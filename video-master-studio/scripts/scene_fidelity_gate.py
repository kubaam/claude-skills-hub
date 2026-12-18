#!/usr/bin/env python3
"""
scene_fidelity_gate.py — Deterministic Pre-Render Literal-Staging & Richness Gate (G2.5 / G3).

Verifies BEFORE expensive full renders that the scene source literally stages what the narration
describes: enough cuts/shots, rich bespoke objects/props, required multi-person casts, living
motion, spoken numbers shown on-screen/diegetically, deterministic APIs, and zero cheap snowmen
or bare premade stages.

Supports native scene formats across factory engines:
  - Blender / Python (`f3d` / `bpy`)
  - Remotion TSX/JSX (`stickman-remotion`, `kinetic-text`)
  - Three.js / React (`ultra-hybrid`)
  - Canvas JS (`mascot-explainer`)
  - Declarative JSON scenes (`codedraw`, `reachmora`)

Usage:
  python -X utf8 scripts/scene_fidelity_gate.py --manifest manifest.json --scene-dir scene/
  python -X utf8 scripts/scene_fidelity_gate.py --shots shots.json --script input/script.txt --src-dir src/
  python -X utf8 scripts/scene_fidelity_gate.py --self-test
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

CHARACTER_DRIVEN_FORMATS = {
    "fmt-cartoon-short",
    "fmt-3d-stick",
    "fmt-blocky-story",
    "fmt-what-if",
    "fmt-stickman-short",
    "fmt-historical-stickman",
    "fmt-faceless-2d-longform",
    "fmt-silent-film",
    "fmt-rules-horror",
}

MULTI_PERSON_WORDS = {
    "everyone", "everybody", "they", "them", "their", "crowd", "rivals", "rival",
    "boss", "doubters", "people", "villagers", "neighbors", "neighbours", "workers",
    "soldiers", "students", "drivers", "guests", "citizens", "team", "friends",
    "vsichni", "všichni", "lide", "lidé", "dav", "souper", "soupeř", "souperi",
    "soupeři", "kolegove", "kolegové", "ostatni", "ostatní", "lidech", "lidi",
}

STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "they", "have", "were",
    "what", "when", "where", "which", "while", "into", "onto", "over", "under",
    "then", "than", "just", "only", "very", "really", "still", "even", "back",
    "here", "there", "their", "them", "these", "those", "could", "would", "should",
    "about", "after", "before", "because", "through", "until", "once", "never",
    "every", "each", "more", "most", "some", "such", "much", "many", "same",
    "other", "another", "first", "second", "third", "last", "next", "made", "make",
    "makes", "said", "says", "looked", "looks", "look", "laughed", "laugh", "right",
    "left", "down", "away", "around", "your", "you", "his", "her", "she", "him",
    "its", "our", "out", "off", "all", "one", "two", "three", "see", "was", "are",
    "had", "has", "did", "does", "not", "but", "who", "why", "how",
    "jako", "jsou", "jsem", "jsi", "jsme", "jste", "byl", "byla", "bylo", "byli",
    "byly", "bude", "budou", "kdyz", "když", "proto", "protoze", "protože", "takze",
    "takže", "ale", "nebo", "ani", "jen", "jenom", "vsechno", "všechno", "kazdy",
    "každý", "tento", "tato", "toto", "tyto", "jeho", "jeji", "její", "jejich",
    "svuj", "svůj", "svou", "svoje", "pred", "před", "pod", "nad", "mezi", "pres",
    "přes", "pro", "bez", "podle", "pak", "potom", "ted", "teď", "tady", "tam",
    "proc", "proč", "jak", "kde", "kdo", "kdy", "coz", "což", "aby", "kdyby",
    "ktery", "který", "ktera", "která", "ktere", "které", "maji", "mají", "mohl",
    "mohla", "nikdo", "nic", "neco", "něco", "jeste", "ještě", "uz", "už",
}

CUT_PATTERNS = (
    r"\bS\.shot\s*\(",
    r"\bK\s*\(",
    r"\bcamera\b",
    r"\bshot_[a-zA-Z0-9_]+\b",
    r"\bcut_to\b",
    r"\bsetCamera\b",
    r"\bSequence\b",
    r"<Cam\b",
    r"\bwordAt\s*\(",
    r"\b(?:cam|zoom|at)\s*:",
    r"\bE\.camera\s*\(",
    r"\bE\.assemble\s*\(",
    r"\bE\.label\s*\(",
    r"\bE\.outline\s*\(",
)

PROP_PATTERNS = (
    r"\bS\.prop\s*\(",
    r"\bS\.lowpoly\s*\(",
    r"\bS\.room\s*\(",
    r"\bS\.ground\s*\(",
    r"\bS\.street\s*\(",
    r"\bS\.card\s*\(",
    r"\bgeo\.[a-zA-Z_]+\s*\(",
    r"\bbmesh\b",
    r"\badd_[a-zA-Z0-9_]+\s*\(",
    r"\bmake[A-Z][a-zA-Z0-9_]*\s*\(",
    r"\bthings\.[a-zA-Z0-9_]+",
    r"\bplacards?\b",
    r"\bprops?\b",
    r"\bMesh\s*\(",
    r"<(?:g|path|rect|circle|polygon|polyline|line|ellipse|svg)\b",
    r"<(?!AbsoluteFill\b|React\b|Fragment\b)[A-Z][A-Za-z0-9_]*\b",
    r"\b(?:SVGMobject|VGroup|Polygon|Rectangle|Circle|Line|Arrow|Axes|NumberPlane|Tex|Text)\s*\(",
    r"\b(?:mat_glossy_cutaway|add_boolean_cutaway|mat_lowpoly_bevel|apply_bevel|mat_fern_fresnel)\b",
    r"\bcreate[A-Z][a-zA-Z0-9_]*\s*\(",
    r"\bbuild[A-Z][a-zA-Z0-9_]*\s*\(",
    r"\bK\.[a-zA-Z_]+\s*\(",
    r"\bM\.[a-zA-Z_]+\s*\(",
    r"\b(?:slab|rr|inked|line|text)\s*\(",
    # bespoke Blender harness (fmt-signature): snake_case builders and revolved meshes; make_empty is only a pivot
    r"\bmake_(?:box|cyl|cone)\s*\(",
    r"\blathe\s*\(",
    # why-diorama (wdk) kit builders: diorama props, vehicles, architecture, number carriers & primitives
    r"\b(?:box|cyl|ball|capsule|plane|polygon_prism|ground|sea|hills|cloud|building|town_row|pier|tank|pipe|truck|car|forklift|boat|ship|crane|container|crate|barrel|cone|bench|bollard|lamp_post|bunting|fence|palm|tree|sheep|extra|crowd|sign_post|gauge|newspaper|phone|arrow|beach_ball|foam_balls|xray)\s*\(",
    r"\bS\.(?:board|hud)\s*\(",
    # countdown-survival (cs) kit builders: HDRI/dark worlds, set pieces, X-ray/hologram bodies, HUD overlays
    r"\bsets\.(?:box|rod|slab|ice_hole|splash|arrow|rings|grid_floor|water_line|footprints)\s*\(",
    r"\bxray\.(?:xray_body|hologram|heat|skeleton|organs)\s*\(",
    r"\blook\.(?:world|dark_world)\s*\(",
    r"\bS\.hud\.(?:timer|check|tag|meter|board|big|result)\s*\(",
)

ACTOR_PATTERNS = (
    r"\bS\.character\s*\(",
    r"\bmakeRicksToonActor\s*\(",
    r"\bmakeLowPolyCharacter\s*\(",
    r"\bmakeZackCutawayRig\s*\(",
    r"\bmakeFernMannequin\s*\(",
    r"\bactors?\b",
    r"\bcharacter\s*\(",
    r"\bcast\b",
    r"\bStickman\b",
    r"\bpuppet\b",
    r"\bpresenter\b",
    r"\bhost\b",
    r"<(?:Stickman|Stick|Figure|Character|Actor|Person|Crowd|Dog)\b",  # Stick/Dog = stickman-remotion kit rigs
)

MOTION_PATTERNS = (
    r"\b\.pose\s*\(",
    r"\b\.move\s*\(",
    r"\b\.hop\s*\(",
    r"\b\.turn\s*\(",
    r"\b\.look\s*\(",
    r"\bS\.animate\s*\(",
    r"\bS\.assemble\s*\(",
    r"\bS\.shot\s*\(",
    r"\bseq\s*\(",
    r"\bK\s*\(",
    r"\binterpolate\s*\(",
    r"\bspring\s*\(",
    r"\bgsap\.",
    r"\.play\s*\(",
    r"\.keyframe_insert\s*\(",
    r"\buseCurrentFrame\s*\(",
    r"\bcamera\b",
    r"\bwordAt\s*\(",
    r"\bE\.(?:assemble|grow|fade|camera|part)\s*\(",
    r"\b\.do\s*\(",
    r"\b(?:lerp|eo|eio|seg|draw)\s*\(",
)

NONDETERMINISTIC_RE = re.compile(
    r"\b(?:Math\.random|Date\.now|performance\.now|requestAnimationFrame|setTimeout)\s*\("
)

ARCHETYPE_RIG_RE = re.compile(
    r"\b(?:makeRicksToonActor|makeLowPolyCharacter|makeZackCutawayRig|makeFernMannequin|bespoke_blender_lib|f3d)\b"
)


@dataclass
class Issue:
    scope: str
    defect: str
    fix: str


@dataclass
class GateReport:
    ok: bool
    mode: str
    format_name: str
    duration_s: float
    total_scenes: int
    total_cuts: int
    required_cuts: int
    spoken_numbers: list[str] = field(default_factory=list)
    matched_numbers: list[str] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    def verdict_line(self) -> str:
        return "SCENE FIDELITY: PASS" if self.ok else "SCENE FIDELITY: FAIL"


def _strip_accents_basic(word: str) -> str:
    table = str.maketrans("áčďéěíňóřšťúůýž", "acdeeinorstuuyz")
    return word.lower().translate(table)


def _extract_numbers(text: str) -> list[str]:
    found: list[str] = []
    for m in re.finditer(r"(?<![A-Za-z_])\d[\d,\.]*(?:%|x)?", text):
        raw = m.group(0).rstrip(".,;:!?").replace(",", "")
        digits = re.sub(r"[^\d.]", "", raw).rstrip(".")
        if digits and raw not in found:
            found.append(raw)
    return found


def _extract_keywords(text: str) -> list[str]:
    words = re.findall(r"[A-Za-zÁ-ž]{4,}", text.lower())
    out: list[str] = []
    for w in words:
        norm = _strip_accents_basic(w)
        if w in STOPWORDS or norm in STOPWORDS:
            continue
        if w not in out:
            out.append(w)
    return out


def _count_pattern_hits(code: str, patterns: tuple[str, ...]) -> int:
    total = 0
    for pat in patterns:
        total += len(re.findall(pat, code))
    return total


def _count_actor_mentions(code: str) -> int:
    calls = len(re.findall(
        r"\b(?:S\.character|sig\.character|makeRicksToonActor|makeLowPolyCharacter|makeZackCutawayRig|makeFernMannequin)\s*\(",
        code,
    ))
    if calls > 0:
        return calls
    ids = set(re.findall(r"""(?:actor|character|id)\s*[:=]\s*["']([a-zA-Z0-9_-]+)["']""", code))
    if ids:
        return len(ids)
    return _count_pattern_hits(code, ACTOR_PATTERNS)


def _check_code_safety(code: str, scope: str, fmt: str, prop_hits: int, issues: list[Issue]) -> None:
    nd_matches = NONDETERMINISTIC_RE.findall(code)
    if nd_matches:
        issues.append(Issue(
            scope=scope,
            defect=f"Non-deterministic API(s) found: {', '.join(sorted(set(nd_matches)))}",
            fix="Replace with frame-derived deterministic math (t = f / fps and seeded mulberry32).",
        ))
    if "SphereGeometry" in code and "CylinderGeometry" in code and not ARCHETYPE_RIG_RE.search(code):
        issues.append(Issue(
            scope=scope,
            defect="Raw smooth SphereGeometry + CylinderGeometry snowman primitives detected",
            fix="Use bespoke Blender 5.3 / studio.py / ultra-hybrid-shorts or studio_engine.mjs archetype builders.",
        ))
    if fmt == "fmt-cartoon-short" and re.search(r"\b(?:downtown|grocery)\b", code) and prop_hits < 3:
        issues.append(Issue(
            scope=scope,
            defect=f"Bare premade stage (downtown/grocery) with only {prop_hits} bespoke props",
            fix="Add >= 3 story-specific bespoke props, hero items, and placards/number boards.",
        ))


def _number_present(num_token: str, corpus: str) -> bool:
    clean = re.sub(r"[^\d.]", "", num_token).rstrip(".")
    if not clean:
        return True
    variants = {num_token, clean}
    if clean.isdigit() and len(clean) >= 4:
        variants.add(f"{int(clean):,}")
    return any(v in corpus for v in variants)


def _analyze_shot_list(shots: list[dict[str, Any]], world: dict[str, Any]) -> tuple[int, int, int, int, bool]:
    """this-world scene (`{"shots": [...]}` + sibling world.json): every shot is a cut with its own cast and move."""
    places_raw = world.get("places")
    places: dict[str, Any] = places_raw if isinstance(places_raw, dict) else {}
    set_props = 0
    for name in {str(s.get("set", "")) for s in shots if s.get("set")}:
        place = places.get(name)
        if isinstance(place, dict) and isinstance(place.get("props"), list):
            set_props += len(place["props"])
    overlays = sum(1 for s in shots for k in ("sticker", "big", "pop") if s.get(k))
    who: set[str] = set()
    crowd = 0
    motion = 0
    for s in shots:
        actors = [a for a in s.get("actors", []) if isinstance(a, dict)] if isinstance(s.get("actors"), list) else []
        who.update(str(a["who"]) for a in actors if a.get("who"))
        if isinstance(s.get("crowd"), dict) and isinstance(s["crowd"].get("n"), int):
            crowd = max(crowd, s["crowd"]["n"])
        if s.get("move") or any(a.get("anim") for a in actors):
            motion += 1
    return len(shots), set_props + overlays, len(who) + crowd, motion, False


def _analyze_json_scene(raw_code: str, sid: str, scene_idx: int = 0,
                        world: dict[str, Any] | None = None) -> tuple[int, int, int, int, bool] | None:
    """Parse declarative JSON scenes (`codedraw`, `reachmora`, `kinetic-text`, `this-world`). Returns (cuts, props, actors, motion, is_card)."""
    try:
        obj = json.loads(raw_code)
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict):
        return None
    if isinstance(obj.get("shots"), list) and obj["shots"] and all(isinstance(s, dict) for s in obj["shots"]):
        return _analyze_shot_list(obj["shots"], world or {})
    if isinstance(obj.get("scenes"), list) and 0 <= scene_idx < len(obj["scenes"]) and isinstance(obj["scenes"][scene_idx], dict):
        obj = obj["scenes"][scene_idx]

    shot_val = str(obj.get("shot", "")).lower()
    kind_val = str(obj.get("kind", obj.get("type", ""))).lower()
    is_card = (
        shot_val in {"title", "card", "intertitle", "closeup"}
        or kind_val in {"title", "card", "intertitle", "hook", "stat", "item", "quote", "end", "text"}
        or "title" in sid.lower()
        or "card" in sid.lower()
    )
    is_graphic_shot = kind_val in {"icon", "list", "counter", "chart", "versus", "table", "title", "polaroid", "skyline", "crowd", "hook", "stat", "item", "quote", "end", "text"}

    props_list = obj.get("props") if isinstance(obj.get("props"), list) else []
    labels_list = obj.get("labels") if isinstance(obj.get("labels"), list) else []
    chars_list = obj.get("chars") if isinstance(obj.get("chars"), list) else []
    actors_list = obj.get("actors") if isinstance(obj.get("actors"), list) else []
    elements_list = obj.get("elements") if isinstance(obj.get("elements"), list) else []
    icons_list = obj.get("icons") if isinstance(obj.get("icons"), list) else []
    items_list = obj.get("items") if isinstance(obj.get("items"), list) else []
    rows_list = obj.get("rows") if isinstance(obj.get("rows"), list) else []
    bars_list = obj.get("bars") if isinstance(obj.get("bars"), list) else []

    visual_fields = sum(
        1 for k in (
            "set", "shot", "calendar", "tag", "chart", "iris", "background",
            "text", "stamp", "who", "lower_third", "left", "right", "value", "caption", "icon", "bubble",
            "big", "highlight", "label", "title", "sub", "rank", "author", "prefix", "suffix",
            "topic", "you_room", "threat", "threat_at", "danger_room", "camera_name", "eyes", "push", "expression",
        )
        if obj.get(k)
    )
    crowd_count = int(obj["count"]) if kind_val == "crowd" and isinstance(obj.get("count"), int) else 0
    prop_hits = (
        len(props_list) + len(labels_list) + len(chars_list) + len(actors_list)
        + len(elements_list) + len(icons_list) + len(items_list) + len(rows_list) + len(bars_list)
        + visual_fields + (2 if crowd_count >= 2 else 0)
    )
    if is_graphic_shot:
        # Graphic cards (`icon`, `counter`, `table`, `versus`, `list`, `chart`) pack fields inside items/icons/left/right.
        for lst in (icons_list, items_list, labels_list):
            prop_hits += sum(1 for el in lst if isinstance(el, dict))
        for side_key in ("left", "right", "value", "bubble"):
            if isinstance(obj.get(side_key), dict):
                prop_hits += len(obj[side_key])
    actor_count = len(chars_list) + len(actors_list) + (1 if obj.get("who") else 0) + crowd_count
    if str(obj.get("style", "")).lower() == "rules-horror":
        actor_count += 2 if str(obj.get("threat", "none")).lower() != "none" else 1
    for side_key in ("left", "right"):
        if isinstance(obj.get(side_key), dict) and obj[side_key].get("who"):
            actor_count += 1
    if is_graphic_shot and kind_val not in {"versus", "crowd"}:
        is_card = True  # graphic cards (`counter`, `table`, `icon`, `chart`, `list`) do not require 2 puppets

    beats_count = sum(
        len(c.get("beats", []))
        for c in chars_list
        if isinstance(c, dict) and isinstance(c.get("beats"), list)
    )
    if isinstance(obj.get("beats"), list):
        beats_count += len(obj["beats"])
    active_actors = sum(
        1 for a in actors_list
        if isinstance(a, dict) and (str(a.get("action", "")).lower() not in {"", "stand", "idle"} or a.get("x0") != a.get("x1"))
    )
    active_chars = sum(1 for c in chars_list if isinstance(c, dict) and (c.get("pose") or c.get("emotion")))
    if obj.get("pose") or obj.get("emotion"):
        active_chars += 1
    cam_motion = 1 if any(obj.get(k) for k in ("iris", "pan", "zoom", "camera", "cam", "kind", "push", "glitch_at")) else 0
    motion_hits = beats_count + active_actors + active_chars + cam_motion
    if is_card:
        motion_hits = max(1, motion_hits)
    cuts = max(1, beats_count + 1) if beats_count > 0 else 1
    return cuts, prop_hits, actor_count, motion_hits, is_card


