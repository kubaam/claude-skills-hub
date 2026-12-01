"""One prompt -> finished film, with any language model, weak or strong.

The model only does two small text jobs, each checked by code and retried with the exact errors:
1. research: pick 3-6 true facts with an exact quote from the source text the code fetched (Wikipedia), which the
   code then proves against a second website found among the article's own references;
2. write: fill the brief form (brief.py) from those proven facts.
Everything else is code: compose (cameras, sets, cast, acting, props, light), the script/hook/lint gates, the
storyboard world gates and the render. A model that writes poor JSON or a weak script gets the gate output back
until it passes or the round budget runs out; the best passing brief wins.

LLM backends (pick one; no model is bundled and nothing runs locally unless you point it there):
- cmd: any shell command that reads the prompt on stdin and prints the answer (an AI CLI, a wrapper script);
- url: any OpenAI-compatible /chat/completions endpoint (base URL, model and key from the environment).
"""

from __future__ import annotations

import difflib
import hashlib
import json
import math
import os
import random
import re
import zlib
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import brief as brief_mod
from . import retention
from . import compose, facts

Llm = Callable[[str], str]
Gate = Callable[[Path], tuple[bool, list[str]]]

LLM_TIMEOUT_S = 3600.0  # the adapter may wait 30 min for the shared browser, then retry a busy app; 600 s cut that wait short
WIKI_API = "https://en.wikipedia.org/w/api.php"
MATERIAL_CHARS = 14000
# auto mode holds a model's script to the authoring guide's aim, above the render gate (70): a weak model that
# scrapes past 70 gets the fix list back instead of shipping a flat hook (live run: "A worker stands ... 75/100")
HOOK_BAR = 85
SCRIPT_BAR = 85
# short: 53-66 s read at the pause-capped ~2.95 words/s; the 19 most viral reference Shorts run 58-69 s (median 65 s,
# about 200 words); ours ran 38-42 s (survey 2026-11-26)
WORDS: dict[str, tuple[int, int]] = {"short": (155, 195), "long": (1500, 100000)}
RESEARCH_TARGET: dict[str, int] = {"short": 5, "long": 12}  # proven facts to collect (numbers build the ladder)
EXAMPLE_BRIEF = Path(__file__).resolve().parents[2] / "examples" / "briefs" / "comet.json"
TOP_PROBLEMS = 4  # a small model fixes a few problems per round well and drowns in fourteen
LLM_FAILS_MAX = 3  # consecutive failed model calls before the run gives up
STALL_ROUNDS = 2# revisions without a better draft before the model gets a fresh write prompt
# a year, never a count: "2000 meters" stays (live risk: it became "back then meters")
YEAR_RE = re.compile(r"\b(?:(?:in|by|during|of|from) )?(?:1[5-9]|20)\d\d\b"
                     r"(?! ?(?:met|feet|foot|mile|ton|pound|kilo|km\b|kg\b|m\b|people|men\b|dollar|times|cycle|hour|day"
                     r"|degree|gallon|lit|fathom|yard|inch|volt|watt|horse|rpm|percent|%))")


def fix_years(raw: dict[str, object]) -> list[str]:
    """Mechanical text repair: a year in a beat becomes "back then" (lint bans years; models keep writing them)."""
    fixed: list[str] = []
    beats = raw.get("beats")
    for i, b in enumerate(beats if isinstance(beats, list) else []):
        text = b.get("text") if isinstance(b, dict) else None
        if isinstance(text, str) and YEAR_RE.search(text):
            new = re.sub(r"\s{2,}", " ", YEAR_RE.sub("back then", text))
            b["text"] = new
            fixed.append(f"beats[{i}].text: year -> 'back then'")
    return fixed
MAX_REFERENCE_PAGES = 120  # read in parallel and cached; an article's facts are stated by its references
FETCH_WORKERS = 4
STOP = frozenset(["the", "a", "an", "of", "in", "on", "at", "to", "and", "or", "for", "with", "by", "from", "as", "is", "was", "were", "be", "been", "that", "this", "it", "its", "into", "after", "before", "their", "his", "her", "they", "them", "than", "then"])


class AutoError(RuntimeError):
    """The pipeline stopped; the message says at which step and why."""


# ---------------------------------------------------------------- LLM backends
def cmd_llm(command: str, timeout: float = LLM_TIMEOUT_S) -> Llm:
    """Prompt on stdin, answer on stdout, through the user's own shell (so aliases and wrappers work)."""

    def ask(prompt: str) -> str:
        try:
            r = subprocess.run(command, input=prompt, capture_output=True, text=True, encoding="utf-8",
                               shell=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            raise AutoError(f"LLM command timed out after {timeout:.0f} s: {command}") from exc
        if r.returncode != 0 or not r.stdout.strip():
            raise AutoError(f"LLM command failed (exit {r.returncode}): {command}\n{r.stderr.strip()[-600:]}")
        return r.stdout

    return ask


Vision = Callable[[str, Sequence[Path]], str]
FILES_ENV = "STICKSTUDIO_LLM_FILES"  # image paths for the model, joined with os.pathsep


def cmd_vision(command: str, timeout: float = LLM_TIMEOUT_S) -> Vision:
    """The same --llm-cmd, shown pictures: their paths go to the command in STICKSTUDIO_LLM_FILES (an adapter that
    can upload files reads it; scripts/llm_adapters/noter_gemini.py does)."""

    def ask(prompt: str, files: Sequence[Path]) -> str:
        env = {**os.environ, FILES_ENV: os.pathsep.join(str(Path(f).resolve()) for f in files)}
        try:
            r = subprocess.run(command, input=prompt, capture_output=True, text=True, encoding="utf-8",
                               shell=True, timeout=timeout, check=False, env=env)
        except subprocess.TimeoutExpired as exc:
            raise AutoError(f"vision command timed out after {timeout:.0f} s: {command}") from exc
        if r.returncode != 0 or not r.stdout.strip():
            raise AutoError(f"vision command failed (exit {r.returncode}): {command}\n{r.stderr.strip()[-600:]}")
        return r.stdout

    return ask


def url_llm(base: str, model: str, key: str | None, timeout: float = LLM_TIMEOUT_S) -> Llm:
    """OpenAI-compatible chat completions with retries (exponential backoff + jitter, Retry-After honoured)."""
    endpoint = base.rstrip("/") + ("" if base.rstrip("/").endswith("/chat/completions") else "/chat/completions")

    def ask(prompt: str) -> str:
        body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                           "temperature": 0.4}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        last: Exception | None = None
        for attempt in range(4):
            req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                return str(data["choices"][0]["message"]["content"])
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code not in (429, 500, 502, 503, 504):
                    raise AutoError(f"LLM endpoint {endpoint} answered HTTP {exc.code}: "
                                    f"{exc.read().decode('utf-8', 'replace')[:400]}") from exc
                wait = exc.headers.get("Retry-After") if exc.headers else None
                delay = float(wait) if wait and wait.isdigit() else 2.0 ** attempt
            except (urllib.error.URLError, TimeoutError, ConnectionError, KeyError, ValueError) as exc:
                last = exc
                delay = 2.0 ** attempt
            time.sleep(min(60.0, delay) + random.uniform(0, 0.5))
        raise AutoError(f"LLM endpoint {endpoint} failed after retries: {last}")

    return ask


def llm_from_env(cmd: str | None = None) -> Llm:
    """--llm-cmd, else STICKSTUDIO_LLM_CMD, else STICKSTUDIO_LLM_URL (+ _MODEL, _KEY)."""
    command = cmd or os.environ.get("STICKSTUDIO_LLM_CMD")
    if command:
        return cmd_llm(command)
    base = os.environ.get("STICKSTUDIO_LLM_URL")
    if base:
        return url_llm(base, os.environ.get("STICKSTUDIO_LLM_MODEL", "auto"), os.environ.get("STICKSTUDIO_LLM_KEY"))
    raise AutoError("no language model configured: pass --llm-cmd \"<command that reads stdin>\" or set "
                    "STICKSTUDIO_LLM_CMD, or STICKSTUDIO_LLM_URL (+ STICKSTUDIO_LLM_MODEL, STICKSTUDIO_LLM_KEY) for "
                    "an OpenAI-compatible endpoint")


def json_block(text: str, keys: Sequence[str] = ()) -> object:
    """The answer's JSON object: the first top-level one holding every key in `keys`, else the largest.

    Models wrap JSON in fences, prose and <think> blocks, and often quote a small example object before the real
    answer (live runs: 9 of 12 rounds returned a lone {"kind": ...} instead of the brief)."""
    t = re.sub(r"(?s)<think>.*?</think>", "", text)
    decoder = json.JSONDecoder()
    found: list[tuple[int, dict[str, object]]] = []
    pos = t.find("{")
    while pos != -1:
        try:
            obj, end = decoder.raw_decode(t, pos)
        except json.JSONDecodeError:
            pos = t.find("{", pos + 1)
            continue
        if isinstance(obj, dict):
            found.append((end - pos, obj))
            if keys and all(k in obj for k in keys):
                return obj
        pos = t.find("{", end)  # skip the nested objects of this one
    if not found:
        raise ValueError("the answer holds no JSON object")
    return max(found, key=lambda f: f[0])[1]


# ---------------------------------------------------------------- research material
@dataclass
class Material:
    title: str
    url: str
    text: str
    references: list[str] = field(default_factory=list)


def _get_json(url: str, fetch_raw: Callable[[str], str]) -> object:
    return json.loads(fetch_raw(url))


def raw_fetch(url: str) -> str:
    # the encyclopedia asks tools to name themselves and to keep the request rate low: one cached answer per
    # query for a month, so reruns and later films of the same subject cost no request
    hit = WIKI_CACHE / (hashlib.sha256(url.encode("utf-8")).hexdigest()[:32] + ".json")
    if hit.is_file() and time.time() - hit.stat().st_mtime < WIKI_CACHE_S:
        return hit.read_text("utf-8")
    req = urllib.request.Request(url, headers={"User-Agent": WIKI_AGENT})
    for attempt in range(FETCH_TRIES):
        try:
            with urllib.request.urlopen(req, timeout=facts.TIMEOUT_S) as resp:
                raw: bytes = resp.read(facts.MAX_BYTES)
            text = raw.decode("utf-8", "replace")
            try:
                WIKI_CACHE.mkdir(parents=True, exist_ok=True)
                hit.write_text(text, "utf-8")
            except OSError:
                pass  # a cache that cannot be written never stops a film
            return text
        except urllib.error.HTTPError as exc:  # live run: Wikipedia answered 429 to a burst of requests
            if exc.code not in (429, 500, 502, 503, 504) or attempt + 1 == FETCH_TRIES:
                raise AutoError(f"fetch failed (HTTP {exc.code}) for {url[:120]}") from exc
            wait = exc.headers.get("Retry-After", "") if exc.headers else ""
            time.sleep(min(120.0, float(wait)) if wait.isdigit() else 5.0 * 3 ** attempt + random.uniform(0, 3))
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt + 1 == FETCH_TRIES:
                raise AutoError(f"fetch failed ({exc}) for {url[:120]}") from exc
            time.sleep(2.0 * 2 ** attempt + random.uniform(0, 1))
    raise AutoError(f"fetch failed for {url[:120]}")


FETCH_TRIES = 4
WIKI_AGENT = "stickstudio/1.0 (narrated cartoon fact research; cached, low volume) python-urllib"
WIKI_CACHE = Path.home() / ".cache" / "stickstudio" / "wiki"
WIKI_CACHE_S = 30 * 86400.0


TITLE_WORDS = frozenset("why how what when where who if you could would should not never the a an is are was were do "
                        "does did can will that this these those way than they it its inside into about really "
                        "ever nobody everyone your our their and or of to in on for with from".split())


def topic_queries(topic: str) -> list[str]:
    """Search terms for a topic, most specific first: the topic, its part before a colon or dash, and its subject
    words without question and filler words ("Why you could not survive inside a whale" -> "survive whale")."""
    head = re.split(r"\s*[:\u2013\u2014|]\s*|\s+-\s+", topic.strip())[0]
    words = [w for w in re.findall(r"[A-Za-z0-9']+", topic) if w.lower() not in TITLE_WORDS]
    head_words = [w for w in re.findall(r"[A-Za-z0-9']+", head) if w.lower() not in TITLE_WORDS]
    out = [topic.strip(), head, " ".join(words[:6]), " ".join(head_words[:4]),
           " ".join(sorted(head_words, key=len, reverse=True)[:2])]
    return [q for q in dict.fromkeys(out) if q]


def wikipedia(topic: str, fetch_raw: Callable[[str], str] = raw_fetch, lang: str = "en") -> Material:
    """The best-matching Wikipedia article in `lang`: plain text and its external reference links."""
    api = WIKI_API.replace("//en.", f"//{lang}.") if re.fullmatch(r"[a-z]{2}", lang) else WIKI_API
    title = None
    for query in topic_queries(topic):  # a video title is not a search term: fall back to its subject words
        q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": query, "format": "json",
                                    "srlimit": 1})
        hits = _get_json(f"{api}?{q}", fetch_raw)
        try:
            title = str(hits["query"]["search"][0]["title"])  # type: ignore[index]
            break
        except (KeyError, IndexError, TypeError):
            continue
    if title is None:
        raise AutoError(f"Wikipedia has no article for {topic!r}; pass --brief or a more specific topic")
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts|extlinks", "explaintext": 1, "titles": title,
                                "format": "json", "ellimit": 500, "redirects": 1})
    data = _get_json(f"{api}?{q}", fetch_raw)
    page = next(iter(data["query"]["pages"].values()))  # type: ignore[index]
    text = str(page.get("extract", ""))
    links = [str(e.get("*", "")) for e in page.get("extlinks", [])]
    refs = [u for u in links if u.startswith(("http://", "https://")) and facts.domain(u) not in
            ("wikipedia.org", "wikimedia.org", "wikidata.org", "archive.org", "doi.org", "worldcat.org", "jstor.org",
             "books.google.com", "google.com")]
    host = api.split("/w/api.php")[0]
    url = f"{host}/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
    return Material(title, url, text, list(dict.fromkeys(refs)))


def _content_words(text: str) -> set[str]:
    return {w for w in facts.norm(text).split() if len(w) > 3 and w not in STOP}


def locate(quote: str, source_norm: str, min_ratio: float = 0.85) -> str | None:
    """The source fragment a paraphrased quote was taken from (normalised words), or None when nothing is close.

    Same-length token windows (+-2 words) scored with difflib; numbers must survive unchanged, so a "close" quote
    with another number never snaps to the source."""
    q = facts.norm(quote).split()
    src = source_norm.split()
    if len(q) < 4 or not src:
        return None
    nums = facts.numbers(quote)
    best: tuple[float, str] | None = None
    first = set(q[:3]) | set(q[-3:])
    for i, tok in enumerate(src):
        if tok not in first:
            continue  # anchor windows on the quote's opening or closing words: fast on 2,000-word articles
        for n in (len(q) - 2, len(q), len(q) + 2):
            for start in (i, i - n + 1):
                if start < 0 or start + n > len(src):
                    continue
                window = src[start:start + n]
                ratio = difflib.SequenceMatcher(None, q, window).ratio()
                text = " ".join(window)
                if ratio >= min_ratio and all(re.search(rf"\b{re.escape(x)}\b", text) for x in nums) \
                        and (best is None or ratio > best[0]):
                    best = (ratio, text)
    return best[1] if best else None


def second_source(claim: str, pages: dict[str, str], exclude: str) -> brief_mod.Source | None:
    """A sentence on another website that states the claim's numbers and most of its words, as a source + quote."""
    nums = facts.numbers(claim)
    words = _content_words(claim)
    best: tuple[float, str, str] | None = None
    for url, text in pages.items():
        if facts.domain(url) == facts.domain(exclude):
            continue
        for sent in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)):
            ns = facts.norm(sent)
            if len(ns.split()) < 6 or any(not re.search(rf"\b{re.escape(n)}\b", ns) for n in nums):
                continue
            share = len(words & set(ns.split())) / max(1, len(words))
            # a distinctive number (3+ digits) on the page is strong evidence: fewer shared words are enough
            need = 0.3 if any(len(n.replace(" ", "")) >= 3 for n in nums) else 0.45
            if share >= need and (best is None or share > best[0]):
                best = (share, url, sent)
    if best is None:
        return None
    words_list = best[2].split()
    # a 20-word window around the first number (page "sentences" can be whole nav blocks without full stops)
    at = next((i for i, w in enumerate(words_list) if nums and any(n in facts.norm(w).split() for n in nums)), 0)
    lo = max(0, at - 10)
    quote = " ".join(words_list[lo:lo + 20])
    return brief_mod.Source(best[1], quote.strip(" \"'“”"))


# ---------------------------------------------------------------- prompts
def research_prompt(topic: str, m: Material, fmt: str, feedback: Sequence[str]) -> str:
    fb = ("\nYour previous answer had these problems; fix every one:\n- " + "\n- ".join(feedback)) if feedback else ""
    return (
        f"Topic: {topic}\nSource: {m.url}\n\nSOURCE TEXT:\n{m.text[:MATERIAL_CHARS]}\n\n"
        "Pick the 4-6 most surprising TRUE facts from the SOURCE TEXT that tell one story for a "
        f"{'35-second Short' if fmt == 'short' else 'long video'}: a person or group does something odd, others "
        "doubt it, and a number proves the point. Prefer facts with specific numbers.\n"
        "For each fact copy ONE exact sentence fragment (8-25 words) from the SOURCE TEXT that states it.\n"
        "Quote sentences that name their subject (never one that opens with It, They, This).\n"
        "For each fact also search the web and give 2 addresses of OTHER websites (not Wikipedia) that state the"
        " same fact with the same number: a museum, a university, a news or science site. A program opens each"
        " address and checks the words, so give only pages you found.\n"
        "Output JSON only: {\"facts\": [{\"claim\": \"the fact in plain words, numbers as digits\", "
        "\"quote\": \"exact words from the source text\", \"urls\": [\"https://...\", \"https://...\"]}]}" + fb)


def example_beats() -> str:
    """The worked example a small model imitates: one line per beat of the shipped Comet brief."""
    raw = json.loads(EXAMPLE_BRIEF.read_text("utf-8"))
    keep = ("beat", "text", "place", "who", "do", "feel", "other_do", "other_feel", "prop")
    rows = [json.dumps({k: b[k] for k in keep if k in b}, ensure_ascii=False) for b in raw["beats"]]
    head = json.dumps({k: raw[k] for k in ("title", "cast", "places")}, ensure_ascii=False)
    return head + "\n" + "\n".join(rows)


def revise_prompt(current: dict[str, object], proven: Sequence[brief_mod.Fact], problems: Sequence[str]) -> str:
    fl = facts_text(proven)
    draft = json.dumps({k: v for k, v in current.items() if k != "facts"}, ensure_ascii=False, indent=1)
    return (
        f"{brief_mod.form()}\n\nProven facts (the only facts and numbers allowed):\n{fl}\n\n"
        f"CURRENT BRIEF:\n{draft}\n\nFix ONLY these problems, keep everything else exactly as it is, and return the "
        "full corrected JSON:\n- " + "\n- ".join(problems))


