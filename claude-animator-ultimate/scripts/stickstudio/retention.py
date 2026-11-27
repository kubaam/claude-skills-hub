"""Retention / virality engine for narrated cartoon Shorts.

Two-sided: a video must never be boring (dead time, no events, static camera) and never cluttered (too many
interrupts, strobing, stacked effects). Rules and thresholds: references/retention-rules.md, derived from
references/look-research.md.

- score_hook / score_script: deterministic text scoring with concrete fixes; gate = hook >= 70 and script >= 70.
- direct / direct_with_changes: pure director pass over a film spec (dict) that fills what the author left unset
  under an interrupt budget; it never overrides an explicit author value except the hard rules listed there.
- pacing (alias boredom): measures a rendered MP4 with ffmpeg and flags DEAD and OVERLOAD 0.5 s windows.
"""

from __future__ import annotations

import copy
from contextvars import ContextVar
from dataclasses import dataclass, field
from itertools import pairwise
import math
from pathlib import Path
import re

import numpy as np

from .lint import (CAMERA_SIZE, CTA_RE, HOOK_BANNED_OPENERS, MORAL_RE, NUMBER_WORDS, QUOTED_RE, WORD_RE, YEAR_RE,
                   count_words, reveal_index, split_sentences)
from .qa import Gate, QAError, _run, _video, probe

Json = dict[str, object]

# ---------------------------------------------------------------- vocabularies
ROLE_WORDS: frozenset[str] = frozenset((
    "farmer janitor boss teacher chef cook pilot doctor nurse dentist lawyer judge cop officer guard soldier sailor "
    "captain king queen prince princess knight wizard priest monk prisoner inmate student kid boy girl man woman "
    "grandma grandpa granny mom dad mother father son daughter wife husband baby toddler teen worker builder plumber "
    "electrician mechanic driver trucker cabbie waiter waitress barber baker butcher hunter miner engineer scientist "
    "inventor professor coach player athlete runner boxer climber diver surfer billionaire millionaire beggar thief "
    "robber burglar spy detective tourist neighbor neighbour landlord tenant clerk cashier banker manager ceo mayor "
    "president gardener painter artist singer drummer clown magician courier pirate cowboy astronaut shopkeeper "
    "rival stranger referee umpire tailor carpenter librarian chemist pharmacist sheriff ranger zookeeper major "
    "sergeant general colonel gunner minister reporter senator"
).split())
CONCRETE_NOUNS: frozenset[str] = frozenset((
    "sign bucket boot shoe hat cap rope ladder coin dollar cent bill wallet car truck bus bike train plane boat ship "
    "house door window wall roof floor stair escalator elevator road bridge tree fence field barn farm shop store mall "
    "bank tower clock stopwatch watch phone camera box crate barrel bottle cup mug coffee plate fork spoon knife pan "
    "pot oven fridge table chair bed sofa lamp candle book page letter envelope map key lock chain bell drum guitar "
    "piano ball bat net goal flag trophy medal cake pizza burger egg apple banana bread cheese potato carrot corn "
    "fish chicken cow pig horse sheep goat dog cat duck rat bird bee shark snake glove sock shirt jacket coat helmet "
    "mask glass mirror brick stone rock sand mud snow ice river lake sea ocean beach island hill mountain cave tunnel "
    "pipe wire cable battery engine wheel tire tyre hammer nail saw shovel axe paint brush scrubber mop broom ticket "
    "receipt jar can bag backpack suitcase umbrella kite balloon rocket satellite fountain statue museum castle airliner "
    "prison jail cell court gate garage hall kitchen office desk laptop screen pen pencil paper cardboard tape glue "
    "toilet sink bathtub shower towel soap teeth tooth hair beard mustache finger hand foot leg arm eye nose "
    # things documentaries are about (a line naming the story's machine is a visible line)
    "submarine vessel hull trench cabin hatch crane cockpit wing propeller tank valve gauge lever anchor deck mast "
    "sail cannon sword shield crown throne bomb missile radar antenna microscope telescope robot computer chip "
    "sphere capsule porthole float ballast pellet periscope torpedo harbour harbor dock pier lighthouse buoy raft "
    "canoe airship blimp parachute helicopter runway hangar tractor plough plow wagon cart carriage locomotive "
    "rail track crater volcano glacier iceberg desert jungle swamp reef whale squid octopus crab emu kangaroo lion "
    "tiger bear wolf elephant camel monkey spider ant factory furnace chimney boiler turbine generator dam reservoir "
    "well hose tap laboratory flask tube needle syringe pill bandage skeleton skull bone coffin grave tomb "
    "pyramid temple church palace fort bunker trench tent cabin hut skyscraper stadium arena ring stage curtain "
    "microphone radio television telephone telegraph typewriter printer newspaper poster banner rifle gun pistol "
    "bullet shell grenade tank armour armor uniform medal badge handcuff safe vault gold silver diamond ruby treasure "
    "chest crown machine motor piston gear spring bolt rivet plate beam girder scaffold crane winch pulley hook"
).split())
TENSION_WORDS: frozenset[str] = frozenset((
    "but yet still only never without instead refuses refused nobody every exactly banned illegal secretly despite "
    "even wrong bet bets dares until forbidden against whole entire nothing"
).split())
ABSTRACT_WORDS: frozenset[str] = frozenset((
    "thing things stuff something someone somebody concept idea situation process aspect factor journey story "
    "history interesting amazing incredible crazy unbelievable insane everything"
).split())
FILLER_WORDS: frozenset[str] = frozenset("just really very basically actually literally honestly totally".split())
FILLER_PHRASES: tuple[str, ...] = ("kind of", "sort of", "pretty much")
GENERIC_OPENERS: tuple[str, ...] = HOOK_BANNED_OPENERS + (
    "have you", "do you", "so", "today", "in this", "hey", "this is", "there was", "once upon", "here's", "here is",
    "let me", "welcome", "meet", "it's", "this video")
COMMON_VERBS: frozenset[str] = frozenset((
    "is was has does says makes works lives likes wants needs looks seems thinks knows goes gets"
).split())
MOCK_WORDS: frozenset[str] = frozenset((
    "laughs laughed smirks smirked mocks mocked scoffs scoffed jokes joked giggles sneers snorts chuckles teases"
).split())
FAILURE_WORDS: frozenset[str] = frozenset((
    "falls fall fails failed breaks broke crashes crashed snaps snapped drops dropped sinks sank slips slipped "
    "collapses explodes loses lost misses missed trips tears rips cracks burns spills"
).split())
IMPACT_WORDS: frozenset[str] = frozenset((
    "hits hit slams smashes smacks splats lands landed crashes falls drops sinks flips explodes bursts cracks snaps "
    "topples tips collapses"
).split())
PAST_IRREGULAR: frozenset[str] = frozenset((
    "put bent built hid dug threw drove ate sold bought sank stole broke wore made took gave hung shot spent sent "
    "kept left lit led ran rode sat set shut slid spun stuck swam swung taught tore told won wrote bet bit blew fed "
    "fled flew froze ground grew held hit knelt laid lost paid rang rose sang shook sold split spread stood struck"
).split())
MONTHS: dict[str, int] = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
NUMBER_VALUES: dict[str, float] = {w: float(v) for v, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())} | {
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
    "thousand": 1000, "million": 1e6, "billion": 1e9, "dozen": 12}
HOOK_FAMILIES: tuple[str, ...] = ("odd_act", "if_you", "rule_yet")
ESCALATION_WORDS: frozenset[str] = frozenset((
    "then next now again so finally even starts second third bigger faster higher more suddenly instead keeps "
    "doubles triples"
).split())
LOOP_WORDS: frozenset[str] = frozenset((
    "bet bets but until secret secretly nobody reason wait only without why mystery strange refuses never"
).split())
SUPERLATIVE_STOP: frozenset[str] = frozenset((
    "test rest nest guest chest forest interest honest west east request contest protest digest suggest invest"
).split())

