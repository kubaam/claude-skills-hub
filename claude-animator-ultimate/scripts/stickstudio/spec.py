"""Film spec: load, validate (JSON Schema + references) and resolve defaults into typed objects.

The schema lives in schema/film.schema.json. Validation uses the `jsonschema` package when installed, otherwise
`_mini_validate`, which interprets the same schema file (the keyword subset the schema uses), so both paths apply
identical rules. Every error carries a field path such as ``shots[1].actors[0].pose``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .figure import EXPRESSIONS, Look
from .poses import POSES, resolve_pose

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schema" / "film.schema.json"
WORD_PREFIX = "word:"
MOVING_ACTIONS: tuple[str, ...] = ("walk", "run", "sneak")

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]
Json = dict[str, object]
Time = float | str  # seconds from the shot start, or "word:<text>"
PoseRef = str | dict[str, float | str]


class SpecError(ValueError):
    """Invalid film spec. `errors` holds every (path, message) found; `path` is the first one's path."""

    def __init__(self, errors: list[tuple[str, str]]) -> None:
        self.errors = errors
        self.path = errors[0][0] if errors else ""
        super().__init__("; ".join(f"{p or '<root>'}: {m}" for p, m in errors))


@dataclass(frozen=True)
class Format:
    width: int = 1080
    height: int = 1920
    fps: int = 30


@dataclass(frozen=True)
class VoiceSpec:
    enabled: bool = True
    voice: str = "en-US-AndrewMultilingualNeural"
    rate: str = "+8%"


@dataclass(frozen=True)
class MusicSpec:
    enabled: bool = True
    mood: str = "curious"
    stop_at_shot: int | None = None
    seed: int = 0


@dataclass(frozen=True)
class CaptionSpec:
    enabled: bool = True
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class CastMember:
    id: str
    look: Look
    height: float = 1.8


@dataclass(frozen=True)
class SetSpec:
    id: str
    world: Json
    items: tuple[Json, ...]


@dataclass(frozen=True)
class Key:
    at: Time
    pose: PoseRef | None = None
    expr: str | None = None


@dataclass(frozen=True)
class ActorShot:
    id: str
    at: Vec2
    facing: str = "auto"
    pose: PoseRef = "stand"
    expr: str = "neutral"
    action: str = "none"
    to: Vec2 | None = None
    keys: tuple[Key, ...] = ()


@dataclass(frozen=True)
class CameraSpec:
    type: str
    look_at: str | Vec3 | None = None
    from_: Vec3 | None = None
    move: str | None = None
    lens: float | None = None
    roll: float | None = None
    dof: bool | None = None
    shake_at: Time | None = None
    punch_at: Time | None = None
    continue_: bool = False  # continue the previous shot's camera path (no cut)


@dataclass(frozen=True)
class SfxCue:
    name: str
    at: Time
    gain_db: float = 0.0


@dataclass(frozen=True)
class FxCue:
    type: str
    at: Time


@dataclass(frozen=True)
class Shot:
    index: int
    text: str
    set: str
    camera: CameraSpec
    light: str | None = None
    actors: tuple[ActorShot, ...] = ()
    sfx: tuple[SfxCue, ...] = ()
    fx: tuple[FxCue, ...] = ()
    transition: str = "cut"
    duration: float | None = None
    split_at_word: str | None = None  # director hint; plan.py cuts in (lens x1.35) on this word in long shots


@dataclass(frozen=True)
class Film:
    title: str
    format: Format
    quality: str
    style: str
    voice: VoiceSpec
    music: MusicSpec
    captions: CaptionSpec
    cast: dict[str, CastMember]
    sets: dict[str, SetSpec]
    shots: tuple[Shot, ...]

    @property
    def narration(self) -> str:
        return " ".join(s.text.strip() for s in self.shots)


# ---------------------------------------------------------------- schema validation
def load_schema() -> Json:
    data = json.loads(SCHEMA_PATH.read_text("utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"schema {SCHEMA_PATH} is not a JSON object")
    return data


def _fmt_path(parts: list[str | int]) -> str:
    out = ""
    for p in parts:
        out += f"[{p}]" if isinstance(p, int) else (f".{p}" if out else str(p))
    return out


_TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,), "array": (list,), "string": (str,), "boolean": (bool,), "integer": (int,),
    "number": (int, float), "null": (type(None),),
}


def _is_type(v: object, t: str) -> bool:
    if t in ("integer", "number") and isinstance(v, bool):
        return False
    if t == "integer" and isinstance(v, float):
        return v.is_integer()
    return isinstance(v, _TYPES[t])


