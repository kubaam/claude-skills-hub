"""The brief: the only thing a writer (a person or any AI, however weak) authors for a film.

A brief holds facts with sources, a cast by role, places by kind, and one sentence per beat with choices from fixed
lists. Everything that needs craft (world coordinates, cameras, sets, looks, acting, props, timing, light, music)
is compiled from it by compose.py, so a small model that can fill a form produces the same film quality as a
strong one. Every validation error names its JSON path and says exactly how to fix it, so the error list can be
handed back to the writer verbatim.
"""

from __future__ import annotations

import difflib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from .dress import LOCATIONS

Json = dict[str, object]

FORMATS: tuple[str, ...] = ("short", "long")
STYLES: tuple[str, ...] = ("story", "explainer", "whatif")
BEATS: tuple[str, ...] = ("hook", "bridge", "setup", "doubt", "escalate", "rehook", "reveal", "payoff")
PLACES: tuple[str, ...] = tuple(p for p in LOCATIONS if p != "none")
# role -> look (wardrobe from figure.py); every role reads in 0.5 s by its silhouette feature
ROLES: dict[str, Json] = {
    "engineer": {"outfit": "vest_hivis", "headwear": "hardhat", "accessories": ["glasses"]},
    "worker": {"outfit": "overalls", "headwear": "cap"},
    "boss": {"outfit": "suit", "accessories": ["tie", "mustache"]},
    "scientist": {"outfit": "lab_coat", "accessories": ["glasses"], "hair": "curly"},
    "doctor": {"outfit": "lab_coat", "hair": "short"},
    "pilot": {"outfit": "uniform", "headwear": "cap"},
    "soldier": {"outfit": "uniform", "headwear": "helmet"},
    "police": {"outfit": "uniform", "headwear": "cap", "accessories": ["sunglasses"]},
    "chef": {"outfit": "tunic", "headwear": "chef_hat", "accessories": ["mustache"]},
    "farmer": {"outfit": "overalls", "headwear": "cowboy"},
    "king": {"outfit": "robe", "headwear": "crown", "accessories": ["beard"]},
    "knight": {"outfit": "armor", "headwear": "helmet"},
    "kid": {"outfit": "tshirt", "hair": "spiky", "proportions": "kid", "height": 1.2},
    "athlete": {"outfit": "tshirt", "headwear": "headband"},
    "reporter": {"outfit": "suit", "hair": "bob", "prop": "book"},
    "student": {"outfit": "hoodie", "accessories": ["backpack"], "hair": "short"},
    "inventor": {"outfit": "lab_coat", "accessories": ["glasses"], "hair": "spiky", "prop": "wrench"},
    "person": {"outfit": "tshirt", "hair": "short"},
    "woman": {"outfit": "dress", "hair": "ponytail"},
    "man": {"outfit": "hoodie", "hair": "short", "accessories": ["beard"]},
}
# the one action a character performs in a beat -> how compose acts it
DOES: tuple[str, ...] = ("stand", "talk", "explain", "point", "laugh", "mock", "think", "walk", "run", "pump", "work",
                         "cheer", "shocked", "scared", "sad", "angry", "shrug", "facepalm", "present", "wave", "fall",
                         "carry", "sneak", "celebrate", "salute", "phone", "kneel", "hide")
FEELS: tuple[str, ...] = ("neutral", "happy", "joy", "laugh", "sad", "cry", "angry", "furious", "surprised", "shocked",
                          "scared", "nervous", "thinking", "smirk", "confident", "bored", "tired", "love",
                          "embarrassed", "dizzy", "determined", "evil")
PROP_KINDS: tuple[str, ...] = ("counter", "gauge", "sign", "crack")  # crack: on the place's airliner, 1 = rips open
# big story objects a place may show (set catalogue types that read at a glance)
# test_pool = an open concrete water test tank (sets: "tank"); there is no storage tank/silo model
OBJECTS: tuple[str, ...] = ("airliner", "car", "truck", "bus", "boat", "sailboat", "train_car", "locomotive", "rocket",
                            "emus", "trophy", "snowman", "campfire", "bicycle", "baggage_cart", "traffic_light",
                            "flagpole", "windsock", "pipes", "barrel", "crate", "ladder", "bench", "tv", "laptop",
                            "sofa", "bed", "palm_tree", "pine_tree", "forest",
                            "storage_tank", "test_pool", "hangar", "control_tower", "tower_crane", "building", "castle_wall", "bank_vault",
                            "wind_turbine", "bridge", "tent", "cannon", "podium", "billboard", "pond", "river")