# ---------------------------------------------------------------- scoring thresholds
HOOK_GATE = 70
SCRIPT_GATE = 70
HOOK_WORDS = (5, 18)
WORDS_PER_S_TARGET = 3.5
PACE_BAND = (2.8, 3.8)  # script estimate (3.5-3.7) and the fitted real voice (2.9-3.1) both read as on pace
PACE_BANDS: dict[str, tuple[float, float]] = {"short": PACE_BAND, "long": (2.8, 3.3)}
REVEAL_AT = (0.65, 0.88)  # the reveal marker opens at 65-88 % of the words (viral-playbook section 2)
MAX_SENTENCE_WORDS = 17
PAYOFF_MAX_WORDS = 25
DOUBT_QUOTE_MAX_WORDS = 14


def _key(token: str) -> str:
    """Same normalisation as spec.word_key: lowercase letters/digits only."""
    return re.sub(r"[^0-9a-z]+", "", token.lower())


def _singular(k: str) -> tuple[str, ...]:
    return (k, k[:-1], k[:-2]) if k.endswith("es") else ((k, k[:-1]) if k.endswith("s") else (k,))


def _is_concrete(k: str) -> bool:
    return any(s in CONCRETE_NOUNS for s in _singular(k))


def _is_role(k: str) -> bool:
    return any(s in ROLE_WORDS for s in _singular(k)) or (len(k) > 4 and k.endswith(("man", "men", "woman")))


def _is_number(token: str) -> bool:
    return any(c.isdigit() for c in token) or _key(token) in NUMBER_WORDS


def _is_year(token: str) -> bool:
    # the raw token decides: "1,000" is a count (its key "1000" read as a year, so a ladder 1,000 -> 2,000 -> 3,057
    # never scored and no rewrite could fix it)
    return YEAR_RE.fullmatch(token) is not None


def _is_superlative(k: str) -> bool:
    return k in ("most", "least") or (len(k) > 4 and k.endswith("est") and k not in SUPERLATIVE_STOP)


def _tokens(text: str) -> list[str]:
    return WORD_RE.findall(text)


# ---------------------------------------------------------------- hook score
@dataclass(frozen=True)
class HookScore:
    total: int
    parts: dict[str, int]
    fixes: list[str]

    @property
    def passed(self) -> bool:
        return self.total >= HOOK_GATE


def _is_past(k: str) -> bool:
    return k in PAST_IRREGULAR or (len(k) > 3 and k.endswith("ed"))


def hook_family(hook: str) -> str | None:
    """Which of the three hook classes that reached 11-35M views (viral-playbook section 2) a hook uses:
    odd_act = "He / A <role> <odd act on an object>", if_you = "If you <ordinary act>, <extreme consequence>",
    rule_yet = "<Rule>. Yet/But <contradiction>." (pass both sentences)."""
    low = hook.strip().lower()
    keys = [_key(t) for t in _tokens(hook)]
    if re.match(r"if you\b", low):
        return "if_you"
    if re.search(r"[.!;]\s+[\"“]?(?:yet|but)\b", low):
        return "rule_yet"
    if len(keys) > 1 and keys[0] in ("he", "she", "they") and (_is_past(keys[1]) or keys[1].endswith("s")):
        return "odd_act"
    roles = [i for i, k in enumerate(keys) if _is_role(k)]
    if roles and any(k.endswith("s") or _is_past(k) for k in keys[roles[0] + 1:roles[0] + 4]
                     if k not in COMMON_VERBS and not _is_role(k)):
        return "odd_act"
    return None


def _hook_parts(sentence: str) -> tuple[dict[str, int], list[tuple[int, str]]]:
    toks = _tokens(sentence)
    keys = [_key(t) for t in toks]
    low = " ".join(keys)
    parts: dict[str, int] = {}
    fixes: list[tuple[int, str]] = []
    family = hook_family(sentence)

    n = len(toks)
    parts["length"] = 15 if HOOK_WORDS[0] <= n <= HOOK_WORDS[1] else 0
    if not parts["length"]:
        fixes.append((15, f"Hook has {n} words; make it {HOOK_WORDS[0]}-{HOOK_WORDS[1]}: role + strange action + "
                          "object."))
    question = sentence.rstrip("\"”’ ").endswith("?")
    parts["statement"] = 0 if question else 10
    roles = [i for i, k in enumerate(keys) if _is_role(k)]
    if not roles and family == "odd_act":
        roles = [0]  # "He put a bronze ball in a dragon's mouth": the pronoun carries the person
    if family == "if_you":
        roles = [keys.index("you")]  # the viewer is the person
    parts["role"] = 20 if roles or family == "rule_yet" else 0  # rule_yet: the rule's noun is the subject
    if not parts["role"]:
        fixes.append((20, "Name a person by role (a farmer, a janitor, a pilot), or open 'He <odd act>', "
                          "'If you <act>, <consequence>' or '<Rule>. Yet <contradiction>'."))

    verb: str | None = None
    if family == "rule_yet":
        verb = "yet"  # the contradiction is the strange act
    elif roles:
        for k in keys[roles[0] + 1:roles[0] + 4]:
            if k.endswith("ly") or _is_number(k) or k in ("a", "the", "an"):
                continue
            if family in ("if_you", "odd_act") and k not in COMMON_VERBS and not _is_role(k):
                verb = k  # 'plant', 'put': base form after "you", past tense after "he"
                break
            if k.endswith("s") and not _is_role(k):  # 'paints' is a verb here even though 'paint' is a noun
                verb = k
                break
    if verb is None:
        parts["action"] = 0
        fixes.append((15, "Give the person one strange, visible action verb right after the role (paints, buries, "
                          "bets)."))
    elif verb in COMMON_VERBS:
        parts["action"] = 5
        fixes.append((10, f"'{verb}' is a weak verb; use a strange visible action (paints, buries, bets)."))
    else:
        parts["action"] = 15

    parts["family"] = 10 if family else 0
    if not family:
        fixes.append((10, "Use a proven hook shape: 'A <role> <odd act>' / 'He <did odd act>', 'If you <act>, "
                          "<consequence>', or '<Rule>. Yet <contradiction>.'"))
    numbers = [t for t in toks if _is_number(t) and not _is_year(t)]
    digits = [t for t in numbers if any(c.isdigit() for c in t)]
    odd = [t for t in digits if not re.fullmatch(r"\d*0+", t.replace(",", ""))]
    parts["number"] = 5 if odd else (3 if numbers else 0)  # a bonus: numbers belong in the escalation ladder

    parts["object"] = 15 if any(_is_concrete(k) for k in keys) else 0
    if not parts["object"]:
        fixes.append((15, "Name one concrete object the viewer can see (a sign, a bucket, a boot)."))
    parts["tension"] = 10 if any(k in TENSION_WORDS for k in keys) else 0
    if not parts["tension"]:
        fixes.append((10, "Add a contradiction word (but, never, only, without) so the hook opens a loop."))

    if question:
        parts["question"] = -20
        fixes.append((30, "Turn the question into a statement: show the strange act happening now."))
    opener = next((o for o in GENERIC_OPENERS if re.match(rf"{re.escape(o)}\b", sentence.strip().lower())), None)
    if opener:
        parts["opener"] = -20
        fixes.append((20, f"Drop the generic opener '{opener}'; start on the person ('A farmer paints ...')."))
    years = [t for t in toks if _is_year(t)]
    if years:
        parts["year"] = -15
        fixes.append((15, f"Remove the year '{years[0]}'; years read as a history lesson."))
    abstract = [k for k in keys if k in ABSTRACT_WORDS]
    if abstract:
        parts["abstraction"] = -min(15, 5 * len(abstract))
        fixes.append((5 * len(abstract), f"Replace abstract '{abstract[0]}' with the visible thing itself."))
    filler = [k for k in keys if k in FILLER_WORDS] + [p for p in FILLER_PHRASES if p in low]
    if filler:
        parts["filler"] = -min(15, 5 * len(filler))
        fixes.append((5 * len(filler), f"Cut filler '{filler[0]}'."))
    return parts, fixes