def _mini_validate(v: object, s: Json, root: Json, path: list[str | int]) -> Iterator[tuple[str, str]]:
    """Validate `v` against the keyword subset used by film.schema.json (draft 2020-12 semantics)."""
    if "$ref" in s:
        ref = str(s["$ref"])
        if not ref.startswith("#/$defs/"):
            raise RuntimeError(f"unsupported $ref {ref!r} in schema")
        defs = root["$defs"]
        assert isinstance(defs, dict)
        yield from _mini_validate(v, defs[ref.removeprefix("#/$defs/")], root, path)
    p = _fmt_path(path)
    if "anyOf" in s:
        branches = s["anyOf"]
        assert isinstance(branches, list)
        if not any(not list(_mini_validate(v, b, root, path)) for b in branches):
            yield p, f"{v!r} does not match any allowed form"
            return
    if "type" in s:
        types = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_is_type(v, str(t)) for t in types):
            yield p, f"{v!r} is not of type {' or '.join(map(repr, types))}"
            return
    if "enum" in s:
        allowed = s["enum"]
        assert isinstance(allowed, list)
        if v not in allowed:
            yield p, f"{v!r} is not one of {allowed}"
    if isinstance(v, str):
        if "minLength" in s and len(v) < int(s["minLength"]):  # type: ignore[call-overload]
            yield p, f"{v!r} is too short"
        if "pattern" in s and not re.search(str(s["pattern"]), v):
            yield p, f"{v!r} does not match {s['pattern']!r}"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in s and v < float(s["minimum"]):  # type: ignore[arg-type]
            yield p, f"{v!r} is less than the minimum of {s['minimum']}"
        if "maximum" in s and v > float(s["maximum"]):  # type: ignore[arg-type]
            yield p, f"{v!r} is greater than the maximum of {s['maximum']}"
        if "exclusiveMinimum" in s and v <= float(s["exclusiveMinimum"]):  # type: ignore[arg-type]
            yield p, f"{v!r} is less than or equal to the minimum of {s['exclusiveMinimum']}"
    if isinstance(v, list):
        if "minItems" in s and len(v) < int(s["minItems"]):  # type: ignore[call-overload]
            yield p, f"{v!r} should have at least {s['minItems']} items"
        if "maxItems" in s and len(v) > int(s["maxItems"]):  # type: ignore[call-overload]
            yield p, f"{v!r} should have at most {s['maxItems']} items"
        if isinstance(s.get("items"), dict):
            for i, item in enumerate(v):
                yield from _mini_validate(item, s["items"], root, path + [i])  # type: ignore[arg-type]
    if isinstance(v, dict):
        props = s.get("properties", {})
        assert isinstance(props, dict)
        for k in s.get("required", []):  # type: ignore[attr-defined]
            if k not in v:
                yield p, f"{k!r} is a required property"
        if "minProperties" in s and len(v) < int(s["minProperties"]):  # type: ignore[call-overload]
            yield p, f"{v!r} should be non-empty"
        extra = s.get("additionalProperties", True)
        for k, item in v.items():
            if isinstance(s.get("propertyNames"), dict):
                for _, msg in _mini_validate(k, s["propertyNames"], root, path + [k]):  # type: ignore[arg-type]
                    yield p, msg
            if k in props:
                yield from _mini_validate(item, props[k], root, path + [k])
            elif extra is False:
                yield p, f"Additional properties are not allowed ({k!r} was unexpected)"
            elif isinstance(extra, dict):
                yield from _mini_validate(item, extra, root, path + [k])


def schema_errors(data: object) -> list[tuple[str, str]]:
    """(path, message) for every schema violation, sorted by path."""
    schema = load_schema()
    try:
        import jsonschema
    except ImportError:
        return sorted(set(_mini_validate(data, schema, schema, [])))
    validator = jsonschema.Draft202012Validator(schema)
    return sorted({(_fmt_path(list(e.absolute_path)), e.message) for e in validator.iter_errors(data)})


# ---------------------------------------------------------------- reference checks + resolution
def word_key(text: str) -> str:
    """Normalised word for anchor matching: lowercase letters/digits only."""
    return re.sub(r"[^0-9a-z]+", "", text.lower())


def _vec2(v: object) -> Vec2:
    a = list(v)  # type: ignore[call-overload]
    return (float(a[0]), float(a[1]))


def _vec3(v: object) -> Vec3:
    a = list(v)  # type: ignore[call-overload]
    return (float(a[0]), float(a[1]), float(a[2]))


def _sfx_names() -> set[str] | None:
    try:
        from .sfx import REGISTRY
    except ImportError:
        return None
    return set(REGISTRY)


