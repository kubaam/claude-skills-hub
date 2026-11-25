"""YouTube Shorts upload package: titles, description, hashtags, tags and cover images from a spec + its MP4.

Deterministic and offline: titles come from the viral-playbook templates filled with words of the spec
(hook object, payoff noun phrase, doubter, numbers), never from an LLM. The cover is the most expressive
frame of the rendered video (sharp, high-contrast, a cartoon head big and near a thirds point) with a bold
2-4 word overlay in the caption font, exported as a 1080x1920 cover and a 1280x720 variant.

    from stickstudio.package import make_package
    make_package("examples/demo-short.json", "out/pkg", video="out/demo.mp4")
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
import json
from pathlib import Path
import re
import subprocess
import unicodedata

import numpy as np
from PIL import Image, ImageEnhance
from scipy.ndimage import binary_dilation, binary_erosion, binary_fill_holes, label

from .captions import BUNDLED_FONTS, Caption, CaptionStyle, render_caption_layer, resolve_font
from .retention import CONCRETE_NOUNS, ROLE_WORDS
from .lint import reveal_index
from .spec import Film, load, read

TITLE_WORDS = (3, 7)
TITLE_MAX_CHARS = 50
N_TITLES = 5
BANNED_TITLE = re.compile(r"actually|science behind|explained|#", re.IGNORECASE)  # viral-playbook flops
STYLES = ("story", "zack")  # zack: one trailing emoji per title (Zack D. Films variant)
ZACK_EMOJI = ("\U0001F633", "\U0001F92F", "\U0001F631")
SMALL_WORDS = frozenset("a an the of in on at to for and but or by as vs".split())
STOP_WORDS = SMALL_WORDS | frozenset(
    "it its is are was were be he she they them his her their this that these those who what why how one every "
    "all so then just very not no now today here there with from into out up down over after before than".split())
SCENERY = frozenset("ground room road hills mountains clouds building fence sky water lamp_post".split())
BODY_PARTS = frozenset("teeth tooth hair beard mustache finger hand foot leg arm eye nose".split())  # not title objects
MOCK_WORDS = frozenset("laugh laughs laughed laughing mock mocks mocked joke jokes smirk smirks".split())
SMALL_MARKERS = frozenset("tiny small little single".split())
UNIT_WORDS = frozenset("days weeks months years hours minutes seconds miles feet meters metres kilometers km "
                       "pounds kilos kg tons degrees".split())
IRREGULAR_PAST: dict[str, str] = dict(pair.split(":") for pair in (
    "be:was bend:bent bite:bit blow:blew break:broke bring:brought build:built buy:bought catch:caught "
    "choose:chose cut:cut dig:dug draw:drew drive:drove eat:ate fall:fell feed:fed find:found fly:flew "
    "freeze:froze get:got give:gave go:went grow:grew hang:hung hide:hid hit:hit hold:held keep:kept know:knew "
    "lay:laid lead:led leave:left let:let light:lit lose:lost make:made meet:met pay:paid put:put read:read "
    "ride:rode ring:rang rise:rose run:ran say:said see:saw sell:sold send:sent set:set shake:shook shoot:shot "
    "shut:shut sing:sang sink:sank sit:sat sleep:slept slide:slid spend:spent spin:spun split:split "
    "spread:spread stand:stood steal:stole stick:stuck sting:stung strike:struck sweep:swept swim:swam "
    "swing:swung take:took teach:taught tear:tore tell:told think:thought throw:threw wear:wore win:won "
    "write:wrote").split())
SAMPLE_FPS = 4.0
SAMPLE_W, SAMPLE_H = 216, 384
CAPTION_BAND = (0.62, 0.80)  # where captions.py burns words (centre 0.706)
BAND_W, BAND_H = 540, 172
CAPTION_PIXEL_FRAC = 0.004
CAPTION_PENALTY = 0.3
COVER = (1080, 1920)
THUMB = (1280, 720)
TOOL_TIMEOUT_S = 300.0


class PackageError(RuntimeError):
    """The package cannot be built; the message says what and why."""


# ---------------------------------------------------------------- text
def _words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'-]*|\d[\d,.]*\d|\d", text)


def _sentences(film: Film) -> list[str]:
    out: list[str] = []
    for shot in film.shots:
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+", shot.text.strip()) if s.strip()]
    return out


def _singular(word: str, vocab: Iterable[str]) -> str:
    w = word.lower().strip("'")
    vocab = set(vocab)
    for cand in (w, w[:-1] if w.endswith("s") else "", w[:-2] if w.endswith("es") else "",
                 w[:-3] + "y" if w.endswith("ies") else ""):
        if cand and cand in vocab:
            return cand
    return w


def _past(verb: str) -> str:
    """Past tense of a present-tense verb ("sinks" -> "sank", "pumps" -> "pumped")."""
    v = verb.lower()
    for base in (v, v[:-1] if v.endswith("s") else "", v[:-2] if v.endswith("es") else ""):
        if base in IRREGULAR_PAST:
            return IRREGULAR_PAST[base]
    if v.endswith("ies"):
        return v[:-3] + "ied"
    base = v[:-2] if v.endswith(("shes", "ches", "sses", "xes", "zes")) else v[:-1] if v.endswith("s") else v
    return base + "d" if base.endswith("e") else base + "ed"


def title_case(text: str) -> str:
    words = text.split()
    return " ".join(w if any(c.isdigit() for c in w) else w.lower() if i and w.lower() in SMALL_WORDS
                    else w[:1].upper() + w[1:] for i, w in enumerate(words))


def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def _is_emoji(ch: str) -> bool:
    return unicodedata.category(ch) == "So" or 0x1F000 <= ord(ch) <= 0x1FAFF


def title_problems(title: str, hook: str, nouns: Iterable[str] = (), emoji_ok: bool = False) -> list[str]:
    """Why `title` breaks the packaging rules (empty list = valid).

    3-7 words, <= 50 characters, no banned flop phrase, no emoji (one trailing emoji when emoji_ok), and no
    content word shared with the hook's first 5 words except the object nouns (title names the mystery, hook the act).
    """
    problems: list[str] = []
    body = title.rstrip()
    if emoji_ok and body and _is_emoji(body[-1]):
        body = body[:-1].rstrip()
    if any(_is_emoji(ch) for ch in body):
        problems.append("emoji in title")
    n = len(body.split())
    if not TITLE_WORDS[0] <= n <= TITLE_WORDS[1]:
        problems.append(f"{n} words (need {TITLE_WORDS[0]}-{TITLE_WORDS[1]})")
    if len(body) > TITLE_MAX_CHARS:
        problems.append(f"{len(body)} chars (max {TITLE_MAX_CHARS})")
    if BANNED_TITLE.search(body):
        problems.append(f"banned phrase {BANNED_TITLE.search(body).group(0)!r}")  # type: ignore[union-attr]
    keep = {x.lower() for x in nouns}
    stem = lambda w: re.sub(r"(es|s|ed|d)$", "", w.lower())  # noqa: E731
    hook5 = {stem(w) for w in _words(hook)[:5] if w.lower() not in STOP_WORDS and w.lower() not in keep}
    shared = sorted({w for w in _words(body) if w.lower() not in STOP_WORDS and w.lower() not in keep
                     and stem(w) in hook5})
    if shared:
        problems.append(f"repeats the hook: {', '.join(shared)}")
    return problems


@dataclass(frozen=True)
class Slots:
    """Words pulled from the spec that the title templates fill in."""

    hook: str
    objects: tuple[str, ...]  # concrete nouns in narration order, hook objects first
    hook_objects: tuple[str, ...]
    place: str | None  # hook object after in/inside/on/under ("tank")
    every: str | None  # noun phrase after "every" ("plane window")
    small: str | None  # noun after tiny/small/little/single ("crack")
    verb: str | None  # hook verb before "<it> <N> times" ("pumps")
    number: str | None  # first number in the hook
    count_word: str | None  # word after that number ("times")
    pronoun: str
    role: str | None
    mocked: bool
    reveal: str | None
    payoff: str
    keywords: tuple[str, ...]  # non-numeric caption keywords
    number_line: str | None = None  # the first non-hook sentence with a digit (the escalation ladder's peak)


def slots(film: Film, raw: dict[str, object]) -> Slots:
    sentences = _sentences(film)
    if not sentences:
        raise PackageError("spec has no narration")
    hook = sentences[0]
    sets = raw.get("sets")
    set_types = {str(it.get("type", "")) for s in (sets.values() if isinstance(sets, dict) else ())
                 if isinstance(s, dict) for it in s.get("items", []) if isinstance(it, dict)} - SCENERY
    vocab = (set(CONCRETE_NOUNS) - BODY_PARTS) | set_types
    narration = " ".join(sentences)

    subjects = set(ROLE_WORDS) | {"he", "she", "they", "it", "who", "that", "which"}

    def nouns_in(text: str) -> list[str]:
        out: list[str] = []
        prev = ""
        for w in _words(text):
            s = _singular(w, vocab)
            if s in vocab and s not in out and prev not in subjects:  # "engineer sinks": a verb, not a sink
                out.append(s)
            prev = w.lower()
        return out

    hook_objects = nouns_in(hook)
    objects = hook_objects + [n for n in nouns_in(narration) if n not in hook_objects]
    if not objects:  # last resort: the spec title's last word
        objects = [_singular(_words(film.title)[-1], vocab)] if _words(film.title) else []
    if not objects:
        raise PackageError("no object noun found in the narration or the title")
    m = re.search(r"\b(?:in|inside|on|under|into)\s+(?:an?|the)\s+(\w+)(?:\s+(\w+))?", hook, re.IGNORECASE)
    place = next((_singular(g, vocab) for g in (m.groups() if m else ()) if g and _singular(g, vocab) in vocab), None)
    every = None
    for s in sentences[::-1]:
        m = re.search(r"\bevery\s+((?:[A-Za-z]+\s*){1,3})", s, re.IGNORECASE)
        if m:
            phrase = []
            for w in m.group(1).split():
                if _singular(w, vocab) not in vocab:
                    break
                phrase.append(_singular(w, vocab))
            if phrase:
                every = " ".join(phrase[:2])
                break
    small = None
    words_all = _words(narration)
    for a, b in pairwise(words_all):
        if a.lower() in SMALL_MARKERS and b.isalpha() and b.lower() not in STOP_WORDS:
            small = b.lower()
            break
    m = re.search(r"(\w+)\s+(?:it|them|him|her|this|that)\s+([\d][\d,.]*)\s+times", hook, re.IGNORECASE)
    verb = m.group(1) if m else None
    m = re.search(r"(\d[\d,.]*\d|\d)\s+([A-Za-z]+)", hook)
    number, count_word = (m.group(1), m.group(2).lower()) if m else (None, None)
    if number is None:
        m = re.search(r"\d[\d,.]*\d|\d", hook)
        number = m.group(0) if m else None
    role = next((w.lower() for w in _words(hook) if w.lower() in ROLE_WORDS), None)
    ri = reveal_index(sentences)  # the reveal, not the "You see," bridge in sentence 2
    reveal = sentences[ri] if ri is not None else None
    keywords = tuple(k for k in film.captions.keywords if not any(c.isdigit() for c in k))
    return Slots(hook=hook, objects=tuple(objects), hook_objects=tuple(hook_objects), place=place, every=every,
                 small=small, verb=verb, number=number, count_word=count_word,
                 pronoun="She" if re.search(r"\b(she|her)\b", narration, re.IGNORECASE) else "He",
                 role=role, mocked=any(w.lower() in MOCK_WORDS for w in words_all), reveal=reveal,
                 payoff=sentences[-1], keywords=keywords,
                 number_line=next((x for x in sentences[1:] if any(c.isdigit() for c in x) and x != reveal), None))


def _template_titles(film: Film, s: Slots) -> list[list[str]]:
    """Candidate titles grouped by template, groups in preference order (titles() filters by the rules)."""
    obj = s.hook_objects[0] if s.hook_objects else s.objects[0]
    x = s.place or obj
    every = [s.every, s.every.split()[-1]] if s.every else []
    groups: list[list[str]] = [[film.title]]
    groups.append([f"The {x} That Changed Every {y}" for y in every])  # The <Object> That <Verb>ed <Big Group>
    if s.small:  # How One <Small> Stopped <Big>
        groups.append([f"How One {pre}{s.small} Changed Every {y}" for y in every for pre in ("Tiny ", "")])
    if s.verb and s.number and s.count_word == "times":
        groups.append([f"{s.pronoun} {_past(s.verb)} {_article(o)} {o} {s.number} Times" for o in (obj, x)])
    groups.append([f"Why Every {y} Looks Like This" for y in every])  # Why <Group> <Did Odd Thing>
    if s.number and s.count_word in UNIT_WORDS:  # a time/size ladder number names the stake
        groups.append([f"{s.number} {s.count_word} in {_article(o)} {o}" for o in (x, obj)])
    if s.mocked:
        groups.append([f"Everyone Laughed at the {o}" for o in (x, obj)])
    for o in dict.fromkeys((x, obj, *s.objects[:3])):
        groups.append([f"The {o} Nobody Noticed", f"The Strange Secret of the {o}", f"Nobody Expected the {o}",
                       f"What Happened to the {o}"])
    return [[title_case(c) for c in g] for g in groups]


def titles(film: Film, s: Slots, style: str = "story", n: int = N_TITLES) -> list[str]:
    """`n` distinct rule-passing titles, one per template before any template's second variant."""
    if style not in STYLES:
        raise PackageError(f"unknown package style {style!r}; use one of {STYLES}")
    nouns = set(s.objects) | {w for o in s.objects for w in o.split()}
    valid = [[t for t in g if not title_problems(t, s.hook, nouns)] for g in _template_titles(film, s)]
    out: list[str] = []
    for t in [g[0] for g in valid if g] + [t for g in valid for t in g[1:]]:
        if t.lower() not in {o.lower() for o in out} and len(out) < n:
            out.append(t)
    if len(out) < n:
        raise PackageError(f"only {len(out)} of {n} titles pass the rules: {out}")
    if style == "zack":
        out = [f"{t} {ZACK_EMOJI[i % len(ZACK_EMOJI)]}" for i, t in enumerate(out)]
    return out


