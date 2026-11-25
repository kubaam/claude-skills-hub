"""Script and shot-list lint for narrated stickman Shorts.

Rules come from references/look-research.md ("Story/script rules"). Every check is a pure function of its input,
so the same script always gives the same report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Literal

Level = Literal["error", "warn"]

STYLES: tuple[str, ...] = ("story", "explainer")
WORDS_PER_S_MIN = 3.5
WORDS_PER_S_MAX = 3.7
WORD_TOLERANCE = 0.10

# Copied from scripts/animator-ultimate.py (AI_SLOP_PHRASES, CHANNELS[*].forbidden_terms); keep both in sync.
AI_SLOP_PHRASES: tuple[str, ...] = (
    "in today's video",
    "welcome back to the channel",
    "without further ado",
    "let's delve",
    "delve into",
    "buckle up",
    "smash that like",
    "don't forget to subscribe",
    "in this video we will",
    "have you ever wondered",
    "v dnesnim videu",
    "vitejte zpet",
    "nezapomente dat odber",
)
CHANNEL_FORBIDDEN_TERMS: dict[str, tuple[str, ...]] = {
    "main": ("leak", "spoiler", "story ending", "strip club", "adult club", "unverified"),
    "redline": ("street racing", "illegal mod", "crash gore", "takeover", "delete kit"),
    "infamous": ("nsfw", "hentai", "ecchi", "lewd", "sexual", "chapter leak", "raw scans"),
    "social_cz": ("manipulac", "gaslight", "pickup", "diagnoz", "zdravotni rad", "temna psycholog"),
    "nightferry": ("conspiracy", "hoax", "graphic remains", "partisan", "fake footage"),
    "learning_cz": ("hotove odpovedi", "tahak", "podvadeni", "cheat", "clickbait", "ambis"),
}

BANNED_WORDS: tuple[str, ...] = (
    "delve", "robust", "leverage", "streamline", "seamless", "cutting-edge", "innovative", "empower", "holistic",
    "synergy", "game-changer", "paradigm shift",
)
HOOK_BANNED_OPENERS: tuple[str, ...] = ("how", "what", "why", "did you", "imagine", "ever")
# "one" is left out: as a pronoun ("one of them") it is not a specific number.
NUMBER_WORDS: frozenset[str] = frozenset((
    "two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion "
    "dozen"
).split())

CTA_RE = re.compile(
    r"\b(subscribe|hit (?:the )?like|leave a like|like (?:this|the) video|comment (?:below|down)|"
    r"in the comments|follow (?:me|us|for|the channel)|turn on notifications|link in (?:bio|description))\b",
    re.IGNORECASE,
)
INTRO_RE = re.compile(
    r"\b(welcome (?:back )?to|this channel|my name is|in today'?s (?:video|episode)|today we(?:'re| are| will)?)\b",
    re.IGNORECASE,
)
MORAL_RE = re.compile(
    r"\b(moral of the story|the moral|the lesson (?:here )?is|lesson learned|the takeaway|always remember|"
    r"never give up|believe in yourself)\b",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"(?<![\d$,.])(1\d{3}|20\d{2})(?![\d%]|[.,]\d)")
REVEAL_RE = re.compile(r"\byou see,", re.IGNORECASE)
WORD_RE = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’.,-][A-Za-z0-9À-ɏ]+)*")
SENTENCE_SPLIT_RE = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"”’]))\s+")
QUOTED_RE = re.compile(r"[\"“][^\"”]*[\"”]")

CAMERAS: tuple[str, ...] = ("mcu", "wide", "two_shot", "insert", "reaction", "env_move", "birdseye", "low", "ots",
                            "pov")
# Shot size class; three shots of one class in a row read as one long shot.
CAMERA_SIZE: dict[str, str] = {
    "mcu": "close", "insert": "close", "reaction": "close", "pov": "close",
    "two_shot": "medium", "ots": "medium", "low": "medium",
    "wide": "wide", "env_move": "wide", "birdseye": "wide",
}
LIGHTS: tuple[str, ...] = ("day", "golden", "night", "flash")
FLASH_MAX_S = 0.2  # 6-frame white flash at 30 fps


@dataclass(frozen=True)
class Finding:
    level: Level
    rule_id: str
    message: str
    sentence_index: int | None = None


@dataclass
class LintReport:
    findings: list[Finding] = field(default_factory=list)

    def add(self, level: Level, rule_id: str, message: str, index: int | None = None) -> None:
        self.findings.append(Finding(level, rule_id, message, index))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "warn"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def rule_ids(self) -> set[str]:
        return {f.rule_id for f in self.findings}


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT_RE.split(text.strip()) if s.strip()]


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def count_numbers(text: str) -> int:
    return sum(1 for w in WORD_RE.findall(text) if any(c.isdigit() for c in w) or w.lower() in NUMBER_WORDS)


def _phrase_re(phrase: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w-])" + re.escape(phrase).replace(r"\ ", r"\s+") + r"(?![\w-])", re.IGNORECASE)


_BANNED_RES: tuple[tuple[str, re.Pattern[str]], ...] = tuple((w, _phrase_re(w)) for w in BANNED_WORDS)


def lint_script(text: str, duration_s: float, style: str = "story", channel: str | None = None,
                wps_band: tuple[float, float] | None = None) -> LintReport:
    """Check a narration script against the story rules for a video of `duration_s` seconds."""
    if duration_s <= 0:
        raise ValueError(f"duration_s must be > 0, got {duration_s!r}")
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; valid: {', '.join(STYLES)}")
    if channel is not None and channel not in CHANNEL_FORBIDDEN_TERMS:
        raise ValueError(f"unknown channel {channel!r}; valid: {', '.join(CHANNEL_FORBIDDEN_TERMS)}")
    rep = LintReport()
    sentences = split_sentences(text)
    if not sentences:
        rep.add("error", "empty", "script has no sentences")
        return rep

    words = count_words(text)
    if wps_band is None:  # estimated timing: the script must fit the 3.5-3.7 words/s target
        lo = WORDS_PER_S_MIN * duration_s * (1 - WORD_TOLERANCE)
        hi = WORDS_PER_S_MAX * duration_s * (1 + WORD_TOLERANCE)
        band = f"~{WORDS_PER_S_MIN}-{WORDS_PER_S_MAX} words/s +-{WORD_TOLERANCE:.0%}"
    else:  # duration measured from the voice track: only an implausible read is an error
        lo, hi = wps_band[0] * duration_s, wps_band[1] * duration_s
        band = f"{wps_band[0]}-{wps_band[1]} words/s for a real voice read"
    if not lo <= words <= hi:
        rep.add("error", "word_count", f"{words} words for {duration_s:g} s; need {lo:.0f}-{hi:.0f} ({band})")

    hook = sentences[0]
    hook_words = count_words(hook)
    if not 5 <= hook_words <= 18:
        rep.add("error", "hook_length", f"hook has {hook_words} words; need 5-18", 0)
    if hook.rstrip("\"”’ ").endswith("?"):
        rep.add("error", "hook_question", "hook is a question; make it a statement", 0)
    opener = hook.lstrip("\"“'‘ ").lower()
    for bad in HOOK_BANNED_OPENERS:
        if re.match(re.escape(bad) + r"\b", opener):
            rep.add("error", "hook_opener", f"hook starts with {bad.title()!r}; start with the person and the action", 0)
            break
    if count_numbers(hook) == 0:
        rep.add("error", "hook_number", "hook needs one specific number (digits or a number word)", 0)

    has_punch = False
    for i, s in enumerate(sentences):
        n = count_words(s)
        if 3 <= n <= 6:
            has_punch = True
        elif i > 0 and not 8 <= n <= 17:
            rep.add("warn", "sentence_length", f"sentence has {n} words; aim for 8-17 (or a 3-6 word punch)", i)
        if i > 0 and "?" in QUOTED_RE.sub("", s):
            rep.add("error", "viewer_question", "question to the viewer; state it instead", i)
        for m in YEAR_RE.finditer(s):
            rep.add("error", "year", f"{m.group(1)!r} looks like a year; say \"back then\" instead", i)
        if m2 := CTA_RE.search(s):
            rep.add("error", "cta", f"call to action {m2.group(0)!r}; cut it", i)
        if m3 := INTRO_RE.search(s):
            rep.add("error", "channel_intro", f"channel intro {m3.group(0)!r}; start on the hook", i)
        if m4 := MORAL_RE.search(s):
            rep.add("error", "moral", f"moral phrase {m4.group(0)!r}; end on the payoff image", i)
        for word, pat in _BANNED_RES:
            if pat.search(s):
                rep.add("error", "banned_word", f"banned word {word!r}", i)
        folded = s.lower().replace("’", "'")
        for phrase in AI_SLOP_PHRASES:
            if phrase in folded:
                rep.add("error", "ai_slop", f"AI-slop phrase {phrase!r}", i)
        if channel is not None:
            for term in CHANNEL_FORBIDDEN_TERMS[channel]:
                if term in folded:
                    rep.add("error", "forbidden_term", f"forbidden term for {channel!r}: {term!r}", i)

    if not has_punch:
        rep.add("warn", "punch_line", "no 3-6 word punch line")
    last_words = count_words(sentences[-1])
    if last_words > 25:
        rep.add("error", "last_sentence", f"last sentence has {last_words} words; max 25", len(sentences) - 1)
    numbers = count_numbers(text)
    if numbers < 2:
        rep.add("error", "numbers", f"{numbers} specific number(s); need >= 2")
    if style == "story" and not REVEAL_RE.search(text):
        rep.add("error", "reveal", "no \"You see,\" reveal line")
    return rep


def _shot_field(shot: object, i: int) -> tuple[float, str, str, str, str]:
    if not isinstance(shot, dict):
        raise TypeError(f"shot {i}: expected a dict, got {type(shot).__name__}")
    try:
        duration = float(shot["duration"])
        camera = str(shot["camera"])
    except KeyError as e:
        raise ValueError(f"shot {i}: missing key {e.args[0]!r}") from e
    except (TypeError, ValueError) as e:
        raise ValueError(f"shot {i}: duration must be a number, got {shot.get('duration')!r}") from e
    return duration, camera, str(shot.get("light", "day")), str(shot.get("move", "static")), str(shot.get("text", ""))


def lint_shots(shots: list[dict[str, object]]) -> LintReport:
    """Check a shot list: keys duration (s), camera, light, move, text."""
    rep = LintReport()
    if not shots:
        rep.add("error", "empty", "shot list is empty")
        return rep
    parsed = [_shot_field(s, i) for i, s in enumerate(shots)]
    for i, (dur, cam, light, move, text) in enumerate(parsed):
        if dur <= 0:
            rep.add("error", "shot_duration", f"shot duration {dur:g} s must be > 0", i)
        elif dur > 6:
            rep.add("error", "shot_duration", f"shot lasts {dur:g} s; max 6 s", i)
        elif dur > 4:
            rep.add("warn", "shot_duration", f"shot lasts {dur:g} s; aim for 3-4 s", i)
        if cam not in CAMERAS:
            rep.add("error", "camera", f"unknown camera {cam!r}; valid: {', '.join(CAMERAS)}", i)
        if i > 0 and cam == parsed[i - 1][1]:
            rep.add("error", "camera_repeat", f"camera {cam!r} twice in a row", i)
        if i >= 2 and cam in CAMERA_SIZE and all(
                CAMERA_SIZE.get(p[1]) == CAMERA_SIZE[cam] for p in parsed[i - 2:i]):
            rep.add("warn", "shot_size_repeat", f"three {CAMERA_SIZE[cam]} shots in a row", i)
        if move == "static":
            rep.add("warn", "hold_creep", "static camera; add a push-in creep (the camera never stops)", i)
        if light not in LIGHTS:
            rep.add("error", "light", f"unknown light preset {light!r}; valid: {', '.join(LIGHTS)}", i)
        elif light == "flash" and dur > FLASH_MAX_S:
            rep.add("warn", "light", f"flash lasts {dur:g} s; a time-jump flash is ~6 frames", i)
        elif REVEAL_RE.search(text) and light not in ("night", "golden"):
            rep.add("warn", "light", f"reveal shot lit {light!r}; explanation beats use night (or golden)", i)
    distinct = {p[1] for p in parsed}
    if len(parsed) >= 8 and len(distinct) < 4:
        rep.add("error", "camera_variety", f"{len(distinct)} camera types over {len(parsed)} shots; need >= 4")
    return rep


def format_report(report: LintReport) -> str:
    lines = []
    for f in report.findings:
        where = f" #{f.sentence_index}" if f.sentence_index is not None else ""
        lines.append(f"{f.level.upper():5} {f.rule_id}{where}: {f.message}")
    lines.append(f"{len(report.errors)} error(s), {len(report.warnings)} warning(s): {'PASS' if report.ok else 'FAIL'}")
    return "\n".join(lines)