CUSTOM_SHAPES: tuple[str, ...] = ("box", "cylinder", "cone", "sphere")
CUSTOM_MAX_PARTS = 60
CUSTOM_MAX_SIZE_M = 40.0
LIGHTS: tuple[str, ...] = ("auto", "day", "golden", "overcast", "night", "studio")
ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
# repair mode: what small models write instead of the allowed word -> the allowed word
SYNONYMS: dict[str, str] = {
    # places
    "building": "town", "city": "town", "street": "town", "village": "town", "market": "town", "school": "office",
    "factory": "test_facility", "lab": "test_facility", "laboratory": "test_facility", "warehouse": "test_facility",
    "plant": "test_facility", "workshop": "test_facility", "airport": "airfield", "runway": "airfield",
    "house": "home", "kitchen": "home", "room": "home", "bedroom": "home", "forest": "nature", "park": "nature",
    "mountain": "nature", "jungle": "nature", "desert": "nature", "field": "farm", "ranch": "farm", "sea": "beach",
    "harbor": "beach", "harbour": "beach", "port": "beach", "ocean": "beach", "coast": "beach", "highway": "road",
    "seabed": "underwater", "seafloor": "underwater", "deep_sea": "underwater", "deepsea": "underwater",
    "trench": "underwater", "abyss": "underwater", "ocean_floor": "underwater", "sea_floor": "underwater",
    "reef": "underwater", "under_water": "underwater", "depths": "underwater", "deep": "underwater",
    # acting
    "watch": "stand", "look": "stand", "observe": "stand", "listen": "stand", "wait": "stand", "nod": "talk",
    "speak": "talk", "say": "talk", "tell": "talk", "ask": "talk", "argue": "angry", "yell": "angry",
    "shout": "angry", "smile": "cheer", "dance": "celebrate", "jump": "celebrate", "cry": "sad", "worry": "scared",
    "panic": "scared", "flee": "run", "escape": "run", "push": "work", "build": "work",
    "fix": "work", "repair": "work", "hammer": "work", "dig": "work", "lift": "carry", "hold": "present",
    "show": "present", "give": "present", "read": "think", "study": "think", "plan": "think", "wonder": "think",
    "doubt": "mock", "scoff": "mock", "tease": "mock", "giggle": "laugh", "call": "phone",
    "shoot": "point", "fire": "point", "aim": "point", "pour": "work", "cook": "work", "paint": "work",
    "write": "work", "search": "think", "drink": "present", "eat": "present", "throw": "point", "chase": "run",
    "march": "walk", "climb": "work", "swim": "run", "fight": "angry", "attack": "angry", "measure": "work",
    "test": "work", "experiment": "work", "inspect": "think", "smirk": "mock", "sigh": "sad", "faint": "fall",
    # feelings
    "proud": "confident", "calm": "neutral", "curious": "thinking", "afraid": "scared", "fear": "scared",
    "excited": "joy", "amazed": "surprised", "upset": "sad", "mad": "angry", "worried": "nervous",
    "smug": "smirk", "serious": "determined", "focused": "determined", "relieved": "happy",
    # roles
    "businessman": "boss", "ceo": "boss", "manager": "boss", "mayor": "boss", "official": "boss",
    "child": "kid", "boy": "kid", "girl": "kid", "professor": "scientist", "researcher": "scientist",
    "nurse": "doctor", "officer": "police", "detective": "police", "general": "soldier", "emperor": "king",
    "queen": "king", "captain": "pilot", "astronaut": "pilot", "cook": "chef", "mechanic": "worker",
    "driver": "worker", "builder": "worker", "teacher": "person", "citizen": "person", "lady": "woman",
    "guy": "man",
}
SHORT_BEATS = (7, 16)
LONG_MIN_BEATS = 60
MAX_CAST = 5
MAX_WORDS = 17


@dataclass(frozen=True)
class Source:
    url: str
    quote: str  # an exact phrase copied from the page (proves the fact is there)


@dataclass(frozen=True)
class Fact:
    claim: str
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class Prop:
    id: str
    kind: str
    label: str = ""
    value: float | None = None  # the state this beat ends in (counter number, gauge 0..1)
    on_word: str | None = None  # the word of the beat's text that triggers the change


@dataclass(frozen=True)
class Beat:
    beat: str
    text: str
    place: str
    who: tuple[str, ...]
    do: str
    feel: str
    other_do: str = "stand"
    other_feel: str = "neutral"
    prop: Prop | None = None
    light: str = "auto"
    chapter: str | None = None