def hook_text(sentences: list[str]) -> str:
    """The hook as scored: sentence 1, plus sentence 2 when it is a 'Yet/But' contradiction (rule_yet class)."""
    if len(sentences) > 2 and re.match(r"^[\"“]?(?:yet|but)\b", sentences[1].strip(), re.IGNORECASE):
        return f"{sentences[0]} {sentences[1]}"
    return sentences[0] if sentences else ""


def score_hook(first_sentence: str) -> HookScore:
    """Score the hook 0-100: person/role 20, strange act 15, visible object 15, length 15, statement 10, tension 10,
    a proven hook family 10, odd number bonus 5."""
    if not first_sentence.strip():
        return HookScore(0, {}, ["Write a hook: a person by role doing one strange visible thing with a number."])
    parts, fixes = _hook_parts(first_sentence.strip())
    total = max(0, min(100, sum(parts.values())))
    return HookScore(total, parts, [f for _, f in sorted(fixes, key=lambda x: -x[0])])


# ---------------------------------------------------------------- script score
@dataclass(frozen=True)
class SentenceScore:
    index: int
    text: str
    words: int
    visual: bool
    issues: tuple[str, ...]


@dataclass(frozen=True)
class ScriptScore:
    total: int
    hook: HookScore
    parts: dict[str, int]
    sentences: list[SentenceScore]
    words_per_s: float
    fixes: list[str]

    @property
    def passed(self) -> bool:
        return self.hook.total >= HOOK_GATE and self.total >= SCRIPT_GATE

    @property
    def verdict(self) -> str:
        return "viral" if self.passed else "not viral enough"


def _is_joke(sentence: str) -> bool:
    return QUOTED_RE.search(sentence) is not None or any(_key(t) in MOCK_WORDS for t in _tokens(sentence))


def _values(text: str) -> list[float]:
    out: list[float] = []
    for t in _tokens(text):
        k = _key(t)
        if any(c.isdigit() for c in t) and not _is_year(t):
            try:
                out.append(float(re.sub(r"[^0-9.]", "", t.replace(",", "")).strip(".") or "nan"))
            except ValueError:
                continue
        elif k in NUMBER_VALUES:
            out.append(NUMBER_VALUES[k])
        elif k in MONTHS:
            out.append(1000.0 + MONTHS[k])  # "In May ... By July": a time ladder (kept apart from counts)
    return [v for v in out if math.isfinite(v)]


def ladder_steps(sentences: list[str]) -> int:
    """Longest run of strictly rising numbers (or of months) across the middle 20-80 % of the sentences, counting
    only runs that span >= 2 sentences: "In May one car stops. By June three. Then nine." (number ladder)."""
    n = len(sentences)
    lo, hi = int(n * 0.2), max(int(n * 0.2) + 1, math.ceil(n * 0.8))
    best = 0
    for months in (False, True):
        seq = [(v, i) for i in range(lo, min(n, hi)) for v in _values(sentences[i]) if (1000 < v < 1013) == months]
        run, first = 0, 0
        for j, (v, i) in enumerate(seq):
            if j and v > seq[j - 1][0]:
                run += 1
            else:
                run, first = 1, i
            if i > first:
                best = max(best, run)
    return best


def score_script(text: str, duration_s: float, kind: str = "short") -> ScriptScore:
    """Score a narration script 0-100 for a video of `duration_s` seconds; returns the top 5 fixes.

    visual 15, escalation 10, number ladder 10, doubter 15, reveal 10 (marker at 65-88 % of the words), payoff 10
    (karma / impact ending), curiosity 10, pacing 10 (band per format kind), sentence length 10."""
    if duration_s <= 0:
        raise ValueError(f"duration_s must be > 0, got {duration_s!r}")
    sents = split_sentences(text)
    hook = score_hook(hook_text(sents))
    if not sents:
        return ScriptScore(0, hook, {}, [], 0.0, ["Write the script: hook, setup, doubt, escalation, reveal, payoff."])
    fixes: list[tuple[int, str]] = []
    rows: list[SentenceScore] = []
    for i, s in enumerate(sents):
        keys = [_key(t) for t in _tokens(s)]
        visual = any(_is_concrete(k) or _is_role(k) for k in keys) or any(_is_number(t) for t in _tokens(s))
        issues: list[str] = []
        if not visual:
            issues.append("names nothing visible")
        if len(keys) > MAX_SENTENCE_WORDS:
            issues.append(f"{len(keys)} words > {MAX_SENTENCE_WORDS}")
        rows.append(SentenceScore(i, s, len(keys), visual, tuple(issues)))
    n = len(rows)
    reveal = reveal_index(sents)
    before = rows[:reveal] if reveal is not None else rows[:-1]
    parts: dict[str, int] = {}

    vis_frac = sum(r.visual for r in rows) / n
    parts["visual"] = round(15 * vis_frac)
    for r in rows:
        if not r.visual:
            fixes.append((round(15 / n), f"Sentence {r.index + 1} names nothing visible; add a concrete object or "
                                         f"number: {r.text[:50]!r}"))

    steps = sum(1 for r in before[1:] if any(_key(t) in ESCALATION_WORDS for t in _tokens(r.text)))
    parts["escalation"] = 10 if steps >= 2 else (5 if steps == 1 else 0)
    if steps < 2:
        fixes.append((10 - parts["escalation"], f"Escalation has {steps} step(s); add 2-3 rising steps before the "
                                                "reveal (then..., so he..., now...)."))

    ladder = ladder_steps(sents)
    parts["ladder"] = 10 if ladder >= 3 else (4 if ladder == 2 else 0)
    if parts["ladder"] < 10:
        fixes.append((10 - parts["ladder"], "Add a number ladder in the middle: the same object, rising numbers or "
                                            "months over 3 steps ('one ball... then another... all eight')."))

    quote_ok = any(count_words(q) <= DOUBT_QUOTE_MAX_WORDS for r in rows for q in QUOTED_RE.findall(r.text))
    jokes = sum(1 for r in rows if _is_joke(r.text))
    parts["doubter"] = (8 if quote_ok else 0) + (7 if jokes >= 2 else (3 if jokes == 1 else 0))
    if not quote_ok:
        fixes.append((8, f"Add a doubter's mocking quote (<= {DOUBT_QUOTE_MAX_WORDS} words) in quotation marks."))
    if jokes < 2:
        fixes.append((7 - (3 if jokes == 1 else 0), f"Only {jokes} doubter joke(s); need >= 2 (a laugh, a smirk, a "
                                                    "jab)."))

    if reveal is None:
        parts["reveal"] = 0
        fixes.append((10, "Add the reveal: 'You see, <one plain true sentence>.' at 65-88 % of the script."))
    else:
        total_w = sum(r.words for r in rows) or 1
        at = sum(r.words for r in rows[:reveal]) / total_w
        in_band = REVEAL_AT[0] <= at <= REVEAL_AT[1] and reveal < n - 1
        parts["reveal"] = 10 if in_band else (6 if at >= 0.5 and reveal < n - 1 else 3)
        if not in_band:
            fixes.append((10 - parts["reveal"], f"Open the reveal (sentence {reveal + 1}, at {at:.0%} of the words) "
                                                f"at {REVEAL_AT[0]:.0%}-{REVEAL_AT[1]:.0%}, before the last sentence."))

    last = rows[-1]
    last_keys = {_key(t) for t in _tokens(last.text)}
    karma = bool(last_keys & (FAILURE_WORDS | IMPACT_WORDS))
    payoff = (3 if last.words <= PAYOFF_MAX_WORDS else 0) + (3 if last.visual else 0) + (2 if karma else 0)
    payoff += 0 if (MORAL_RE.search(last.text) or CTA_RE.search(last.text)) else 2
    parts["payoff"] = payoff
    if payoff < 10:
        fixes.append((10 - payoff, f"End on impact: <= {PAYOFF_MAX_WORDS} words, a visible object, the doubter "
                                   "suffering the failure (karma), no moral or CTA."))

    # a doubter's quote opens a loop too (will he prove them wrong?)
    loops = sum(1 for r in before if QUOTED_RE.search(r.text) or any(_key(t) in LOOP_WORDS for t in _tokens(r.text)))
    parts["curiosity"] = (10 if loops >= 2 else (5 if loops == 1 else 0)) // (1 if reveal is not None else 2)
    if parts["curiosity"] < 10:
        fixes.append((10 - parts["curiosity"], f"{loops} open loop(s) before the reveal; open >= 2 (a bet, 'but "
                                               "nobody knows', 'until') and close them with 'You see,'."))

    words = sum(r.words for r in rows)
    wps = words / duration_s
    lo, hi = PACE_BANDS.get(kind, PACE_BAND)
    out = max(0.0, lo - wps, wps - hi)
    parts["pacing"] = round(10 * max(0.0, 1 - out / (0.3 * WORDS_PER_S_TARGET)))
    if parts["pacing"] < 10:
        target = round((lo + hi) / 2 * duration_s)
        fixes.append((10 - parts["pacing"], f"Pacing {wps:.2f} words/s; aim {lo}-{hi} (~{target} words for "
                                            f"{duration_s:g} s)."))

    long_rows = [r for r in rows if r.words > MAX_SENTENCE_WORDS]
    parts["sentences"] = round(10 * (n - len(long_rows)) / n)
    for r in long_rows:
        fixes.append((round(10 / n), f"Split sentence {r.index + 1} ({r.words} words > {MAX_SENTENCE_WORDS})."))

    total = max(0, min(100, sum(parts.values())))
    if hook.total < HOOK_GATE:
        fixes = [(HOOK_GATE - hook.total, f"Hook {hook.total}/100: {f}") for f in hook.fixes] + fixes
    ranked = [f for _, f in sorted(fixes, key=lambda x: -x[0])][:5]
    return ScriptScore(total, hook, parts, rows, round(wps, 3), ranked)