def _tag_word(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def hashtags(s: Slots) -> list[str]:
    out = ["#shorts"]
    for cand in (s.hook_objects[0] if s.hook_objects else s.objects[0], s.every, s.role, *s.objects):
        tag = "#" + _tag_word(cand) if cand else ""
        if len(tag) > 2 and tag not in out:
            out.append(tag)
        if len(out) == 3:
            break
    return out


def description(s: Slots, tags: Sequence[str], fact_source: str | None) -> str:
    """2-3 sentences: synopsis with its number, the true mechanism, the payoff; then source and 3 hashtags."""
    parts = [s.hook]
    if not any(c.isdigit() for c in s.hook) and s.number_line:  # the hook family carries no number: add the ladder's
        parts.append(s.number_line)
    if s.reveal:
        fact = re.sub(r"^(you see|well|so here's why)[,:]?\s*", "", s.reveal, flags=re.IGNORECASE)
        parts.append(fact[:1].upper() + fact[1:])
    if s.payoff not in parts and len(_words(s.payoff)) <= 25:
        parts.append(s.payoff)
    text = " ".join(p if p[-1] in ".!?" else p + "." for p in parts[:3])
    if fact_source:
        text += f"\n\nSource: {fact_source}"
    return f"{text}\n\n{' '.join(tags)}"


def tags_list(film: Film, s: Slots) -> list[str]:
    cands = [film.title.lower(), s.every, *s.objects[:6], s.role, *s.keywords, "animated story", "cartoon short",
             "stick figure animation", "shorts"]
    out: list[str] = []
    for c in cands:
        if c and c.lower() not in out and sum(len(t) + 1 for t in out) + len(c) <= 450:  # YouTube cap: 500 chars
            out.append(c.lower())
    return out


def cover_text(s: Slots) -> str:
    """Bold 2-4 word overlay: the keyword contrast, else the hook number, else the object as a question."""
    if len(s.keywords) >= 2:
        return f"{s.keywords[0]} vs {s.keywords[1]}".upper()
    if s.number and s.count_word:
        return f"{s.number} {s.count_word}?!".upper()
    return f"the {s.place or s.objects[0]}?".upper()


# ---------------------------------------------------------------- video frames
def _run(cmd: Sequence[str], what: str) -> bytes:
    try:
        r = subprocess.run(list(cmd), capture_output=True, timeout=TOOL_TIMEOUT_S, check=False)
    except FileNotFoundError as exc:
        raise PackageError(f"{cmd[0]} not found on PATH ({what})") from exc
    except subprocess.TimeoutExpired as exc:
        raise PackageError(f"{what} exceeded {TOOL_TIMEOUT_S:.0f} s") from exc
    if r.returncode != 0:
        tail = r.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise PackageError(f"{what} failed ({r.returncode}): {' | '.join(tail)}")
    return r.stdout


def probe(video: Path) -> tuple[int, int, float]:
    out = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                "-of", "json", str(video)], f"ffprobe {video}")
    info = json.loads(out)
    st = info["streams"][0]
    return int(st["width"]), int(st["height"]), float(info["format"]["duration"])