@dataclass(frozen=True)
class Brief:
    title: str
    format: str
    style: str
    facts: tuple[Fact, ...]
    cast: dict[str, str]  # id -> role
    places: dict[str, str]  # id -> place kind
    objects: dict[str, tuple[str, ...]]  # place id -> big story objects (catalogue types or custom names)
    beats: tuple[Beat, ...]
    voice: str = "en-US-AndrewMultilingualNeural"
    repairs: tuple[str, ...] = ()
    custom: dict[str, tuple[dict[str, object], ...]] = field(default_factory=dict)  # name -> parts
    looks: dict[str, dict[str, object]] = field(default_factory=dict)  # place id -> designed look (clean_look)


# shortcut: module state set by parse(repair=True) (enum misses are mapped, not errors); not thread-safe, pass a context object if briefs are ever parsed concurrently
_REPAIRS: list[str] | None = None


@dataclass
class BriefErrors(ValueError):
    errors: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return "\n".join(self.errors)


def _choices(name: str, allowed: Sequence[str]) -> str:
    return f"use one of: {', '.join(allowed)}"


def _str(raw: Mapping[str, object], key: str, path: str, errs: list[str], required: bool = True) -> str:
    v = raw.get(key)
    if v is None:
        if required:
            errs.append(f"{path}.{key}: missing; add a string")
        return ""
    if not isinstance(v, str) or not v.strip():
        errs.append(f"{path}.{key}: must be a non-empty string, got {v!r}")
        return ""
    return v.strip()


def nearest(value: object, allowed: Sequence[str], default: str | None = None) -> str:
    """The allowed word a writer most likely meant: exact, synonym, close spelling, else the default."""
    v = str(value).strip().lower().replace(" ", "_").replace("-", "_")
    if v in allowed:
        return v
    syn = SYNONYMS.get(v)
    if syn in allowed:
        return str(syn)
    close = difflib.get_close_matches(v, list(allowed), n=1, cutoff=0.75)
    return close[0] if close else (default if default is not None else allowed[0])


def _enum(raw: Mapping[str, object], key: str, path: str, allowed: Sequence[str], errs: list[str],
          default: str | None = None) -> str:
    v = raw.get(key, default)
    if v is None:
        errs.append(f"{path}.{key}: missing; {_choices(key, allowed)}")
        return allowed[0]
    if v not in allowed:
        if _REPAIRS is not None and isinstance(v, str):
            fixed = nearest(v, allowed, default)
            _REPAIRS.append(f"{path}.{key}: {v!r} -> {fixed!r}")
            return fixed
        errs.append(f"{path}.{key}: {v!r} is not allowed; {_choices(key, allowed)}")
        return allowed[0]
    return str(v)


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"\s+", text.strip()) if w]


def _word_in(word: str, text: str) -> bool:
    key = re.sub(r"[^0-9a-z]", "", word.lower())
    return bool(key) and any(re.sub(r"[^0-9a-z]", "", w.lower()) == key for w in _words(text))


def _facts(raw: object, errs: list[str]) -> tuple[Fact, ...]:
    if not isinstance(raw, list) or not raw:
        errs.append("facts: missing; add 2-6 facts as [{\"claim\": ..., \"sources\": [{\"url\": ..., \"quote\": ...}, "
                    "{\"url\": ..., \"quote\": ...}]}]")
        return ()
    out: list[Fact] = []
    for i, f in enumerate(raw):
        p = f"facts[{i}]"
        if not isinstance(f, dict):
            errs.append(f"{p}: must be an object with claim and sources")
            continue
        claim = _str(f, "claim", p, errs)
        srcs = f.get("sources")
        if not isinstance(srcs, list) or (len(srcs) < 2 and not encyclopedia_only(srcs)):
            errs.append(f"{p}.sources: needs 2 sources from different websites, each {{\"url\", \"quote\"}}"
                        " (one exact quote from an encyclopedia article is enough)")
            srcs = srcs if isinstance(srcs, list) else []
        sources: list[Source] = []
        for j, s in enumerate(srcs):
            sp = f"{p}.sources[{j}]"
            if not isinstance(s, dict):
                errs.append(f"{sp}: must be {{\"url\": \"https://...\", \"quote\": \"exact words from that page\"}}")
                continue
            url = _str(s, "url", sp, errs)
            if url and not re.match(r"^https?://[^\s/]+\.[^\s/]+", url):
                errs.append(f"{sp}.url: {url!r} is not a web address; use the full https:// page URL")
            quote = _str(s, "quote", sp, errs)
            if quote and len(_words(quote)) < 4:
                errs.append(f"{sp}.quote: copy at least 4 consecutive words exactly as written on the page")
            sources.append(Source(url, quote))
        out.append(Fact(claim, tuple(sources)))
    return tuple(out)