def write_prompt(topic: str, proven: Sequence[brief_mod.Fact], fmt: str, style: str, feedback: Sequence[str]) -> str:
    fl = facts_text(proven)
    fb = ("\nYour previous brief failed these checks; fix every one and return the FULL corrected JSON:\n- "
          + "\n- ".join(feedback)) if feedback else ""
    return (
        f"{brief_mod.form()}\n\nEXAMPLE of a brief that scores 95/100 (copy its shape and energy, not its topic):\n"
        f"{example_beats()}\n\nWrite the brief for a {fmt} {style} video about: {topic}\n"
        "The hook must show a person doing a strange, specific act (\"An engineer sinks a whole jet airliner in a"
        " giant tank\"), never a mood (\"something feels wrong\"). The doubt beat quotes a mocker. The reveal explains"
        " WHY in plain words. Every number you say must come from the facts.\n"
        f"Use ONLY these proven facts (do not add other facts or numbers):\n{fl}\n"
        "Leave \"facts\" as [] (the studio inserts the proven facts).\n"
        f"Set \"format\": \"{fmt}\" and \"style\": \"{style}\"." + fb)


# ---------------------------------------------------------------- the writer chain (one small job per prompt)
def _rules() -> str:
    form = brief_mod.form()
    return form[form.index("Beat order:"):]


AVOID = "avoid: "  # a lesson from earlier films (not a problem of this answer)


def _fb(feedback: Sequence[str]) -> str:
    lessons = [f[len(AVOID):] for f in feedback if f.startswith(AVOID)]
    problems = [f for f in feedback if not f.startswith(AVOID)]
    return (("\nMistakes earlier scripts made most often; avoid each:\n- " + "\n- ".join(lessons)) if lessons else "") \
        + (("\nProblems in your previous answer; fix every one:\n- " + "\n- ".join(problems)) if problems else "")


HOOK_CANDIDATES = 6
SPOKEN_WORDS = 14  # the real voice reads ~2.4 words/s and a shot lasts at most 6 s (live run: 17 words took 7.8 s)


HOOK_ROLES = ("engineer, scientist, inventor, pilot, captain, sailor, diver, officer, soldier, guard, farmer, miner,"
              " builder, mechanic, driver, doctor, professor, manager, banker, mayor, hunter, reporter, king, thief")


# The shape of the most-watched narrated cartoon Shorts (6-35 million views each, 58-69 s, studied 2026-11-26):
# an invented little drama built around ONE real mechanism. A nobody does a strange, costly act with a plain
# object; the boss and a rival laugh; the rival does it the "perfect" way and wins at first; a test comes
# (heat, ice, weight, time) and climbs step by step; the rival's perfect version fails; the last line states the
# real cause in plain words. Only the mechanism is a claim about the real world.
PARABLE = (
    "(none) This video is an INVENTED STORY built around ONE REAL MECHANISM of physics, nature, engineering, money"
    " or human behaviour that fits the topic (steel grows in heat, dried peas swell in water, liquid sloshes in a"
    " half-empty tank, people copy the crowd). Choose the mechanism first; it must be true and simple.\n"
    "The story: a nobody named only by role does a strange, costly act with a plain object, again and again; a"
    " boss and a rival laugh at it in short spoken quotes; the rival does it the normal, perfect-looking way and"
    " wins at first; then a test comes and climbs step by step; the rival's version fails in a visible way and"
    " the hero's holds. The reveal names the real mechanism in plain words; the last line shows its result.\n"
    "Every line is one visible action with the same 2-3 characters and the same 1-2 objects in one or two places."
    " Wherever these instructions ask for a number from the facts or a proven number, use a count from your own"
    " story in digits (5 walls, 39 feet, 300 gallons, 10,000 peas) and let it grow on the SAME thing. Wherever"
    " they say to state only what the facts state, state only what happens in your story and the one real"
    " mechanism. Never state a real statistic, a year, a real person, company, brand, product, study or event.")


def story_mode() -> bool:
    """Shorts are told as an invented story around one real mechanism unless STICKSTUDIO_STORY=0 asks for a
    researched film (owner 2026-11-26: match the most-watched cartoon Shorts, which are exactly that)."""
    return os.environ.get("STICKSTUDIO_STORY", "1") != "0"


def facts_text(proven: Sequence[brief_mod.Fact]) -> str:
    """The facts block of every writer and critic prompt; without facts, the rules of an invented story."""
    return "\n".join(f"- {f.claim}" for f in proven) if proven else PARABLE


def hook_prompt(topic: str, proven: Sequence[brief_mod.Fact], feedback: Sequence[str]) -> str:
    """Writer prompt 0: several first sentences; code scores them and keeps the best (a weak model rarely writes a
    95-point hook on demand, but one of six usually is). The numbered rules are the scorer's own parts."""
    fl = facts_text(proven)
    rule = next(ln for ln in _rules().splitlines() if ln.startswith("hook:"))
    return (
        f"Topic of a cartoon video: {topic}\nProven facts:\n{fl}\n\n"
        f"Write {HOOK_CANDIDATES} different first sentences (hooks) for it.\n{rule}\n"
        "A program scores every hook on these points; give each hook ALL of them, in this order:\n"
        "1. Pick the shape that fits THIS topic. A topic about what people did: open with A or An and a role"
        f" (one of: {HOOK_ROLES}). A topic about nature, the body, space, science or a what-if: open with"
        " \"If you\" and a visible act, then the extreme result.\n"
        "2. Right after the role (or after \"If you\") comes one strange, visible action verb in the present"
        " tense (sinks, welds, buries, paints, bolts, floods, drags, straps, chains, hangs, falls, swallows)."
        " Never is, was, has, makes, wants, tries, decides, builds or uses.\n"
        "3. Then the concrete object of THIS story that the person acts on: a plain thing you can draw (a ship, a"
        " tank, a hatch, a window, a cable), never an idea.\n"
        "4. One number from the facts, written in digits (10,916 not ten thousand).\n"
        "5. Then a comma, a tension word (but, until, only, never, without) and the twist that makes a viewer ask"
        " why.\n"
        f"6. 10-{SPOKEN_WORDS} words in total. A statement. No year, no question mark, none of the words something,"
        " thing, amazing, incredible, crazy, story, journey, just, really, very.\n"
        "7. Only what the facts state: no invented act, place or number.\n"
        "Shapes: \"A <role> <strange verb> <object> <number detail>, but <twist>.\" or \"If you <strange verb>"
        " <object>, only <number detail> <extreme result>.\"\n"
        "Make the hooks really different from each other: another verb, another object or another twist in each.\n"
        "Output JSON only: {\"hooks\": [\"...\", \"...\"]}" + _fb(feedback))


def pick_hook(topic: str, proven: Sequence[brief_mod.Fact], llm: Llm) -> tuple[str | None, object]:
    """(the best-scoring hook or None, the raw answer). Candidates with an unproven number are dropped."""
    allowed = set().union(*(facts.numbers(f.claim) for f in proven)) if proven else set()
    best: tuple[int, str] | None = None
    fb: list[str] = []
    got: object = None
    for _ in range(CHAIN_TRIES):
        try:
            got = json_block(llm(hook_prompt(topic, proven, fb)), ("hooks",))
        except ValueError:
            return (best[1] if best else None), None
        rows = got.get("hooks") if isinstance(got, dict) else None
        if not isinstance(rows, list):
            return (best[1] if best else None), got
        for h in rows:
            if isinstance(h, str) and h.strip() and (not proven or not facts.numbers(h) - allowed):
                sc = retention.score_hook(h.strip())
                if best is None or sc.total > best[0]:
                    best = (sc.total, h.strip())
                    fb = [f"the best hook so far scores {sc.total}/100; " + HOOK_PARTS[k][1]
                          for k, v in sc.parts.items() if k in HOOK_PARTS and v < HOOK_PARTS[k][0]][:4]
        if best and best[0] >= HOOK_BAR:
            break
        fb = fb or ["no hook used only the facts' numbers; use one proven number and nothing invented"]
    return (best[1] if best else None), got