def sample_frames(video: Path, fps: float = SAMPLE_FPS) -> tuple[list[float], np.ndarray]:
    """Small RGB frames (n, SAMPLE_H, SAMPLE_W, 3) at `fps` plus their times in seconds."""
    raw = _run(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
                f"fps={fps},scale={SAMPLE_W}:{SAMPLE_H}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
               f"sampling frames of {video}")
    n = len(raw) // (SAMPLE_W * SAMPLE_H * 3)
    if n == 0:
        raise PackageError(f"{video}: no frames decoded")
    frames = np.frombuffer(raw[: n * SAMPLE_W * SAMPLE_H * 3], np.uint8).reshape(n, SAMPLE_H, SAMPLE_W, 3)
    return [(i + 0.5) / fps for i in range(n)], frames


def full_frame(video: Path, t: float) -> Image.Image:
    w, h, _ = probe(video)
    raw = _run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-f", "rawvideo",
                "-pix_fmt", "rgb24", "-"], f"frame at {t:.2f} s of {video}")
    if len(raw) < w * h * 3:
        raise PackageError(f"{video}: no frame at {t:.2f} s")
    return Image.frombytes("RGB", (w, h), raw[: w * h * 3])


@dataclass(frozen=True)
class Head:
    cx: float  # centre, fraction of width / height
    cy: float
    area: float  # fraction of frame area


