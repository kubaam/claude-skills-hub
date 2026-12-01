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
# a reveal (or bridge) marker opens its sentence: "You see, ...", "Well, ...", "So how does this keep happening?"
MARKER_RE = re.compile(r"^\W*(?:you see,|well,|so how does this keep happening\b)", re.IGNORECASE)
WORD_RE = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’.,-][A-Za-z0-9À-ɏ]+)*")
SENTENCE_SPLIT_RE = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"”’]))\s+")
QUOTED_RE = re.compile(r"[\"“][^\"”]*[\"”]")
# an escalation step (music stingers land on the last one before a reveal)
ESC_SHOT_WORDS = re.compile(r"\b(?:then|so|now|again|finally|even|faster|suddenly|keeps|doubles|triples|by)\b",
                            re.IGNORECASE)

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
SHOT_MAX_S: dict[str, float] = {"short": 6.0, "long": 7.0}
# format length rules (user rule 2026-11-25): short = vertical Short, hard max 60 s, ideal 25-45 s, default ~35 s;
# long = vertical long-form, hard min 8 minutes, chapters, a re-hook every 60-90 s
# owner 2026-11-26: match the most-watched cartoon Shorts, which run 56-73 s. YouTube classes any vertical or
# square upload of up to 3 minutes as a Short (support.google.com/youtube/answer/15424877, read 2026-11-26); a
# Short over 1 minute is blocked only when it carries a Content ID claim, and this studio's music is generated.
SHORT_MAX_S = 75.0
SHORT_IDEAL_S = (45.0, 70.0)
SHORT_DEFAULT_S = 60.0
LONG_MIN_S = 480.0
REHOOK_MAX_GAP_S = 90.0
REHOOK_MIN_GAP_S = 45.0  # re-hooks closer than this read as a loop, not a story
LONG_MIN_CHAPTERS = 5
LONG_MIN_SETS = 4
LONG_REVEAL_FROM = 0.65  # the final "You see," reveal opens the last act
LONG_WPS_ERROR = (2.6, 3.5)  # a real voice read outside this is implausible
LONG_WPS_TARGET = (2.85, 3.2)  # the word budget ~2.9-3.1 words/s at the fitted voice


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


def _marked(sentence: str) -> bool:
    return MARKER_RE.match(sentence) is not None or REVEAL_RE.search(sentence) is not None


def bridge_index(sentences: list[str]) -> int | None:
    """1 when sentence 2 opens with "You see," (the hook -> world bridge, 6/10 top RicksClips scripts)."""
    return 1 if len(sentences) > 3 and _marked(sentences[1]) else None


def reveal_index(sentences: list[str]) -> int | None:
    """Index of the reveal: the last marker sentence ("You see," / "Well,") after the bridge, preferring one that
    is not the final sentence; None when the script has no reveal (a bridge alone is not one)."""
    marks = [i for i, x in enumerate(sentences) if _marked(x) and i != bridge_index(sentences)]
    if not marks:
        return None
    inner = [i for i in marks if i < len(sentences) - 1]
    return (inner or marks)[-1]


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def _spoken_int(n: int) -> int:
    """Words a voice says for an integer: 57034 -> fifty seven thousand thirty four = 5."""
    if n == 0:
        return 1
    words, scale = 0, 0
    while n:
        n, group = divmod(n, 1000)
        if group:
            hundreds, rest = divmod(group, 100)
            words += 2 * (hundreds > 0) + (0 if rest == 0 else 1 if rest < 20 or rest % 10 == 0 else 2)
            words += 1 if scale else 0  # thousand / million / billion
        scale += 1
    return words


def count_spoken_words(text: str) -> int:
    """Words as the voice reads them: digits expand ("3,057" = 4 words, "1.5" = 3, "$628,000" adds "dollars").

    A real read's rate is measured in spoken words; a number-heavy script read at a normal pace otherwise looks
    implausibly slow (live run: 111 written words in 45.6 s with 57,034, 9,860 and 2,500 in the text)."""
    total = 0
    for w in WORD_RE.findall(text):
        digits = w.replace(",", "")
        m = re.fullmatch(r"\$?(\d+)(?:\.(\d+))?%?", digits)
        if not m:
            total += 1
            continue
        total += _spoken_int(int(m.group(1))) + (1 + len(m.group(2)) if m.group(2) else 0)
        total += 1 if digits.startswith("$") or digits.endswith("%") else 0
    return total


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
        band = f"{wps_band[0]}-{wps_band[1]} spoken words/s for a real voice read"
        words = count_spoken_words(text)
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
    # numbers live in the escalation ladder (viral-playbook: 1/10 top hooks has one); a hook number is a bonus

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
    if style == "story" and reveal_index(sentences) is None:
        rep.add("error", "reveal", "no \"You see,\" reveal line (a \"You see,\" bridge in sentence 2 does not count)")
    return rep