def _aggregate_sibling_code(scene_dir: Path) -> str:
    parts: list[str] = []
    for p in sorted(scene_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in {".ts", ".tsx", ".js", ".mjs", ".py", ".json"}:
            parts.append(p.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


def _load_local_imports(code: str, scene_dir: Path) -> str:
    """Include local sibling/subpackage helper modules imported by a scene (e.g. `_harbor.py` in wdk,
    `common.py` in cs, `lib.episode` in junk-build)."""
    parts: list[str] = []
    seen: set[str] = set()
    for mod in re.findall(r"^\s*(?:from|import)\s+([A-Za-z_][A-Za-z0-9_.]*)\b", code, re.MULTILINE):
        if mod in seen:
            continue
        seen.add(mod)
        rel_parts = mod.split(".")
        helper = scene_dir.joinpath(*rel_parts[:-1], f"{rel_parts[-1]}.py")
        if helper.is_file():
            parts.append(helper.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


def evaluate_factory(manifest_path: Path, scene_dir: Path, fmt_override: str | None = None) -> GateReport:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    fmt = fmt_override or str(data.get("format", ""))
    kind = str(data.get("kind", "short")).lower()
    duration_s = float(data.get("duration_s", 0.0) or 0.0)
    scenes = list(data.get("scenes", []))
    lines = list(data.get("lines", []))
    on_screen_text = list(data.get("on_screen_text", []))

    is_short = kind == "short" or (kind == "" and duration_s <= 75.0)
    max_static_s = 4.0 if is_short else 9.0
    required_cuts = max(6, math.ceil(duration_s / 3.5)) if is_short else max(10, math.ceil(duration_s / 12.0))

    lines_by_scene: dict[str, list[str]] = {}
    for line in lines:
        sid = str(line.get("scene_id", ""))
        lines_by_scene.setdefault(sid, []).append(str(line.get("text", "")))

    ost_by_scene: dict[str, list[str]] = {}
    for ost in on_screen_text:
        sid = str(ost.get("scene_id", ""))
        ost_by_scene.setdefault(sid, []).append(str(ost.get("text", "")))

    all_ost_text = " ".join(str(o.get("text", "")) for o in on_screen_text)
    issues: list[Issue] = []

    if not scenes:
        issues.append(Issue(
            scope="manifest",
            defect="manifest.scenes is empty (0 scenes)",
            fix="Author granular scenes matching every narration beat.",
        ))

    total_cuts = 0
    all_spoken_nums: list[str] = []
    matched_nums: list[str] = []
    sibling_cache: str | None = None

    is_kinetic = fmt == "fmt-kinetic-text"
    default_min_props = 2 if is_kinetic else 3
    is_char_fmt = fmt in CHARACTER_DRIVEN_FORMATS
    world_path = scene_dir / "world.json"  # this-world: places (with their props) shared by every scene file
    try:
        world_obj = json.loads(world_path.read_text(encoding="utf-8")) if world_path.is_file() else {}
    except json.JSONDecodeError:
        world_obj = {}
    world: dict[str, Any] = world_obj if isinstance(world_obj, dict) else {}

    for scene_idx, scene in enumerate(scenes):
        sid = str(scene.get("id", "unknown"))
        start_s = float(scene.get("start_s", 0.0) or 0.0)
        end_s = float(scene.get("end_s", 0.0) or 0.0)
        dur = max(0.0, end_s - start_s)
        scope = f"{sid} ({start_s:.1f}-{end_s:.1f}s)"
        src_rel = str(scene.get("source_file", ""))
        src_path = scene_dir / src_rel if src_rel else None

        if src_path is None or not src_path.is_file():
            issues.append(Issue(
                scope=scope,
                defect=f"Missing scene source file '{src_rel}'",
                fix=f"Create '{src_rel}' inside {scene_dir} with full bespoke staging.",
            ))
            continue

        raw_code = src_path.read_text(encoding="utf-8", errors="ignore")
        # For shared-file engines where manifest points to a text script (e.g. ultra-hybrid `script.txt`),
        # inspect sibling TSX/TS/JS/PY code files in scene_dir.
        shared_txt_mode = src_path.suffix.lower() == ".txt"
        if shared_txt_mode:
            if sibling_cache is None:
                sibling_cache = _aggregate_sibling_code(scene_dir)
            code = sibling_cache or raw_code
        else:
            code = raw_code

        json_metrics = _analyze_json_scene(code, sid, scene_idx, world) if src_path.suffix.lower() == ".json" else None
        is_card = False

        if json_metrics is not None:
            internal_cuts, prop_hits, actor_count, motion_hits, is_card = json_metrics
            effective_cuts = internal_cuts
            min_props = 1 if is_card else default_min_props
        else:
            helper_code = _load_local_imports(code, scene_dir) if src_path.suffix.lower() == ".py" else ""
            # Thin wrapper scenes that delegate to a shared episode module (e.g. junk-build `from lib.episode import build`)
            # carry their camera, props, and motion in the imported module.
            combined_code = code + ("\n" + helper_code if helper_code else "")
            internal_cuts = _count_pattern_hits(combined_code, CUT_PATTERNS)
            effective_cuts = max(1, internal_cuts)
            prop_hits = _count_pattern_hits(combined_code, PROP_PATTERNS)
            actor_count = _count_actor_mentions(combined_code)
            motion_hits = _count_pattern_hits(combined_code, MOTION_PATTERNS)
            min_props = default_min_props

        total_cuts += 1 if shared_txt_mode else effective_cuts

        if not shared_txt_mode and dur > max_static_s and internal_cuts < math.ceil(dur / max_static_s):
            issues.append(Issue(
                scope=scope,
                defect=f"Scene spans {dur:.1f}s (> {max_static_s:.1f}s) with only {internal_cuts} camera/cut markers",
                fix=f"Split scene or add >= {math.ceil(dur / max_static_s)} camera/cut changes so no hold exceeds {max_static_s:.1f}s.",
            ))

        if prop_hits < min_props:
            issues.append(Issue(
                scope=scope,
                defect=f"Sparse visual staging: only {prop_hits} bespoke props/objects (need >= {min_props})",
                fix=f"Add at least {min_props - prop_hits} more story-specific props/objects/visual elements in {src_rel}.",
            ))

        if motion_hits < 1:
            issues.append(Issue(
                scope=scope,
                defect="Static scene: 0 animation, pose, move, or camera motion calls found",
                fix=f"Add character/object animation or camera motion in {src_rel}.",
            ))

        _check_code_safety(code, scope, fmt, prop_hits, issues)

        spoken_text = " ".join(lines_by_scene.get(sid, []))
        ost_text = " ".join(ost_by_scene.get(sid, []))
        search_corpus = f"{raw_code}\n{code}\n{helper_code}\n{ost_text}\n{all_ost_text}" if json_metrics is None else f"{raw_code}\n{code}\n{ost_text}\n{all_ost_text}"
        corpus_lower = _strip_accents_basic(search_corpus)

        if spoken_text.strip():
            kws = _extract_keywords(spoken_text)
            if kws and not is_card:
                kw_hits = [
                    kw for kw in kws
                    if kw in corpus_lower or _strip_accents_basic(kw) in corpus_lower
                ]
                if not kw_hits:
                    issues.append(Issue(
                        scope=scope,
                        defect=f"Narration keywords ({', '.join(kws[:4])}) have 0 matching identifiers/labels/props in {src_rel}",
                        fix="Stage the exact objects, actions, or labels described by the narration lines.",
                    ))

            nums = _extract_numbers(spoken_text)
            for n in nums:
                if n not in all_spoken_nums:
                    all_spoken_nums.append(n)
                if _number_present(n, search_corpus):
                    if n not in matched_nums:
                        matched_nums.append(n)
                else:
                    issues.append(Issue(
                        scope=scope,
                        defect=f"Spoken number '{n}' is missing from scene visuals / on-screen boards",
                        fix=f"Display '{n}' on an unlit diegetic board (makeDiegeticBoard3D / S.card / label / text).",
                    ))

            spoken_words = {_strip_accents_basic(w) for w in re.findall(r"[A-Za-zÁ-ž]+", spoken_text.lower())}
            if is_char_fmt and (spoken_words & MULTI_PERSON_WORDS) and not is_card and "insert" not in sid.lower():
                if actor_count < 2:
                    issues.append(Issue(
                        scope=scope,
                        defect=f"Narration implies multiple people/rivals/crowd, but {src_rel} stages only {actor_count} character(s)",
                        fix="Add >= 2 characters (hero + rival/crowd) in this scene.",
                    ))

    if scenes and total_cuts < required_cuts:
        issues.append(Issue(
            scope="timeline",
            defect=f"Total visual cuts/shots {total_cuts} < required minimum {required_cuts} for {duration_s:.1f}s",
            fix=f"Increase scene count or internal camera cuts to >= {required_cuts}.",
        ))

    if all_spoken_nums:
        cov = len(matched_nums) / len(all_spoken_nums)
        if cov < 0.75:
            issues.append(Issue(
                scope="numbers",
                defect=f"Spoken-number visual coverage {cov:.0%} ({len(matched_nums)}/{len(all_spoken_nums)}) < 75%",
                fix="Put spoken numbers onto diegetic boards, cards, or visual callouts.",
            ))

    return GateReport(
        ok=len(issues) == 0,
        mode="factory",
        format_name=fmt or kind,
        duration_s=duration_s,
        total_scenes=len(scenes),
        total_cuts=total_cuts,
        required_cuts=required_cuts,
        spoken_numbers=all_spoken_nums,
        matched_numbers=matched_nums,
        issues=issues,
    )


def evaluate_studio(shots_path: Path, script_path: Path, src_dir: Path | None, fmt: str = "short") -> GateReport:
    raw = json.loads(shots_path.read_text(encoding="utf-8"))
    shots: list[dict[str, Any]] = raw["shots"] if isinstance(raw, dict) and "shots" in raw else list(raw)
    script_text = script_path.read_text(encoding="utf-8", errors="ignore")

    duration_s = max((float(s.get("end", 0.0) or 0.0) for s in shots), default=0.0)
    is_short = fmt == "short" or (fmt.startswith("fmt-") and "long" not in fmt and duration_s <= 75.0)
    max_static_s = 4.0 if is_short else 9.0
    required_cuts = max(6, math.ceil(duration_s / 3.5)) if is_short else max(10, math.ceil(duration_s / 12.0))

    src_corpus = ""
    if src_dir and src_dir.is_dir():
        parts: list[str] = []
        for p in sorted(src_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".py", ".js", ".mjs", ".ts", ".tsx", ".html", ".json"}:
                parts.append(p.read_text(encoding="utf-8", errors="ignore"))
        src_corpus = "\n".join(parts)

    issues: list[Issue] = []
    if not shots:
        issues.append(Issue(scope="shots.json", defect="0 shots in shots.json", fix="Define shots matching the script."))

    if src_corpus:
        prop_hits = _count_pattern_hits(src_corpus, PROP_PATTERNS)
        _check_code_safety(src_corpus, str(src_dir), fmt, prop_hits, issues)
        if prop_hits < 3:
            issues.append(Issue(
                scope=str(src_dir),
                defect=f"Only {prop_hits} bespoke prop/object declarations across source directory",
                fix="Add >= 3 bespoke story props/objects in your scene source.",
            ))

    for shot in shots:
        sid = str(shot.get("id", "shot"))
        start_s = float(shot.get("start", 0.0) or 0.0)
        end_s = float(shot.get("end", 0.0) or 0.0)
        dur = max(0.0, end_s - start_s)
        scope = f"{sid} ({start_s:.1f}-{end_s:.1f}s)"
        if dur > max_static_s:
            issues.append(Issue(
                scope=scope,
                defect=f"Shot duration {dur:.1f}s exceeds {max_static_s:.1f}s static limit",
                fix=f"Split {sid} into sub-shots <= {max_static_s:.1f}s.",
            ))
        line_text = str(shot.get("line", ""))
        actors = shot.get("actors", [])
        words = {_strip_accents_basic(w) for w in re.findall(r"[A-Za-zÁ-ž]+", line_text.lower())}
        if (words & MULTI_PERSON_WORDS) and isinstance(actors, list) and len(actors) < 2 and "insert" not in str(shot.get("shot_size", "")):
            issues.append(Issue(
                scope=scope,
                defect=f"Shot line implies multiple people but actors[] has {len(actors)} entry",
                fix="Add >= 2 actors to shots[].actors for multi-person beats.",
            ))

    if shots and len(shots) < required_cuts:
        issues.append(Issue(
            scope="shots.json",
            defect=f"Shot count {len(shots)} < required minimum {required_cuts} for {duration_s:.1f}s",
            fix=f"Add shots to reach >= {required_cuts}.",
        ))

    spoken_nums = _extract_numbers(script_text)
    combined_corpus = json.dumps(shots, ensure_ascii=False) + "\n" + src_corpus
    matched_nums = [n for n in spoken_nums if _number_present(n, combined_corpus)]
    for n in spoken_nums:
        if n not in matched_nums:
            issues.append(Issue(
                scope="numbers",
                defect=f"Spoken number '{n}' not found in shots.json props/boards or source",
                fix=f"Add '{n}' to a diegetic board/prop in shots.json or scene source.",
            ))

    return GateReport(
        ok=len(issues) == 0,
        mode="studio",
        format_name=fmt,
        duration_s=duration_s,
        total_scenes=len(shots),
        total_cuts=len(shots),
        required_cuts=required_cuts,
        spoken_numbers=spoken_nums,
        matched_numbers=matched_nums,
        issues=issues,
    )


def _run_self_test() -> int:
    assert _extract_numbers("In 1997, 2006.") == ["1997", "2006"]

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        # 1. Passing rich Python/Blender factory Short
        ok_dir = root / "ok_case"
        (ok_dir / "scene").mkdir(parents=True)
        manifest_ok = {
            "format": "fmt-cartoon-short",
            "kind": "short",
            "duration_s": 21.0,
            "scenes": [
                {"id": "hook", "start_s": 0.0, "end_s": 3.5, "source_file": "hook.py"},
                {"id": "setup", "start_s": 3.5, "end_s": 7.0, "source_file": "setup.py"},
                {"id": "doubt", "start_s": 7.0, "end_s": 10.5, "source_file": "doubt.py"},
                {"id": "escalate", "start_s": 10.5, "end_s": 14.0, "source_file": "escalate.py"},
                {"id": "turn", "start_s": 14.0, "end_s": 17.5, "source_file": "turn.py"},
                {"id": "button", "start_s": 17.5, "end_s": 21.0, "source_file": "button.py"},
            ],
            "lines": [
                {"id": "L1", "scene_id": "hook", "text": "A baker paints her brand new truck white at 80 dollars."},
                {"id": "L2", "scene_id": "setup", "text": "Every rival shop on the block paints theirs black."},
                {"id": "L3", "scene_id": "doubt", "text": "The rival boss laughs at the white sign."},
                {"id": "L4", "scene_id": "escalate", "text": "At noon the thermometer hits 114 degrees."},
                {"id": "L5", "scene_id": "turn", "text": "Inside the black trucks the butter melts fast."},
                {"id": "L6", "scene_id": "button", "text": "Only the baker delivers crisp loaves at 40 percent profit."},
            ],
            "on_screen_text": [
                {"scene_id": "hook", "text": "$80"},
                {"scene_id": "escalate", "text": "114°F"},
                {"scene_id": "button", "text": "40%"},
            ],
        }
        (ok_dir / "manifest.json").write_text(json.dumps(manifest_ok), encoding="utf-8")
        scene_templates = {
            "hook.py": "S.room(8,8)\nbaker = S.character('baker')\nS.prop('car',0,0)\nS.prop('board',1,0,label='$80')\nS.prop('sign',2,0)\nbaker.pose('point',0.2)\nS.shot(0.0,eye=(0,-4,1.6))\n# baker truck white",
            "setup.py": "S.ground()\nrival = S.character('rival')\nbaker = S.character('baker')\nS.prop('car',-1,0)\nS.prop('car',1,0)\nS.prop('shop',0,2)\nrival.pose('smug',0.5)\nS.shot(0.0,eye=(0,-5,2))\n# rival shop black",
            "doubt.py": "S.room(6,6)\nboss = S.character('boss')\nbaker = S.character('baker')\nS.prop('sign',0,1)\nS.prop('board',1,1)\nS.prop('table',-1,1)\nboss.pose('laugh',0.4)\nS.shot(0.0,eye=(0,-3,1.5))\n# rival boss laughs white sign",
            "escalate.py": "S.ground()\nbaker = S.character('baker')\nS.prop('thermometer',0,0,label='114')\nS.prop('sun',0,4)\nS.prop('car',1,0)\nbaker.pose('think',0.5)\nS.shot(0.0,eye=(0,-3,1.5))\n# noon thermometer 114",
            "turn.py": "S.room(6,6)\nrival = S.character('rival')\nS.prop('car',0,0)\nS.prop('butter',0,1)\nS.prop('crate',1,0)\nrival.pose('shock',0.3)\nS.shot(0.0,eye=(0,-3,1.5))\n# black trucks butter melts",
            "button.py": "S.ground()\nbaker = S.character('baker')\nrival = S.character('rival')\nS.prop('bread',0,0)\nS.prop('board',1,0,label='40%')\nS.prop('car',-1,0)\nbaker.pose('cheer',0.4)\nS.shot(0.0,eye=(0,-4,1.6))\n# baker delivers loaves 40",
        }
        for name, body in scene_templates.items():
            (ok_dir / "scene" / name).write_text(body, encoding="utf-8")

        rep_ok = evaluate_factory(ok_dir / "manifest.json", ok_dir / "scene")
        assert rep_ok.ok, f"Expected PASS, got issues: {rep_ok.issues}"

        # 2. Passing declarative JSON (`reachmora` / `codedraw`) + TSX (`stickman-remotion`)
        json_dir = root / "json_case"
        (json_dir / "scene").mkdir(parents=True)
        m_json = {
            "format": "fmt-faceless-2d-longform",
            "kind": "short",
            "duration_s": 18.0,
            "scenes": [
                {"id": "s01_title", "start_s": 0.0, "end_s": 3.0, "source_file": "s01.json"},
                {"id": "s02", "start_s": 3.0, "end_s": 6.0, "source_file": "s02.json"},
                {"id": "s03", "start_s": 6.0, "end_s": 9.0, "source_file": "s03.json"},
                {"id": "s04", "start_s": 9.0, "end_s": 12.0, "source_file": "s04.json"},
                {"id": "s05", "start_s": 12.0, "end_s": 15.0, "source_file": "s05.json"},
                {"id": "s06", "start_s": 15.0, "end_s": 18.0, "source_file": "s06.tsx"},
            ],
            "lines": [
                {"id": "L1", "scene_id": "s01_title", "text": "Six million books."},
                {"id": "L2", "scene_id": "s02", "text": "Everyone stared at the 18 charts in Aarhus."},
            ],
        }
        (json_dir / "manifest.json").write_text(json.dumps(m_json), encoding="utf-8")
        (json_dir / "scene" / "s01.json").write_text(json.dumps({"shot": "title", "text": "6M"}), encoding="utf-8")
        rich_json = {
            "kind": "wide", "set": "office", "time": "night",
            "chars": [
                {"id": "a", "pose": "think", "beats": [{"at": "stared", "pose": "hold"}]},
                {"id": "b", "pose": "explain"},
            ],
            "labels": [{"text": "18 CHARTS"}, {"text": "AARHUS"}],
        }
        for fn in ("s02.json", "s03.json", "s04.json", "s05.json"):
            (json_dir / "scene" / fn).write_text(json.dumps(rich_json), encoding="utf-8")
        (json_dir / "scene" / "s06.tsx").write_text(
            "export const S6 = () => { wordAt(t,'x',1); return <Cam><Stage><MapLayer><DataCard/></DataCard></MapLayer></Stage></Cam>; };",
            encoding="utf-8",
        )
        rep_json = evaluate_factory(json_dir / "manifest.json", json_dir / "scene")
        assert rep_json.ok, f"Expected JSON/TSX PASS, got issues: {rep_json.issues}"

        # 3. Failing sparse / snowman / non-deterministic / missing number case
        bad_dir = root / "bad_case"
        (bad_dir / "scene").mkdir(parents=True)
        manifest_bad = {
            "format": "fmt-cartoon-short",
            "kind": "short",
            "duration_s": 12.0,
            "scenes": [
                {"id": "hook", "start_s": 0.0, "end_s": 12.0, "source_file": "hook.ts"},
            ],
            "lines": [
                {"id": "L1", "scene_id": "hook", "text": "Everyone laughed at the 99 dollar bridge."},
            ],
        }
        (bad_dir / "manifest.json").write_text(json.dumps(manifest_bad), encoding="utf-8")
        (bad_dir / "scene" / "hook.ts").write_text(
            "const r = Math.random(); new SphereGeometry(); new CylinderGeometry(); downtown;",
            encoding="utf-8",
        )
        rep_bad = evaluate_factory(bad_dir / "manifest.json", bad_dir / "scene")
        assert not rep_bad.ok
        defects = " | ".join(i.defect for i in rep_bad.issues)
        assert "Non-deterministic" in defects
        assert "snowman" in defects.lower()
        assert "downtown" in defects.lower()
        assert "99" in defects
        assert "multiple people" in defects.lower()

        # 4. Passing studio mode
        st_dir = root / "studio_case"
        (st_dir / "src").mkdir(parents=True)
        (st_dir / "script.txt").write_text("The steel gauge jumped 42 percent.", encoding="utf-8")
        shots = [
            {"id": f"S{i}", "start": i * 3.0, "end": (i + 1) * 3.0, "line": "Steel gauge 42.", "actors": ["hero"]}
            for i in range(6)
        ]
        (st_dir / "shots.json").write_text(json.dumps(shots), encoding="utf-8")
        (st_dir / "src" / "scene.py").write_text(
            "makeGauge(42)\nadd_lever()\nadd_dial()\n# 42",
            encoding="utf-8",
        )
        rep_st = evaluate_studio(st_dir / "shots.json", st_dir / "script.txt", st_dir / "src", "short")
        assert rep_st.ok, f"Expected studio PASS, got issues: {rep_st.issues}"

        # 5. Passing why-diorama (wdk) scene importing shared _set.py helper
        wdk_dir = root / "wdk_case"
        (wdk_dir / "scene").mkdir(parents=True)
        manifest_wdk = {
            "format": "fmt-why-diorama",
            "engine": "why-diorama",
            "kind": "short",
            "duration_s": 16.0,
            "scenes": [
                {"id": "s1", "start_s": 0.0, "end_s": 8.0, "source_file": "s1.py"},
                {"id": "s2", "start_s": 8.0, "end_s": 16.0, "source_file": "s2.py"},
            ],
            "lines": [
                {"id": "l1", "scene_id": "s1", "text": "He dropped 90 psi on the rail."},
                {"id": "l2", "scene_id": "s2", "text": "The yard cheered."},
            ],
        }
        (wdk_dir / "manifest.json").write_text(json.dumps(manifest_wdk), encoding="utf-8")
        (wdk_dir / "scene" / "_yard.py").write_text(
            "def yard(S):\n    ground((80, 80))\n    building('depot', (0, 8, 0))\n    truck('t1', (4, 2, 0))\n",
            encoding="utf-8",
        )
        (wdk_dir / "scene" / "s1.py").write_text(
            "from _yard import yard\nfrom wdk import *\nS = Scene('day')\nyard(S)\n"
            "gauge('rail_gauge', (0, 0, 1), '90 PSI')\nS.shot(0, 3, (0, -5, 2), (0, 0, 1))\n"
            "S.shot(3, 6, (1, -4, 2), (0, 0, 1))\nS.shot(6, 8, (-1, -4, 2), (0, 0, 1))\nS.done()\n",
            encoding="utf-8",
        )
        (wdk_dir / "scene" / "s2.py").write_text(
            "from _yard import yard\nfrom wdk import *\nS = Scene('day')\nyard(S)\n"
            "S.shot(0, 3, (0, -5, 2), (0, 0, 1))\nS.shot(3, 6, (1, -4, 2), (0, 0, 1))\n"
            "S.shot(6, 8, (-1, -4, 2), (0, 0, 1))\nS.done()\n",
            encoding="utf-8",
        )
        rep_wdk = evaluate_factory(wdk_dir / "manifest.json", wdk_dir / "scene")
        assert rep_wdk.ok, f"Expected why-diorama PASS, got issues: {rep_wdk.issues}"

        # 6. Passing countdown-survival (cs) scene importing sibling common.py
        cs_dir = root / "cs_case"
        (cs_dir / "scene").mkdir(parents=True)
        manifest_cs = {
            "format": "fmt-countdown-survival",
            "engine": "countdown-survival",
            "kind": "short",
            "duration_s": 10.0,
            "scenes": [
                {"id": "s01", "start_s": 0.0, "end_s": 5.0, "source_file": "s01.py"},
                {"id": "s02", "start_s": 5.0, "end_s": 10.0, "source_file": "s02.py"},
            ],
            "lines": [
                {"id": "l01", "scene_id": "s01", "text": "You hit cold water. Keep 60 seconds."},
                {"id": "l02", "scene_id": "s02", "text": "Float on your back."},
            ],
        }
        (cs_dir / "manifest.json").write_text(json.dumps(manifest_cs), encoding="utf-8")
        (cs_dir / "scene" / "common.py").write_text(
            "def ocean(S):\n    look.world(S, 'winter_lake')\n    sets.water_line(0.0)\n"
            "def hud(S):\n    S.hud.timer(60, S.v(0.0))\n    S.hud.check(1, 'FLOAT ON BACK', 'do', S.v('float'))\n",
            encoding="utf-8",
        )
        (cs_dir / "scene" / "s01.py").write_text(
            "import common as C\nimport cs\nS = cs.Scene()\nC.ocean(S)\nC.hud(S)\n"
            "sets.splash(S, (0, 0, 0), 0.2)\nS.shot(0, (0, -2, 1), (0, 0, 0), 35)\n"
            "S.shot(2.0, (1, -2, 1), (0, 0, 0), 40)\nS.shot(3.5, (-1, -2, 1), (0, 0, 0), 40)\nS.done()\n",
            encoding="utf-8",
        )
        (cs_dir / "scene" / "s02.py").write_text(
            "import common as C\nimport cs\nS = cs.Scene()\nC.ocean(S)\nC.hud(S)\n"
            "xray.xray_body(S, h, bpm=120)\nS.shot(0, (0, -2, 1), (0, 0, 0), 35)\n"
            "S.shot(2.0, (1, -2, 1), (0, 0, 0), 40)\nS.shot(3.5, (-1, -2, 1), (0, 0, 0), 40)\nS.done()\n",
            encoding="utf-8",
        )
        rep_cs = evaluate_factory(cs_dir / "manifest.json", cs_dir / "scene")
        assert rep_cs.ok, f"Expected countdown-survival PASS, got issues: {rep_cs.issues}"

    print("SELF-TEST: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-render literal-staging & richness gate (G2.5/G3).")
    parser.add_argument("--manifest", type=Path, help="Factory manifest.json path")
    parser.add_argument("--scene-dir", type=Path, help="Factory scene directory path")
    parser.add_argument("--shots", type=Path, help="Studio shots.json path")
    parser.add_argument("--script", type=Path, help="Studio script.txt path")
    parser.add_argument("--src-dir", type=Path, help="Studio source directory path")
    parser.add_argument("--format", default="", help="Format override (e.g. fmt-cartoon-short, short, long)")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in gate self-tests")
    args = parser.parse_args()

    if args.self_test:
        return _run_self_test()

    if args.manifest and args.scene_dir:
        report = evaluate_factory(args.manifest, args.scene_dir, args.format or None)
    elif args.shots and args.script:
        report = evaluate_studio(args.shots, args.script, args.src_dir, args.format or "short")
    else:
        parser.error("Provide either (--manifest and --scene-dir), (--shots and --script), or --self-test.")
        return 2

    if args.json:
        print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
    else:
        print(
            f"format={report.format_name} duration={report.duration_s:.1f}s "
            f"scenes={report.total_scenes} cuts={report.total_cuts}/{report.required_cuts} "
            f"numbers={len(report.matched_numbers)}/{len(report.spoken_numbers)}"
        )
        for iss in report.issues:
            print(f"  - {iss.scope}: {iss.defect} -> FIX: {iss.fix}")
        print(report.verdict_line())
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