def find_heads(rgb: np.ndarray) -> list[Head]:
    """Cartoon heads: near-white, low-saturation, round blobs with dark features (eyes) inside."""
    f = rgb.astype(np.float32) / 255
    luma = f @ np.array([0.299, 0.587, 0.114], np.float32)
    sat = f.max(axis=2) - f.min(axis=2)
    lab, n = label((luma > 0.8) & (sat < 0.12))
    h, w = luma.shape
    heads: list[Head] = []
    for i in range(1, n + 1):
        blob = lab == i
        area = blob.sum() / blob.size
        if not 0.0025 <= area <= 0.12:  # smaller blobs are caption letters (o, e) or far props
            continue
        ys, xs = np.nonzero(blob)
        bh, bw = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
        box = blob[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        filled = binary_fill_holes(box)
        holes = filled & ~box
        _, n_holes = label(holes)
        # an ellipse fills ~0.79 of its box; eyes/glasses = 1-6 holes (a fuselage or sign has many windows/letters)
        if (not 0.7 <= bw / bh <= 1.45 or not 0.65 <= filled.sum() / (bw * bh) <= 0.9
                or not 1 <= n_holes <= 6 or holes.sum() < 0.01 * filled.sum()):
            continue
        heads.append(Head(float(xs.mean() / w), float(ys.mean() / h), float(filled.sum() / blob.size)))
    return heads


def caption_flags(video: Path, fps: float = SAMPLE_FPS) -> np.ndarray:
    """True per sampled frame (same times as sample_frames) when a burned caption shows in its band.

    Caption = bright fill touching a thick pure-black outline; thin world ink (~3 px at 1080) and the plum
    character ink (luma ~0.09) do not count. Decoded at half width so a 15 px outline survives one erosion.
    """
    y0, y1 = CAPTION_BAND
    raw = _run(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
                f"fps={fps},crop=iw:ih*{y1 - y0:.3f}:0:ih*{y0:.3f},scale={BAND_W}:{BAND_H}:flags=area",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], f"sampling the caption band of {video}")
    n = len(raw) // (BAND_W * BAND_H * 3)
    f = np.frombuffer(raw[: n * BAND_W * BAND_H * 3], np.uint8).reshape(n, BAND_H, BAND_W, 3).astype(np.float32) / 255
    luma = f @ np.array([0.299, 0.587, 0.114], np.float32)
    sat = f.max(axis=3) - f.min(axis=3)
    bright = ((luma > 0.85) & (sat < 0.15)) | ((f[..., 0] > 0.9) & (f[..., 2] < 0.45))  # white or yellow fill
    flags = np.zeros(n, bool)
    for i in range(n):
        black = binary_erosion(luma[i] < 0.06, np.ones((3, 3), bool))
        flags[i] = (bright[i] & binary_dilation(black, iterations=3)).mean() > CAPTION_PIXEL_FRAC
    return flags