# ---------------------------------------------------------------- director pass
ROTATION: tuple[str, ...] = ("mcu", "wide", "two_shot", "insert", "reaction", "low", "birdseye", "env_move", "ots")
CLOSE_TYPES: frozenset[str] = frozenset({"mcu", "insert", "reaction", "pov"})
DEFAULT_MOVE: dict[str, str] = {
    "mcu": "push_in", "insert": "push_in", "reaction": "push_in", "pov": "push_in", "low": "push_in",
    "two_shot": "glide_left", "ots": "glide_right", "wide": "glide_right", "env_move": "glide_right",
    "birdseye": "crane_down",
}
GLIDES: frozenset[str] = frozenset({"glide_left", "glide_right", "crane_up", "crane_down", "orbit"})
BIG_ACTIONS: frozenset[str] = frozenset({"walk", "run", "sneak", "jump", "fall"})
AMBIENT_SFX: frozenset[str] = frozenset({"wind", "water", "crowd_murmur", "fire_crackle", "bird_chirps"})
TRANSITION_SFX: frozenset[str] = frozenset({"whoosh", "swish"})
WHIP_TRANSITIONS: frozenset[str] = frozenset({"flash", "wipe_left"})
SOFT_TRANSITIONS: frozenset[str] = frozenset({"fade", "iris"})
OUTDOOR_ITEMS: frozenset[str] = frozenset({"ground", "road", "tree", "forest", "mountains", "hills", "fence", "rocks",
                                           "clouds", "lamp_post", "sign"})
TIME_JUMP_RE = re.compile(
    r"^(?:later|that night|by morning|the next (?:day|morning|night|week)|next (?:day|morning)|"
    r"(?:\w+ )?(?:hours|days|weeks|months|years) later)\b", re.IGNORECASE)

MIN_INTERRUPT_GAP_S = 1.5  # between any two pattern interrupts (punch, SFX hit, shake, flash, whip)
SHAKE_WINDOW_S = 15.0  # at most one shake per window
SPLIT_OVER_S = 3.0  # estimate at 3.6 w/s; real edge-tts reads ~3 w/s, and plan.py re-checks the real length
PUNCH_SCALE = 0.04  # renderer contract: zoom punch +3-6 % scale ...
PUNCH_FRAMES = 6  # ... eased in and out over ~6 frames
REVEAL_ROLL_DEG = 4.5
SFX_GAIN_DB: dict[str, float] = {"whoosh": -9.0, "sting": -4.0, "impact": -6.0, "low_hit": -6.0, "pop": -8.0,
                                 "ding": -8.0}
AMBIENT_GAIN_DB = -24.0
# Keys direct() adds that film.schema.json does not know yet; strip_hints() removes them before spec.parse.
SHOT_HINT_KEYS: tuple[str, ...] = ("split_at_word",)
CAMERA_HINT_KEYS: tuple[str, ...] = ("punch_at", "continue")
# Timing estimate without a voice track; mirrors plan.py LEAD_S / TAIL_S / WORDS_PER_S.
LEAD_S = 0.05
TAIL_S = 0.2
EST_WORDS_PER_S = 3.6
EST_WPS_BY_KIND: dict[str, float] = {"short": EST_WORDS_PER_S, "long": 3.0}
_EST_WPS: ContextVar[float] = ContextVar("est_wps", default=EST_WORDS_PER_S)


def _kind(spec: Json) -> str:
    fmt = spec.get("format")
    return str(fmt.get("kind", "short")) if isinstance(fmt, dict) else "short"


def _dict(v: object, what: str) -> Json:
    if not isinstance(v, dict):
        raise TypeError(f"{what} must be an object, got {type(v).__name__}")
    return v


def _shots(spec: Json) -> list[Json]:
    shots = spec.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("spec.shots must be a non-empty list")
    return [_dict(s, f"shots[{i}]") for i, s in enumerate(shots)]


def _text(shot: Json) -> str:
    return str(shot.get("text", ""))


def _shot_duration(shot: Json) -> float:
    d = shot.get("duration")
    if isinstance(d, (int, float)) and not isinstance(d, bool) and d > 0:
        return float(d)
    return LEAD_S + len(_text(shot).split()) / _EST_WPS.get() + TAIL_S


def _starts(shots: list[Json]) -> list[float]:
    out, t = [], 0.0
    for s in shots:
        out.append(t)
        t += _shot_duration(s)
    return out


def _speech_span(shot: Json) -> float:
    n = len(_text(shot).split())
    return min(n / _EST_WPS.get(), max(_shot_duration(shot) - LEAD_S - TAIL_S, 0.1))


def _local_time(shot: Json, at: object) -> float:
    """Estimated shot-local seconds of a spec time (number or 'word:<text>'); unknown words map to 0."""
    if isinstance(at, (int, float)) and not isinstance(at, bool):
        return float(at)
    if not isinstance(at, str):
        return 0.0
    toks = [_key(t) for t in _text(shot).split()]
    k = _key(at.removeprefix("word:"))
    if k not in toks:
        return 0.0
    return LEAD_S + _speech_span(shot) * toks.index(k) / max(1, len(toks))


