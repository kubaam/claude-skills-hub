"""Fact gate: every fact of a brief is proven by two websites before a frame is rendered.

A weak model invents facts, numbers and URLs. This gate fetches each source page, checks that the copied quote is
really on it (punctuation- and case-insensitive), that every number of the claim appears on a page that carries
the quote, that the two sources sit on different sites, and that every number the narration speaks is backed by
a fact. Failures come back as fix instructions for the writer.
"""

from __future__ import annotations

import hashlib
import html
import random
import re
import time
import http.client
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .brief import Brief

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/126.0.0.0 Safari/537.36")  # live run: 4 of 5 reference sites refused a tool's name
TIMEOUT_S = 20.0
MAX_BYTES = 6_000_000
RETRIES = 3
NUM_RE = re.compile(r"\d[\d,.]*\d|\d")

Fetch = Callable[[str], str]


@dataclass
class FactReport:
    ok: bool
    lines: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def norm(text: str) -> str:
    """Lower case, typographic quotes/dashes folded, punctuation dropped, whitespace collapsed."""
    # citation markers ("[12]", "[ 12 ]", "[a]", "[citation needed]") sit between sentences on Wikipedia HTML but
    # not in its API plain text: a quote spanning two sentences must match both
    t = re.sub(r"\[\s*(?:\d{1,3}|[a-z]|note \d+|citation needed|nb \d+)\s*\]", " ", text, flags=re.IGNORECASE)
    t = t.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"[‐-―]", "-", t)
    t = re.sub(r"(?<=\d)[,  ](?=\d{3}\b)", "", t)  # 3,057 -> 3057
    t = re.sub(r"[^0-9a-z]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def numbers(text: str) -> set[str]:
    """Numbers a sentence states, in norm() form (3,057 -> 3057; 1.5 -> "1 5", as norm() renders the page)."""
    out: set[str] = set()
    for m in NUM_RE.finditer(text):
        n = m.group(0).replace(",", "").rstrip(".").replace(".", " ")
        if len(n) == 4 and n.startswith(("18", "19", "20")):
            continue  # a year: scripts say "back then", years are lint errors anyway
        out.add(n)
    return out


def page_text(raw: str) -> str:
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return html.unescape(t)


def domain(url: str) -> str:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    host = host.removeprefix("www.")
    parts = host.split(".")
    # en.wikipedia.org and de.wikipedia.org are one site
    return ".".join(parts[-2:]) if len(parts) > 2 and not re.match(r"^\d+$", parts[-1]) else host


def http_fetch(cache: Path | None = None) -> Fetch:
    """A fetcher with retries (exponential backoff + jitter, Retry-After honoured) and an on-disk cache."""

    def fetch(url: str) -> str:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        if cache is not None:
            hit = cache / f"{key}.txt"
            if hit.is_file():
                return hit.read_text("utf-8")
        last: Exception | None = None
        for attempt in range(RETRIES):
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                                                       "Accept-Language": "en-US,en;q=0.9"})
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                    raw = resp.read(MAX_BYTES)
                    charset = resp.headers.get_content_charset() or "utf-8"
                text = page_text(raw.decode(charset, "replace"))
                if cache is not None:
                    cache.mkdir(parents=True, exist_ok=True)
                    (cache / f"{key}.txt").write_text(text, "utf-8")
                return text
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code not in (429, 500, 502, 503, 504):
                    break
                wait = exc.headers.get("Retry-After") if exc.headers else None
                delay = float(wait) if wait and wait.isdigit() else 2.0 ** attempt
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:  # a cut-off body too
                last = exc
                delay = 2.0 ** attempt
            time.sleep(min(30.0, delay) + random.uniform(0, 0.5))
        raise OSError(f"fetch {url} failed after retries: {last}")

    return fetch


def check(brief: Brief, fetch: Fetch) -> FactReport:
    """Prove every fact of the brief and back every spoken number. Network errors count as an unproven source."""
    rep = FactReport(ok=True)
    pages: dict[str, str | None] = {}

    def page(url: str) -> str | None:
        if url not in pages:
            try:
                pages[url] = norm(fetch(url))
            except OSError as exc:
                pages[url] = None
                rep.lines.append(f"  fetch failed: {url}: {exc}")
        return pages[url]

    backed: set[str] = set()
    for i, fact in enumerate(brief.facts):
        proven: list[str] = []
        problems: list[str] = []
        for j, src in enumerate(fact.sources):
            text = page(src.url)
            if text is None:
                problems.append(f"facts[{i}].sources[{j}].url: {src.url} cannot be opened; use a real, public page")
                continue
            if norm(src.quote) not in text:
                problems.append(f"facts[{i}].sources[{j}].quote: {src.quote!r} is not on {src.url}; copy 4+ words "
                                "exactly as the page writes them")
                continue
            proven.append(src.url)
        sites = {domain(u) for u in proven}
        if len(sites) < 2:
            problems.append(f"facts[{i}]: proven by {len(sites)} website(s) ({', '.join(sorted(sites)) or 'none'}); "
                            "a fact needs quotes from 2 different websites")
        for n in sorted(numbers(fact.claim)):
            if not any(re.search(rf"\b{re.escape(n)}\b", pages[u] or "") for u in proven):
                problems.append(f"facts[{i}].claim: the number {n} is not on any page that carries the quote; fix "
                                "the number or quote the sentence that states it")
        if problems:
            rep.ok = False
            rep.errors += problems
            rep.lines.append(f"FACT   FAIL #{i} {fact.claim}")
        else:
            backed |= numbers(fact.claim)
            rep.lines.append(f"FACT   PASS #{i} {fact.claim} ({', '.join(sorted(sites))})")
    for i, beat in enumerate(brief.beats):
        for n in sorted(numbers(beat.text) - backed):
            rep.ok = False
            rep.errors.append(f"beats[{i}].text: says {n}, but no proven fact states {n}; add the fact with two "
                              "sources or drop the number")
    rep.lines.append(f"=> {'PASS' if rep.ok else 'FAIL'} facts ({len(brief.facts)} checked)")
    return rep