def _rank(v: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(v)) / max(1, len(v) - 1)


def score_frames(frames: np.ndarray,
                 captioned: np.ndarray | None = None) -> tuple[np.ndarray, list[dict[str, object]]]:
    """Per-frame cover score (~0-1) and its parts: sharpness, contrast, head size, thirds placement, layout.

    A frame with a burned caption loses CAPTION_PENALTY and must use the bottom layout (its dark band hides the
    caption), so a face low in that frame is penalised too; a clean frame puts the text where the face is not.
    """
    f = frames.astype(np.float32) / 255
    luma = f @ np.array([0.299, 0.587, 0.114], np.float32)
    lap = (4 * luma[:, 1:-1, 1:-1] - luma[:, :-2, 1:-1] - luma[:, 2:, 1:-1] - luma[:, 1:-1, :-2] - luma[:, 1:-1, 2:])
    sharp = lap.reshape(len(f), -1).var(axis=1)
    rg = f[..., 0] - f[..., 1]
    yb = (f[..., 0] + f[..., 1]) / 2 - f[..., 2]
    colourful = (np.hypot(rg.reshape(len(f), -1).std(axis=1), yb.reshape(len(f), -1).std(axis=1))
                 + 0.3 * np.hypot(rg.reshape(len(f), -1).mean(axis=1), yb.reshape(len(f), -1).mean(axis=1)))
    contrast = (_rank(luma.reshape(len(f), -1).std(axis=1)) + _rank(colourful)) / 2
    mean_luma = luma.reshape(len(f), -1).mean(axis=1)
    thirds = [(x, y) for x in (1 / 3, 2 / 3) for y in (1 / 3, 2 / 3)]
    scores, parts = [], []
    for i in range(len(f)):
        heads = find_heads(frames[i])
        best = max(heads, key=lambda hd: hd.area, default=None)
        head = 0.0 if best is None else 0.4 + 0.6 * min(1.0, best.area / 0.025)
        place = 0.0 if best is None else max(0.0, 1 - min(np.hypot(best.cx - x, best.cy - y) for x, y in thirds) / 0.35)
        cap = bool(captioned[i]) if captioned is not None else False
        layout = "bottom" if cap or best is None or best.cy < 0.55 else "top"
        low = 0.25 if cap and best is not None and best.cy > 0.58 else 0.0  # the band would cover the face
        flat = 0.5 if not 0.12 < mean_luma[i] < 0.88 else 0.0  # flash / fade frames
        score = (0.25 * _rank(sharp)[i] + 0.2 * contrast[i] + 0.35 * head + 0.2 * place - low - flat
                 - CAPTION_PENALTY * cap)
        scores.append(score)
        parts.append({"sharpness": round(float(_rank(sharp)[i]), 3), "contrast": round(float(contrast[i]), 3),
                      "head": round(head, 3), "thirds": round(float(place), 3), "heads": len(heads), "caption": cap,
                      "layout": layout})
    return np.array(scores), parts