def _sfx_list(shot: Json) -> list[Json]:
    v = shot.get("sfx")
    return [c for c in v if isinstance(c, dict)] if isinstance(v, list) else []


def _camera(shot: Json) -> Json:
    v = shot.get("camera")
    return v if isinstance(v, dict) else {}


def _shot_interrupts(shot: Json, index: int, start: float) -> list[float]:
    cam = _camera(shot)
    out: list[float] = []
    if "shake_at" in cam:
        out.append(start + _local_time(shot, cam["shake_at"]))
    if "punch_at" in cam:
        out.append(start + _local_time(shot, cam["punch_at"]))
    fx = shot.get("fx")
    for f in fx if isinstance(fx, list) else []:
        if isinstance(f, dict):
            out.append(start + _local_time(shot, f.get("at", 0)))
    for c in _sfx_list(shot):
        if str(c.get("name")) not in AMBIENT_SFX:
            out.append(start + _local_time(shot, c.get("at", 0)))
    if index > 0 and shot.get("transition") in WHIP_TRANSITIONS:
        out.append(start)
    return out


def _merge(times: list[float], within: float) -> list[float]:
    out: list[float] = []
    for t in sorted(times):
        if not out or t - out[-1] >= within:
            out.append(t)
    return out


@dataclass(frozen=True)
class SpecTiming:
    """Estimated global timeline of a spec (seconds); pass to pacing() for narration-aware checks."""
    duration: float
    speech: tuple[tuple[float, float], ...]
    sfx: tuple[tuple[float, str], ...]
    interrupts: tuple[float, ...]
    reveal_at: float | None


def spec_timing(spec: Json) -> SpecTiming:
    """Estimated timeline (EST_WPS_BY_KIND words/s); render.make() builds the real one from the voice timing."""
    from .spec import flatten

    spec = flatten(spec)[0]
    token = _EST_WPS.set(EST_WPS_BY_KIND.get(_kind(spec), EST_WORDS_PER_S))
    try:
        shots = _shots(spec)
        starts = _starts(shots)
        speech, sfx, inter = [], [], []
        reveal = reveal_index([_text(s) for s in shots])
        reveal_at: float | None = None
        for i, (s, t0) in enumerate(zip(shots, starts)):
            speech.append((t0 + LEAD_S, t0 + LEAD_S + _speech_span(s)))
            sfx += [(t0 + _local_time(s, c.get("at", 0)), str(c.get("name"))) for c in _sfx_list(s)]
            inter += _shot_interrupts(s, i, t0)
            if i == reveal:
                reveal_at = t0 + LEAD_S + 0.3
        total = starts[-1] + _shot_duration(shots[-1])
        return SpecTiming(total, tuple(speech), tuple(sorted(sfx)), tuple(_merge(inter, 0.05)), reveal_at)
    finally:
        _EST_WPS.reset(token)


def _key_word(text: str, kinds: tuple[str, ...]) -> str | None:
    """Most important raw word of a sentence by kind priority: number, superlative, object, role."""
    toks = [t for t in text.split() if _key(t)]
    tests = {"number": lambda t: _is_number(t) and not _is_year(t), "superlative": lambda t: _is_superlative(_key(t)),
             "object": lambda t: _is_concrete(_key(t)), "role": lambda t: _is_role(_key(t))}
    for kind in kinds:
        for t in toks:
            if tests[kind](t):
                return t
    return None


def _anchor(token: str) -> str:
    return "word:" + _key(token)


def _pick_type(prev: str, prevprev: str | None, nxt: str | None) -> str:
    start = ROTATION.index(prev) + 1 if prev in ROTATION else 0
    for k in range(len(ROTATION)):
        c = ROTATION[(start + k) % len(ROTATION)]
        if c in (prev, nxt):
            continue
        if prevprev is not None and CAMERA_SIZE.get(c) == CAMERA_SIZE.get(prev) == CAMERA_SIZE.get(prevprev):
            continue
        return c
    return ROTATION[start % len(ROTATION)]


def _ambient_for(set_spec: object) -> str | None:
    items = set_spec.get("items") if isinstance(set_spec, dict) else None
    types = {str(it.get("type")) for it in items if isinstance(it, dict)} if isinstance(items, list) else set()
    if "water" in types:
        return "water"
    if types & {"city", "building"}:
        return "crowd_murmur"
    if "room" in types:
        return None
    return "wind" if types & OUTDOOR_ITEMS else None


def _split_word(text: str) -> str | None:
    toks = text.split()
    if len(toks) < 6:
        return None
    mid = len(toks) / 2
    cands = [i + 1 for i, t in enumerate(toks[:-1]) if t.endswith((",", ";", ":"))]
    cands += [i for i, t in enumerate(toks) if _key(t) in ("and", "but", "then", "so", "while", "until") and i > 1]
    best = min(cands, key=lambda i: (abs(i - mid), i)) if cands else round(mid)
    return _anchor(toks[best]) if _key(toks[best]) else None


def _add_sfx(shot: Json, name: str, at: object, gain_db: float) -> None:
    lst = shot.get("sfx")
    if not isinstance(lst, list):
        lst = []
        shot["sfx"] = lst
    lst.append({"name": name, "at": at, "gain_db": gain_db})


def direct_with_changes(spec: Json) -> tuple[Json, list[str]]:
    """Director pass: returns (new spec, changes). The input is never mutated; direct() of the output is a no-op.

    Fills only unset fields, except three hard rules: a 'static' move becomes a glide/push (flat holds read as
    freezes), shot 1 'none' action becomes 'talk'/'walk', and a camera type equal to the previous shot's (or the third
    of one size class in a row) is rotated. Changes prefixed 'warn:' / 'hint:' are advice, not edits.
    """
    from .spec import flatten

    out = flatten(copy.deepcopy(spec))[0]
    token = _EST_WPS.set(EST_WPS_BY_KIND.get(_kind(out), EST_WORDS_PER_S))
    try:
        return _direct(out)
    finally:
        _EST_WPS.reset(token)