def _check_time(t: object, words: set[str], path: str, errs: list[tuple[str, str]]) -> None:
    if isinstance(t, str) and word_key(t.removeprefix(WORD_PREFIX)) not in words:
        errs.append((path, f"anchor {t!r} names no word of this shot's text"))


def _check_pose(p: object, path: str, errs: list[tuple[str, str]]) -> None:
    if isinstance(p, str) and p not in POSES:
        errs.append((path, f"unknown pose {p!r}; known: {', '.join(POSES)}"))
        return
    if isinstance(p, dict) and isinstance(p.get("base"), str) and p["base"] not in POSES:
        errs.append((path + ".base", f"unknown pose {p['base']!r}; known: {', '.join(POSES)}"))
        return
    try:
        resolve_pose(p)  # type: ignore[arg-type]
    except (ValueError, TypeError) as exc:
        errs.append((path, str(exc)))


def _check_expr(e: object, path: str, errs: list[tuple[str, str]]) -> None:
    if e is not None and e not in EXPRESSIONS:
        errs.append((path, f"unknown expression {e!r}; known: {', '.join(EXPRESSIONS)}"))


def reference_errors(d: Json) -> list[tuple[str, str]]:
    """Cross-reference checks the schema cannot express (ids, names, anchors)."""
    errs: list[tuple[str, str]] = []
    cast = d["cast"]
    sets = d["sets"]
    shots = d["shots"]
    assert isinstance(cast, dict) and isinstance(sets, dict) and isinstance(shots, list)
    for cid, member in cast.items():
        try:
            Look.from_spec({"style": "cartoon"} | dict(member["look"]))
        except ValueError as exc:
            errs.append((f"cast.{cid}.look", str(exc)))
    sfx_names = _sfx_names()
    for i, shot in enumerate(shots):
        sp = f"shots[{i}]"
        if shot["set"] not in sets:
            errs.append((f"{sp}.set", f"unknown set {shot['set']!r}; known: {', '.join(sets)}"))
        words = {word_key(w) for w in str(shot["text"]).split()} - {""}
        ids: list[str] = []
        for j, actor in enumerate(shot.get("actors", [])):
            ap = f"{sp}.actors[{j}]"
            aid = actor["id"]
            if aid not in cast:
                errs.append((f"{ap}.id", f"unknown cast id {aid!r}; known: {', '.join(cast)}"))
            if aid in ids:
                errs.append((f"{ap}.id", f"actor {aid!r} appears twice in this shot"))
            ids.append(aid)
            if "pose" in actor:
                _check_pose(actor["pose"], f"{ap}.pose", errs)
            _check_expr(actor.get("expr"), f"{ap}.expr", errs)
            if actor.get("action", "none") in MOVING_ACTIONS and "to" not in actor:
                errs.append((f"{ap}.to", f"action {actor['action']!r} needs a 'to' destination"))
            for k, key in enumerate(actor.get("keys", [])):
                kp = f"{ap}.keys[{k}]"
                _check_time(key["at"], words, f"{kp}.at", errs)
                if "pose" in key:
                    _check_pose(key["pose"], f"{kp}.pose", errs)
                _check_expr(key.get("expr"), f"{kp}.expr", errs)
        cam = shot["camera"]
        look_at = cam.get("look_at")
        if isinstance(look_at, str) and look_at not in ids:
            who = ", ".join(ids) or "(none)"
            errs.append((f"{sp}.camera.look_at", f"look_at {look_at!r} is not an actor of this shot; actors: {who}"))
        for key in ("shake_at", "punch_at"):
            if key in cam:
                _check_time(cam[key], words, f"{sp}.camera.{key}", errs)
        if cam.get("continue") and (i == 0 or shots[i - 1]["set"] != shot["set"]):
            errs.append((f"{sp}.camera.continue", "continue needs a previous shot in the same set"))
        for k, cue in enumerate(shot.get("sfx", [])):
            if sfx_names is not None and cue["name"] not in sfx_names:
                errs.append((f"{sp}.sfx[{k}].name", f"unknown sfx {cue['name']!r}; known: {', '.join(sorted(sfx_names))}"))
            _check_time(cue["at"], words, f"{sp}.sfx[{k}].at", errs)
        for k, cue in enumerate(shot.get("fx", [])):
            _check_time(cue["at"], words, f"{sp}.fx[{k}].at", errs)
    music = d.get("music", {})
    assert isinstance(music, dict)
    stop = music.get("stop_at_shot")
    if isinstance(stop, int) and not 0 <= stop < len(shots):
        errs.append(("music.stop_at_shot", f"shot index {stop} outside 0..{len(shots) - 1}"))
    return errs