# ---------------------------------------------------------------- images
def _fill(img: Image.Image, size: tuple[int, int], focus_y: float = 0.5) -> Image.Image:
    """Scale to cover `size` and crop, keeping `focus_y` (fraction of height) as close to centre as possible."""
    w, h = size
    k = max(w / img.width, h / img.height)
    big = img.resize((round(img.width * k), round(img.height * k)), Image.Resampling.LANCZOS)
    x = (big.width - w) // 2
    y = int(min(max(0, focus_y * big.height - h / 2), big.height - h))
    return big.crop((x, y, x + w, y + h))


def _grade(img: Image.Image) -> Image.Image:
    return ImageEnhance.Color(ImageEnhance.Contrast(img).enhance(1.08)).enhance(1.12)


def _band(size: tuple[int, int], y0: float, y1: float, alpha: float, vertical: bool = True) -> Image.Image:
    """Black overlay fading in from y0 to y1 (fractions of height, or of width when not vertical), solid beyond
    y1 (y0 > y1: fades in towards the top / left)."""
    w, h = size
    n = h if vertical else w
    ramp = (np.clip((np.arange(n) / n - y0) / ((y1 - y0) or 1e-6), 0, 1) ** 1.5 * alpha * 255).astype(np.uint8)
    a = Image.fromarray(np.broadcast_to(ramp[:, None] if vertical else ramp[None, :], (h, w)).copy(), "L")
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.putalpha(a)
    return out