def lint_format(kind: str, duration_s: float, chapter_starts: list[float], rehooks: list[float],
                n_sets: int, reveal_at: float | None = None, voiced_wps: float | None = None) -> LintReport:
    """Length and structure rules of the output format (seconds are film times).

    short: <= 60 s (error), 25-45 s ideal (warn). long: >= 480 s (error), >= 5 chapters, a re-hook (chapter start or
    a shot with beat 'rehook') at least every 90 s, >= 4 sets, the final reveal in the last act, and a real voice
    read of ~2.9-3.1 words/s (error outside 2.6-3.5)."""
    rep = LintReport()
    if kind not in ("short", "long"):
        raise ValueError(f"unknown format kind {kind!r}; valid: short, long")
    if duration_s <= 0:
        raise ValueError(f"duration_s must be > 0, got {duration_s!r}")
    if kind == "short":
        if duration_s > SHORT_MAX_S:
            rep.add("error", "length", f"short runs {duration_s:.1f} s; max {SHORT_MAX_S:g} s (cut sentences or use "
                                       "format.kind long)")
        elif not SHORT_IDEAL_S[0] <= duration_s <= SHORT_IDEAL_S[1]:
            rep.add("warn", "length", f"short runs {duration_s:.1f} s; ideal {SHORT_IDEAL_S[0]:g}-{SHORT_IDEAL_S[1]:g} s "
                                      f"(default ~{SHORT_DEFAULT_S:g} s)")
        return rep
    if duration_s < LONG_MIN_S:
        rep.add("error", "length", f"long-form runs {duration_s:.1f} s; min {LONG_MIN_S:g} s (8 minutes)")
    if not chapter_starts:
        rep.add("error", "chapters", "long-form needs chapters ('chapters' list or shot 'chapter' markers)")
    elif len(chapter_starts) < LONG_MIN_CHAPTERS:
        rep.add("warn", "chapters", f"{len(chapter_starts)} chapters; aim for >= {LONG_MIN_CHAPTERS} (one per 60-90 s)")
    if chapter_starts and chapter_starts[0] > 0.5:
        rep.add("error", "chapters", "the first shot must open a chapter")
    pts = sorted(set([0.0, *chapter_starts, *rehooks]))
    for a, b in zip(pts, [*pts[1:], duration_s]):
        if b - a > REHOOK_MAX_GAP_S:
            rep.add("error", "rehook", f"no re-hook between {a:.0f} s and {b:.0f} s ({b - a:.0f} s > "
                                       f"{REHOOK_MAX_GAP_S:g} s): open a chapter or mark a shot beat 'rehook'")
        elif 0 < a and b < duration_s and b - a < REHOOK_MIN_GAP_S and b in rehooks:
            rep.add("warn", "rehook", f"re-hooks at {a:.0f} s and {b:.0f} s are {b - a:.0f} s apart (< "
                                      f"{REHOOK_MIN_GAP_S:g} s)")
    if n_sets < LONG_MIN_SETS:
        rep.add("warn", "sets", f"{n_sets} sets for a long-form story; use >= {LONG_MIN_SETS} places")
    if reveal_at is None:
        rep.add("error", "reveal", "long-form needs a final \"You see,\" reveal")
    elif reveal_at < LONG_REVEAL_FROM * duration_s:
        rep.add("warn", "act_structure", f"final reveal at {reveal_at:.0f} s ({reveal_at / duration_s:.0%}); open the "
                                         f"last act with it after {LONG_REVEAL_FROM:.0%}")
    if voiced_wps is not None:
        if not LONG_WPS_ERROR[0] <= voiced_wps <= LONG_WPS_ERROR[1]:
            rep.add("error", "word_rate", f"{voiced_wps:.2f} words/s read; need {LONG_WPS_ERROR[0]}-{LONG_WPS_ERROR[1]}")
        elif not LONG_WPS_TARGET[0] <= voiced_wps <= LONG_WPS_TARGET[1]:
            rep.add("warn", "word_rate", f"{voiced_wps:.2f} words/s read; budget {LONG_WPS_TARGET[0]}-"
                                         f"{LONG_WPS_TARGET[1]}")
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


def lint_shots(shots: list[dict[str, object]], max_shot_s: float = SHOT_MAX_S["short"],
               warn_shot_s: float = 4.0) -> LintReport:
    """Check a shot list: keys duration (s), camera, light, move, text (and optional bool 'reveal')."""
    rep = LintReport()
    if not shots:
        rep.add("error", "empty", "shot list is empty")
        return rep
    parsed = [_shot_field(s, i) for i, s in enumerate(shots)]
    for i, (dur, cam, light, move, text) in enumerate(parsed):
        if dur <= 0:
            rep.add("error", "shot_duration", f"shot duration {dur:g} s must be > 0", i)
        elif dur > max_shot_s:
            rep.add("error", "shot_duration", f"shot lasts {dur:g} s; max {max_shot_s:g} s", i)
        elif dur > warn_shot_s:
            rep.add("warn", "shot_duration", f"shot lasts {dur:.1f} s; aim for 3-{warn_shot_s:g} s", i)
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
        elif bool(shots[i].get("reveal", REVEAL_RE.search(text) is not None)) and light not in ("night", "golden"):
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