def _direct(out: Json) -> tuple[Json, list[str]]:
    shots = _shots(out)
    changes: list[str] = []
    sets = out.get("sets") if isinstance(out.get("sets"), dict) else {}
    assert isinstance(sets, dict)
    n = len(shots)
    texts = [_text(s) for s in shots]
    reveal = reveal_index(texts)
    cams: list[Json] = []
    for i, s in enumerate(shots):
        cam = s.get("camera")
        if not isinstance(cam, dict):
            cam = {}
            s["camera"] = cam
        cams.append(cam)

    # camera types: hook is a close shot, then never the same angle (or size class 3x) twice in a row
    original = [str(c.get("type", "")) for c in cams]
    # a composed hook (explicit lens position: the hero WITH the story object, owner 2026-11-26) keeps its frame;
    # forcing it to mcu aimed a close lens at the object and left the hero out (live nightferry storyboard)
    if original[0] not in CLOSE_TYPES and "from" not in cams[0]:
        cams[0]["type"] = "mcu"
        changes.append(f"shot 0: camera.type {original[0] or 'unset'} -> mcu (hook is a close shot)")
    for i in range(1, n):
        prev, t = str(cams[i - 1]["type"]), str(cams[i].get("type", ""))
        prevprev = str(cams[i - 2]["type"]) if i >= 2 else None
        triple = prevprev is not None and CAMERA_SIZE.get(t) == CAMERA_SIZE.get(prev) == CAMERA_SIZE.get(prevprev)
        if (not t or t == prev or triple) and "from" not in cams[i]:  # a composed frame keeps its lens
            c = _pick_type(prev, prevprev, original[i + 1] if i + 1 < n else None)
            cams[i]["type"] = c
            changes.append(f"shot {i}: camera.type {t or 'unset'} -> {c} (no repeated angle)")

    for i, (s, cam) in enumerate(zip(shots, cams)):
        same_set = i > 0 and s.get("set") == shots[i - 1].get("set")
        if i > 0 and "transition" not in s and TIME_JUMP_RE.match(texts[i].strip()):
            s["transition"] = "flash"
            changes.append(f"shot {i}: transition flash (time jump)")
        if same_set and s.get("transition", "cut") == "cut" and "continue" not in cam:
            cam["continue"] = True
            changes.append(f"shot {i}: camera.continue (same set: glide on, no cut)")
        move = cam.get("move")
        if move is None or move == "static":
            prev_move = cams[i - 1].get("move") if i > 0 else None
            if i == n - 1:
                new = "pull_out"
            elif i == reveal:
                new = "push_in"
            elif cam.get("continue") is True and prev_move in GLIDES:
                new = str(prev_move)
            else:
                new = DEFAULT_MOVE.get(str(cam["type"]), "push_in")
            cam["move"] = new
            changes.append(f"shot {i}: camera.move {move or 'unset'} -> {new}")
        if i == reveal and "roll" not in cam:
            cam["roll"] = REVEAL_ROLL_DEG
            changes.append(f"shot {i}: camera.roll {REVEAL_ROLL_DEG} (reveal)")
        if _shot_duration(s) > SPLIT_OVER_S and "split_at_word" not in s:
            w = _split_word(texts[i])
            if w:
                s["split_at_word"] = w
                changes.append(f"shot {i}: split_at_word {w} ({_shot_duration(s):.1f} s > {SPLIT_OVER_S:g} s)")

    if reveal is not None:
        music = out.get("music")
        if not isinstance(music, dict):
            music = {}
            out["music"] = music
        if "stop_at_shot" not in music:
            music["stop_at_shot"] = reveal
            changes.append(f"music.stop_at_shot = {reveal} (reveal)")

    actors = shots[0].get("actors")
    lead = actors[0] if isinstance(actors, list) and actors and isinstance(actors[0], dict) else None
    if lead is None:
        changes.append("warn: shot 0 has no actor; the hook must open mid-action")
    elif lead.get("action", "none") == "none":
        lead["action"] = "walk" if "to" in lead else "talk"
        changes.append(f"shot 0: actors[0].action -> {lead['action']} (open mid-action)")

    _place_cues(out, shots, cams, sets, reveal, changes)
    _caption_keywords(out, texts, changes)

    hook_obj = _key_word(texts[0], ("object",))
    if hook_obj and n > 1 and _key(hook_obj) not in {_key(t) for t in texts[-1].split()}:
        changes.append(f"hint: loop: end on the hook's object '{_key(hook_obj)}' so the replay reads as one story")
    return out, changes


def _place_cues(out: Json, shots: list[Json], cams: list[Json], sets: Json, reveal: int | None,
                changes: list[str]) -> None:
    """SFX + punches under the interrupt budget: mandatory cues first, then accents, punches, number pops."""
    n = len(shots)
    starts = _starts(shots)
    events = [t for i, s in enumerate(shots) for t in _shot_interrupts(s, i, starts[i])]

    def free(t: float) -> bool:
        return all(abs(t - e) >= MIN_INTERRUPT_GAP_S - 1e-6 for e in events)

    def accent(s: Json) -> bool:
        return any(str(c.get("name")) not in AMBIENT_SFX | TRANSITION_SFX for c in _sfx_list(s))

    def add(i: int, name: str, at: object, why: str) -> None:
        _add_sfx(shots[i], name, at, SFX_GAIN_DB[name])
        events.append(starts[i] + _local_time(shots[i], at))
        changes.append(f"shot {i}: sfx {name} at {at} ({why})")

    shakes = sorted(starts[i] + _local_time(s, cams[i]["shake_at"]) for i, s in enumerate(shots)
                    if "shake_at" in cams[i])
    if any(b - a < SHAKE_WINDOW_S for a, b in pairwise(shakes)):
        changes.append(f"warn: {len(shakes)} shakes closer than {SHAKE_WINDOW_S:g} s; keep one per real impact")
    authored = sorted(events)
    if any(b - a < MIN_INTERRUPT_GAP_S for a, b in pairwise(authored)):
        changes.append(f"warn: author interrupts closer than {MIN_INTERRUPT_GAP_S} s; thin them out")

    # mandatory: reveal sting, payoff button, whoosh on real cuts (place jump or whip)
    if reveal is not None and not accent(shots[reveal]):
        add(reveal, "sting", "word:see", "reveal")
    if n > 1 and not accent(shots[-1]):
        last = [t for t in _text(shots[-1]).split() if _key(t)]
        hit = next((t for t in reversed(last) if _key(t) in FAILURE_WORDS | IMPACT_WORDS), None)
        at = _anchor(hit or last[-1]) if last else 0.0
        if free(starts[-1] + _local_time(shots[-1], at)):  # karma ending: cut on the impact, not on a button
            add(n - 1, "impact" if hit else "ding", at, "payoff impact" if hit else "payoff button")
    prev_set: object = None
    for i, s in enumerate(shots):
        if s.get("set") != prev_set and not any(str(c.get("name")) in AMBIENT_SFX for c in _sfx_list(s)):
            amb = _ambient_for(sets.get(str(s.get("set"))))
            if amb:
                _add_sfx(s, amb, 0.0, AMBIENT_GAIN_DB)
                changes.append(f"shot {i}: ambient {amb} bed at {AMBIENT_GAIN_DB:g} dB")
        prev_set = s.get("set")
        soft = s.get("transition") in SOFT_TRANSITIONS  # a fade is not a cut: never a whoosh (section 4 rule)
        real_cut = i > 0 and not soft and (s.get("set") != shots[i - 1].get("set")
                                           or s.get("transition") in WHIP_TRANSITIONS)
        has_whoosh = any(str(c.get("name")) in TRANSITION_SFX for c in _sfx_list(s))
        whip_counted = s.get("transition") in WHIP_TRANSITIONS  # its start is already an interrupt
        if real_cut and i != reveal and not has_whoosh and (whip_counted or free(starts[i])):
            _add_sfx(s, "whoosh", 0.0, SFX_GAIN_DB["whoosh"])
            if not whip_counted:
                events.append(starts[i])
            changes.append(f"shot {i}: sfx whoosh at 0 (real cut)")

    # budgeted: one accent per shot (doubter impact / failure low_hit), one punch, else a number pop
    for i, s in enumerate(shots):
        if i == reveal:
            continue
        text = _text(s)
        toks = [t for t in text.split() if _key(t)]
        if not accent(s) and i != n - 1:
            quotes = QUOTED_RE.findall(text)
            q_toks = [t for t in quotes[-1].split() if _key(t)] if quotes else []
            mock = next((t for t in toks if _key(t) in MOCK_WORDS), None)
            fail = next((t for t in toks if _key(t) in FAILURE_WORDS), None)
            cand = ("impact", q_toks[-1], "doubter punchline") if q_toks else (
                ("impact", mock, "doubter") if mock else (("low_hit", fail, "failure") if fail else None))
            if cand and cand[1] and free(starts[i] + _local_time(s, _anchor(cand[1]))):
                add(i, cand[0], _anchor(cand[1]), cand[2])
        cam = cams[i]
        actors = s.get("actors")
        busy = "shake_at" in cam or bool(s.get("fx")) or any(
            isinstance(a, dict) and a.get("action") in BIG_ACTIONS for a in (actors if isinstance(actors, list) else []))
        if "punch_at" not in cam and not busy and i != n - 1:
            word = _key_word(text, ("number", "superlative", "object"))
            if word:
                t = starts[i] + _local_time(s, _anchor(word))
                if free(t):
                    cam["punch_at"] = _anchor(word)
                    events.append(t)
                    changes.append(f"shot {i}: camera.punch_at {_anchor(word)} (+{PUNCH_SCALE:.0%}, {PUNCH_FRAMES} f)")
        if not accent(s) and i != n - 1:
            num = _key_word(text, ("number",))
            if num and free(starts[i] + _local_time(s, _anchor(num))):
                add(i, "pop", _anchor(num), "number")