def _custom(raw: object, errs: list[str]) -> dict[str, tuple[dict[str, object], ...]]:
    """Writer-designed objects: name -> validated parts (shape, size, at, color, rot)."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        errs.append("custom: must map an object name to {\"parts\": [...]}")
        return {}
    out: dict[str, tuple[dict[str, object], ...]] = {}
    for name, spec in raw.items():
        p = f"custom.{name}"
        if not ID_RE.match(str(name)) or name in OBJECTS:
            errs.append(f"{p}: name must be lower_snake_case and not a catalogue object")
            continue
        parts = spec.get("parts") if isinstance(spec, dict) else None
        if not isinstance(parts, list) or not 1 <= len(parts) <= CUSTOM_MAX_PARTS:
            errs.append(f"{p}.parts: a list of 1-{CUSTOM_MAX_PARTS} parts")
            continue
        good: list[dict[str, object]] = []
        for i, part in enumerate(parts):
            pp = f"{p}.parts[{i}]"
            if not isinstance(part, dict):
                errs.append(f"{pp}: must be an object with shape, size, at, color")
                continue
            shape = part.get("shape")
            if shape not in CUSTOM_SHAPES:
                if _REPAIRS is not None and isinstance(shape, str):
                    fixed = nearest({"cube": "box", "cuboid": "box", "rectangle": "box", "tube": "cylinder",
                                     "pipe": "cylinder", "disc": "cylinder", "ball": "sphere", "dome": "sphere",
                                     "pyramid": "cone", "roof": "cone"}.get(shape.lower(), shape), CUSTOM_SHAPES)
                    _REPAIRS.append(f"{pp}.shape: {shape!r} -> {fixed!r}")
                    shape = fixed
                else:
                    errs.append(f"{pp}.shape: {shape!r} is not allowed; use one of: {', '.join(CUSTOM_SHAPES)}")
                    continue
            vecs: dict[str, list[float]] = {}
            for key, default in (("size", None), ("at", [0.0, 0.0, 0.0]), ("rot", [0.0, 0.0, 0.0])):
                v = part.get(key, default)
                if (not isinstance(v, list) or len(v) != 3
                        or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in v)):
                    errs.append(f"{pp}.{key}: three numbers [x, y, z]")
                    v = [1.0, 1.0, 1.0]
                vecs[key] = [float(x) for x in v]
            if any(not 0.02 <= x <= CUSTOM_MAX_SIZE_M for x in vecs["size"]):
                errs.append(f"{pp}.size: each side is 0.02-{CUSTOM_MAX_SIZE_M:g} metres, got {vecs['size']}")
            if any(abs(x) > CUSTOM_MAX_SIZE_M for x in vecs["at"]) or vecs["at"][2] < -0.5:
                errs.append(f"{pp}.at: metres from the object's base centre (z >= 0), got {vecs['at']}")
            color = part.get("color", "#b8ab94")
            if not isinstance(color, str) or not re.match(r"^#[0-9a-fA-F]{6}$", color):
                errs.append(f"{pp}.color: a hex colour like \"#8a5a3c\"")
                color = "#b8ab94"
            good.append({"shape": shape, "size": vecs["size"], "at": vecs["at"], "rot": vecs["rot"], "color": color})
        if good:
            top = max(float(g["at"][2]) + float(g["size"][2]) for g in good)  # type: ignore[index]
            if top < 0.3:
                errs.append(f"{p}: the object is {top:.2f} m tall; build it at real size in metres")
            out[str(name)] = tuple(good)
    return out


def _prop(raw: object, path: str, text: str, errs: list[str]) -> Prop | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        errs.append(f"{path}: must be an object {{\"id\", \"kind\", \"label\", \"value\", \"on_word\"}} or left out")
        return None
    pid = _str(raw, "id", path, errs)
    if pid and not ID_RE.match(pid):
        errs.append(f"{path}.id: {pid!r} must be lower_snake_case (a-z, 0-9, _), max 24 chars")
    kind = _enum(raw, "kind", path, PROP_KINDS, errs)
    label = raw.get("label", "")
    if not isinstance(label, str) or len(label) > 16:
        errs.append(f"{path}.label: a short upper-case label (<= 16 chars) such as \"CYCLES\"")
        label = ""
    value = raw.get("value")
    if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
        errs.append(f"{path}.value: must be a number (counter: the number shown; gauge: 0 to 1)")
        value = None
    on_word = raw.get("on_word")
    if on_word is not None:
        if not isinstance(on_word, str) or not _word_in(on_word, text):
            spoken_numbers = [w.strip(".,;:!?\"'") for w in _words(text) if any(c.isdigit() for c in w)]
            if _REPAIRS is not None and spoken_numbers:
                _REPAIRS.append(f"{path}.on_word: {on_word!r} -> {spoken_numbers[-1]!r} (the beat's number)")
                on_word = spoken_numbers[-1]
            elif _REPAIRS is not None:
                _REPAIRS.append(f"{path}.on_word: {on_word!r} dropped (not in the text): the prop changes on the cut")
                on_word = None
            else:
                errs.append(f"{path}.on_word: {on_word!r} is not a word of this beat's text; pick the word on which "
                            "the prop changes (usually its number)")
                on_word = None
    if kind in ("gauge", "crack") and isinstance(value, (int, float)) and not 0 <= value <= 1:
        errs.append(f"{path}.value: a {kind} value is 0 to 1, got {value}")
    if kind == "sign" and not label:
        errs.append(f"{path}.label: a sign needs its text in label (<= 16 chars)")
    return Prop(pid, kind, str(label).upper(), None if value is None else float(value), on_word)


def parse(raw: object, repair: bool = False) -> Brief:
    """Validate a brief (dict). Raises BriefErrors listing every problem with its path and its fix.

    repair: map a wrong choice (place kind, role, do, feel, object, unknown place or cast id) to the nearest
    allowed one and record it in Brief.repairs instead of failing; text and structure errors still fail."""
    global _REPAIRS
    _REPAIRS = [] if repair else None
    try:
        b = _parse(raw)
        return Brief(**{**b.__dict__, "repairs": tuple(_REPAIRS or ())})
    finally:
        _REPAIRS = None


def _parse(raw: object) -> Brief:
    errs: list[str] = []
    if not isinstance(raw, dict):
        raise BriefErrors(["brief: must be a JSON object"])
    title = _str(raw, "title", "brief", errs)
    if title and len(title) > 70:
        errs.append("brief.title: keep it under 70 characters")
    fmt = _enum(raw, "format", "brief", FORMATS, errs, "short")
    style = _enum(raw, "style", "brief", STYLES, errs, "story")
    # an invented story (auto.PARABLE) states nothing about the real world: it has no facts to prove
    facts = () if raw.get("fiction") is True and not raw.get("facts") else _facts(raw.get("facts"), errs)

    custom = _custom(raw.get("custom"), errs)
    cast_raw = raw.get("cast")
    cast: dict[str, str] = {}
    if not isinstance(cast_raw, dict) or not cast_raw:
        errs.append(f"cast: missing; map each character id to a role, e.g. {{\"hero\": \"engineer\", \"boss\": \"boss\"}}; "
                    f"roles: {', '.join(ROLES)}")
    else:
        if len(cast_raw) > MAX_CAST:
            errs.append(f"cast: at most {MAX_CAST} characters (viewers track 2-3)")
        for cid, role in cast_raw.items():
            if not ID_RE.match(str(cid)):
                errs.append(f"cast.{cid}: ids are lower_snake_case (a-z, 0-9, _), max 24 chars")
            if role not in ROLES:
                if _REPAIRS is not None and isinstance(role, str):
                    fixed = nearest(role, list(ROLES), "person")
                    _REPAIRS.append(f"cast.{cid}: {role!r} -> {fixed!r}")
                    role = fixed
                else:
                    errs.append(f"cast.{cid}: role {role!r} is not allowed; use one of: {', '.join(ROLES)}")
            cast[str(cid)] = str(role) if role in ROLES else "person"

    places_raw = raw.get("places")
    places: dict[str, str] = {}
    objects: dict[str, tuple[str, ...]] = {}
    if not isinstance(places_raw, dict) or not places_raw:
        errs.append(f"places: missing; map each place id to a kind, e.g. {{\"lab\": {{\"kind\": \"test_facility\", "
                    f"\"objects\": [\"airliner\"]}}}}; kinds: {', '.join(PLACES)}")
    else:
        for pid, spec in places_raw.items():
            p = f"places.{pid}"
            if not ID_RE.match(str(pid)):
                errs.append(f"{p}: ids are lower_snake_case (a-z, 0-9, _), max 24 chars")
            if isinstance(spec, str):
                spec = {"kind": spec}
            if not isinstance(spec, dict):
                errs.append(f"{p}: must be {{\"kind\": one of {', '.join(PLACES)}, \"objects\": [...]}}")
                continue
            places[str(pid)] = _enum(spec, "kind", p, PLACES, errs)
            objs = spec.get("objects", [])
            if not isinstance(objs, list) or len(objs) > 4:
                errs.append(f"{p}.objects: a list of 0-4 big story objects; use: {', '.join(OBJECTS)}")
                objs = []
            bad = [o for o in objs if o not in OBJECTS and o not in custom]
            if bad and _REPAIRS is not None:
                _REPAIRS.append(f"{p}.objects: dropped {bad}")
            elif bad:
                errs.append(f"{p}.objects: {bad} not allowed; use: {', '.join(OBJECTS)}")
            objects[str(pid)] = tuple(str(o) for o in objs if o in OBJECTS or o in custom)

    beats_raw = raw.get("beats")
    beats: list[Beat] = []
    if not isinstance(beats_raw, list) or not beats_raw:
        errs.append("beats: missing; one object per sentence of narration, in order")
        beats_raw = []
    lo, hi = SHORT_BEATS
    if fmt == "short" and beats_raw and not lo <= len(beats_raw) <= hi:
        errs.append(f"beats: a short has {lo}-{hi} beats (~105 words), got {len(beats_raw)}")
    if fmt == "long" and len(beats_raw) < LONG_MIN_BEATS:
        errs.append(f"beats: a long video needs >= {LONG_MIN_BEATS} beats (8+ minutes), got {len(beats_raw)}")
    for i, b in enumerate(beats_raw):
        p = f"beats[{i}]"
        if not isinstance(b, dict):
            errs.append(f"{p}: must be an object")
            continue
        text = _str(b, "text", p, errs)
        n = len(_words(text))
        if text and n > MAX_WORDS:
            errs.append(f"{p}.text: {n} words; one sentence of at most {MAX_WORDS} words (split it into two beats)")
        beat = _enum(b, "beat", p, BEATS, errs)
        place = _str(b, "place", p, errs)
        if place and places and place not in places:
            if _REPAIRS is not None:
                fixed = nearest(place, list(places))
                _REPAIRS.append(f"{p}.place: {place!r} -> {fixed!r}")
                place = fixed
            else:
                errs.append(f"{p}.place: {place!r} is not in places; use one of: {', '.join(places)}")
        who_raw = b.get("who", [])
        who = tuple(str(w) for w in who_raw) if isinstance(who_raw, list) else ()
        if not isinstance(who_raw, list) or len(who) > 2:
            errs.append(f"{p}.who: a list of 0-2 cast ids on screen (first = the one acting)")
        if _REPAIRS is not None and cast and any(w not in cast for w in who):
            _REPAIRS.append(f"{p}.who: dropped {[w for w in who if w not in cast]} (not in cast)")
            who = tuple(w for w in who if w in cast)
        for w in who:
            if cast and w not in cast:
                errs.append(f"{p}.who: {w!r} is not in cast; use: {', '.join(cast)}")
        do = _enum(b, "do", p, DOES, errs, "stand")
        feel = _enum(b, "feel", p, FEELS, errs, "neutral")
        other_do = _enum(b, "other_do", p, DOES, errs, "stand")
        other_feel = _enum(b, "other_feel", p, FEELS, errs, "neutral")
        light = _enum(b, "light", p, LIGHTS, errs, "auto")
        chapter = b.get("chapter")
        if chapter is not None and (not isinstance(chapter, str) or not chapter.strip()):
            errs.append(f"{p}.chapter: a chapter title string, or leave it out")
            chapter = None
        if fmt == "long" and i == 0 and not chapter:
            errs.append(f"{p}.chapter: a long video opens a chapter on its first beat; add \"chapter\": \"<title>\"")
        beats.append(Beat(beat, text, place, who, do, feel, other_do, other_feel,
                          _prop(b.get("prop"), f"{p}.prop", text, errs), light, chapter))
    if beats and beats[0].place in places and not objects.get(beats[0].place):
        errs.append(f"places.{beats[0].place}.objects: the hook's place shows nothing; add the object the story is "
                    f"about (the thing the hook names): one of {', '.join(OBJECTS)}; or design it under "
                    "\"custom\" and list its name here")
    if beats and beats[0].beat != "hook":
        errs.append("beats[0].beat: the first beat must be \"hook\"")
    if style == "story" and beats and not any(b.beat == "reveal" for b in beats):
        errs.append("beats: a story needs one beat \"reveal\" whose text starts with \"You see,\"")
    for i, b in enumerate(beats):
        if b.beat == "reveal" and style == "story" and not b.text.lower().startswith(("you see,", "well,")):
            errs.append(f"beats[{i}].text: a reveal starts with \"You see,\" followed by one plain true sentence")
    kinds: dict[str, str] = {}
    counts: dict[str, float] = {}
    for i, b in enumerate(beats):
        if b.prop is None:
            continue
        if kinds.setdefault(b.prop.id, b.prop.kind) != b.prop.kind:
            errs.append(f"beats[{i}].prop: {b.prop.id!r} was a {kinds[b.prop.id]} earlier; one id = one kind")
        if b.prop.kind == "counter" and b.prop.value is not None:
            # a counter counts one thing up (live run: one ROUNDS counter went 10000 -> 9860 -> 986 "kills")
            if b.prop.value < counts.get(b.prop.id, float("-inf")):
                errs.append(f"beats[{i}].prop.value: counter {b.prop.id!r} goes down to {b.prop.value:g}; a counter "
                            "only counts up; use a new prop id and label for a different quantity")
            counts[b.prop.id] = max(b.prop.value, counts.get(b.prop.id, float("-inf")))
        if b.prop.kind == "crack" and "airliner" not in objects.get(b.place, ()):
            errs.append(f"beats[{i}].prop: a crack grows on an airliner; add \"airliner\" to places.{b.place}.objects")
        if b.prop.kind != "sign" and b.prop.value is not None and b.prop.on_word is None and _REPAIRS is not None:
            last = _words(b.text)[-1].strip(".,;:!?\"'”")
            beats[i] = Beat(**{**b.__dict__, "prop": Prop(**{**b.prop.__dict__, "on_word": last})})
            _REPAIRS.append(f"beats[{i}].prop.on_word: none -> {last!r} (the last word)")
        elif b.prop.kind != "sign" and b.prop.value is not None and b.prop.on_word is None:
            errs.append(f"beats[{i}].prop.on_word: say on which word of the text the {b.prop.kind} changes")
    voice = raw.get("voice", "en-US-AndrewMultilingualNeural")
    if not isinstance(voice, str) or not re.match(r"^[a-z]{2}-[A-Z]{2}-\w+Neural$", voice):
        errs.append("brief.voice: an edge-tts voice such as \"en-US-AndrewMultilingualNeural\"")
        voice = "en-US-AndrewMultilingualNeural"
    if errs:
        raise BriefErrors(errs)
    looks: dict[str, dict[str, object]] = {}
    for pid, spec in (raw.get("places") or {}).items() if isinstance(raw.get("places"), dict) else ():
        look = clean_look(spec.get("look")) if isinstance(spec, dict) else None
        if look is not None and str(pid) in places:
            looks[str(pid)] = look
    return Brief(title, fmt, style, facts, cast, places, objects, tuple(beats), voice, custom=custom, looks=looks)


def load(path: str | Path, repair: bool = False) -> Brief:
    try:
        raw = json.loads(Path(path).read_text("utf-8"))
    except json.JSONDecodeError as exc:
        raise BriefErrors([f"brief: not valid JSON ({exc.msg} at line {exc.lineno} column {exc.colno})"]) from exc
    return parse(raw, repair)


LOOK_COLORS: tuple[str, ...] = ("sky_top", "sky_horizon", "ground", "ground2")
LOOK_NUMBERS: dict[str, tuple[float, float, float]] = {  # field -> (min, max, default)
    # floors from a rendered film: at light 0.2 and 25 m haze the deep sea was 99 % one flat colour and the
    # story object could not be seen. A dark place keeps its dark sky; its subject stays lit and in view.
    "light": (0.5, 1.0, 0.8), "haze_m": (60.0, 400.0, 250.0), "sun_height": (5.0, 88.0, 50.0)}
LOOK_FLAGS: dict[str, bool] = {"hills": False, "clouds": False, "scenery": False, "people": True, "floating": False}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def clean_look(v: object) -> dict[str, object] | None:
    """A place look with every field present and in range, or None when a colour is missing or malformed.

    The look is what a model designs for one place: sky and ground colours, how bright and how hazy it is, and
    what can exist there. Any setting (deep sea, open ocean, ice, desert night, space) is such a look."""
    if not isinstance(v, dict):
        return None
    out: dict[str, object] = {}
    for k in LOOK_COLORS:
        c = v.get(k)
        if not isinstance(c, str) or not HEX_RE.match(c):
            return None
        out[k] = c.lower()
    for k, (lo, hi, default) in LOOK_NUMBERS.items():
        n = v.get(k)
        out[k] = min(hi, max(lo, float(n))) if isinstance(n, (int, float)) and not isinstance(n, bool) else default
    for k, default in LOOK_FLAGS.items():
        out[k] = v[k] if isinstance(v.get(k), bool) else default
    return out


ENCYCLOPEDIAS: tuple[str, ...] = ("wikipedia.org",)


def is_encyclopedia(url: str) -> bool:
    host = (re.sub(r"^https?://", "", url).split("/")[0]).lower()
    return any(host == site or host.endswith("." + site) for site in ENCYCLOPEDIAS)


def encyclopedia_only(srcs: object) -> bool:
    """One source that is an exact quote from an encyclopedia article. Measured on live articles: of 93 number
    sentences only 2 were restated word for word by another readable website, so a second site is preferred but a
    verbatim encyclopedia sentence that names its subject also counts as a fact."""
    return (isinstance(srcs, list) and len(srcs) == 1 and isinstance(srcs[0], dict)
            and is_encyclopedia(str(srcs[0].get("url", ""))))


def form() -> str:
    """The fill-in form a writer model receives: every field, its allowed values and the beat rules."""
    lines = [
        "Fill this JSON brief. Use ONLY the listed values. Output JSON only.",
        "{",
        '  "title": "<= 70 chars, the curiosity question or claim",',
        f'  "format": "short" (7-12 beats, ~105 words) | "long" (>= {LONG_MIN_BEATS} beats with chapters),',
        f'  "style": {" | ".join(STYLES)},',
        '  "facts": [{"claim": "one checkable fact", "sources": [{"url": "https://page", "quote": "4+ exact words'
        ' copied from that page"}, {"url": "https://other-site", "quote": "..."}]}],',
        f'  "cast": {{"<id>": "<role>"}}  roles: {", ".join(ROLES)},',
        f'  "places": {{"<id>": {{"kind": "<kind>", "objects": [0-4 of: {", ".join(OBJECTS)}]}}}}  kinds: {", ".join(PLACES)},',
        '  "custom": {"<name>": {"parts": [{"shape": "box|cylinder|cone|sphere", "size": [x, y, z], "at": [x, y, z],'
        ' "color": "#rrggbb"}]}}  (ONLY when the story needs an object the list above lacks: build it from 3-15'
        ' parts at real size in metres; size = full width, depth, height; a cylinder/cone uses x as its diameter;'
        ' "at" = the part\'s base centre, z up; then put <name> into a place\'s objects),',
        '  "beats": [{',
        f'     "beat": {" | ".join(BEATS)},',
        f'     "text": "ONE spoken sentence, 8-{MAX_WORDS} words (a 3-6 word punch is fine)",',
        '     "place": "<a places id>", "who": ["<cast id acting>", "<optional second cast id>"],',
        f'     "do": {" | ".join(DOES)},',
        f'     "feel": {" | ".join(FEELS)},',
        '     "other_do": (what the second character does), "other_feel": (their feeling),',
        f'     "prop": {{"id": "snake_id", "kind": {" | ".join(PROP_KINDS)}, "label": "CYCLES", "value": 3057, '
        '"on_word": "3,057"}} (optional: a story object whose state changes on a word; crack = 0..1 on the'
        ' airliner, 1 rips it open),',
        f'     "light": {" | ".join(LIGHTS)}, "chapter": "<title>" (long only: starts a chapter)',
        "  }]",
        "}",
        "Beat order: hook -> (bridge) -> setup -> doubt -> escalate x2-3 -> reveal -> payoff.",
        "hook: 5-18 words, a statement: \"A <role> <odd act on an object>, but ...\" or \"If you <act>, <extreme"
        " result>\". Never a question; never start with How/What/Why/Imagine/Did you/Ever/So/Today.",
        "doubt: someone mocks the idea in a quote (\"...\", max 14 words).",
        "escalate: start with Then/So/Now/Finally and climb a number on the same object (a thousand -> two"
        " thousand -> 3,057); show it with the same prop id.",
        "reveal: starts with \"You see,\" + one plain true sentence; payoff: the last sentence, a visible image,"
        " <= 25 words, no moral, no call to action.",
        "No years (say \"back then\"), no questions to the viewer, no channel intro, at least 2 specific numbers.",
        "Every fact in the text must appear in facts with two sources.",
        "Show what the story is ABOUT: put it in places.objects (emus for an emu story, an airliner for a plane"
        " story) and pick the place kind that matches the real location (a wheat farm is farm, not road).",
    ]
    return "\n".join(lines)