def _time(v: object) -> Time:
    return float(v) if isinstance(v, (int, float)) else str(v)  # type: ignore[arg-type]


def _resolve(d: Json) -> Film:
    fmt = dict(d.get("format", {}))  # type: ignore[call-overload]
    voice = dict(d.get("voice", {}))  # type: ignore[call-overload]
    music = dict(d.get("music", {}))  # type: ignore[call-overload]
    caps = dict(d.get("captions", {}))  # type: ignore[call-overload]
    cast = {cid: CastMember(cid, Look.from_spec({"style": "cartoon"} | dict(m["look"])), float(m.get("height", 1.8)))
            for cid, m in d["cast"].items()}  # type: ignore[attr-defined]
    sets = {sid: SetSpec(sid, dict(s.get("world", {})), tuple(dict(it) for it in s["items"]))
            for sid, s in d["sets"].items()}  # type: ignore[attr-defined]
    shots: list[Shot] = []
    for i, s in enumerate(d["shots"]):  # type: ignore[arg-type]
        cam = s["camera"]
        look_at = cam.get("look_at")
        actors = tuple(
            ActorShot(
                id=a["id"], at=_vec2(a["at"]), facing=a.get("facing", "auto"), pose=a.get("pose", "stand"),
                expr=a.get("expr", "neutral"), action=a.get("action", "none"),
                to=_vec2(a["to"]) if "to" in a else None,
                keys=tuple(Key(_time(k["at"]), k.get("pose"), k.get("expr")) for k in a.get("keys", [])))
            for a in s.get("actors", []))
        shots.append(Shot(
            index=i, text=str(s["text"]).strip(), set=s["set"], light=s.get("light"),
            camera=CameraSpec(
                type=cam["type"],
                look_at=_vec3(look_at) if isinstance(look_at, list) else look_at,
                from_=_vec3(cam["from"]) if "from" in cam else None, move=cam.get("move"),
                lens=float(cam["lens"]) if "lens" in cam else None,
                roll=float(cam["roll"]) if "roll" in cam else None, dof=cam.get("dof"),
                shake_at=_time(cam["shake_at"]) if "shake_at" in cam else None,
                punch_at=_time(cam["punch_at"]) if "punch_at" in cam else None,
                continue_=bool(cam.get("continue", False))),
            actors=actors,
            sfx=tuple(SfxCue(c["name"], _time(c["at"]), float(c.get("gain_db", 0.0))) for c in s.get("sfx", [])),
            fx=tuple(FxCue(c["type"], _time(c["at"])) for c in s.get("fx", [])),
            transition=s.get("transition", "cut"),
            duration=float(s["duration"]) if "duration" in s else None, split_at_word=s.get("split_at_word")))
    stop = music.get("stop_at_shot")
    return Film(
        title=str(d["title"]),
        format=Format(int(fmt.get("width", 1080)), int(fmt.get("height", 1920)), int(fmt.get("fps", 30))),
        quality=str(d.get("quality", "preview")), style=str(d.get("style", "story")),
        voice=VoiceSpec(bool(voice.get("enabled", True)), str(voice.get("voice", VoiceSpec.voice)),
                        str(voice.get("rate", VoiceSpec.rate))),
        music=MusicSpec(bool(music.get("enabled", True)), str(music.get("mood", "curious")),
                        int(stop) if stop is not None else None, int(music.get("seed", 0))),
        captions=CaptionSpec(bool(caps.get("enabled", True)), tuple(str(k) for k in caps.get("keywords", []))),
        cast=cast, sets=sets, shots=tuple(shots))


def parse(data: object) -> Film:
    """Validate a decoded spec and resolve it; raises SpecError listing every problem with its path."""
    errs = schema_errors(data)
    if errs:
        raise SpecError(errs)
    assert isinstance(data, dict)
    errs = reference_errors(data)
    if errs:
        raise SpecError(errs)
    return _resolve(data)


def read(path: str | Path) -> Json:
    """Decode a spec file (no validation)."""
    p = Path(path)
    try:
        data = json.loads(p.read_text("utf-8"))
    except FileNotFoundError as exc:
        raise SpecError([("", f"spec file not found: {p}")]) from exc
    except json.JSONDecodeError as exc:
        raise SpecError([("", f"{p}: invalid JSON at line {exc.lineno} col {exc.colno}: {exc.msg}")]) from exc
    if not isinstance(data, dict):
        raise SpecError([("", f"{p}: the spec must be a JSON object")])
    return data


def load(path: str | Path) -> Film:
    return parse(read(path))