def _caption_keywords(out: Json, texts: list[str], changes: list[str]) -> None:
    """At most one highlighted caption word per sentence: its number, else its key object.

    Keywords highlight everywhere they are spoken, so a candidate is taken only if no sentence containing it has a
    highlight yet.
    """
    cap = out.get("captions")
    if not isinstance(cap, dict):
        cap = {}
        out["captions"] = cap
    kw = cap.get("keywords")
    if not isinstance(kw, list):
        kw = []
        cap["keywords"] = kw
    sent_keys = [{_key(t) for t in text.split()} for text in texts]

    def lit(keys: set[str]) -> bool:
        return any(_key(str(k)) in keys for k in kw)

    for i, text in enumerate(texts):
        if lit(sent_keys[i]):
            continue
        toks = [t for t in text.split() if _key(t)]
        cands = [t for t in toks if _is_number(t) and not _is_year(t)] + [t for t in toks if _is_concrete(_key(t))]
        for word in cands:
            if any(lit(keys) for keys in sent_keys if _key(word) in keys):
                continue
            clean = re.sub(r"^[^\w]+|[^\w]+$", "", word)
            kw.append(clean)
            changes.append(f"captions.keywords += {clean!r} (shot {i})")
            break


def direct(spec: Json) -> Json:
    """Pure director pass; see direct_with_changes()."""
    return direct_with_changes(spec)[0]


def strip_hints(spec: Json) -> Json:
    """Copy of `spec` without the director hint keys the schema does not define yet (for spec.parse today)."""
    out = copy.deepcopy(spec)
    for s in _shots(out):
        for k in SHOT_HINT_KEYS:
            s.pop(k, None)
        cam = s.get("camera")
        if isinstance(cam, dict):
            for k in CAMERA_HINT_KEYS:
                cam.pop(k, None)
    return out


# ---------------------------------------------------------------- pacing gate (dead + overload)
SAMPLE_FPS = 12
ANALYSIS_W = 108
WINDOW_S = 0.5
CAPTION_BAND = (0.62, 0.78)
CAPTION_LUMA = 225
CAPTION_DARK = 60  # captions are bright fill with a black outline
CAPTION_CHANGE_FRAC = 0.02
VIS_DEAD = 0.004  # mean |frame diff| (0-1) below this = visually still
VIS_CHAOS = 0.08  # above this for > CHAOS_MAX_S = strobe / chaos
CHAOS_MAX_S = 1.5
SPIKE_ABS = 0.06
SPIKE_REL = 2.0
FLASH_JUMP = 0.2
AUDIO_SR = 8000
AUDIO_BLOCK_S = 0.05
SILENCE_DB = -50.0
SILENCE_MAX_S = 0.6
ONSET_DB = 10.0
ONSET_FLOOR_DB = -30.0
EVENT_MERGE_S = 0.25
MAX_EVENT_GAP_S = 3.5
MIN_EVENT_GAP_S = 1.2
STACK_S = 0.3
EVENTS_PER_10S = (4.0, 9.0)
DEAD_MAX_PCT = 5.0
OVERLOAD_MAX_PCT = 3.0
EVENT_SLACK = 1.5  # while overload only warns, a film may run this far above the event range (a strobe still fails)
OVERLOAD_BLOCKS = False  # user deferred overload/clutter work on 2026-11-25: measured and reported, never fails
LONGEST_DEAD_MAX_S = 1.5
BREATH_MIN_S = 1.0
MAX_SIMULTANEOUS_SFX = 2


@dataclass(frozen=True)
class PacingLimits:
    dead_max_pct: float
    events_per_10s: tuple[float, float]
    longest_dead_max_s: float
    max_event_gap_s: float


# long form breathes more than a Short (chapters, explanations) but never sits dead > 2 s (QA rule for long)
PACING_LIMITS: dict[str, PacingLimits] = {
    "short": PacingLimits(DEAD_MAX_PCT, EVENTS_PER_10S, LONGEST_DEAD_MAX_S, MAX_EVENT_GAP_S),
    "long": PacingLimits(8.0, (2.5, 9.0), 2.0, 4.5),
}


@dataclass(frozen=True)
class Window:
    start: float
    visual: float
    caption_change: bool
    dead: bool
    overload: bool
    reasons: tuple[str, ...]


@dataclass
class PacingReport:
    path: str
    duration: float
    windows: list[Window]
    events: list[float]
    dead_pct: float
    overload_pct: float
    longest_dead_s: float
    events_per_10s: float
    first_second_energy: float
    median_energy: float
    breathing_room: bool | None
    gates: list[Gate] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(g.passed for g in self.gates)

    def gate(self, name: str) -> Gate:
        for g in self.gates:
            if g.name == name:
                return g
        raise KeyError(f"no gate {name!r} in pacing report for {self.path}")

    def format(self) -> str:
        lines = [f"PACING {self.path} ({self.duration:.1f} s, {len(self.events)} events)"]
        lines += [f"  {'PASS' if g.passed else 'FAIL'} {g.name}: {g.detail}" for g in self.gates]
        lines.append(f"  => {'PASS' if self.passed else 'FAIL'}")
        return "\n".join(lines)


def _decode_gray(path: Path, w: int, h: int) -> np.ndarray:
    r = _run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf",
              f"fps={SAMPLE_FPS},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
             f"pacing: decode frames of {path}")
    buf = np.frombuffer(r.stdout, np.uint8)
    n = buf.size // (w * h)
    if n < 2:
        raise QAError(f"pacing: {path} decoded to {n} frame(s); need >= 2")
    return buf[:n * w * h].reshape(n, h, w).astype(np.int16)