def _text_lines(text: str) -> list[str]:
    words = text.split()
    if len(words) <= 2:
        return [" ".join(words)]
    cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return [" ".join(words[:cut]), " ".join(words[cut:])]


def _overlay(img: Image.Image, text: str, style: CaptionStyle, centre_y: float, size_frac: float,
             x0: int = 0, width: int | None = None) -> Image.Image:
    """Text in 1-2 centred lines (last line highlighted) inside the column x0..x0+width."""
    width = width or img.width
    lines = _text_lines(text)
    line_h = size_frac * 1.08
    out = img.convert("RGBA")
    for i, line in enumerate(lines):
        y = centre_y + (i - (len(lines) - 1) / 2) * line_h
        st = replace(style, size_frac=size_frac, y_frac=y, uppercase=True, stroke_frac=0.12,
                     shadow_offset_frac=0.06, shadow_blur_frac=0.09, shadow_alpha=0.7)
        out.alpha_composite(render_caption_layer(Caption(line, 0, 1, i == len(lines) - 1), 1.0, width,
                                                 img.height, st), (x0, 0))
    return out.convert("RGB")


def compose_cover(frame: Image.Image, text: str, layout: str, style: CaptionStyle) -> Image.Image:
    """1080x1920 cover; layout "bottom" darkens the caption band under the text, "top" the sky above the face."""
    base = _grade(_fill(frame, COVER)).convert("RGBA")
    if layout == "top":
        band = _band(COVER, 0.42, 0.06, 0.8)  # y0 > y1: fades in towards the top
        return _overlay(Image.alpha_composite(base, band).convert("RGB"), text, style, 0.16, 0.085)
    base = Image.alpha_composite(base, _band(COVER, 0.58, 0.7, 0.88)).convert("RGB")
    return _overlay(base, text, style, 0.77, 0.085)