def ladder_hint(proven: Sequence[brief_mod.Fact]) -> str:
    """A concrete count-up for the escalate lines, computed from a proven number (models skip an abstract rule)."""
    nums = sorted({int(n) for f in proven for n in facts.numbers(f.claim) if n.isdigit() and 10 <= int(n) <= 100000})
    if not nums:
        return ""
    top = nums[-1]

    def step(v: float) -> int:
        mag = 10 ** (len(str(int(v))) - 1)
        return max(1, int(v // mag * mag))

    a, b = step(top / 3), step(top * 2 / 3)
    if not a < b < top:
        return ""
    return (f"The escalate lines count ONE number up on the same object, one step per line, for example"
            f" {a:,} -> {b:,} -> {top:,} (only {top:,} is a proven fact; the lower steps are the count-up).\n")


LINE_COUNT = {"short": (13, 17), "long": (13, 15)}  # short: 155-195 words at 8-14 words a line


def script_card() -> str:
    """The scorer's rules as a checklist with its own trigger words (a model cannot guess a closed word list)."""
    return (
        "CHECKLIST: a program scores the script on these points and rejects it when one is missing.\n"
        "1. Every line names what a camera can film: a person by role (the engineer, a sailor), a number, or a"
        " plain object (ship, hatch, cable, window, tank). No line of pure opinion or mood.\n"
        "2. Beat order: hook, setup, doubt, escalate, escalate, escalate, reveal, payoff (one bridge after the hook"
        " is allowed). The reveal is the second-to-last or third-to-last line, never the last one.\n"
        "3. doubt: a mocking quote in \"double quotes\" of at most 12 words, plus who says it and a mocking verb:"
        " \"It will sink like a stone,\" laughs a sailor. ONE MORE line before the reveal shows a person who"
        " laughs, smirks, scoffs or mocks.\n"
        "4. Three escalate lines in a row. Each starts with Then, So, Now or Finally and states a BIGGER number"
        " than the line before, about the same object, in digits (1,000 then 5,000 then 10,916).\n"
        "5. Two different lines before the reveal use one of: but, until, only, never, nobody, without, secret."
        " They open the question the reveal answers.\n"
        "6. reveal: starts with \"You see,\" then the plain cause in one sentence that names an object.\n"
        f"7. payoff (the last line): at most {SPOKEN_WORDS} words, a visible object and one impact verb (falls,"
        " sinks, cracks, snaps, crashes, lands, hits, breaks, drops, collapses, bursts). No moral, no lesson, no"
        " call to action.\n"
        "8. Forbidden in every line: years, questions, the words just, really, very, actually, literally,"
        " basically, something, thing, stuff, amazing, incredible. Any number must be one of the facts' numbers"
        " (only the lower steps of the count-up in the escalate lines may be round numbers below a fact's number).\n"
        "9. Present tense, active voice, plain words a ten-year-old knows. Each line is exactly ONE sentence.\n"
        "10. The lines tell ONE chain of events in time order: each line follows from the line before it.\n")


def lines_prompt(topic: str, proven: Sequence[brief_mod.Fact], fmt: str, style: str, feedback: Sequence[str],
                 hook: str | None = None) -> str:
    """Writer prompt 1: only the spoken sentences (no staging, no choices to get wrong)."""
    fl = facts_text(proven)
    ex = json.loads(EXAMPLE_BRIEF.read_text("utf-8"))
    rows = "\n".join(json.dumps({"beat": b["beat"], "text": b["text"]}, ensure_ascii=False) for b in ex["beats"])
    lo, hi = WORDS[fmt]
    n_lo, n_hi = LINE_COUNT[fmt]
    return (
        f"Write the narration of a {fmt} {style} cartoon video about: {topic}\n"
        f"{n_lo}-{n_hi} lines, one spoken sentence per line, 8-{SPOKEN_WORDS} words each (a longer line cannot be"
        f" shown in one shot), {lo}-{hi} words in total.\n{_rules()}\n"
        + (f"Line 0, the hook, is already written; keep it word for word: {hook}\n" if hook else
           "The hook shows a person doing a strange, specific act on an object, never a mood.\n")
        + ladder_hint(proven) + script_card() +
        f"Use ONLY these proven facts and their numbers:\n{fl}\n\n"
        f"EXAMPLE that scores 95/100 (copy its shape and energy, never its words or its topic):\n{rows}\n\n"
        "Before you answer, read your lines against checklist points 1-10 and fix what fails.\n"
        "Output JSON only: {\"title\": \"<= 70 chars\", \"lines\": [{\"beat\": \"hook\", \"text\": \"...\"}, ...]}"
        + _fb(feedback))


def script_problems(lines: Sequence[dict[str, object]], proven: Sequence[brief_mod.Fact], fmt: str) -> list[str]:
    """The script scored by code right after it is written, before any staging prompt is spent on it: unproven
    numbers, the word budget and the scorer's own fixes. Form that code repairs later (a long line) is not listed."""
    texts = [str(b.get("text") or "").strip() for b in lines]
    out: list[str] = []
    allowed = set().union(*(facts.numbers(f.claim) for f in proven)) if proven else set()
    top = max((float(n.replace(" ", ".")) for n in allowed), default=0.0)
    for i, (b, t) in enumerate(zip(lines, texts)):
        extra = {n for n in facts.numbers(t) - allowed if not (b.get("beat") == "escalate" and ladder_step(n, top))}
        if not proven:
            extra = set()  # an invented story counts its own things
        if extra:
            out.append(f"beats[{i}].text: says {', '.join(sorted(extra))}, which no proven fact states; use only the "
                       "facts' numbers")
    words = sum(len(t.split()) for t in texts)
    lo, hi = WORDS[fmt]
    if not lo <= words <= hi:
        out.append(f"script: {words} words; write {lo}-{hi} (add or cut lines)")
    if not words:
        return out
    joined = " ".join(t if t[-1:] in ".!?\"\u201d" else t + "." for t in texts if t)
    score = retention.score_script(joined, words / retention.WORDS_PER_S_TARGET, fmt)
    if score.total - score.parts.get("pacing", 10) + 10 < SCRIPT_BAR + SCRIPT_MARGIN:
        out += [_fix(f) for f in score.fixes if not f.startswith(("Pacing", "Split sentence", "Hook "))]
    return out


SCRIPT_MARGIN = 5  # the real gate times the voice; the early check keeps this many points in hand
LINES_TRIES = 3  # the script alone: one draft and up to two repairs, before staging and acting are asked


def _numbered(lines: Sequence[dict[str, object]]) -> str:
    return "\n".join(f"{i}. [{b.get('beat')}] {b.get('text')}" for i, b in enumerate(lines))


PLACE_GUIDE = ("airfield = runway, hangar, aircraft; test_facility = laboratory, workshop, factory hall, test tank;"
               " office = desks, meetings, headquarters; home = inside a house; town = street, shops, a crowd;"
               " road = highway or country road; nature = forest, mountain, open land; beach = shore, harbour, dock,"
               " a ship at the surface; farm = fields, barn, animals; underwater = below the sea surface")


def staging_prompt(lines: Sequence[dict[str, object]], feedback: Sequence[str]) -> str:
    """Writer prompt 2: who is in the story and where each sentence happens."""
    return (
        f"Script of a cartoon video:\n{_numbered(lines)}\n\n"
        "Choose its cast and places, then give every line a place and the people on screen. A program checks every"
        " rule:\n"
        "1. cast: 2-4 people, snake_case ids, each with the role that fits what the script calls that person. The"
        " person of line 0 is the main character.\n"
        f"2. places: one per REAL location of the script, at most 3. Pick the kind by where it happens: {PLACE_GUIDE}.\n"
        "3. objects of a place: first the thing the lines there are about, then at most 2 more that those lines"
        " name. Never an object the script does not name; never decoration.\n"
        "4. Each line gets the place where its action happens. Lines in the same location share one place id. Do"
        " not jump back and forth between places.\n"
        "5. who = the people on screen, the one who acts first. Line 0 always shows the main character. The doubt"
        " line shows the mocker first and the main character second.\n"
        "6. A line only about a machine, an animal or a number has \"who\": []. Nobody stands under water or in"
        " the sky: lines there have \"who\": [].\n"
        "7. Never the same single person alone for more than 3 lines in a row.\n"
        f"roles: {', '.join(brief_mod.ROLES)}\nplace kinds: {', '.join(brief_mod.PLACES)}\n"
        f"objects: {', '.join(brief_mod.OBJECTS)}\n"
        "If the thing the story is about is not in the objects list, leave it out here (it is modelled later).\n"
        "Output JSON only: {\"cast\": {\"<id>\": \"<role>\"}, \"places\": {\"<id>\": {\"kind\": \"<kind>\","
        " \"objects\": [...]}}, \"beats\": [{\"place\": \"<place id>\", \"who\": [\"<cast id>\"]}]}"
        f" with exactly {len(lines)} beats, in line order." + _fb(feedback))


def acting_prompt(lines: Sequence[dict[str, object]], staged: Sequence[dict[str, object]],
                  feedback: Sequence[str]) -> str:
    """Writer prompt 3: what each person does and feels in every line, and the number props."""
    rows = "\n".join(f"{i}. [{b.get('beat')}] who={json.dumps(st.get('who'))} {b.get('text')}"
                     for i, (b, st) in enumerate(zip(lines, staged)))
    return (
        f"Script of a cartoon video (who = the people on screen, the first one acts):\n{rows}\n\n"
        "For every line choose the acting.\n"
        f"do / other_do: {', '.join(brief_mod.DOES)}\nfeel / other_feel: {', '.join(brief_mod.FEELS)}\n"
        "How to choose:\n"
        "1. do = what the first person visibly does in THAT line. Take it from the verb of the sentence: carries or"
        " loads = carry; runs or rushes = run; explains or shows = explain or present; points at = point; laughs ="
        " laugh; mocks or scoffs = mock; builds, welds, repairs, tests = work; wins = celebrate or cheer; falls ="
        " fall; hides = hide; calls = phone; waits or wonders = think.\n"
        "2. By beat: hook = the strange act itself (work, carry, pump, present), feel determined. doubt = the"
        " mocker does mock or laugh with feel smirk, the second person gets other_do shrug or think and other_feel"
        " determined. escalate = another do on each line, feel rising from nervous to scared to shocked. reveal ="
        " explain or point, feel confident. payoff = celebrate, cheer, shocked or facepalm with a strong feel.\n"
        "3. stand and talk are the last resort: at most one line each.\n"
        "4. Never the same do on two lines in a row. Never the same feel on three lines in a row.\n"
        "5. other_do and other_feel only when the line has a second person. A line with who=[] gets do stand, feel"
        " neutral.\n"
        "6. prop: every line that states a number gets a counter: {\"id\": \"snake_id\", \"kind\": "
        f"{' | '.join(brief_mod.PROP_KINDS)}, \"label\": \"ONE WORD\", \"value\": <the number of that line>,"
        " \"on_word\": \"<that number exactly as the line writes it>\"}. Lines that climb the same number share"
        " ONE prop id and ONE label (the unit: METERS, TONS, DAYS). A line that names a written sign gets kind sign."
        " No prop on any other line.\n"
        "Output JSON only: {\"beats\": [{\"do\": \"...\", \"feel\": \"...\"}]}"
        f" with exactly {len(lines)} beats, in line order." + _fb(feedback))


CHAIN_TRIES = 2  # attempts per chain step before the round is lost


def _rows(got: object, key: str, n: int | None) -> list[dict[str, object]]:
    rows = got.get(key) if isinstance(got, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError(f'the answer needs a "{key}" list of objects')
    if n is not None and len(rows) != n:
        raise ValueError(f"the answer has {len(rows)} {key}, the script has {n} lines; give exactly {n}")
    return rows


def _step(llm: Llm, build: Callable[[Sequence[str]], str], key: str, n: int | None,
          feedback: Sequence[str] = ()) -> tuple[dict[str, object], list[dict[str, object]]]:
    """One chain step: ask, check the row count, retry once with the exact problem."""
    fb = list(feedback)
    for attempt in range(CHAIN_TRIES):
        try:
            got = json_block(llm(build(fb)), (key,))
            assert isinstance(got, dict)
            if key == "lines" and "lines" not in got and "beats" in got and "cast" in got:
                return got, []  # the model wrote the whole brief at once: take it
            return got, _rows(got, key, n)
        except ValueError as exc:
            if attempt + 1 == CHAIN_TRIES:
                raise
            fb = [str(exc)]
    raise ValueError("unreachable")


def chain_draft(topic: str, proven: Sequence[brief_mod.Fact], llm: Llm, fmt: str, style: str,
                feedback: Sequence[str], log: list[str] | None = None) -> dict[str, object]:
    """A first brief from three small prompts: the sentences, then cast and places, then the acting."""
    if fmt == "long":
        return chain_long(topic, proven, llm, style, feedback, log)
    hook, answer = pick_hook(topic, proven, llm)
    if isinstance(answer, dict) and "beats" in answer and "cast" in answer:
        return answer  # the model wrote the whole brief at once: take it
    got, lines = _step(llm, lambda fb: lines_prompt(topic, proven, fmt, style, fb, hook), "lines", None, feedback)
    if not lines:
        return got
    kept: tuple[list[dict[str, object]], list[str]] | None = None
    for attempt in range(LINES_TRIES):
        if hook:
            lines[0] = {"beat": "hook", "text": hook}  # code keeps the picked hook, whatever the model retyped
        problems = script_problems(lines, proven, fmt)
        if kept is None or len(problems) < len(kept[1]):
            kept = (lines, problems)
        if not kept[1] or attempt + 1 == LINES_TRIES:
            break
        try:  # a repair of the best script so far: the model sees its lines and the exact findings
            _, lines = _step(llm, lambda fb, cur=kept: revise_lines_prompt(
                {"beats": cur[0]}, proven, [*cur[1][:TOP_PROBLEMS + 2], *fb]), "lines", None)
        except ValueError:
            break
        if not lines:
            break
    assert kept is not None
    lines = kept[0]
    if log is not None:
        log.append(f"script check: {len(kept[1])} open finding(s) before staging"
                   + (": " + " | ".join(x[:80] for x in kept[1][:2]) if kept[1] else ""))
    n = len(lines)
    stage, staged = _step(llm, lambda fb: staging_prompt(lines, fb), "beats", n)
    _, acted = _step(llm, lambda fb: acting_prompt(lines, staged, fb), "beats", n)
    beats = [{**a, **st, "beat": ln.get("beat"), "text": ln.get("text")} for ln, st, a in zip(lines, staged, acted)]
    return {"title": got.get("title", topic)[:70] if isinstance(got.get("title", topic), str) else topic[:70],
            "cast": stage.get("cast", {}), "places": stage.get("places", {}), "beats": beats}


LEAK_WORDS = 5  # a run of this many words shared with the worked example is a copied phrase
CRITIC_RUNS = 3  # fact-critic calls per film; after that the draft that passes the gates is taken


def _runs(text: str) -> set[tuple[str, ...]]:
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {tuple(w[i:i + LEAK_WORDS]) for i in range(len(w) - LEAK_WORDS + 1)}


def example_leaks(raw: dict[str, object], proven: Sequence[brief_mod.Fact]) -> list[str]:
    """Lines that reuse a phrase of the worked example (live run: a molasses story said the tank "kept breaking in
    the sky"). Skipped when the film is about the example's own topic."""
    ex = json.loads(EXAMPLE_BRIEF.read_text("utf-8"))
    ex_text = " ".join(str(b.get("text", "")) for b in ex["beats"])
    own = facts.numbers(" ".join(f.claim for f in proven))
    if {n for n in own & facts.numbers(ex_text) if len(n) >= 3}:
        return []
    ex_runs = _runs(ex_text)
    out: list[str] = []
    for i, b in enumerate(raw.get("beats", [])):  # type: ignore[union-attr, arg-type]
        hit = sorted(_runs(str(b.get("text", ""))) & ex_runs) if isinstance(b, dict) else []
        if hit:
            out.append(f"beats[{i}].text: \"{' '.join(hit[0])}\" is copied from the example about another topic; "
                       "say what happened in THIS story")
    return out


def critic_prompt(raw: dict[str, object], proven: Sequence[brief_mod.Fact]) -> str:
    """A separate small job: does every sentence say only what the proven facts state?"""
    fl = facts_text(proven)
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    if not proven:  # an invented story: the only lie it can tell is a claim about the real world
        return (
            f"Narration of an invented cartoon parable (line number, [beat], sentence):\n{_numbered(beats)}\n\n"
            "Which lines claim something about the REAL world: a statistic, a year, a named real person, company,"
            " brand, product, study or historical event? Events and counts inside the invented story are fine.\n"
            "The cause the reveal gives must be a real, well-known effect of physics, nature, engineering, money"
            " or human behaviour; list the reveal line when its cause is false or made up.\n"
            "Output JSON only: {\"unsupported\": [{\"line\": 0, \"why\": \"max 12 words\"}]} (an empty list when"
            " no line does).")
    return (
        f"Proven facts:\n{fl}\n\nNarration (line number, [beat], sentence):\n{_numbered(beats)}\n\n"
        "Which lines state something the facts do not support: an invented event, action, person, cause or number?\n"
        "These are fine: dramatic wording, a mocking quote, a count-up with round numbers below a proven number, a"
        " person described only by role.\n"
        "Output JSON only: {\"unsupported\": [{\"line\": 0, \"why\": \"max 12 words\"}]} (an empty list when every"
        " line is supported).")


def critic(raw: dict[str, object], proven: Sequence[brief_mod.Fact], llm: Llm) -> list[str]:
    """Fix instructions from the fact critic; [] when it finds nothing or cannot answer (it never blocks alone)."""
    try:
        got = json_block(llm(critic_prompt(raw, proven)), ("unsupported",))
    except (ValueError, AutoError):
        return []
    rows = got.get("unsupported") if isinstance(got, dict) else None
    beats = raw.get("beats", [])
    n = len(beats)  # type: ignore[arg-type]
    # the hook's role-and-act wording and the mocking doubter are the format's own devices, not factual claims
    # (live run: the critic flagged "a skeptic scoffs" and the hook on every pass and no draft could ever clear)
    device = {i for i, b in enumerate(beats) if isinstance(b, dict) and b.get("beat") in ("hook", "doubt", "rehook")}  # type: ignore[arg-type]
    out: list[str] = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and isinstance(row.get("line"), int) and 0 <= row["line"] < n \
                and row["line"] not in device:
            out.append(f"beats[{row['line']}].text: states something no proven fact supports "
                       f"({str(row.get('why', ''))[:90]}); say only what the facts state")
    return out


SENSE_MIN = 7
SENSE_RUNS = 5  # sense-critic calls per film


def sense_prompt(topic: str, raw: dict[str, object], proven: Sequence[brief_mod.Fact]) -> str:
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    fl = facts_text(proven)
    return (
        f"A narrated cartoon video is titled: {raw.get('title') or topic}\nIts topic: {topic}\n\n"
        f"Its narration, one line per shot:\n{_numbered(beats)}\n\nThe facts it may use:\n{fl}\n\n"
        "Read it as a first-time viewer who knows nothing. Judge:\n"
        "- Does every line make sense on its own and follow from the line before it?\n"
        "- Is any number absurd for the thing it describes (a whale that weighs grams, a man 40 metres tall)?\n"
        "- Does the script deliver what the title promises?\n"
        "- Is a number repeated as if it were new, or used for a different thing than the facts say?\n"
        "Output JSON only: {\"score\": <1-10, 10 = clear, true to the title, satisfying>, \"problems\":"
        " [{\"line\": <number>, \"why\": \"what is wrong, max 16 words\", \"fix\": \"what the line should say"
        " instead, using only the facts, max 16 words\"}]}")


def sense(topic: str, raw: dict[str, object], proven: Sequence[brief_mod.Fact], llm: Llm) -> list[str]:
    """Fix instructions from a reader's verdict; [] when the script reads well or the critic cannot answer."""
    try:
        got = json_block(llm(sense_prompt(topic, raw, proven)), ("score",))
    except (ValueError, AutoError):
        return []
    score = got.get("score") if isinstance(got, dict) else None
    if not isinstance(score, (int, float)) or isinstance(score, bool) or score >= SENSE_MIN:
        return []
    n = len(raw.get("beats", []))  # type: ignore[arg-type]
    out: list[str] = []
    rows = got.get("problems") if isinstance(got, dict) else None
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and isinstance(row.get("line"), int) and 0 <= row["line"] < n:
            out.append(f"beats[{row['line']}].text: makes no sense to a viewer ({str(row.get('why', ''))[:100]});"
                       f" say instead: {str(row.get('fix', ''))[:110]}")
    return out or [f"script: a first-time viewer scores it {int(score)}/10 for sense; tell one clear chain of events"
                   " that delivers what the title promises"]


def _slug(value: object) -> str:
    t = re.sub(r"[^a-z0-9_]+", "_", str(value).lower()).strip("_")[:24] or "x"
    return t if t[0].isalpha() else ("c" + t)[:24]


def tidy(raw: dict[str, object]) -> list[str]:
    """Mechanical repairs no model round should be spent on: ids to snake_case (cast "1" -> "c1", "Mr Jell" ->
    "mr_jell") everywhere they are used, and a gauge holding a real number becomes a counter."""
    notes: list[str] = []
    rename: dict[str, dict[str, str]] = {}
    for key in ("cast", "places"):
        table = raw.get(key)
        if isinstance(table, dict):
            rename[key] = {str(k): _slug(k) for k in table if _slug(k) != k}
            if rename[key]:
                raw[key] = {rename[key].get(str(k), str(k)): v for k, v in table.items()}
                notes.append(f"{key} ids: " + ", ".join(f"{a!r} -> {b!r}" for a, b in rename[key].items()))
    for i, b in enumerate(raw.get("beats", []) if isinstance(raw.get("beats"), list) else []):  # type: ignore[arg-type]
        if not isinstance(b, dict):
            continue
        if b.get("who") is None or isinstance(b.get("who"), dict):
            b["who"] = []  # live run: a missing or malformed "who" failed the whole brief
        elif isinstance(b["who"], list) and len(b["who"]) > 2:
            notes.append(f"beats[{i}].who: kept the first two of {len(b['who'])} people")
            b["who"] = b["who"][:2]
        if isinstance(b.get("who"), str):
            b["who"] = [b["who"]]
        if isinstance(b.get("who"), list):
            b["who"] = [rename.get("cast", {}).get(str(w), w) for w in b["who"]]
        if "place" in b:
            b["place"] = rename.get("places", {}).get(str(b["place"]), b["place"])
        prop = b.get("prop")
        if isinstance(prop, dict):
            v = prop.get("value")
            if prop.get("kind") == "gauge" and isinstance(v, (int, float)) and not isinstance(v, bool) and v > 1:
                prop["kind"] = "counter"
                notes.append(f"beats[{i}].prop: gauge {v:g} -> counter")
            if "id" in prop and _slug(prop["id"]) != prop["id"]:
                prop["id"] = _slug(prop["id"])
    return (notes + _props_say_the_line(raw) + _only_named_objects(raw) + _nobody_under_water(raw)
            + _object_where_named(raw))


NUMBER_TOKEN = re.compile(r"\d[\d,.]*\d|\d")


def _props_say_the_line(raw: dict[str, object]) -> list[str]:
    """A counter shows exactly the number and the unit its line speaks (live film: the board read "10,916 METERS"
    while the voice said "35,814 feet"). One counter id keeps one unit; a new unit gets its own counter."""
    notes: list[str] = []
    beats_ = [b for b in raw.get("beats", []) if isinstance(b, dict)] if isinstance(raw.get("beats"), list) else []  # type: ignore[union-attr]
    votes: dict[str, list[str]] = {}
    for b in beats_:  # the unit most lines of a counter speak is that counter's unit
        prop = b.get("prop")
        if isinstance(prop, dict) and prop.get("kind") == "counter":
            m = re.search(r"(?:\d[\d,.]*\d|\d)[-\s]+([A-Za-z]+)", str(b.get("text", "")))
            if m:
                votes.setdefault(str(prop.get("id", "count")), []).append(m.group(1).lower())
    unit_of: dict[str, str] = {pid: max(dict.fromkeys(us), key=us.count) for pid, us in votes.items()}  # a tie: the first
    # one counter per place: the one most lines there use stays, a line with another counter shows none
    per_place: dict[str, list[str]] = {}
    for b in beats_:
        prop = b.get("prop")
        if isinstance(prop, dict) and prop.get("kind") == "counter":
            per_place.setdefault(str(b.get("place")), []).append(str(prop.get("id", "count")))
    for i, b in enumerate(beats_):
        prop = b.get("prop")
        ids = per_place.get(str(b.get("place")), [])
        if isinstance(prop, dict) and prop.get("kind") == "counter" and ids \
                and str(prop.get("id", "count")) != max(dict.fromkeys(ids), key=ids.count):
            b.pop("prop")
            notes.append(f"beats[{i}].prop: dropped (one counter per place)")
    for i, b in enumerate(beats_):
        prop = b.get("prop") if isinstance(b, dict) else None
        if not isinstance(prop, dict) or prop.get("kind") != "counter":
            continue
        text = str(b.get("text", ""))
        tokens = NUMBER_TOKEN.findall(text)
        if not tokens:
            continue
        word = str(prop.get("on_word", ""))
        token = word if word in tokens else tokens[-1]
        digits = token.replace(",", "")
        value: float = float(digits) if "." in digits else int(digits)
        after = re.search(re.escape(token) + r"[-\s]+([A-Za-z]+)", text)
        unit = after.group(1).lower() if after else ""
        pid = str(prop.get("id", "count"))
        if unit and unit_of.get(pid, unit) != unit:
            b.pop("prop")
            notes.append(f"beats[{i}].prop: dropped ({token} {unit} on a counter that counts {unit_of[pid]})")
            continue
        label = unit.upper()[:10] if unit else str(prop.get("label", "COUNT"))
        new = {**prop, "id": pid, "on_word": token, "value": value, "label": label}
        if new != prop:
            notes.append(f"beats[{i}].prop: shows {token} {label}")
            b["prop"] = new
    return notes


GENERIC_PARTS = frozenset({"big", "test", "tower", "storage", "control", "train", "wind", "traffic", "baggage", "palm",
                           "pine", "castle", "bank"})


def _only_named_objects(raw: dict[str, object]) -> list[str]:
    """A place keeps a ready-made object only when the script names it (live film: a tower crane and pipes stood in
    a deep-sea story). Designed objects stay; the hook's place keeps at least one object."""
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)] if isinstance(raw.get("beats"), list) else []  # type: ignore[union-attr]
    words = re.findall(r"[a-z]+", " ".join(str(b.get("text", "")) for b in beats).lower())
    custom = raw.get("custom") if isinstance(raw.get("custom"), dict) else {}
    assert isinstance(custom, dict)
    for name in [n for n in custom if set(str(n).split("_")) & TERRAIN_WORDS]:
        custom.pop(name)
    hook_place = str(beats[0].get("place")) if beats else ""
    notes: list[str] = []
    if not words:
        return notes  # no script yet (the long chain plans its places before the lines exist)
    places = raw.get("places")
    for pid, spec in places.items() if isinstance(places, dict) else []:
        objs = spec.get("objects") if isinstance(spec, dict) else None
        if not isinstance(objs, list):
            continue

        def named(obj: object) -> bool:
            if obj in custom:
                return True
            if set(str(obj).split("_")) & TERRAIN_WORDS and obj not in brief_mod.OBJECTS:
                return False
            parts = [x for x in str(obj).lower().split("_") if len(x) >= 3 and x not in GENERIC_PARTS]
            return any(w.startswith(x[:4]) for x in parts for w in words)

        keep = [o for o in objs if named(o)]
        if not keep and pid == hook_place and objs:
            keep = objs[:1]
        if keep != objs:
            notes.append(f"places.{pid}.objects: dropped {[o for o in objs if o not in keep]} (the script never names them)")
            spec["objects"] = keep
    return notes


def _object_where_named(raw: dict[str, object]) -> list[str]:
    """A designed object stands in every place where a line names it (live film: "the vessel rises to the surface"
    showed a harbour without the vessel). Its words come from the object plan (raw["object_words"])."""
    stars = raw.get("object_words")
    places = raw.get("places")
    custom = raw.get("custom")
    if not isinstance(stars, dict) or not isinstance(places, dict) or not isinstance(custom, dict):
        return []
    notes: list[str] = []
    for b in raw.get("beats", []) if isinstance(raw.get("beats"), list) else []:  # type: ignore[union-attr]
        if not isinstance(b, dict):
            continue
        words = set(re.findall(r"[a-z]+", str(b.get("text", "")).lower()))
        pid = b.get("place")
        for name, aliases in stars.items():
            if name not in custom or pid not in places or not isinstance(aliases, list):
                continue
            if not any(w.startswith(str(a)[:5]) for a in aliases for w in words):
                continue
            spec = places[pid] if isinstance(places[pid], dict) else {"kind": places[pid]}
            objs = [o for o in spec.get("objects", []) if isinstance(o, str)]
            if name not in objs:
                spec["objects"] = [name, *objs][:4]
                places[pid] = spec
                notes.append(f"places.{pid}.objects: added {name} (a line there names it)")
    return notes


def _nobody_under_water(raw: dict[str, object]) -> list[str]:
    places = raw.get("places") if isinstance(raw.get("places"), dict) else {}
    def nobody(spec: object) -> bool:
        look = spec.get("look") if isinstance(spec, dict) else None
        if isinstance(look, dict) and isinstance(look.get("people"), bool):
            return not look["people"]
        return (spec.get("kind") if isinstance(spec, dict) else spec) in ("underwater", *UNDERWATER_WORDS)

    wet = {pid for pid, spec in places.items() if nobody(spec)}  # type: ignore[union-attr]
    notes: list[str] = []
    all_beats = [b for b in raw.get("beats", []) if isinstance(b, dict)] if isinstance(raw.get("beats"), list) else []  # type: ignore[union-attr]
    dry = next((b for b in all_beats if b.get("place") not in wet and b.get("who")), None)
    if all_beats and all_beats[0].get("place") in wet and dry is not None:
        hook = all_beats[0]  # the first frame shows a person with the story object
        hook["place"] = dry["place"]
        if not hook.get("who"):
            hook["who"] = list(dry["who"])[:1]  # type: ignore[call-overload]
        notes.append(f"beats[0].place: the hook moved to {dry['place']} (the first frame shows a person)")
    for i, b in enumerate(raw.get("beats", []) if isinstance(raw.get("beats"), list) else []):  # type: ignore[arg-type]
        if isinstance(b, dict) and b.get("place") in wet and b.get("who"):
            b["who"] = []
            for k in ("other_do", "other_feel"):
                b.pop(k, None)
            notes.append(f"beats[{i}].who: nobody stands under water")
        if isinstance(b, dict) and b.get("place") in wet and isinstance(b.get("prop"), dict):
            b.pop("prop")  # a counter board on legs on the sea floor is absurd; the caption carries the number
            notes.append(f"beats[{i}].prop: no board under water")
    return notes


TERRAIN_WORDS = frozenset({"seabed", "seafloor", "floor", "ground", "ocean", "sea", "trench", "sky", "terrain",
                           "landscape", "mountain", "valley", "desert", "abyss", "water", "land", "field"})
UNDERWATER_WORDS = ("seabed", "seafloor", "deep_sea", "deepsea", "trench", "abyss", "ocean_floor", "sea_floor", "reef",
                    "under_water", "depths", "deep")


REWRITE_WINDOW = 3  # neighbours shown around a line to rewrite in a long script
LINE_PROBLEM = re.compile(r"^beats\[(\d+)\]\.text")


def rewrite_prompt(current: dict[str, object], proven: Sequence[brief_mod.Fact], problems: Sequence[str]) -> str:
    """The smallest revision: the model rewrites only the named sentences and returns only those."""
    fl = facts_text(proven)
    beats = [b for b in current.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    idx = sorted({int(m.group(1)) for m in map(LINE_PROBLEM.match, problems) if m})
    near = [i for i in range(len(beats)) if len(beats) <= 20 or any(abs(i - j) <= REWRITE_WINDOW for j in idx)]
    shown = "\n".join(f"{i}. [{beats[i].get('beat')}] {beats[i].get('text')}" for i in near)
    return (
        f"Narration of a cartoon video (line number, [beat], sentence):\n{shown}\n\n{_rules()}\n"
        f"Proven facts (the only facts and numbers allowed):\n{fl}\n\n"
        f"Rewrite ONLY line(s) {', '.join(map(str, idx))} (beats[N].text = line N) so that:\n- "
        + "\n- ".join(problems)
        + f"\nEach rewritten line is ONE sentence of 8-{SPOKEN_WORDS} words that still fits between its neighbours.\n"
          "Output JSON only: {\"lines\": [{\"line\": <number>, \"text\": \"...\"}]} with only the rewritten lines.")


def merge_rewrites(current: dict[str, object], rows: Sequence[dict[str, object]]) -> dict[str, object]:
    beats = [dict(b) for b in current.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    done = 0
    for row in rows:
        i, text = row.get("line"), row.get("text")
        if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(beats) and isinstance(text, str) and text.strip():
            beats[i]["text"] = text.strip()
            done += 1
    if not done:
        raise ValueError('no rewritten line: each row needs "line" (a listed number) and "text"')
    return {**current, "beats": beats}


# ---------------------------------------------------------------- the long-form chain (one chapter per prompt)
LONG_CHAPTERS = 9
CHAPTER_TRIES = 4  # a chapter is rewritten alone until its form is clean; a bad one would sink the whole film
CHAPTER_LINES = (13, 15)
CHAPTER_WORDS = (10, SPOKEN_WORDS)


def outline_prompt(topic: str, proven: Sequence[brief_mod.Fact], hook: str | None, feedback: Sequence[str]) -> str:
    fl = "\n".join(f"{i}. {f.claim}" for i, f in enumerate(proven))
    return (
        f"Plan a {LONG_CHAPTERS}-chapter narrated cartoon documentary (8+ minutes) about: {topic}\n"
        "It is ONE continuous story from the first chapter to the last: the same main people, one chain of events"
        " in time order, each chapter starting where the one before ended (never a list of separate stories).\n"
        + (f"It opens with this hook: {hook}\n" if hook else "")
        + f"Proven facts (number. fact):\n{fl}\n\n"
        "Chapter 1 sets up the people and the strange act. The middle chapters raise the stakes in time order, each"
        " with its own small question. The second-to-last chapter is the disaster or turning point. The last chapter"
        " explains WHY (the reveal) and what remained.\n"
        "Each chapter: a 2-5 word title, one sentence on what happens, and the numbers of the 1-3 facts it uses."
        " Use every fact at least once; nothing the facts do not state.\n"
        f"Output JSON only: {{\"title\": \"<= 70 chars\", \"chapters\": [{{\"title\": \"...\", \"about\": \"...\","
        f" \"facts\": [0, 2]}}]}} with exactly {LONG_CHAPTERS} chapters." + _fb(feedback))


def world_prompt(chapters: Sequence[dict[str, object]], feedback: Sequence[str]) -> str:
    rows = "\n".join(f"{i + 1}. {c.get('title')}: {c.get('about')}" for i, c in enumerate(chapters))
    return (
        f"Chapters of a cartoon documentary:\n{rows}\n\n"
        "Choose its cast (3-5 people, each with a snake_case id) and its places (4-6, snake_case ids).\n"
        "Pick each place kind by where the line REALLY happens (under the sea = underwater, a shore or harbour ="
        " beach). Give a place only objects the script names; never decorate it with unrelated things."
        " Nobody can stand under water: lines there have \"who\": [].\n"

        f"roles: {', '.join(brief_mod.ROLES)}\nplace kinds: {', '.join(brief_mod.PLACES)}\n"
        f"objects (1-4 per place, the things the story is ABOUT first): {', '.join(brief_mod.OBJECTS)}\n"
        "Output JSON only: {\"cast\": {\"<id>\": \"<role>\"}, \"places\": {\"<id>\": {\"kind\": \"<kind>\","
        " \"objects\": [...]}}}" + _fb(feedback))


def chapter_prompt(chapters: Sequence[dict[str, object]], c: int, proven: Sequence[brief_mod.Fact],
                   prev: Sequence[str], hook: str | None, feedback: Sequence[str]) -> str:
    """One chapter of narration: the model sees the plan, this chapter's facts and the two lines before it."""
    plan = "\n".join(f"{'>>' if i == c else '  '} {i + 1}. {ch.get('title')}: {ch.get('about')}"
                     for i, ch in enumerate(chapters))
    use = [i for i in chapters[c].get("facts", []) if isinstance(i, int) and 0 <= i < len(proven)]  # type: ignore[union-attr]
    fl = "\n".join(f"- {proven[i].claim}" for i in use) or "- (no new fact: tell what follows from the earlier ones)"
    lo, hi = CHAPTER_LINES
    wlo, whi = CHAPTER_WORDS
    first, last = c == 0, c == len(chapters) - 1
    return (
        f"Cartoon documentary plan (>> marks the chapter to write):\n{plan}\n\n"
        + (f"The story so far ends with:\n- " + "\n- ".join(prev) + "\n\n" if prev else "")
        + f"Write the narration of chapter {c + 1} only: {lo}-{hi} lines, each ONE spoken sentence of {wlo}-{whi} words.\n"
        + (f"Line 1 is already written, keep it word for word: {hook}\n" if first and hook else
           "Line 1 is a cliffhanger statement that pulls the viewer into this chapter (no question).\n" if not first
           else "Line 1 shows a person doing a strange, specific act on an object.\n")
        + "Inside the chapter: say who does what with which object, let one person mock or doubt in a short quote"
          " (\"...\"), then raise the stakes with lines that start with Then / So / Now / Finally.\n"
        + ("The last three lines: one that starts with \"You see,\" and explains WHY in plain words, then the"
           " consequence, then a final visible image (no moral, no call to action).\n" if last else
           "The last line leaves something open for the next chapter (a statement, not a question).\n")
        + "Every line names what a camera can film: a person by role, a number in digits, or a plain object."
          " Present tense, active voice, one chain of events in time order. At least two lines use but, until,"
          " only, never, nobody or without. One line shows a person who laughs, smirks or scoffs. Never the words"
          " just, really, very, actually, something, thing, amazing, incredible.\n"
        + "No years (say \"back then\"), no questions to the viewer, only visible things, simple words.\n"
        f"Facts this chapter may state (use their exact numbers; no other numbers, no invented events):\n{fl}\n"
        "Output JSON only: {\"lines\": [\"sentence\", \"sentence\"]}" + _fb(feedback))


SENTENCE_END = re.compile(r'(?<=[.!])["\u201d]?\s+(?=["\u201c]?[A-Z])')
CLAUSE_BREAK = re.compile(r",\s+(?:and|but|so|while|then|which|as)\s+|;\s+|,\s+|\s+(?:and|but|while)\s+")


def one_sentence_lines(rows: Sequence[str]) -> list[str]:
    """One spoken sentence per line, done by code: a model that answers with a paragraph (live run: 5 of 18
    chapters came back as a single 140-word line) is split at sentence ends, and a sentence over the word limit
    is cut at the clause break nearest its middle. Quotes are never cut."""
    out: list[str] = []
    for row in rows:
        for sent in SENTENCE_END.split(row) if len(row.split()) > brief_mod.MAX_WORDS else [row]:
            sent = sent.strip()
            if len(sent.split()) > brief_mod.MAX_WORDS:
                out += cut_clause(sent)
            elif sent:
                out.append(sent)
    return out


def cut_clause(sent: str, min_words: int = 4) -> list[str]:
    """A sentence cut in two at the clause break nearest its middle; [sent] when it has none or holds a quote."""
    if '"' in sent:
        return [sent]
    mid = len(sent) / 2
    for m in sorted(CLAUSE_BREAK.finditer(sent), key=lambda m: abs(m.start() - mid)):
        a, b = sent[:m.start()].strip(), sent[m.end():].strip()
        if min(len(a.split()), len(b.split())) >= min_words:
            return [a.rstrip(",;") + ".", b[0].upper() + b[1:]]
    return [sent]


def split_slow_beats(raw: dict[str, object], problems: Sequence[str]) -> dict[str, object] | None:
    """The real voice read a line longer than a shot may last: code cuts that line into two beats (no model round).
    The prop stays with the half that says its word. None when nothing could be cut."""
    slow = {int(m.group(1)) for m in map(LINE_PROBLEM.match, problems) if m and "shot_duration" in m.string}
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    out: list[dict[str, object]] = []
    changed = False
    for i, b in enumerate(beats):
        halves = cut_clause(str(b.get("text", ""))) if i in slow else []
        if len(halves) != 2:
            out.append(b)
            continue
        changed = True
        first, second = {**b, "text": halves[0]}, {**b, "text": halves[1]}
        second.pop("chapter", None)
        if second.get("beat") in ("hook", "rehook", "reveal"):
            second["beat"] = "bridge" if b.get("beat") != "reveal" else "payoff" if i == len(beats) - 1 else "setup"
        prop = b.get("prop")
        word = str(prop.get("on_word", "")) if isinstance(prop, dict) else ""
        (first if word and word in halves[1] else second).pop("prop", None)
        out += [first, second]
    return {**raw, "beats": out} if changed else None


def chapter_problems(texts: Sequence[str], allowed: set[str], hook: str | None, first: bool, last: bool) -> list[str]:
    """Cheap local checks, so one bad chapter is rewritten alone and never spoils the whole film."""
    out: list[str] = []
    lo, hi = CHAPTER_LINES
    if not lo - 2 <= len(texts) <= hi + 2:
        out.append(f"{len(texts)} lines; write {lo}-{hi}")
    for i, t in enumerate(texts):
        n = len(t.split())
        if n > brief_mod.MAX_WORDS or n < 5:
            out.append(f"line {i + 1} has {n} words; write {CHAPTER_WORDS[0]}-{CHAPTER_WORDS[1]}")
        if "?" in re.sub(r'"[^"]*"', "", t):
            out.append(f"line {i + 1} asks a question; make it a statement")
        extra = facts.numbers(t) - allowed
        if extra:
            out.append(f"line {i + 1} says {', '.join(sorted(extra))}, which this chapter's facts do not state")
    if last and not any(t.lower().startswith("you see") for t in texts):
        out.append('no line starts with "You see,"; the reveal must')
    words = sum(len(t.split()) for t in texts)
    if words < lo * CHAPTER_WORDS[0] * 0.9:
        out.append(f"only {words} words; the chapter needs about {lo * 14}")
    return out[:6]


def _label(text: str, i: int, n: int, first: bool, last: bool) -> str:
    """The beat of a chapter line, decided by code from its position and wording."""
    if i == 0:
        return "hook" if first else "rehook"
    if last and i == n - 1:
        return "payoff"
    if text.lower().startswith("you see"):
        return "reveal" if last else "bridge"
    if '"' in text:
        return "doubt"
    if re.match(r"^(then|so|now|finally)\b", text.lower()):
        return "escalate"
    return "setup"


def chapter_stage_prompt(texts: Sequence[str], labels: Sequence[str], cast: dict[str, object],
                         places: dict[str, object], feedback: Sequence[str]) -> str:
    rows = "\n".join(f"{i}. [{lb}] {t}" for i, (t, lb) in enumerate(zip(texts, labels)))
    return (
        f"One chapter of a cartoon video:\n{rows}\n\n"
        f"cast ids: {', '.join(f'{k} ({v})' for k, v in cast.items())}\nplace ids: {', '.join(places)}\n"
        "For every line choose where it happens, who is on screen (1 or 2 cast ids, the first one acts) and the"
        " acting. Stay in one place for several lines; change place 1-3 times in the chapter.\n"
        f"do / other_do: {', '.join(brief_mod.DOES)}\nfeel / other_feel: {', '.join(brief_mod.FEELS)}\n"
        "other_do and other_feel only with a second person. Never the same do twice in a row.\n"
        "Output JSON only: {\"beats\": [{\"place\": \"<place id>\", \"who\": [\"<cast id>\"], \"do\": \"...\","
        f" \"feel\": \"...\"}}]}} with exactly {len(texts)} beats, in line order." + _fb(feedback))


def chain_long(topic: str, proven: Sequence[brief_mod.Fact], llm: Llm, style: str,
               feedback: Sequence[str], log: list[str] | None = None) -> dict[str, object]:
    """A long film from small prompts: hook candidates -> chapter plan -> cast and places -> one narration prompt
    and one staging prompt per chapter. Each chapter is checked by code and by the fact critic, and retried alone."""
    note = log.append if log is not None else (lambda _m: None)
    hook, answer = pick_hook(topic, proven, llm)
    if isinstance(answer, dict) and "beats" in answer and "cast" in answer:
        return answer
    plan, chapters = _step(llm, lambda fb: outline_prompt(topic, proven, hook, fb), "chapters", LONG_CHAPTERS, feedback)
    world = None
    fb: list[str] = []
    for _ in range(CHAIN_TRIES):
        world = json_block(llm(world_prompt(chapters, fb)), ("cast", "places"))
        if isinstance(world, dict) and isinstance(world.get("cast"), dict) and isinstance(world.get("places"), dict) \
                and len(world["places"]) >= 4 and all(
                    isinstance(v, dict) and any(o in brief_mod.OBJECTS for o in v.get("objects", []) or [])
                    for v in world["places"].values()):
            break
        fb = ['the answer needs "cast" (3-5 people) and "places" (4-6 places), every place with 1-4 objects from'
              " the list"]
    if not isinstance(world, dict) or not isinstance(world.get("cast"), dict) or not isinstance(world.get("places"), dict):
        raise ValueError("no usable cast and places")
    tidy(world)
    cast, places = world["cast"], world["places"]
    assert isinstance(cast, dict) and isinstance(places, dict)
    everything = set().union(*(facts.numbers(f.claim) for f in proven)) if proven else set()
    beats: list[dict[str, object]] = []
    prev: list[str] = []
    for c, ch in enumerate(chapters):
        first, last = c == 0, c == len(chapters) - 1
        texts: list[str] = []
        problems: list[str] = []
        best: tuple[int, list[str]] | None = None
        for attempt in range(CHAPTER_TRIES):
            got = json_block(llm(chapter_prompt(chapters, c, proven, prev, hook, problems)), ("lines",))
            rows = got.get("lines") if isinstance(got, dict) else None
            texts = [re.sub(r"\s+", " ", (r if isinstance(r, str) else str(r.get("text", "")) if isinstance(r, dict)
                                          else "")).strip() for r in (rows if isinstance(rows, list) else [])]
            texts = one_sentence_lines([t for t in texts if t])
            if first and hook and texts:
                texts[0] = hook
            problems = chapter_problems(texts, everything, hook, first, last) if texts else ["no lines in the answer"]
            if texts and not problems and attempt < CHAPTER_TRIES - 1:  # form is right: one truth check
                raw_ch = {"beats": [{"beat": "setup", "text": t} for t in texts]}
                problems = [re.sub(r"^beats\[(\d+)\]\.text", lambda m: f"line {int(m.group(1)) + 1}", x)
                            for x in critic(raw_ch, proven, llm)]
            if texts and (best is None or len(problems) < best[0]):
                best = (len(problems), texts)
            if not problems:
                break
        if best is None:
            raise ValueError(f"chapter {c + 1} came back without lines")
        texts = best[1]
        note(f"chapter {c + 1}/{len(chapters)} '{ch.get('title')}': {len(texts)} lines, "
             f"{sum(len(t.split()) for t in texts)} words, {best[0]} open problem(s)")
        labels = [_label(t, i, len(texts), first, last) for i, t in enumerate(texts)]
        _, staged = _step(llm, lambda fb2: chapter_stage_prompt(texts, labels, cast, places, fb2), "beats", len(texts))
        for i, (t, lb, st) in enumerate(zip(texts, labels, staged)):
            beat: dict[str, object] = {**st, "beat": lb, "text": t}
            if i == 0:
                beat["chapter"] = str(ch.get("title") or f"Chapter {c + 1}")[:40]
            beats.append(beat)
        prev = texts[-2:]
    title = plan.get("title") if isinstance(plan.get("title"), str) else topic
    return {"title": str(title)[:70], "cast": cast, "places": places, "beats": beats}


TEXT_PROBLEM = re.compile(r"^(beats\[\d+\]\.text|script|hook|HOOK|SCRIPT|fix:)")


def revise_lines_prompt(current: dict[str, object], proven: Sequence[brief_mod.Fact], problems: Sequence[str]) -> str:
    """Revision of the wording only: the model sees and returns just the sentences."""
    fl = facts_text(proven)
    beats = [b for b in current.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    return (
        f"Narration of a cartoon video (line number, [beat], sentence):\n{_numbered(beats)}\n\n{_rules()}\n"
        f"{script_card()}"
        f"Proven facts (the only facts and numbers allowed):\n{fl}\n\n"
        "Fix ONLY these problems (beats[N].text = line N); keep every other line exactly as it is:\n- "
        + "\n- ".join(problems)
        + f"\nOutput JSON only: {{\"lines\": [{{\"beat\": \"...\", \"text\": \"...\"}}]}} with all {len(beats)} lines"
          " (add or remove a line only when a problem asks for it).")


def merge_lines(current: dict[str, object], lines: Sequence[dict[str, object]]) -> dict[str, object]:
    """New wording onto the best draft; a line keeps the staging of its position (extra lines copy the last one)."""
    old = [b for b in current.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    beats = [{**(old[min(i, len(old) - 1)] if old else {}), "beat": ln.get("beat"), "text": ln.get("text")}
             for i, ln in enumerate(lines)]
    for i in range(len(old), len(beats)):
        beats[i].pop("prop", None)  # a copied prop would repeat its number on the new line
    return {**current, "beats": beats}


# ---------------------------------------------------------------- meaning: does each picture show its line?
MEANING_ROUNDS = 2  # judge -> restage -> judge again
MEANING_TRIES = 3  # asks per round when the critic's answer is unusable
MEANING_MIN_OK = 0.85  # share of shots whose picture must show what the line says
MEANING_MIN_SCORE = 7


def meaning_prompt(lines: Sequence[str]) -> str:
    rows = "\n".join(f"{i}. {t}" for i, t in enumerate(lines))
    return (
        "The picture is the storyboard of a narrated cartoon: one frame per shot, in reading order, each labelled"
        " with its shot number (00, 01, ...).\nThe narration, one line per shot:\n" + rows + "\n\n"
        "Judge each frame as a viewer who hears its line: does the frame SHOW what the line says? Check the place"
        " (a deep-sea line must be under water, an office line indoors), the MAIN thing the line names (the one"
        " object the action is done to: is it in the frame and recognisable; a line may name more things than one"
        " frame can hold, so a missing secondary thing is not a problem), the people (are the right ones there; is anyone there who cannot be), any number"
        " on a board (does it match the line), and things that make no sense (a crane in the sea, a face filling"
        " the whole frame for a line about a machine).\n"
        "Output JSON only: {\"shots\": [{\"shot\": 0, \"ok\": true, \"sees\": \"what the frame shows, max 12 words\","
        " \"problem\": \"what is wrong, max 16 words, empty when ok\"}], \"score\": <1-10: would the whole film make"
        " sense to a first-time viewer>}")


def judge_meaning(board: Path, lines: Sequence[str], vision: Vision) -> tuple[list[tuple[int, str]], int]:
    """([(shot, problem)], score 1-10) from the picture critic; raises AutoError/ValueError when it cannot answer."""
    got = json_block(vision(meaning_prompt(lines), [board]), ("shots",))
    rows = got if isinstance(got, list) else next(
        (got[k] for k in ("shots", "frames", "results") if isinstance(got, dict) and isinstance(got.get(k), list)), None)
    if not isinstance(rows, list) or not rows:
        raise ValueError("the picture critic returned no shots")
    bad: list[tuple[int, str]] = []
    for row in rows:
        if isinstance(row, dict) and row.get("ok") is False and isinstance(row.get("shot"), int) \
                and 0 <= row["shot"] < len(lines):
            bad.append((row["shot"], str(row.get("problem") or row.get("sees") or "does not show the line")[:160]))
    score = got.get("score") if isinstance(got, dict) else None
    return bad, int(score) if isinstance(score, (int, float)) and not isinstance(score, bool) else 0


def restage_prompt(raw: dict[str, object], bad: Sequence[tuple[int, str]]) -> str:
    """A small job: new staging for the shots whose picture did not show their line."""
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    places = raw.get("places") if isinstance(raw.get("places"), dict) else {}
    cast = raw.get("cast") if isinstance(raw.get("cast"), dict) else {}
    place_rows = "\n".join(f"- {pid}: {spec.get('kind') if isinstance(spec, dict) else spec}, shows "
                           f"{', '.join(spec.get('objects', []) if isinstance(spec, dict) else []) or 'nothing'}"
                           for pid, spec in places.items())  # type: ignore[union-attr]
    rows = "\n".join(
        f"{i}. \"{beats[i].get('text')}\"\n   now: place={beats[i].get('place')} who={json.dumps(beats[i].get('who'))}"
        f" do={beats[i].get('do')}\n   the picture is wrong: {why}" for i, why in bad if i < len(beats))
    return (
        f"A cartoon film. Its places:\n{place_rows}\nIts cast: {', '.join(f'{k} ({v})' for k, v in cast.items())}\n\n"  # type: ignore[union-attr]
        f"These shots do not show what their line says:\n{rows}\n\n"
        "Give each of them new staging so the picture shows the line: the place where it really happens (you may"
        " also change a place's kind), the people on screen (\"who\": [] when nobody can be there or the line is"
        " about a thing), and the acting.\n"
        f"place kinds: {', '.join(brief_mod.PLACES)}\ndo: {', '.join(brief_mod.DOES)}\nfeel: {', '.join(brief_mod.FEELS)}\n"
        "Output JSON only: {\"beats\": [{\"line\": <number>, \"place\": \"<place id>\", \"who\": [], \"do\": \"...\","
        " \"feel\": \"...\"}], \"places\": {\"<place id>\": {\"kind\": \"<kind>\"}}} (\"places\" only for kinds you change).")


def restage(raw: dict[str, object], bad: Sequence[tuple[int, str]], llm: Llm) -> int:
    """Apply the model's new staging for the bad shots to the brief; returns how many beats changed."""
    got = json_block(llm(restage_prompt(raw, bad)), ("beats",))
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    places = raw.get("places")
    wanted = {i for i, _ in bad}
    changed = 0
    kinds = got.get("places") if isinstance(got, dict) else None
    for pid, spec in kinds.items() if isinstance(kinds, dict) else []:
        if isinstance(places, dict) and pid in places and isinstance(spec, dict) and isinstance(spec.get("kind"), str):
            cur = places[pid] if isinstance(places[pid], dict) else {"kind": places[pid]}
            places[pid] = {**cur, "kind": spec["kind"]}
    for row in got.get("beats", []) if isinstance(got, dict) and isinstance(got.get("beats"), list) else []:
        i = row.get("line") if isinstance(row, dict) else None
        if not isinstance(i, int) or i not in wanted or i >= len(beats):
            continue
        b = beats[i]
        if isinstance(row.get("place"), str) and isinstance(places, dict) and row["place"] in places:
            b["place"] = row["place"]
        if isinstance(row.get("who"), list):
            b["who"] = [w for w in row["who"] if isinstance(w, str)][:2]
            if len(b["who"]) < 2:  # type: ignore[arg-type]
                b.pop("other_do", None)
                b.pop("other_feel", None)
        for k in ("do", "feel"):
            if isinstance(row.get(k), str):
                b[k] = row[k]
        changed += 1
    return changed


def meaning_loop(brief_path: Path, spec_path: Path, llm: Llm, vision: Vision, storyboard: Gate, validate: Gate,
                 log: list[str]) -> tuple[bool, Path]:
    """Storyboard -> picture critic -> new staging for the shots that do not show their line -> again. The film goes
    on only when the pictures make sense; (False, spec) stops it before any render."""
    for rnd in range(MEANING_ROUNDS + 1):
        ok, lines = storyboard(spec_path)
        if not ok:
            log += lines
            return False, spec_path
        spec = json.loads(spec_path.read_text("utf-8"))
        texts = [str(sh.get("text", "")) for sh in spec["shots"]]
        verdict: tuple[list[tuple[int, str]], int] | None = None
        for _ in range(MEANING_TRIES):
            try:
                verdict = judge_meaning(spec_path.with_suffix(".board.png"), texts, vision)
                break
            except (ValueError, AutoError) as exc:
                log.append(f"meaning: the picture critic could not answer ({str(exc).splitlines()[-1][:120]})")
        if verdict is None:
            # live run: a film that had passed every gate was thrown away because the critic returned nothing.
            # The script already passed the reader's verdict and the frames passed the picture gates: go on.
            log.append("meaning: unjudged after 3 tries; the film goes on with its passed gates")
            return True, spec_path
        bad, score = verdict
        share = 1 - len(bad) / max(1, len(texts))
        log.append(f"meaning round {rnd + 1}: {len(texts) - len(bad)}/{len(texts)} shots show their line, score {score}/10"
                   + ("; " + " | ".join(f"shot {i}: {why[:70]}" for i, why in bad[:3]) if bad else ""))
        if share >= MEANING_MIN_OK and score >= MEANING_MIN_SCORE:
            return True, spec_path
        if rnd == MEANING_ROUNDS:
            break
        raw = json.loads(brief_path.read_text("utf-8"))
        try:
            n = restage(raw, bad, llm)
        except (ValueError, AutoError) as exc:
            log.append(f"meaning: restaging failed ({str(exc).splitlines()[-1][:120]})")
            return False, spec_path
        notes = tidy(raw)
        try:
            b = brief_mod.parse(raw, repair=True)
        except brief_mod.BriefErrors as exc:
            log.append(f"meaning: the new staging broke the brief ({exc.errors[0][:120]})")
            return False, spec_path
        brief_path.write_text(json.dumps(raw, indent=2, ensure_ascii=False), "utf-8")
        spec_path.write_text(json.dumps(compose.compose(b), indent=2, ensure_ascii=False), "utf-8")
        log.append(f"meaning: restaged {n} shot(s)" + (f"; {'; '.join(notes[:3])}" if notes else ""))
        ok, lines = validate(spec_path)
        if not ok:
            log += lines
            return False, spec_path
    log.append("=> FAIL at meaning: the pictures still do not show what the lines say")
    return False, spec_path


# ---------------------------------------------------------------- other languages (the film in its main language)
# code -> (name for the prompt, narrator voice, reveal opener). The English master passes every wording gate
# first; the translation keeps its beats, numbers, quotes and staging.
LANGS: dict[str, tuple[str, str, str]] = {
    "cs": ("Czech", "cs-CZ-AntoninNeural", "Víte,"),
    "es": ("Spanish", "es-ES-AlvaroNeural", "Verás,"),
    "de": ("German", "de-DE-ChristophNeural", "Weißt du,"),
    "fr": ("French", "fr-FR-HenriNeural", "Tu vois,"),
    "pt": ("Portuguese", "pt-BR-AntonioNeural", "Veja,"),
}
TRANSLATE_CHUNK = 15
TRANSLATE_WORDS = 13  # most languages need more syllables than English for the same line


def _digits(text: str) -> set[str]:
    """Numbers written in digits, separators dropped ("10,916" = "10 916" = "10.916")."""
    return {re.sub(r"\D", "", m) for m in re.findall(r"\d[\d.,\u00a0 ]*\d|\d", text)}


def _plain_quotes(text: str) -> str:
    return re.sub(r"[\u201e\u201c\u201d\u00ab\u00bb]", '"', text)


def translate_prompt(lang: str, rows: Sequence[tuple[int, str, str]], title: str | None,
                     feedback: Sequence[str]) -> str:
    name, _voice, opener = LANGS[lang]
    listed = "\n".join(f"{i}. [{beat}] {text}" for i, beat, text in rows)
    return (
        f"Translate this narration of a cartoon video into natural spoken {name}, the way a storyteller would say"
        f" it aloud (not word for word).\n{listed}\n\n"
        f"Rules: one {name} sentence per line, same number of lines, same order; at most {TRANSLATE_WORDS} words per"
        " line (shorten, never add); keep every number in digits exactly as written; keep names; a quoted line"
        f" stays quoted with straight quotes (\"...\"); a line that starts with \"You see,\" starts with \"{opener}\";"
        " no questions.\n"
        + (f"Also translate the title: {title}\n" if title else "")
        + "Output JSON only: {" + ("\"title\": \"...\", " if title else "") + "\"lines\": [\"...\"]} with exactly "
        f"{len(rows)} lines." + _fb(feedback))


def polish_prompt(lang: str, src: Sequence[str], out: Sequence[str], feedback: Sequence[str]) -> str:
    """A second small job: a native editor reads the translation next to the original and repairs it."""
    name = LANGS[lang][0]
    rows = "\n".join(f"{i + 1}. EN: {a}\n   {lang.upper()}: {b}" for i, (a, b) in enumerate(zip(src, out)))
    return (
        f"You are a native {name} editor of spoken narration. Each line below has the English original and a {name}"
        f" translation.\n{rows}\n\n"
        f"Rewrite every {name} line so a native speaker would say it aloud: correct grammar and word forms, real"
        f" {name} words (no invented or half-English words), names spelled as in the original, numbers read"
        " naturally and kept in digits, the same meaning, at most "
        f"{TRANSLATE_WORDS} words. Keep quotes as straight quotes. A line that is already right stays as it is.\n"
        f"Output JSON only: {{\"lines\": [\"...\"]}} with exactly {len(out)} {name} lines." + _fb(feedback))


def _names(text: str) -> set[str]:
    """Proper names: capitalised words that do not open the sentence or a quote."""
    words = re.findall(r"[A-Za-z\u00c0-\u017f']+|[\".!?]", text)
    out: set[str] = set()
    for prev, w in zip(["."] + words, words):
        if w[0].isupper() and prev not in ('"', ".", "!", "?") and len(w) > 3:
            out.add(w)
    return out


def translation_problems(src: Sequence[str], out: Sequence[str]) -> list[str]:
    probs: list[str] = []
    if len(out) != len(src):
        return [f"{len(out)} lines returned, {len(src)} were given; return exactly {len(src)}"]
    for i, (a, b) in enumerate(zip(src, out)):
        missing = _digits(a) - _digits(b)
        if missing:
            probs.append(f"line {i + 1} lost the number {', '.join(sorted(missing))}; keep it in digits")
        lost = [n for n in _names(a) if n[:4].lower() not in b.lower()]
        if lost:
            probs.append(f"line {i + 1} lost or misspelled the name {', '.join(sorted(lost))}; spell it as given")
        if ('"' in a) != ('"' in _plain_quotes(b)):
            probs.append(f"line {i + 1}: keep the quote marks exactly where the original has a quote")
        if len(b.split()) > brief_mod.MAX_WORDS:
            probs.append(f"line {i + 1} has {len(b.split())} words; at most {TRANSLATE_WORDS}")
        if "?" in re.sub(r'"[^"]*"', "", _plain_quotes(b)):
            probs.append(f"line {i + 1} became a question; keep it a statement")
    return probs[:6]


def _anchor(word: str, src: str, dst: str) -> str:
    """The word of the translated line that stands where `word` stood: the same digits, else the same position."""
    toks = [t.strip(".,!?;:\"()") for t in dst.split()]
    toks = [t for t in toks if t]
    want = _digits(word)
    for t in toks:
        if want and want & _digits(t):
            return t
    src_toks = [t.strip(".,!?;:\"()").lower() for t in src.split()]
    k = src_toks.index(word.lower()) if word.lower() in src_toks else len(src_toks) - 1
    return toks[min(len(toks) - 1, round(k * (len(toks) - 1) / max(1, len(src_toks) - 1)))] if toks else word


def _reanchor(node: object, src: str, dst: str) -> object:
    if isinstance(node, dict):
        return {k: (_anchor(v, src, dst) if k == "split_at_word" and isinstance(v, str) else _reanchor(v, src, dst))
                for k, v in node.items()}
    if isinstance(node, list):
        return [_reanchor(v, src, dst) for v in node]
    if isinstance(node, str) and node.startswith("word:"):
        return "word:" + _anchor(node[5:], src, dst)
    return node


def localize(spec_path: Path, lang: str, llm: Llm, log: list[str]) -> Path:
    """The gated English spec in another language: small translation prompts (15 lines each), checked by code;
    word anchors of props and sound cues move to the matching translated word. Returns the new spec path."""
    if lang not in LANGS:
        raise AutoError(f"language {lang!r} is not one of en, {', '.join(LANGS)}")
    spec = json.loads(spec_path.read_text("utf-8"))
    shots = [sh for sh in spec["shots"] if isinstance(sh, dict)]
    src = [str(sh.get("text", "")) for sh in shots]
    out: list[str] = []
    title = str(spec.get("title", ""))
    new_title = title
    for a in range(0, len(src), TRANSLATE_CHUNK):
        rows = [(a + j, str(shots[a + j].get("beat", "")), t) for j, t in enumerate(src[a:a + TRANSLATE_CHUNK])]
        best: tuple[int, list[str]] | None = None
        fb: list[str] = []
        for _ in range(CHAPTER_TRIES):
            try:
                got = json_block(llm(translate_prompt(lang, rows, title if a == 0 else None, fb)), ("lines",))
            except ValueError as exc:
                fb = [str(exc)]
                continue
            lines = got.get("lines") if isinstance(got, dict) else None
            texts = [_plain_quotes(re.sub(r"\s+", " ", str(x)).strip()) for x in (lines if isinstance(lines, list) else [])]
            fb = translation_problems([r[2] for r in rows], texts)
            if len(texts) == len(rows) and (best is None or len(fb) < best[0]):
                best = (len(fb), texts)
                if a == 0 and isinstance(got, dict) and isinstance(got.get("title"), str) and got["title"].strip():
                    new_title = got["title"].strip()[:70]
            if not fb:
                break
        if best is None:
            raise AutoError(f"translation to {lang}: lines {a}-{a + len(rows) - 1} never came back complete")
        chunk_src = [r[2] for r in rows]
        try:  # the editor pass; its answer is used only when it is at least as clean as the draft
            got = json_block(llm(polish_prompt(lang, chunk_src, best[1], [])), ("lines",))
            lines = got.get("lines") if isinstance(got, dict) else None
            texts = [_plain_quotes(re.sub(r"\s+", " ", str(x)).strip()) for x in (lines if isinstance(lines, list) else [])]
            left = translation_problems(chunk_src, texts)
            if len(texts) == len(rows) and len(left) <= best[0]:
                best = (len(left), texts)
        except (ValueError, AutoError):
            pass
        if best[0]:
            log.append(f"translate {lang}: lines {a}-{a + len(rows) - 1} kept {best[0]} open problem(s)")
        out += best[1]
    for sh, a_text, b_text in zip(shots, src, out):
        fixed = _reanchor(sh, a_text, b_text)
        assert isinstance(fixed, dict)
        sh.clear()
        sh.update(fixed)
        sh["text"] = b_text
    spec["language"] = lang
    spec["title"] = new_title
    spec["voice"] = {**spec.get("voice", {}), "voice": LANGS[lang][1]}
    path = spec_path.with_name(f"{spec_path.stem}.{lang}.json")
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), "utf-8")
    log.append(f"translate {lang}: {len(out)} lines, title '{new_title}', voice {LANGS[lang][1]}")
    return path


def split_slow_shots(spec_path: Path, lines: Sequence[str]) -> bool:
    """A translated line the voice reads longer than a shot may last is cut in two shots by code (the second shot
    keeps the set and the actors, loses the word-anchored changes). True when the spec was changed."""
    slow = {int(m.group(1)) for m in re.finditer(r"ERROR\s+shot_duration #(\d+)", "\n".join(lines))}
    if not slow:
        return False
    spec = json.loads(spec_path.read_text("utf-8"))
    shots: list[dict[str, object]] = []
    changed = False
    for i, sh in enumerate(spec["shots"]):
        halves = cut_clause(str(sh.get("text", ""))) if i in slow else []
        if len(halves) != 2:
            shots.append(sh)
            continue
        changed = True
        first = _reanchor({**sh, "text": halves[0]}, str(sh["text"]), halves[0])
        assert isinstance(first, dict)
        second = {k: v for k, v in sh.items() if k not in ("changes", "sfx", "chapter", "split_at_word", "transition")}
        second["text"] = halves[1]
        if second.get("beat") in ("hook", "rehook", "reveal"):
            second["beat"] = "setup"
        shots += [first, second]
    if changed:
        spec["shots"] = shots
        spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), "utf-8")
    return changed


# ---------------------------------------------------------------- the pipeline
@dataclass
class AutoResult:
    ok: bool
    brief_path: Path | None
    spec_path: Path | None
    log: list[str]


SHORTLIST_MAX = 40  # confirmed sentences shown to the model
SHORTLIST_MIN = 4  # below this the model reads the whole article instead
LONG_TITLE_WORDS = 5  # a topic this long is a video title, not the name of an article


WIKI_NAMES = {"en": "English", "cs": "Czech", "es": "Spanish", "de": "German", "fr": "French", "pt": "Portuguese"}


def article_prompt(topic: str, lang: str = "en") -> str:
    return (f"Video topic: {topic}\nWhich {WIKI_NAMES.get(lang, 'English')} Wikipedia articles hold checkable facts"
            " with numbers for this video? Give the exact titles of the 3 best articles, the most specific first"
            " (the animal, machine, person, place, event or scientific effect itself, never a list or a broad"
            " overview). For an advice topic name the articles of the effects and studies behind the advice.\n"
            "Output JSON only: {\"articles\": [\"...\", \"...\"]}")


def find_article(topic: str, llm: Llm, fetch_raw: Callable[[str], str], log: list[str],
                 lang: str = "en") -> Material:
    """The article for a topic. A long video title is first turned into article titles by the model (live run:
    'Why you could not survive inside a whale ... sperm whale throat' searched as text gave 'Gray whale')."""
    if len(topic.split()) >= LONG_TITLE_WORDS or lang != "en":
        titles: object = None
        best: Material | None = None
        for _ in range(CHAIN_TRIES):
            try:
                got = json_block(llm(article_prompt(topic, lang)), ("articles",))
                titles = got.get("articles") if isinstance(got, dict) else None
                break
            except (ValueError, AutoError) as exc:
                log.append(f"research: article pick failed ({str(exc).splitlines()[-1][:100]})")
        for title in (titles if isinstance(titles, list) else [])[:3]:
            if not isinstance(title, str) or not title.strip():
                continue
            try:
                m = wikipedia(title.strip()[:120], fetch_raw, lang)
            except (AutoError, OSError, ValueError):
                continue
            if len(m.text) >= 2000 and (best is None or len(m.text) > len(best.text)):
                best = m  # the richest of the named articles: a stub has no second-source facts
        if best is not None:
            return best
    return wikipedia(topic, fetch_raw, lang)


# a sentence that opens like this talks about something named earlier: alone it states no checkable fact (live
# run: "It is the largest among the toothed whales, weighing about 170 g" became "the whale weighs 170 g")
SUBJECTLESS = re.compile(r"(?:It|Its|They|Their|This|These|Those|He|She|His|Her|Such|Both|One|Some|Others?)\b")


def unit_variants(sentence: str) -> list[str]:
    """The sentence as written, without its bracketed conversions, and with only them ("16 metres (52 ft)" is
    stated by a page that says 16 metres and by one that says 52 ft)."""
    plain = re.sub(r"\s*\([^)]*\d[^)]*\)", "", sentence)
    other = re.sub(r"[\d][\d,.]*(?:\s*[-\u2013]\s*[\d][\d,.]*)?\s*[A-Za-z%\u00b0]*\s*\(([^)]*\d[^)]*)\)", r"\1", sentence)
    return list(dict.fromkeys([sentence, plain, other]))


SEARCH_MODE = "#mode:auto"  # first line of a prompt: the adapter asks the searching model instead of the light one


def pages_prompt(title: str, topic: str) -> str:
    return (f"{SEARCH_MODE}\nSubject: {title} (for a video about: {topic})\nSearch the web and list 10 web pages that describe this subject with"
            " facts and numbers: government agencies, museums, universities, encyclopedias other than Wikipedia,"
            " science magazines, major news sites. Give full addresses of real pages about this exact subject,"
            " the best known sites first.\nOutput JSON only: {\"pages\": [\"https://...\", \"https://...\"]}")


def subject_pages(m: Material, topic: str, llm: Llm, fetch: facts.Fetch, pages: dict[str, str],
                  log: list[str]) -> None:
    """Read well-known pages about the article's subject, so its sentences can be matched against them."""
    try:
        got = json_block(llm(pages_prompt(m.title, topic)), ("pages",))
    except (ValueError, AutoError) as exc:
        log.append(f"research: subject pages not listed ({str(exc).splitlines()[-1][:100]})")
        return
    urls = [u for u in (got.get("pages") if isinstance(got, dict) and isinstance(got.get("pages"), list) else [])
            if isinstance(u, str) and u.startswith(("http://", "https://"))
            and facts.domain(u) != facts.domain(m.url)][:12]
    with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as pool:
        texts = list(pool.map(lambda u: read_page(u, fetch), urls))
    found = {u: t for u, t in zip(urls, texts) if t}
    pages.update(found)
    log.append(f"research: {len(found)} of {len(urls)} listed subject pages readable")


def confirmable(m: Material, pages: dict[str, str]) -> list[tuple[str, brief_mod.Source]]:
    """Sentences of the article that state a number and that a second website confirms, with that second source.
    The model then only chooses among facts that are already proven (it cannot pick an unconfirmable one)."""
    normed = {u: facts.norm(t) for u, t in pages.items() if facts.domain(u) != facts.domain(m.url)}
    out: list[tuple[str, brief_mod.Source]] = []
    seen: set[str] = set()
    for sent in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", m.text)):
        nums = facts.numbers(sent)
        key = facts.norm(sent)
        if not nums or not 8 <= len(sent.split()) <= 40 or key in seen or sent.lstrip().startswith(("=", "^")) \
                or SUBJECTLESS.match(sent.lstrip()):
            continue
        second = None
        for variant in unit_variants(sent):  # a page that gives only the feet confirms the metres sentence too
            want = facts.numbers(variant)
            hits = {u: pages[u] for u, text in normed.items()
                    if want and all(re.search(rf"\b{re.escape(n)}\b", text) for n in want)}
            second = second_source(variant, hits, m.url) if hits else None
            if second is not None:
                break
        if second is not None:
            seen.add(key)
            out.append((sent.strip(), second))
            if len(out) >= SHORTLIST_MAX:
                break
    return out


FACT_URLS = 3  # pages read per fact from the model's own web search


def fact_urls(item: dict[str, object], article_url: str) -> list[str]:
    """The http(s) addresses a model gave for one fact, without the article's own site."""
    urls = item.get("urls")
    return [u for u in (urls if isinstance(urls, list) else [])
            if isinstance(u, str) and u.startswith(("http://", "https://"))
            and facts.domain(u) != facts.domain(article_url)][:FACT_URLS]


def read_page(url: str, fetch: facts.Fetch) -> str | None:
    try:
        text = fetch(url)
    except OSError:
        return None
    return text if text and len(text) > 400 else None


def shortlist_prompt(topic: str, cands: Sequence[tuple[str, brief_mod.Source]], fmt: str,
                     feedback: Sequence[str]) -> str:
    rows = "\n".join(f"{i}. {sent}" for i, (sent, _) in enumerate(cands))
    want = RESEARCH_TARGET[fmt]
    return (
        f"Topic of a narrated cartoon video: {topic}\n\nThese sentences are each confirmed by two websites:\n{rows}\n\n"
        f"Pick the {want} that together tell the most surprising story about the topic for a "
        f"{'35-second Short' if fmt == 'short' else 'long video'}: something a viewer can picture, an obstacle or"
        " a doubt, and numbers that prove the point. Prefer sentences about the topic itself over side notes, and"
        " sentences whose numbers can form a rising count. Every pick must help answer the topic; if fewer than"
        f" {want} do, pick fewer.\n"
        "For each, write the fact as one plain sentence a ten-year-old understands, keeping its numbers exactly as"
        " digits. Add nothing the sentence does not state.\n"
        "Output JSON only: {\"facts\": [{\"n\": <sentence number>, \"claim\": \"the fact in plain words\"}]}"
        + _fb(feedback))


RESEARCH_DRY_MAX = 3


def research(topic: str, llm: Llm, fmt: str, log: list[str], rounds: int,
             fetch_raw: Callable[[str], str] = raw_fetch,
             page_fetch: facts.Fetch | None = None, sources: Sequence[str] = (),
             lang: str = "en") -> list[brief_mod.Fact]:
    """Proven facts for the topic: model-picked quotes from Wikipedia, each backed by a second website.

    sources: extra pages to search for the second website (an article whose references are only books has no
    fetchable reference; a caller with web search passes pages here)."""
    m = find_article(topic, llm, fetch_raw, log, lang)
    m.references = list(dict.fromkeys([*sources, *m.references]))
    log.append(f"research: Wikipedia '{m.title}' ({len(m.text)} chars, {len(m.references)} reference links)")
    fetch = page_fetch or facts.http_fetch()
    pages: dict[str, str] = {}

    def grab(u: str) -> tuple[str, str | None]:
        try:
            return u, fetch(u)
        except OSError:
            return u, None

    with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as pool:
        for u, text in pool.map(grab, m.references[:MAX_REFERENCE_PAGES]):
            if text and len(text) > 400:
                pages[u] = text
    log.append(f"research: {len(pages)} reference pages readable")
    source_norm = facts.norm(m.text)
    cands = confirmable(m, pages)
    if len(cands) < SHORTLIST_MIN + 4 and page_fetch is None:  # live only: tests pass their own pages
        subject_pages(m, topic, llm, fetch, pages, log)
        cands = confirmable(m, pages)
    if len(cands) < SHORTLIST_MIN:
        cands = []
    dry = 0  # rounds in a row that proved nothing new
    single: list[tuple[str, str]] = []  # (claim, exact article sentence) without a second website
    log.append(f"research: {len(cands)} article sentence(s) already confirmed by a second website")
    feedback: list[str] = []
    best: list[brief_mod.Fact] = []
    for r in range(rounds):
        try:
            prompt = shortlist_prompt(topic, cands, fmt, feedback) if cands else research_prompt(topic, m, fmt, feedback)
            got = json_block(llm(prompt), ("facts",))
            items = got.get("facts", []) if isinstance(got, dict) else []
        except ValueError as exc:
            feedback = [f"answer was not JSON ({exc}); output only the JSON object"]
            continue
        except AutoError as exc:  # a model timeout costs this round only
            log.append(f"research round {r + 1}: model call failed ({str(exc).splitlines()[-1][:120]})")
            dry += 1
            if dry >= RESEARCH_DRY_MAX or "ConstraintError" in str(exc):
                break  # a refused or unreachable model is not asked twelve times
            continue
        proven: list[brief_mod.Fact] = []
        feedback = []
        for i, it in enumerate(items if isinstance(items, list) else []):
            if not isinstance(it, dict):
                continue
            claim, quote = str(it.get("claim", "")).strip(), str(it.get("quote", "")).strip()
            pick = it.get("n")
            if cands and isinstance(pick, int) and not isinstance(pick, bool):  # a choice from the proven list
                if not 0 <= pick < len(cands) or not claim:
                    feedback.append(f"facts[{i}].n must be one of the listed sentence numbers, with a claim")
                    continue
                sent, second_src = cands[pick]
                if facts.numbers(claim) - facts.numbers(sent):
                    feedback.append(f"facts[{i}].claim states a number sentence {pick} does not; keep its numbers")
                    continue
                proven.append(brief_mod.Fact(claim, (brief_mod.Source(m.url, sent), second_src)))
                continue
            if claim and facts.norm(quote) not in source_norm:
                quote = locate(quote, source_norm) or quote  # small models paraphrase; snap to the real words
            if not claim or facts.norm(quote) not in source_norm or len(quote.split()) < 4:
                feedback.append(f"facts[{i}].quote is not an exact fragment of the SOURCE TEXT: {quote[:80]!r}")
                continue
            if SUBJECTLESS.match(quote):
                feedback.append(f"facts[{i}].quote opens with a pronoun; quote a sentence that names its subject")
                continue
            if any(not re.search(rf"\b{re.escape(n)}\b", facts.norm(quote)) for n in facts.numbers(claim)):
                feedback.append(f"facts[{i}].claim has a number its quote does not state; use the quote's numbers")
                continue
            second = second_source(claim, pages, m.url)
            if second is None and page_fetch is None:  # live: read the pages the model found for this fact
                named = {u: t for u, t in ((u, read_page(u, fetch)) for u in fact_urls(it, m.url)) if t}
                pages.update(named)
                second = second_source(claim, named, m.url)
            if second is None:
                if facts.numbers(claim) and facts.norm(quote) not in {facts.norm(q) for _, q in single}:
                    single.append((claim, quote))  # true to the article; used when too few are doubly confirmed
                feedback.append(f"facts[{i}] ({claim[:60]}) is not confirmed by a second website; prefer facts "
                                "the article states with its exact numbers")
                continue
            proven.append(brief_mod.Fact(claim, (brief_mod.Source(m.url, quote), second)))
        known = {facts.norm(f.claim) for f in best} | {facts.norm(f.sources[0].quote) for f in best}
        fresh = []
        for f in proven:  # the same source sentence reworded is the same fact
            keys = {facts.norm(f.claim), facts.norm(f.sources[0].quote)}
            if not keys & known:
                fresh.append(f)
                known |= keys
        best += fresh  # collect across rounds
        dry = 0 if fresh else dry + 1
        log.append(f"research round {r + 1}: {len(proven)} proven fact(s), {len(feedback)} rejected, "
                   f"{len(best)} in total" + (f"; e.g. {feedback[0][:110]}" if feedback else ""))
        if len(best) >= RESEARCH_TARGET[fmt] or dry >= RESEARCH_DRY_MAX:
            break  # enough, or this article has nothing more that a second website confirms
        if not feedback or fmt == "long":
            feedback = [f"find {RESEARCH_TARGET[fmt] - len(best)} MORE facts with numbers, different from: "
                        + "; ".join(f.claim for f in best)]
    if len(best) < RESEARCH_TARGET[fmt] and single:
        taken = {facts.norm(f.sources[0].quote) for f in best}
        fill = [brief_mod.Fact(c, (brief_mod.Source(m.url, q),)) for c, q in single if facts.norm(q) not in taken]
        fill = fill[:RESEARCH_TARGET[fmt] - len(best)]
        best += fill
        log.append(f"research: {len(fill)} fact(s) rest on the encyclopedia article alone (exact quote, subject"
                   " named); the others have a second website")
    if len(best) < 2:
        if fmt == "short":  # any topic gets a film: without facts it is told as an invented story (PARABLE)
            log.append("research: fewer than 2 confirmed facts; the film is told as an invented story with no "
                       "real-world claims")
            return []
        raise AutoError("research found fewer than 2 facts confirmed by two websites; pick another topic or write "
                        "the brief yourself (studio.py auto --brief)")
    return best


def _facts_json(proven: Sequence[brief_mod.Fact]) -> list[dict[str, object]]:
    return [{"claim": f.claim, "sources": [{"url": s.url, "quote": s.quote} for s in f.sources]} for f in proven]


# hook score part -> (its full value, what to change); parts are printed by the validator's HOOK line
HOOK_PARTS: dict[str, tuple[int, str]] = {
    "length": (15, "keep the hook 5-18 words"),
    "statement": (10, "make the hook a statement, never a question"),
    "role": (20, "open on a person by role (A farmer..., An engineer...)"),
    "action": (15, "give that person one strange, visible action verb right after the role"),
    "family": (10, "use the shape: A <role> <odd act on an object>, but <twist>"),
    "number": (5, "put one proven number in the hook"),
    "object": (15, "name the concrete object the person acts on"),
    "tension": (10, "add a tension word: but, never, only, without, whole, until"),
    "abstraction": (0, "replace abstract words with things you can see"),
    "question": (0, "remove the question"),
    "opener": (0, "do not open with How/What/Why/Imagine/So; open on the person"),
}


def hook_hints(lines: Sequence[str]) -> list[str]:
    """beats[0].text instructions for every hook score part below its full value."""
    m = re.search(r"^HOOK\s+(?:PASS|FAIL) \d+/100 \(gate \d+\) (.*)$", "\n".join(lines), re.MULTILINE)
    if not m:
        return []
    out: list[str] = []
    for part, value in re.findall(r"(\w+)=(-?\d+)", m.group(1)):
        full, hint = HOOK_PARTS.get(part, (0, ""))
        if hint and int(value) < full or (hint and full == 0 and int(value) < 0):
            out.append(f"beats[0].text: {hint}")
    return out


def ladder_step(n: str, top: float) -> bool:
    """A round number below a proven one is an honest step of a number ladder (counting to 3,057 passes 2,000)."""
    if not n.isdigit():
        return False
    v = int(n)
    return 0 < v < top and len(n.rstrip("0")) <= 2


def quality_feedback(b: brief_mod.Brief, proven: Sequence[brief_mod.Fact], lines: Sequence[str], fmt: str) -> list[str]:
    """Auto-mode bar on top of the validator: hook/script >= 85, word budget, every spoken number proven."""
    out: list[str] = []
    allowed = set().union(*(facts.numbers(f.claim) for f in proven)) if proven else set()
    top = max((float(n.replace(" ", ".")) for n in allowed), default=0.0)
    for i, beat in enumerate(b.beats):
        extra = {n for n in facts.numbers(beat.text) - allowed
                 if not (beat.beat == "escalate" and ladder_step(n, top))} if proven else set()
        if extra:
            out.append(f"beats[{i}].text: says {', '.join(sorted(extra))}, which no proven fact states; use only the "
                       "facts' numbers")
    words = sum(len(beat.text.split()) for beat in b.beats)
    lo, hi = WORDS[fmt]
    if not lo <= words <= hi:
        out.append(f"script: {words} words; write {lo}-{hi} (add or cut beats)")
    text = "\n".join(lines)
    for name, bar in (("HOOK", HOOK_BAR), ("SCRIPT", SCRIPT_BAR)):
        m = re.search(rf"^{name}\s+(?:PASS|FAIL) (\d+)/100", text, re.MULTILINE)
        if m and int(m.group(1)) < bar:
            out.append(f"{name.lower()} scores {m.group(1)}/100; the studio needs >= {bar}")
            if name == "HOOK":
                out += hook_hints(lines)
    if out:
        out += [_fix(ln.split(". ", 1)[1]) for ln in (x.strip() for x in lines)
                if re.match(r"^\d+\. ", ln)][:6]
    return out


def score_of(lines: Sequence[str]) -> int:
    """hook + script score from validator output (0 when a score line is missing)."""
    text = "\n".join(lines)
    return sum(int(m.group(1)) for m in re.finditer(r"^(?:HOOK|SCRIPT)\s+(?:PASS|FAIL) (\d+)/100", text, re.MULTILINE))


def _fix(text: str) -> str:
    """A validator fix as a problem; "Sentence 3 ..." (1-based) becomes beats[2].text so only that line is rewritten."""
    t = strip_examples(text)
    m = re.match(r"^Sentence (\d+) (.*)$", t)
    return f"beats[{int(m.group(1)) - 1}].text: {m.group(2)}" if m else "fix: " + t


def gate_feedback(lines: Sequence[str]) -> list[str]:
    """Validator output -> fix instructions in brief terms ("#3" = sentence 3 = beats[3].text)."""
    out: list[str] = []
    for ln in lines:
        t = ln.strip()
        m = re.match(r"^ERROR\s+(\w+)(?: #(\d+))?: (.*)$", t)
        if m:
            where = f"beats[{m.group(2)}].text" if m.group(2) is not None else "script"
            out.append(f"{where}: {m.group(3)} ({m.group(1)})")
        elif t.startswith(("HOOK   FAIL", "SCRIPT FAIL", "SPEC   FAIL")):
            out.append(re.sub(r"\s+", " ", t))
        elif re.match(r"^\d+\. ", t):
            out.append(_fix(t.split(". ", 1)[1]))
    return out[:25]


def strip_examples(text: str) -> str:
    """Drop quoted sample phrases and parenthesised examples from a fix (a weak model pastes them in as facts)."""
    def keep(m: re.Match[str]) -> str:  # templates stay: they carry <slots> or the "You see," reveal opener
        q = m.group(0)
        return q if "<" in q or re.search(r"['\"](you see|well|yet|but)\b", q, re.IGNORECASE) else ""

    t = re.sub(r"\s*\((?:[^)<]*)\)", "", text)
    t = re.sub(r"\s*[:,]?\s*'[^']{3,}'", keep, t)
    t = re.sub(r'\s*[:,]?\s*"[^"]{3,}"', keep, t)
    return re.sub(r"\s+", " ", t).strip(" :;,")


LESSONS_FILE = "learned_findings.json"  # beside the films of one channel: what its scripts fail on most
LESSONS_MIN = 3  # a finding becomes a lesson after this many films or rounds
LESSONS_MAX = 4


def _lesson_key(finding: str) -> str | None:
    """A finding without its line number, numbers and quoted samples, or None when it is not about the wording."""
    if not TEXT_PROBLEM.match(finding) or re.match(r"^(HOOK|SCRIPT|hook|script) ", finding):
        return None
    t = strip_examples(re.sub(r"^(beats\[\d+\]\.text|script|fix): ?", "", finding))
    t = re.sub(r"\d[\d,.]*%?", "N", t)
    return t[:140] if len(t.split()) >= 4 else None


def learn(work: Path, feedback: Sequence[str]) -> None:
    """Count this round's wording findings in the channel's lesson file."""
    path = work.parent / LESSONS_FILE
    try:
        counts = json.loads(path.read_text("utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        counts = {}
    if not isinstance(counts, dict):
        counts = {}
    for key in {k for k in map(_lesson_key, feedback) if k}:
        counts[key] = int(counts.get(key, 0)) + 1 if isinstance(counts.get(key, 0), int) else 1
    try:
        path.write_text(json.dumps(counts, indent=1, ensure_ascii=False, sort_keys=True), "utf-8")
    except OSError:
        return  # a lesson file that cannot be written never stops a film


def lessons(work: Path) -> list[str]:
    """The channel's most frequent findings, as rules for the first draft of the next film."""
    path = work.parent / LESSONS_FILE
    try:
        counts = json.loads(path.read_text("utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        return []
    if not isinstance(counts, dict):
        return []
    top = sorted(((v, k) for k, v in counts.items() if isinstance(v, int) and v >= LESSONS_MIN), reverse=True)
    return [AVOID + k for _, k in top[:LESSONS_MAX]]


def write_brief(topic: str, proven: Sequence[brief_mod.Fact], llm: Llm, fmt: str, style: str, work: Path,
                validate: Gate, log: list[str], rounds: int, voice: Gate | None = None) -> Path:
    """Model fills the brief; code validates, composes and runs every gate; the best draft so far is revised with
    its top few problems (hill climbing: a small model improves one draft step by step instead of restarting)."""
    feedback: list[str] = []
    best: tuple[int, dict[str, object], list[str]] | None = None  # (score, raw brief, its problems)
    stall = 0  # rounds since the best draft last improved
    critic_left = CRITIC_RUNS
    sense_left = SENSE_RUNS
    sense_ok = False  # the newest reading passed
    pending: dict[str, object] | None = None  # a draft repaired by code, to be gated without a model call
    llm_fails = 0  # consecutive failed model calls
    for r in range(rounds):
        path = work / f"brief_r{r + 1}.json"
        tag = f"\n(attempt {r + 1}: answer differently from earlier attempts where they failed)"  # no cache hit

        def ask(prompt: str) -> str:
            return llm(prompt + tag)

        try:
            if pending is not None:
                raw, pending = pending, None
            elif best is not None and stall < STALL_ROUNDS:
                top = best[2][:TOP_PROBLEMS]
                if all(LINE_PROBLEM.match(t) for t in top):  # single sentences: only those are rewritten
                    got = json_block(ask(rewrite_prompt(best[1], proven, top)), ("lines",))
                    raw = merge_rewrites(best[1], _rows(got, "lines", None)) if isinstance(got, dict)                         and "lines" in got else got  # a model that returns the whole brief is taken as is
                elif all(TEXT_PROBLEM.match(t) for t in top):  # wording problems: the model gets only the sentences
                    got = json_block(ask(revise_lines_prompt(best[1], proven, top)), ("lines",))
                    raw = merge_lines(best[1], _rows(got, "lines", None)) if isinstance(got, dict) and "lines" in got \
                        else got
                else:
                    raw = json_block(ask(revise_prompt(best[1], proven, top)), ("beats",))
            else:
                # first draft, or the model keeps returning the same draft (live run: 8 identical rounds): start
                # over through the chain, the known problems as rules
                problems = best[2][:TOP_PROBLEMS] if best is not None else feedback[:TOP_PROBLEMS]
                problems = [*problems, *lessons(work)]
                stall = 0
                raw = chain_draft(topic, proven, ask, fmt, style, problems, log)
            llm_fails = 0
        except ValueError as exc:
            feedback = [f"the answer was not JSON ({exc}); output only the JSON object"]
            log.append(f"write round {r + 1}: no JSON")
            continue
        except AutoError as exc:  # one model timeout or busy account costs a round, not the film
            llm_fails += 1
            log.append(f"write round {r + 1}: model call failed ({str(exc).splitlines()[-1][:120]})")
            if llm_fails >= LLM_FAILS_MAX or "ConstraintError" in str(exc):
                raise
            continue
        if not isinstance(raw, dict):
            feedback = ["the answer must be one JSON object"]
            continue
        if best is not None:  # a revision often returns only what it changed: keep the rest of the best draft
            raw = {**best[1], **raw}
        raw["facts"] = _facts_json(proven)
        raw["fiction"] = not proven
        raw["format"], raw["style"] = fmt, style
        years = fix_years(raw) + tidy(raw)
        if years:
            log.append(f"write round {r + 1}: text repairs: " + "; ".join(years))
        path.write_text(json.dumps(raw, indent=2, ensure_ascii=False), "utf-8")
        try:
            b = brief_mod.parse(raw, repair=True)  # wrong choices are mapped by code, not retried by the model
        except brief_mod.BriefErrors as exc:
            feedback = exc.errors
            if best is None and (fmt == "long" or all(LINE_PROBLEM.match(e) for e in exc.errors)):
                best = (-1000, raw, list(exc.errors))  # repair this draft; a new one would cost every prompt again
            log.append(f"write round {r + 1}: brief FAIL ({len(exc.errors)} error(s)): {exc.errors[0][:120]}")
            continue
        if b.repairs:
            log.append(f"write round {r + 1}: repaired {len(b.repairs)} choice(s): " + "; ".join(b.repairs[:6]))
        spec_path = work / f"spec_r{r + 1}.json"
        spec_path.write_text(json.dumps(compose.compose(b), indent=2, ensure_ascii=False), "utf-8")
        ok, lines = validate(spec_path)
        bar = quality_feedback(b, proven, lines, fmt) + example_leaks(raw, proven)
        if ok and not bar and voice is not None:
            # the estimate (3.6 words/s) passed; the real TTS read decides (live run: 107 words took 42.4 s)
            ok, voice_lines = voice(spec_path)
            lines = [*lines, *voice_lines]
            if not ok:
                log.append(f"write round {r + 1}: real voice read FAIL")
        if ok and not bar and critic_left > 0:  # the gates check form; a second small prompt checks the truth
            critic_left -= 1
            bar = critic(raw, proven, llm)
            if bar:
                log.append(f"write round {r + 1}: fact critic: {len(bar)} unsupported line(s)")
        if ok and not bar and sense_left > 0:  # true lines can still add up to nonsense
            sense_left -= 1
            bar = sense(topic, raw, proven, llm)
            sense_ok = not bar
            if bar:
                log.append(f"write round {r + 1}: sense critic: {len(bar)} finding(s): {bar[0][:110]}")
        if ok and not bar and SENSE_RUNS and sense_left <= 0 and not sense_ok:
            # live run: three failed readings used the budget up and the next draft passed unread (nonsense film)
            raise AutoError(f"the script made no sense to a reader in {SENSE_RUNS} readings; another topic is tried")
        if ok and not bar:
            log.append(f"write round {r + 1}: PASS")
            return path
        # concrete errors first (a beat, the script length), then the scores, then generic fix hints
        feedback = sorted(dict.fromkeys(gate_feedback(lines) + bar),
                          key=lambda f: 2 if f.startswith("fix:") else 0 if f.startswith(("beats[", "script")) else 1)
        score = score_of(lines) - 5 * len(feedback)
        learn(work, feedback)
        pending = split_slow_beats(raw, feedback)
        if pending is not None:
            log.append(f"write round {r + 1}: code split the line(s) the voice reads too slowly for one shot")
        if best is None or score > best[0]:
            best = (score, raw, feedback)
            stall = 0
        else:
            stall += 1
        log.append(f"write round {r + 1}: gates FAIL ({len(feedback)} finding(s), score {score}); top: "
                   + " | ".join(f[:90] for f in feedback[:2]))
    raise AutoError(f"no brief passed the gates in {rounds} rounds; last findings:\n- " + "\n- ".join(feedback[:12]))


DESIGN_MIN_PARTS = 18  # a story object is the star of its shots: a few plain blocks do not read
DESIGN_MIN_COLORS = 4
DESIGN_ROUNDS = 3
DESIGN_EXAMPLE = (
    '{"parts": ['
    '{"shape": "cylinder", "size": [4, 4, 9], "at": [0, 0, 0], "color": "#d9c8a4"}, '
    '{"shape": "cylinder", "size": [4.3, 4.3, 0.5], "at": [0, 0, 0], "color": "#8f8472"}, '
    '{"shape": "cylinder", "size": [4.15, 4.15, 0.25], "at": [0, 0, 4.4], "color": "#b9a988"}, '
    '{"shape": "cone", "size": [4.8, 4.8, 2.6], "at": [0, 0, 9], "color": "#8a3b2e"}, '
    '{"shape": "sphere", "size": [0.5, 0.5, 0.5], "at": [0, 0, 11.5], "color": "#d9a441"}, '
    '{"shape": "box", "size": [1.1, 0.2, 2.1], "at": [0, -2.0, 0], "color": "#5a3b25"}, '
    '{"shape": "sphere", "size": [0.12, 0.12, 0.12], "at": [0.35, -2.12, 1.0], "color": "#d9a441"}, '
    '{"shape": "box", "size": [0.8, 0.15, 0.9], "at": [0, -2.0, 5.6], "color": "#7fb6d9"}, '
    '{"shape": "box", "size": [1.0, 0.1, 0.12], "at": [0, -2.05, 5.5], "color": "#f1ead8"}, '
    '{"shape": "cylinder", "size": [0.5, 0.5, 1.0], "at": [0, -2.6, 8.2], "color": "#3b3f45", "rot": [90, 0, 0]}, '
    '{"shape": "box", "size": [0.35, 0.2, 11], "at": [0, -2.8, 3.2], "color": "#5a4636", "rot": [0, 45, 0]}, '
    '{"shape": "box", "size": [0.35, 0.2, 11], "at": [0, -2.8, 3.2], "color": "#5a4636", "rot": [0, -45, 0]}, '
    '{"shape": "box", "size": [1.6, 0.06, 4.2], "at": [2.3, -2.9, 9.4], "color": "#efe3c8", "rot": [0, 45, 0]}, '
    '{"shape": "box", "size": [1.6, 0.06, 4.2], "at": [-2.3, -2.9, 9.4], "color": "#efe3c8", "rot": [0, -45, 0]}'
    ']}'
)


# the asset library: every finished design under its plain name, kept with the skill (git) and reused by every
# film. Only assets that are not in it are ever designed.
LIBRARY = Path(os.environ.get("STICKSTUDIO_LIBRARY") or Path(__file__).resolve().parents[2] / "library")
OBJECT_LIBRARY = LIBRARY / "objects"
LOOK_LIBRARY = LIBRARY / "looks"


def library_index(folder: Path) -> dict[str, dict[str, object]]:
    """name -> stored asset, for every readable file of one library folder."""
    out: dict[str, dict[str, object]] = {}
    for f in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        try:
            data = json.loads(f.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            out[f.stem] = data
    return out


def library_name(name: str, words: Sequence[str], index: dict[str, dict[str, object]]) -> str | None:
    """The library asset that is this object: the same name, or an asset one of whose words is this name (a model
    that calls the bathyscaphe 'deep_submersible' still gets the stored bathyscaphe when the words say so)."""
    if name in index:
        return name
    mine = {name, name.replace("_", " "), *words}
    for known, data in index.items():
        theirs = {known, known.replace("_", " "), *[str(w) for w in data.get("words", []) if isinstance(w, str)]}  # type: ignore[union-attr]
        if {known, known.replace("_", " ")} & mine or name in theirs:
            return known
    return None
PLAN_MAX_OBJECTS = 4
PLAN_MAX_PER_PLACE = 2
DETAIL_MIN_NEW = 8  # the detail pass must add at least this many parts
DETAIL_TARGET = "15-25"


def plan_prompt(raw: dict[str, object]) -> str:
    """Prompt 1 of the object chain: which physical things must the viewer see? No geometry yet (short answer)."""
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    lines = "\n".join(f"{i}. [{b.get('place')}] {b.get('text')}" for i, b in enumerate(beats))
    places = ", ".join(str(k) for k in raw.get("places", {}))  # type: ignore[union-attr]
    return (
        f"Script (one line per shot, [place] first):\n{lines}\n\nPlaces: {places}\n"
        f"Ready-made models: {', '.join(brief_mod.OBJECTS)}\n"
        + (f"Models already in the library (when the object is one of these, give exactly this \"name\"; it costs"
           f" nothing): {', '.join(sorted(library_index(OBJECT_LIBRARY))[:120])}\n" if library_index(OBJECT_LIBRARY) else "")
        + "A new \"name\" is the plain English noun of the thing in snake_case, the way a toy box would label it"
          " (bathyscaphe, steam_locomotive, lighthouse), never a story name (not trieste_vessel, not his_machine).\n\n"
        f"List the {PLAN_MAX_OBJECTS} or fewer physical objects a viewer MUST see for this story to make sense (the"
        " thing the hook names first). Objects are THINGS (a vehicle, a machine, a building, an animal), never"
        " people (a sailor, a diver, a crowd are the cast, not objects) and never"
        " terrain: the ground, the sea, the sea floor, a trench, the sky or a mountain come with the place."
        " For each: if a ready-made model is that object, give it as \"use\"; otherwise"
        " give a new snake_case \"name\" and describe it for a 3D modeller in one sentence (shape, material,"
        " colours, real height in metres, what identifies it).\n"
        "Output JSON only: {\"objects\": [{\"place\": \"<a place id>\", \"use\": \"<ready-made model>\"} or"
        " {\"place\": \"<a place id>\", \"name\": \"snake_case\", \"describe\": \"...\", \"height_m\": 12,"
        " \"words\": [\"every word the script uses for this object, e.g. vessel, ship, it is not a word\"]}]}")


def structure_prompt(name: str, describe: str, feedback: Sequence[str]) -> str:
    """Prompt 2: the big shapes only, so the silhouette is right before any detail is spent."""
    fb = ("\nProblems in your previous answer; fix every one:\n- " + "\n- ".join(feedback)) if feedback else ""
    return (
        f"Model: {name.replace('_', ' ')}. {describe}\n"
        "Step 1 of 2: build its MAIN STRUCTURE from 10-18 parts at real size in metres (the detail comes later).\n"
        "Its outline alone must tell a viewer what it is. An animal or any rounded thing is built from spheres"
        " stretched into long ellipsoids (size [8, 2, 2]) and cones for the tapering ends (head, tail, fins,"
        " beak, horns); never from boxes. A machine or building uses boxes and cylinders. Name the 3 features"
        " that identify this thing and give each its own part (a whale: the huge blunt head, the thin lower jaw,"
        " the wide flat tail fluke).\n"
        "shapes: box, cylinder, cone, sphere. size [x, y, z] = full width, depth, height (a cylinder/cone uses x as"
        " its diameter, z as its height; rot [90, 0, 0] lays it on its side: it then runs from `at` toward the viewer). at [x, y, z] = the part's base"
        " centre, z up, ground z = 0. The viewer stands on the -y side. Colour each part \"#rrggbb\". Every part"
        " touches another.\n"
        f"Format example (a windmill): {DESIGN_EXAMPLE}\n"
        "Output JSON only: {\"parts\": [...]}" + fb)


def detail_prompt(name: str, describe: str, parts: Sequence[dict[str, object]], feedback: Sequence[str]) -> str:
    """Prompt 3: only NEW small parts on the existing structure (the answer stays short; nothing is rewritten)."""
    fb = ("\nProblems in your previous answer; fix every one:\n- " + "\n- ".join(feedback)) if feedback else ""
    compact = json.dumps([{k: p[k] for k in ("shape", "size", "at", "color")} for p in parts], separators=(",", ":"))
    return (
        f"Model: {name.replace('_', ' ')}. {describe}\nIts structure (metres, viewer on the -y side):\n{compact}\n"
        f"Step 2 of 2: add {DETAIL_TARGET} SMALL detail parts that sit ON this structure and make it unmistakable and"
        " rich: rivet bands, seams, hatches, doors, windows with frames, handles, pipes, valves, ladders, signs,"
        " lamps, bolts, trims, stains, wheels, railings. Put most of them on the -y side where the viewer looks."
        " Every new part must stick out of the surface it sits on (a part inside the structure is invisible)."
        " Use darker and lighter tones of the body colours plus 2-3 accent colours.\n"
        "Return ONLY the new parts, same format. Output JSON only: {\"parts\": [...]}" + fb)


def _valid_parts(raw: dict[str, object], name: str, parts: object) -> tuple[tuple[dict[str, object], ...], list[str]]:
    """brief.py's own validation (with repairs) applied to one object's parts."""
    probe = dict(raw)
    probe["custom"] = {**(raw.get("custom") or {}), name: {"parts": parts}}  # type: ignore[dict-item]
    try:
        return brief_mod.parse(probe, repair=True).custom.get(name, ()), []
    except brief_mod.BriefErrors as exc:
        errs = [e.replace(f"custom.{name}.", "") for e in exc.errors if e.startswith(f"custom.{name}")]
        return (), errs or [e for e in exc.errors[:3]]


def _aabb(part: dict[str, object]) -> tuple[list[float], list[float]]:
    """World-axis bounding box of one custom part, as kit_props.custom builds it (pivot = `at`, Euler XYZ)."""
    sx, sy, sz = (float(v) for v in part["size"])  # type: ignore[union-attr]
    at = [float(v) for v in part["at"]]  # type: ignore[union-attr]
    rx, ry, rz = (math.radians(float(v)) for v in part.get("rot", [0, 0, 0]))  # type: ignore[union-attr]
    if part["shape"] != "box":
        sy = sx  # cylinder, cone: x is the diameter (a sphere keeps its own y)
    if part["shape"] == "sphere":
        sy = float(part["size"][1])  # type: ignore[index]
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for cx in (-sx / 2, sx / 2):
        for cy in (-sy / 2, sy / 2):
            for cz in (0.0, sz):
                x, y, z = cx, cy, cz
                y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
                x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
                x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
                for i, v in enumerate((x + at[0], y + at[1], z + at[2])):
                    lo[i], hi[i] = min(lo[i], v), max(hi[i], v)
    return lo, hi


ROUND_CORE = 0.7  # share of a round part's bounding box that is surely solid


def hidden_parts(base: Sequence[dict[str, object]], extra: Sequence[dict[str, object]]) -> list[int]:
    """Indexes of `extra` parts that lie completely inside one structure part (a viewer can never see them).

    shortcut: round parts are tested as a box shrunk to ROUND_CORE, so a part near a curved edge may pass."""
    solids = []
    for b in base:
        lo, hi = _aabb(b)
        if b["shape"] != "box":
            mid = [(a + c) / 2 for a, c in zip(lo, hi)]
            lo = [m - (m - a) * ROUND_CORE for m, a in zip(mid, lo)]
            hi = [m + (c - m) * ROUND_CORE for m, c in zip(mid, hi)]
        solids.append((lo, hi))
    out: list[int] = []
    for n, e in enumerate(extra):
        lo, hi = _aabb(e)
        if any(all(sl[i] <= lo[i] and hi[i] <= sh[i] for i in range(3)) for sl, sh in solids):
            out.append(n)
    return out


def _ask_parts(llm: Llm, prompt: str) -> object:
    got = json_block(llm(prompt), ("parts",))
    return got.get("parts") if isinstance(got, dict) else None


PERSON_WORDS = frozenset({*brief_mod.ROLES, "person", "people", "man", "woman", "boy", "girl", "child", "kid",
                          "sailor", "captain", "diver", "crew", "crowd", "human", "viewer", "you", "narrator",
                          "biologist", "researcher", "fisherman", "explorer", "skeptic", "doubter"})


def plan_objects(raw: dict[str, object], llm: Llm, log: list[str]) -> dict[str, str]:
    """Run the plan prompt; add its objects to the brief's places. Returns {custom name: description}."""
    places = raw.get("places")
    if not isinstance(places, dict):
        return {}
    got: object = None
    for attempt in range(DESIGN_ROUNDS):
        try:
            got = json_block(llm(plan_prompt(raw)), ("objects",))
            break
        except (ValueError, AutoError) as exc:
            log.append(f"object plan: attempt {attempt + 1} failed ({str(exc).splitlines()[-1][:100]})")
    if got is None:  # without the plan the film may not show what it is about: stop, never render blind
        raise AutoError("the object plan failed 3 times; the film would not show its story object")
    todo: dict[str, str] = {}
    custom = raw.setdefault("custom", {})
    items = got.get("objects", []) if isinstance(got, dict) else []
    for it in (items if isinstance(items, list) else [])[:PLAN_MAX_OBJECTS]:
        if not isinstance(it, dict):
            continue
        place = brief_mod.nearest(it.get("place"), list(places)) if places else None
        if place is None:
            continue
        spec = places[place] if isinstance(places[place], dict) else {"kind": places[place]}
        places[place] = spec
        objs = [o for o in spec.get("objects", []) if isinstance(o, str)]
        use, name = it.get("use"), it.get("name")
        if isinstance(use, str) and use in brief_mod.OBJECTS:
            pick = use
        elif isinstance(name, str) and brief_mod.ID_RE.match(name) and name not in brief_mod.OBJECTS \
                and not set(name.split("_")) & (TERRAIN_WORDS | PERSON_WORDS):
            words = [str(w).lower() for w in it.get("words", []) if isinstance(w, str) and len(w) >= 3][:8] \
                if isinstance(it.get("words"), list) else []
            name = library_name(name, words, library_index(OBJECT_LIBRARY)) or name
            pick = name
            todo[name] = str(it.get("describe", ""))[:400]
            stars = raw.setdefault("object_words", {})
            if isinstance(stars, dict):
                stars[name] = sorted({*words, *[x for x in name.split("_") if len(x) >= 4]})
            if isinstance(custom, dict):
                h = it.get("height_m")
                tall = float(h) if isinstance(h, (int, float)) and 0.3 <= h <= 30 else 2.0
                custom.setdefault(name, {"parts": [{"shape": "box", "size": [tall * 0.6, tall * 0.6, tall],
                                                    "at": [0, 0, 0], "color": "#b8ab94"}]})
        else:
            continue
        if pick not in objs:
            objs = [pick, *objs]
        objs.sort(key=lambda o: o not in todo)  # a designed story object takes the centre slot of its place
        planned = sum(1 for o in objs if o in todo)
        spec["objects"] = objs[:max(PLAN_MAX_PER_PLACE, planned) + 1][:4]
    log.append(f"object plan: {len(todo)} to design ({', '.join(todo) or 'none'})")
    return todo


def design_object(raw: dict[str, object], name: str, describe: str, llm: Llm, log: list[str]) -> bool:
    """structure prompt -> detail prompt for one object; the result replaces raw['custom'][name]. Library first."""
    lib = OBJECT_LIBRARY / f"{name}.json"
    custom = raw["custom"]
    assert isinstance(custom, dict)
    if lib.is_file():
        good, errs = _valid_parts(raw, name, json.loads(lib.read_text("utf-8")).get("parts"))
        if good and not errs:
            custom[name] = {"parts": [dict(p) for p in good]}
            log.append(f"design {name}: {len(good)} parts from the library (no model call)")
            return True
    base: tuple[dict[str, object], ...] = ()
    feedback: list[str] = []
    for _ in range(DESIGN_ROUNDS):
        try:
            base, errs = _valid_parts(raw, name, _ask_parts(llm, structure_prompt(name, describe, feedback)))
        except (ValueError, AutoError) as exc:
            base, errs = (), [f"no usable JSON ({str(exc).splitlines()[-1][:100]}); output only the JSON object"]
        if base and len(base) < 6:
            errs = [*errs, f"only {len(base)} parts; the structure needs 10-18"]
        if base and not errs:
            break
        feedback, base = errs[:6], ()
    if not base:
        log.append(f"design {name}: no structure passed; keeping the placeholder")
        return False
    final = base
    feedback = []
    for _ in range(DESIGN_ROUNDS):
        room = brief_mod.CUSTOM_MAX_PARTS - len(base)
        try:
            extra = _ask_parts(llm, detail_prompt(name, describe, base, feedback))
            extra = extra[:room] if isinstance(extra, list) else extra
            buried: list[int] = []
            if isinstance(extra, list):
                good_extra, _ = _valid_parts(raw, name, extra)
                buried = hidden_parts(base, good_extra) if len(good_extra) == len(extra) else []
                extra = [e for n, e in enumerate(extra) if n not in buried]
            merged, errs = _valid_parts(raw, name, [*[dict(p) for p in base], *(extra if isinstance(extra, list) else [])])
        except (ValueError, AutoError) as exc:
            merged, errs = (), [f"no usable JSON ({str(exc).splitlines()[-1][:100]}); output only the JSON object"]
        added = len(merged) - len(base)
        if merged and not errs and added < DETAIL_MIN_NEW:
            errs = [f"only {max(0, added)} new parts; add {DETAIL_TARGET}"]
            if buried:
                errs.append(f"{len(buried)} of your parts were completely inside the structure and invisible; put"
                            " every part on an outer surface so it sticks out by at least 0.05 m")
        if merged and not errs:
            final = merged
            break
        feedback = errs[:6]
    colours = {str(p["color"]).lower() for p in final}
    custom[name] = {"parts": [dict(p) for p in final]}
    log.append(f"design {name}: {len(base)} structure + {len(final) - len(base)} detail parts, {len(colours)} colours")
    if len(final) >= DESIGN_MIN_PARTS and len(colours) >= DESIGN_MIN_COLORS:
        OBJECT_LIBRARY.mkdir(parents=True, exist_ok=True)
        stars = raw.get("object_words")
        words = stars.get(name, []) if isinstance(stars, dict) else []
        lib.write_text(json.dumps({"name": name, "describe": describe, "words": words,
                                   "parts": custom[name]["parts"]}, indent=1), "utf-8")
        log.append(f"design {name}: stored in the library as {lib.name}")
    return True


LOOK_CONTRAST = 0.10  # mean channel distance two colours need to read as two things
INDOOR_KINDS = ("office", "home")


def _distance(a: str, b: str) -> float:
    return sum(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5)) / 765


# the studio's own look: every film is painted in ONE of these warm/cool pairs, picked by its title, so a film
# reads as one world and the channel as one hand (the references each keep a pair per film)
PALETTES: tuple[str, ...] = (
    "burnt orange with deep cobalt blue", "terracotta red with turquoise", "golden amber with teal",
    "coral pink with dark navy", "mustard yellow with violet", "brick red with mint green")


def film_palette(title: str) -> str:
    return PALETTES[zlib.crc32(title.encode("utf-8")) % len(PALETTES)]


def look_prompt(raw: dict[str, object], todo: Sequence[str], known: Sequence[str], feedback: Sequence[str]) -> str:
    """One small job: the art direction of each outdoor place, as numbers a renderer can use."""
    places = raw.get("places") if isinstance(raw.get("places"), dict) else {}
    beats = [b for b in raw.get("beats", []) if isinstance(b, dict)]  # type: ignore[union-attr]
    rows = []
    for pid in todo:
        spec = places.get(pid)  # type: ignore[union-attr]
        kind = spec.get("kind") if isinstance(spec, dict) else spec
        objs = ", ".join(spec.get("objects", [])) if isinstance(spec, dict) else ""
        said = " / ".join(str(b.get("text", ""))[:90] for b in beats if b.get("place") == pid)[:420]
        rows.append(f"- {pid} (kind {kind}; shows {objs or 'nothing yet'}): {said}")
    return (
        "You are the art director of a flat-colour cartoon. Places of the film, with the lines spoken there:\n"
        + "\n".join(rows) + "\n\n"
        "Design how each place LOOKS so a viewer knows in half a second where the line happens. Give every place:\n"
        "- name: the plain name of this look in snake_case (deep_sea, open_ocean, polar_ice, desert_noon,"
        " harbour_dawn, night_city, outer_space).\n"
        "- sky_top, sky_horizon: the colour overhead and the colour at the horizon (deep sea: almost black blue and"
        " dark blue; open ocean by day: blue and pale haze; night: dark navy; space: black; a cave: dark brown).\n"
        "- ground, ground2: two close tones of what lies below the camera (sea surface: two blues; seabed: grey-green"
        " silt; ice: two whites; lava: black and dark red; desert: two sands).\n"
        "- light: how brightly the SUBJECT is lit, 0.5 (a lamp in the dark) to 1.0 (noon sun). Darkness is"
        " shown by dark sky and ground colours, never by an unlit subject: deep water, night and caves use a"
        " near-black sky with light 0.5-0.6.\n"
        "- haze_m: how far one can see, 60 (murky water, thick fog) to 400 (a clear day).\n"
        "- The ground must be clearly lighter or clearly different in hue than the sky, so the frame is never one"
        " flat colour.\n"
        "- Palette: saturated cartoon colours in two families that contrast, one warm and one cool. This film's"
        f" signature pair is {film_palette(str(raw.get('title') or ''))}: build every place from these two families"
        " (ground and objects in one, sky and shadows in the other). The ground keeps the real material of the"
        " place (a ship deck is planks, the sea is water, a field is grass): only its tone comes from the pair."
        " Never grey asphalt under a pale sky: a street is warm cobblestone, terracotta, wood or brick.\n"
        "- sun_height: 5 (sunset) to 85 (noon, or light falling straight down through water).\n"
        "- hills: true when distant land rolls at the horizon; false on water, ice, plains and in space.\n"
        "- clouds: true only under an open sky by day or at dusk.\n"
        "- scenery: true when the usual things of the place kind belong here (trees in nature, houses in a town,"
        " cranes in a harbour); false when the place is empty (open sea, deep sea, ice, desert, space).\n"
        "- people: false when no person can stand there (under water, in the air, in space, on open sea).\n"
        "- floating: true when things move freely up and down there (in water, in the air, in space).\n"
        "Rules a program checks: colours are \"#rrggbb\"; the ground and the horizon differ clearly; two places of"
        " the film never look the same; the look is true to the real location of the lines.\n"
        + (f"Looks already in the library (to reuse one, answer {{\"use\": \"<its name>\"}} for that place):"
           f" {', '.join(known)}\n" if known else "")
        + "Output JSON only: {\"places\": {\"<place id>\": {\"name\": \"...\", \"sky_top\": \"#rrggbb\","
          " \"sky_horizon\": \"#rrggbb\", \"ground\": \"#rrggbb\", \"ground2\": \"#rrggbb\", \"light\": 0.8,"
          " \"haze_m\": 200, \"sun_height\": 50, \"hills\": false, \"clouds\": true, \"scenery\": false,"
          " \"people\": true, \"floating\": false}}}" + _fb(feedback))


def design_looks(brief_path: Path, llm: Llm, log: list[str]) -> None:
    """The look chain: one prompt designs every outdoor place that has no look yet; library looks cost nothing.
    A film whose looks cannot be designed still renders with the place kinds' presets."""
    raw = json.loads(brief_path.read_text("utf-8"))
    places = raw.get("places")
    if not isinstance(places, dict):
        return
    for pid, spec in list(places.items()):
        if not isinstance(spec, dict):
            places[pid] = {"kind": spec}
    todo = [pid for pid, spec in places.items()
            if spec.get("kind") not in INDOOR_KINDS and brief_mod.clean_look(spec.get("look")) is None]
    if not todo:
        return
    index = library_index(LOOK_LIBRARY)
    feedback: list[str] = []
    done: dict[str, tuple[str | None, dict[str, object]]] = {}  # place -> (name to store under, look)
    for _ in range(DESIGN_ROUNDS):
        try:
            got = json_block(llm(look_prompt(raw, todo, sorted(index), feedback)), ("places",))
        except (ValueError, AutoError) as exc:
            feedback = [f"no usable JSON ({str(exc).splitlines()[-1][:100]}); output only the JSON object"]
            continue
        rows = got.get("places") if isinstance(got, dict) else None
        feedback, done = [], {}
        for pid in todo:
            row = rows.get(pid) if isinstance(rows, dict) else None
            use = row.get("use") if isinstance(row, dict) else None
            stored = brief_mod.clean_look(index[use]) if isinstance(use, str) and use in index else None
            look = stored or brief_mod.clean_look(row)
            if look is None:
                feedback.append(f"places.{pid}: give all four colours as \"#rrggbb\" and every field")
                continue
            if _distance(str(look["ground"]), str(look["sky_horizon"])) < LOOK_CONTRAST:
                feedback.append(f"places.{pid}: the ground and the horizon are almost the same colour; make them"
                                " clearly different")
                continue
            twin = next((q for q, (_, other) in done.items()
                         if _distance(str(look["ground"]), str(other["ground"])) < LOOK_CONTRAST / 2
                         and _distance(str(look["sky_top"]), str(other["sky_top"])) < LOOK_CONTRAST / 2), None)
            if twin is not None:
                feedback.append(f"places.{pid}: looks the same as {twin}; two places must differ at a glance")
                continue
            name = row.get("name") if isinstance(row, dict) and stored is None else None
            done[pid] = (name if isinstance(name, str) and brief_mod.ID_RE.match(name) else None, look)
        if not feedback:
            break
    for pid, (name, look) in done.items():
        places[pid]["look"] = look
        if name is not None and name not in index:
            LOOK_LIBRARY.mkdir(parents=True, exist_ok=True)
            (LOOK_LIBRARY / f"{name}.json").write_text(json.dumps({"name": name, **look}, indent=1), "utf-8")
            index[name] = look
    log.append(f"place looks: {len(done)}/{len(todo)} designed"
               + (f"; open: {' | '.join(f[:70] for f in feedback[:2])}" if feedback else ""))
    notes = _nobody_under_water(raw)  # a look that says nobody can stand there empties those shots
    if notes:
        log.append("place looks: " + "; ".join(notes[:4]))
    brief_path.write_text(json.dumps(raw, indent=2, ensure_ascii=False), "utf-8")


def design_objects(brief_path: Path, llm: Llm, log: list[str]) -> None:
    """The object chain, one small job per prompt so no answer has to carry everything:
    1 plan prompt (which objects the story needs) -> per object 1 structure prompt + 1 detail prompt (new parts
    only). Finished designs go to a library and cost no prompt in later films. The brief is updated in place."""
    raw = json.loads(brief_path.read_text("utf-8"))
    todo = plan_objects(raw, llm, log)
    custom = raw.get("custom")
    if isinstance(custom, dict):
        for name in list(custom):
            todo.setdefault(str(name), "")  # objects the writer sketched itself get the same treatment
        story = " ".join(str(b.get("text", "")) for b in raw.get("beats", []) if isinstance(b, dict))[:500]
        for name, describe in todo.items():
            if name in custom:
                design_object(raw, name, describe or f"The star object of this story: {story}", llm, log)
        if not custom:
            raw.pop("custom", None)
    brief_path.write_text(json.dumps(raw, indent=2, ensure_ascii=False), "utf-8")


def run(work: Path, *, topic: str | None = None, brief_path: Path | None = None, llm: Llm | None = None,
        fmt: str = "short", style: str = "story", rounds: int = 4, validate: Gate,
        storyboard: Gate | None = None, make: Gate | None = None, factcheck: bool = True,
        fetch_raw: Callable[[str], str] = raw_fetch, page_fetch: facts.Fetch | None = None,
        sources: Sequence[str] = (), voice: Gate | None = None, lang: str = "en",
        vision: Vision | None = None) -> AutoResult:
    """topic (needs llm) or brief_path -> proven, composed, gated spec -> storyboard gates -> render.

    voice: the validate gate timed by the real TTS read, run once the estimate passes (None = offline)."""
    work.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    if brief_path is None:
        if topic is None or llm is None:
            raise AutoError("give a topic and a language model, or --brief")
        try:
            saved = work / "proven_facts.json"  # a rerun of the same film never pays for research twice
            if saved.is_file():
                proven = [brief_mod.Fact(f["claim"], tuple(brief_mod.Source(x["url"], x["quote"]) for x in f["sources"]))
                          for f in json.loads(saved.read_text("utf-8"))]
                log.append(f"research: {len(proven)} proven fact(s) reused from {saved.name}")
            else:
                if fmt == "short" and story_mode():
                    proven = []
                    log.append("story mode: an invented story around one real mechanism (no research)")
                else:
                    proven = research(topic, llm, fmt, log, rounds, fetch_raw, page_fetch, sources, lang)
                saved.write_text(json.dumps(_facts_json(proven), indent=1, ensure_ascii=False), "utf-8")
            brief_path = write_brief(topic, proven, llm, fmt, style, work, validate, log, rounds, voice)
        except AutoError as exc:
            return AutoResult(False, None, None, log + [f"=> FAIL {exc}"])
        factcheck = False  # every fact was proven during research
        try:
            design_looks(brief_path, llm, log)
            design_objects(brief_path, llm, log)
        except AutoError as exc:
            return AutoResult(False, brief_path, None, log + [f"=> FAIL {exc}"])
    try:
        b = brief_mod.load(brief_path, repair=True)
    except brief_mod.BriefErrors as exc:
        return AutoResult(False, brief_path, None, log + ["BRIEF  FAIL", *[f"  {e}" for e in exc.errors]])
    log += [f"repaired {x}" for x in b.repairs]
    if factcheck:
        rep = facts.check(b, page_fetch or facts.http_fetch(work / "factcache"))
        log += rep.lines + [f"  {e}" for e in rep.errors]
        if not rep.ok:
            return AutoResult(False, brief_path, None, log)
    spec_path = work / f"{re.sub(r'[^a-z0-9]+', '-', b.title.lower()).strip('-') or 'film'}.json"
    spec_path.write_text(json.dumps(compose.compose(b), indent=2, ensure_ascii=False), "utf-8")
    log.append(f"spec: {spec_path}")
    ok, lines = validate(spec_path)
    log += lines
    if not ok:
        return AutoResult(False, brief_path, spec_path, log)
    if storyboard is not None and llm is not None and vision is not None and b.format == "short":
        # shortcut: a long film's board (100+ frames) is not judged yet; judge it per chapter when long films ship
        ok, spec_path = meaning_loop(brief_path, spec_path, llm, vision, storyboard, validate, log)
        if not ok:
            return AutoResult(False, brief_path, spec_path, log)
    elif storyboard is not None:
        log.append("meaning: not judged (needs a model that can see pictures: --llm-cmd with an adapter that reads "
                   f"{FILES_ENV}; short films only)")
    if lang != "en":  # the English master passed every wording gate: the film is made in its main language
        if llm is None:
            return AutoResult(False, brief_path, spec_path, log + [f"=> FAIL language {lang} needs a language model"])
        try:
            spec_path = localize(spec_path, lang, llm, log)
        except AutoError as exc:
            return AutoResult(False, brief_path, spec_path, log + [f"=> FAIL {exc}"])
        log.append(f"spec: {spec_path}")
        for _ in range(3):  # the real voice decides; a line too long for its shot is cut in two by code
            if voice is None:
                break
            ok, lines = voice(spec_path)
            if ok or not split_slow_shots(spec_path, lines):
                break
            log.append(f"translate {lang}: code split the line(s) the voice reads too slowly for one shot")
    for name, gate in (("voice", voice), ("storyboard", storyboard), ("make", make)):
        if gate is None:
            continue
        ok, lines = gate(spec_path)
        log += lines
        if not ok:
            log.append(f"=> FAIL at {name}")
            return AutoResult(False, brief_path, spec_path, log)
    log.append("=> PASS")
    return AutoResult(True, brief_path, spec_path, log)