def _decode_audio_db(path: Path) -> np.ndarray:
    r = _run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(AUDIO_SR), "-f", "s16le", "-"],
             f"pacing: decode audio of {path}")
    pcm = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768.0
    blk = int(AUDIO_SR * AUDIO_BLOCK_S)
    nb = pcm.size // blk
    if nb == 0:
        return np.zeros(0)
    rms = np.sqrt(np.mean(pcm[:nb * blk].reshape(nb, blk) ** 2, axis=1))
    return 20 * np.log10(rms + 1e-9)


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """[start, end) index runs where mask is True."""
    out: list[tuple[int, int]] = []
    start: int | None = None
    for i, v in enumerate(mask.tolist() + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append((start, i))
            start = None
    return out


def pacing(video_path: str | Path, spec_timing: SpecTiming | None = None, kind: str = "short") -> PacingReport:
    """Two-sided pacing gate on a rendered video: flags DEAD (boring) and OVERLOAD (cluttered) 0.5 s windows.

    kind 'long' uses the scaled long-form limits (PACING_LIMITS)."""
    if kind not in PACING_LIMITS:
        raise ValueError(f"unknown format kind {kind!r}; valid: {', '.join(PACING_LIMITS)}")
    lim = PACING_LIMITS[kind]
    p = _video(video_path)
    info = probe(p)
    dur = info.duration
    if dur <= 0:
        raise QAError(f"pacing: {p} has duration {dur}")
    w = ANALYSIS_W
    h = max(2, round(w * info.height / info.width / 2) * 2)
    frames = _decode_gray(p, w, h)
    nf = frames.shape[0]
    ft = np.arange(nf) / SAMPLE_FPS
    diff = np.zeros(nf)
    diff[1:] = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)) / 255.0
    luma = frames.mean(axis=(1, 2)) / 255.0
    g = frames[:, int(CAPTION_BAND[0] * h):int(CAPTION_BAND[1] * h), :]
    dark = g < CAPTION_DARK
    near = np.zeros_like(dark)
    near[:, 1:, :] |= dark[:, :-1, :]
    near[:, :-1, :] |= dark[:, 1:, :]
    near[:, :, 1:] |= dark[:, :, :-1]
    near[:, :, :-1] |= dark[:, :, 1:]
    band = (g > CAPTION_LUMA) & near  # bright pixels touching an outline = caption text, not white scenery
    cap = np.zeros(nf, dtype=bool)
    cap[1:] = (band[1:] ^ band[:-1]).mean(axis=(1, 2)) > CAPTION_CHANGE_FRAC
    cap[1:] &= np.abs(np.diff(luma)) < FLASH_JUMP / 2  # a flash or bright cut repaints the band; not a caption

    spikes, flashes = [], []
    for i in range(1, nf):
        base = float(np.median(diff[max(1, i - 12):i])) if i > 1 else 0.0
        if diff[i] > max(SPIKE_ABS, SPIKE_REL * base):
            spikes.append(float(ft[i]))
        if luma[i] - luma[i - 1] > FLASH_JUMP:
            flashes.append(float(ft[i]))

    db = _decode_audio_db(p) if info.has_audio else np.zeros(0)
    bt = np.arange(db.size) * AUDIO_BLOCK_S
    onsets = []
    win = int(1.0 / AUDIO_BLOCK_S)
    for j in range(1, db.size):
        base = float(np.median(db[max(0, j - win):j]))
        if db[j] > ONSET_FLOOR_DB and db[j] - base > ONSET_DB:
            onsets.append(float(bt[j]))
    events = _merge(spikes + flashes + onsets, EVENT_MERGE_S)

    nw = max(1, math.floor(dur / WINDOW_S + 0.5))
    wstart = np.arange(nw) * WINDOW_S
    widx = np.minimum((ft / WINDOW_S).astype(int), nw - 1)
    visual = np.array([float(diff[1:][widx[1:] == k].mean()) if np.any(widx[1:] == k) else 0.0 for k in range(nw)])
    capw = np.array([bool(np.any(cap[widx == k])) for k in range(nw)])
    reasons: list[list[str]] = [[] for _ in range(nw)]

    def mark(a: float, b: float, why: str) -> None:
        for k in range(nw):
            if wstart[k] < b and wstart[k] + WINDOW_S > a and why not in reasons[k]:
                reasons[k].append(why)

    for k in range(nw):
        if visual[k] < VIS_DEAD and not capw[k]:
            reasons[k].append("still")
    narration = list(spec_timing.speech) if spec_timing else [(0.0, dur)]
    silent_runs: list[tuple[float, float]] = []
    if db.size:
        silent_runs = [(a * AUDIO_BLOCK_S, b * AUDIO_BLOCK_S) for a, b in _runs(db < SILENCE_DB)]
    else:
        silent_runs = [(0.0, dur)]
    for a, b in silent_runs:
        for na, nb_ in narration:
            lo, hi = max(a, na), min(b, nb_)
            if hi - lo > SILENCE_MAX_S:
                mark(lo, hi, "silence")
    pts = [0.0] + events + [dur]
    for a, b in pairwise(pts):
        if b - a > lim.max_event_gap_s:
            mark(a + lim.max_event_gap_s, b, "no_event")
    dead = np.array([any(r in ("still", "silence", "no_event") for r in rs) for rs in reasons])

    over: list[list[str]] = [[] for _ in range(nw)]

    def omark(a: float, b: float, why: str) -> None:
        for k in range(nw):
            if wstart[k] < b and wstart[k] + WINDOW_S > a and why not in over[k]:
                over[k].append(why)

    for a, b in pairwise(events):
        if b - a < MIN_EVENT_GAP_S:
            omark(b, b + 1e-3, "close_events")
    span = min(10.0, dur)
    for k in range(nw):
        c = wstart[k] + WINDOW_S / 2
        lo = min(max(0.0, c - span / 2), dur - span)
        cnt = sum(1 for e in events if lo <= e < lo + span)
        if cnt * 10.0 / span > lim.events_per_10s[1]:
            over[k].append("dense")
    for a, b in _runs(visual > VIS_CHAOS):
        if (b - a) * WINDOW_S > CHAOS_MAX_S:
            omark(a * WINDOW_S, b * WINDOW_S, "chaos")
    cap_t = ft[cap].tolist()
    for f in flashes:
        near = [any(abs(t - f) <= STACK_S for t in ts) for ts in (cap_t, spikes, onsets)]
        if all(near):
            omark(f, f + 1e-3, "stacked")
    if spec_timing:
        sfx_t = [t for t, _ in spec_timing.sfx]
        for t in sfx_t:
            if sum(1 for u in sfx_t if t <= u < t + STACK_S) > MAX_SIMULTANEOUS_SFX:
                omark(t, t + STACK_S, "sfx_pileup")
    overload = np.array([bool(o) for o in over])
    windows = [Window(float(wstart[k]), round(float(visual[k]), 5), bool(capw[k]), bool(dead[k]), bool(overload[k]),
                      tuple(reasons[k] + over[k])) for k in range(nw)]

    dead_pct = 100.0 * float(dead.mean())
    overload_pct = 100.0 * float(overload.mean())
    longest = max(((b - a) for a, b in _runs(dead)), default=0) * WINDOW_S
    epm = len(events) * 10.0 / dur
    first = float(diff[1:][ft[1:] < 1.0].mean()) if np.any(ft[1:] < 1.0) else 0.0
    median = float(np.median(visual))
    breath: bool | None = None
    if spec_timing is not None and spec_timing.reveal_at is not None:
        r = spec_timing.reveal_at
        bp = [r] + [e for e in events if e > r] + [dur]
        breath = any(b - a >= BREATH_MIN_S for a, b in pairwise(bp))

    gates = [
        Gate("dead_time", dead_pct < lim.dead_max_pct, f"{dead_pct:.1f} % dead (< {lim.dead_max_pct:g} %)"),
        Gate("overload", overload_pct < OVERLOAD_MAX_PCT or not OVERLOAD_BLOCKS,
             f"{overload_pct:.1f} % overload (< {OVERLOAD_MAX_PCT:g} %)"
             + ("" if OVERLOAD_BLOCKS or overload_pct < OVERLOAD_MAX_PCT else "; WARN only (OVERLOAD_BLOCKS off)")),
        # too few events is a dead film and blocks; too many is overload, which only warns while OVERLOAD_BLOCKS is off
        Gate("event_rate", lim.events_per_10s[0] <= epm <= lim.events_per_10s[1] * (1.0 if OVERLOAD_BLOCKS else EVENT_SLACK),
             f"{epm:.1f} events/10 s (need {lim.events_per_10s[0]:g}-{lim.events_per_10s[1]:g})"
             + (f"; WARN only up to {lim.events_per_10s[1] * EVENT_SLACK:g} (OVERLOAD_BLOCKS off)"
                if lim.events_per_10s[1] < epm and not OVERLOAD_BLOCKS else "")),
        Gate("longest_dead", longest <= lim.longest_dead_max_s, f"{longest:.1f} s (<= {lim.longest_dead_max_s:g} s)"),
        Gate("hook_motion", first > median, f"first second {first:.4f} vs median {median:.4f}"),
    ]
    if breath is not None:
        gates.append(Gate("breathing_room", breath, f"{'a' if breath else 'no'} >= {BREATH_MIN_S:g} s hold after the "
                                                    "reveal"))
    return PacingReport(str(p), dur, windows, events, round(dead_pct, 2), round(overload_pct, 2), longest,
                        round(epm, 2), round(first, 5), round(median, 5), breath, gates)


boredom = pacing
BoredomReport = PacingReport