def compose_thumb(frame: Image.Image, text: str, head: Head | None, style: CaptionStyle) -> Image.Image:
    """1280x720 crop around the face; the text takes the half of the frame the face is not in."""
    base = _grade(_fill(frame, THUMB, head.cy if head else 0.45)).convert("RGBA")
    if head is None:
        base = Image.alpha_composite(base, _band(THUMB, 0.45, 0.72, 0.85)).convert("RGB")
        return _overlay(base, text, style, 0.8, 0.13)
    right = head.cx < 0.5
    band = _band(THUMB, 0.42, 0.62, 0.72, vertical=False) if right else _band(THUMB, 0.58, 0.38, 0.72, vertical=False)
    half = THUMB[0] // 2
    return _overlay(Image.alpha_composite(base, band).convert("RGB"), text, style, 0.5, 0.15,
                    x0=half if right else 0, width=half)


# ---------------------------------------------------------------- entry point
def make_package(spec_path: str | Path, out_dir: str | Path, video: str | Path | None = None,
                 style: str = "story", font: str | None = None, overlay: str | None = None) -> Path:
    """Write OUT_DIR/package.json (+ cover_1080x1920.png, thumb_1280x720.png when a video is given)."""
    spec_path = Path(spec_path)
    raw = read(spec_path)
    film = load(spec_path)
    s = slots(film, raw)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tags = hashtags(s)
    fact = raw.get("fact_source")
    cap_style = CaptionStyle(font=font) if font else CaptionStyle()
    pkg: dict[str, object] = {
        "spec": str(spec_path.resolve()),
        "style": style,
        "titles": titles(film, s, style),
        "description": description(s, tags, fact if isinstance(fact, str) and fact.strip() else None),
        "hashtags": tags,
        "tags": tags_list(film, s),
        "chapters": None,  # Shorts: chapter-free
        "font": {"name": cap_style.font, "file": resolve_font(cap_style)[0].name},
    }
    pkg["title"] = pkg["titles"][0]  # type: ignore[index]
    text = (overlay or cover_text(s)).strip()
    if not 1 <= len(text.split()) <= 4:
        raise PackageError(f"cover overlay must be 1-4 words, got {text!r}")
    if video is not None:
        video = Path(video)
        if not video.is_file():
            raise PackageError(f"video not found: {video}")
        times, frames = sample_frames(video)
        scores, parts = score_frames(frames, caption_flags(video))
        keep = [i for i, t in enumerate(times) if t > 0.3]  # skip the very first frames (fade-in/encoder warm-up)
        best = max(keep or range(len(times)), key=lambda i: (scores[i], -i))
        heads = find_heads(frames[best])
        head = max(heads, key=lambda hd: hd.area) if heads else None
        frame = full_frame(video, times[best])
        cover = compose_cover(frame, text, str(parts[best]["layout"]), cap_style)
        thumb = compose_thumb(frame, text, head, cap_style)
        cover.save(out / "cover_1080x1920.png")
        thumb.save(out / "thumb_1280x720.png")
        pkg["video"] = str(video.resolve())
        pkg["cover"] = {"time_s": round(times[best], 3), "score": round(float(scores[best]), 3),
                        "parts": parts[best], "overlay": text,
                        "files": {"cover_1080x1920": "cover_1080x1920.png", "thumb_1280x720": "thumb_1280x720.png"}}
    else:
        pkg["cover"] = {"overlay": text, "files": None, "note": "no --video: cover images skipped"}
    path = out / "package.json"
    path.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), "utf-8")
    return path


__all__ = ["BUNDLED_FONTS", "PackageError", "Slots", "caption_flags", "find_heads", "make_package", "score_frames", "slots",
           "title_problems", "titles"]
