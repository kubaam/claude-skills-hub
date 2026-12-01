"""Automatic set dressing: a closed world, layered props by location, background extras and living motion.

Pure host-side planning (no Blender): every set gets
- a closed world (close_world): an effectively infinite ground (1.6 km, flat around the action), a horizon ring of
  hills and drifting clouds outdoors, sand under open water, a floor under rooms. build.py adds the rest of the
  guarantee: the world background below the horizon is hazy ground, never sky, and every rendered still runs a
  ray-cast closed-world check (render.py turns it into the `closed_world` QA gate).
- props from a location palette (dress_film): a midground ring 3-12 m around the action (odd clusters, hero props
  nearest), a background layer 14-45 m out, environment motion (birds, windsock, flags, steam, blinking lights, a
  vehicle crossing the background), and per-shot top-ups until wides show >= 8 props and close shots >= 3;
- a foreground parallax prop (2.5-3.5 m from the lens, at the frame edge) in every third shot;
- background extras: cartoon cards in location outfits idling (talk, nod, think, carry) in the midground.

Everything is seeded by the set id, so a set looks the same in every shot and every render. Keep-clear zones: a
1.4 m circle around every actor position, the corridor from every camera position to its aim point, the camera
positions themselves and the footprints of authored items. Palettes use scripts/blender/build.py and kit_props.py
item types only.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
import math
import random
import zlib

LOCATIONS: tuple[str, ...] = ("airfield", "test_facility", "office", "home", "town", "road", "nature", "beach",
                              "farm", "underwater", "none")
NO_SKY = frozenset({"studio", "underwater"})  # light presets without clouds
OUTDOOR_HORIZON = frozenset({"hills", "mountains", "city"})
GROUND_SIZE = 1600.0  # metres: rays from any preset camera meet ground long before the edge (fog hides the rest)
WIDE_TYPES = frozenset({"wide", "env_move", "birdseye", "low", "two_shot", "ots"})
VISIBLE_TARGET = {"wide": 8, "close": 3}  # distinct dressed/authored props on screen (coordinator rule 2026-11-25)
FG_EVERY = 3  # a foreground parallax prop in every third shot (~1/3 of shots)
ACTOR_CLEAR = 1.4
CORRIDOR = 0.7  # a portrait frame is narrow: a wider corridor leaves no ground in the frame to dress

Item = dict[str, object]
P = tuple[str, Item]  # (type, extra fields)

# Prop palettes per location: mid (around the action), bg (silhouettes behind), fg (parallax, small),
# env (living motion), outfits for extras, a background vehicle that drives across in wides.
PALETTES: dict[str, dict[str, object]] = {
    "airfield": {
        "mid": [("traffic_cone", {}), ("traffic_cone", {}), ("baggage_cart", {}), ("crate", {"size": 0.9}),
                ("barrel", {}), ("toolbox", {}), ("warning_sign", {"text": "JET BLAST"}), ("ladder", {}),
                ("truck", {"color": "#d9a441", "cargo": "#efe3c8"}), ("street_lamp", {})],
        "bg": [("hangar", {}), ("hangar", {"color": "#c9ced2"}), ("control_tower", {}), ("building", {"size": [16, 10, 8]}),
               ("fence", {}), ("windsock", {}), ("flagpole", {"color": "#2f5fb3"})],
        "fg": [("traffic_cone", {}), ("crate", {"size": 0.7}), ("barrel", {})],
        "env": [("windsock", {}), ("birds", {})],
        "vehicle": ("baggage_cart", {}),
        "outfits": [("vest_hivis", "hardhat"), ("uniform", "cap"), ("vest_hivis", None), ("overalls", "cap")],
    },
    "test_facility": {
        "mid": [("pipes", {"length": 5.0}), ("gauge", {}), ("crate", {"size": 0.9}), ("barrel", {}),
                ("barrel", {"color": "#c4473a"}), ("toolbox", {}), ("warning_sign", {"text": "HIGH PRESSURE"}),
                ("worker_lamp", {}), ("ladder", {}), ("hand_pump", {"rate": 0.8}), ("trash_bin", {})],
        "bg": [("tower_crane", {"height": 18.0}), ("building", {"size": [18, 10, 12], "roof": "flat"}),
               ("pipes", {"length": 9.0}), ("steam", {"height": 4.0}), ("truck", {"color": "#5a86b4"}),
               ("flagpole", {"color": "#d9a441"})],
        "fg": [("crate", {"size": 0.7}), ("barrel", {}), ("traffic_cone", {})],
        "env": [("steam", {"height": 3.5}), ("worker_lamp", {})],
        "vehicle": ("truck", {"color": "#d9a441"}),
        "outfits": [("lab_coat", None), ("overalls", "hardhat"), ("vest_hivis", "hardhat"), ("lab_coat", None)],
    },
    "office": {
        "mid": [("table", {"width": 1.6}), ("chair", {}), ("shelf", {}), ("cabinet", {}), ("potted_plant", {}),
                ("desk_lamp", {}), ("laptop", {}), ("mug", {}), ("poster", {"text": "SAFETY FIRST"}),
                ("trash_bin", {}), ("tv", {})],
        "bg": [("shelf", {}), ("cabinet", {}), ("potted_plant", {"height": 1.4}), ("door", {})],
        "fg": [("potted_plant", {}), ("chair", {}), ("trash_bin", {})],
        "env": [],
        "vehicle": None,
        "outfits": [("suit", None), ("tshirt", None), ("suit", None), ("hoodie", None)],
    },
    "home": {
        "mid": [("sofa", {}), ("table", {}), ("chair", {}), ("rug", {}), ("tv", {}), ("potted_plant", {}),
                ("shelf", {}), ("desk_lamp", {})],
        "bg": [("shelf", {}), ("cabinet", {}), ("door", {}), ("window", {})],
        "fg": [("potted_plant", {}), ("chair", {})],
        "env": [],
        "vehicle": None,
        "outfits": [("tshirt", None), ("hoodie", None), ("dress", None)],
    },
    "town": {
        "mid": [("street_lamp", {}), ("bench", {}), ("mailbox", {}), ("fire_hydrant", {}), ("trash_bin", {}),
                ("bicycle", {}), ("bus_stop", {}), ("traffic_light", {}), ("potted_plant", {}), ("signpost", {})],
        "bg": [("building", {}), ("building", {"roof": "flat"}), ("building", {}), ("tree", {}),
               ("billboard", {}), ("flagpole", {})],
        "fg": [("fire_hydrant", {}), ("trash_bin", {}), ("bush", {})],
        "env": [("birds", {}), ("flagpole", {})],
        "vehicle": ("bus", {}),
        "outfits": [("hoodie", None), ("tshirt", None), ("dress", None), ("suit", None)],
    },
    "road": {
        "mid": [("traffic_cone", {}), ("signpost", {}), ("street_lamp", {}), ("bush", {}), ("rock_big", {}),
                ("fence", {}), ("mailbox", {}), ("tree", {})],
        "bg": [("tree", {}), ("pine_tree", {}), ("building", {}), ("pine_tree", {}), ("tree", {})],
        "fg": [("bush", {}), ("rock_big", {}), ("traffic_cone", {})],
        "env": [("birds", {})],
        "vehicle": ("truck", {}),
        "outfits": [("tshirt", None), ("hoodie", None), ("vest_hivis", "cap")],
    },
    "nature": {
        "mid": [("bush", {}), ("flowers", {}), ("rock_big", {}), ("tree", {}), ("pine_tree", {}), ("bush", {}),
                ("flowers", {}), ("tent", {}), ("campfire", {})],
        "bg": [("tree", {}), ("pine_tree", {}), ("tree", {}), ("rock_big", {"scale": 2.0}), ("pine_tree", {})],
        "fg": [("bush", {}), ("flowers", {}), ("rock_big", {})],
        "env": [("birds", {})],
        "vehicle": None,
        "outfits": [("tshirt", "cap"), ("hoodie", None), ("tunic", None)],
    },
    "beach": {
        "mid": [("palm_tree", {}), ("rock_big", {}), ("bucket", {}), ("bench", {}), ("flowers", {}), ("barrel", {})],
        "bg": [("palm_tree", {}), ("sailboat", {}), ("boat", {}), ("rock_big", {"scale": 2.5}), ("palm_tree", {})],
        "fg": [("rock_big", {}), ("bucket", {})],
        "env": [("birds", {}), ("flagpole", {})],
        "vehicle": None,
        "outfits": [("tshirt", None), ("dress", None)],
    },
    "underwater": {  # the sea floor: rocks only (nothing that lives on land, nothing that flies)
        "mid": [("rock_big", {}), ("rock_big", {"scale": 0.6}), ("rock_big", {"scale": 1.4}), ("rock_big", {"scale": 0.8})],
        "bg": [("rock_big", {"scale": 3.0}), ("rock_big", {"scale": 2.2}), ("rock_big", {"scale": 4.0})],
        "fg": [("rock_big", {"scale": 0.7})],
        "env": [],
        "vehicle": None,
        "outfits": [],  # nobody stands on the sea floor
    },
    "farm": {
        "mid": [("fence", {}), ("barrel", {}), ("crate", {}), ("bucket", {}), ("ladder", {}), ("tree", {}),
                ("bush", {}), ("mailbox", {})],
        "bg": [("building", {"roof": "gable", "color": "#b8664a"}), ("tree", {}), ("bush", {}),
               ("pine_tree", {}), ("tree", {})],
        "fg": [("bush", {}), ("barrel", {}), ("crate", {})],
        "env": [("birds", {}), ("windsock", {})],
        "vehicle": ("truck", {"color": "#4f8a3a"}),
        "outfits": [("overalls", "cowboy"), ("tshirt", "cap"), ("dress", None)],
    },
}
# footprint radius (m) used for keep-clear and spacing; unknown types default to 0.8
RADIUS: dict[str, float] = {
    "hangar": 16.0, "storage_tank": 9.5, "control_tower": 3.5, "building": 8.0, "tower_crane": 4.0, "truck": 4.0, "bus": 6.0,
    "train_car": 6.5, "locomotive": 4.6, "tree": 2.5, "pine_tree": 2.0, "palm_tree": 2.0, "wind_turbine": 3.0,
    "tent": 1.6, "emus": 6.0, "pond": 3.0, "sofa": 1.2, "table": 1.0, "bed": 1.4, "shelf": 0.8, "baggage_cart": 1.6, "billboard": 3.2,
    "bus_stop": 1.8, "pipes": 4.8, "fence": 8.0, "sailboat": 3.5, "boat": 2.2, "rug": 1.4, "airliner": 16.0,
    "tank": 20.0, "car": 2.5, "room": 6.0, "rock_big": 1.0, "campfire": 0.8, "bicycle": 1.0, "windsock": 0.6,
}
NO_FOOTPRINT = frozenset({"ground", "road", "water", "hills", "mountains", "clouds", "city", "forest", "rocks",
                          "birds", "river", "crosswalk", "rail"})
EXTRA_POSES = ("arms_crossed", "think", "explain", "hands_hips", "stand", "phone", "lean_wall", "carry_box",
               "thinking_chin", "point")
EXTRA_ACTIONS = ("talk", "nod", "none", "talk", "none")
EXTRA_PROPS = ("book", "coffee_mug", "wrench", "briefcase", "phone", None, None, None)
SHIRTS = ("#d9482f", "#2d6cdf", "#3f7f5f", "#c9a227", "#7a3b8f", "#e9a3c9", "#5a86b4", "#8a5a3a", "#4f8a8b")


@dataclass
class ShotView:
    """What the dresser needs from one planned shot (plan.py fills it after the camera track)."""

    index: int
    set: str
    camera_type: str
    rows: list[list[float]]  # camera rows of the rendered frames (plan.camera_row layout)
    aims: list[tuple[float, float, float]]
    actors: list[tuple[float, float]]  # sampled actor ground positions
    width: int
    height: int


@dataclass
class ExtraSpec:
    id: str
    at: tuple[float, float]
    pose: str
    action: str
    facing: str
    look: dict[str, object]
    height: float


@dataclass
class Dressing:
    items: dict[str, list[Item]] = field(default_factory=dict)  # per set: authored + closed world + dressed
    fg: dict[int, list[Item]] = field(default_factory=dict)  # per shot: foreground parallax props
    extras: dict[int, list[ExtraSpec]] = field(default_factory=dict)  # per shot: extras in frame
    vehicles: dict[str, Item] = field(default_factory=dict)  # per set: the crossing vehicle (mover)
    log: list[str] = field(default_factory=list)


def _rng(*parts: object) -> random.Random:
    return random.Random(zlib.crc32("/".join(map(str, parts)).encode("utf-8")))


def is_indoor(items: Sequence[Item]) -> bool:
    return any(it.get("type") == "room" for it in items)


def location_kind(set_id: str, items: Sequence[Item], explicit: str | None = None) -> str:
    """The location palette of a set: explicit `dress`, else inferred from its items."""
    if explicit:
        if explicit not in LOCATIONS:
            raise ValueError(f"set {set_id!r}: unknown dress {explicit!r}; known: {', '.join(LOCATIONS)}")
        return explicit
    types = {str(it.get("type")) for it in items}
    kinds = {str(it.get("kind")) for it in items if it.get("type") == "ground"}
    if "room" in types:
        return "home" if types & {"bed", "sofa"} else "office"
    if "tank" in types or types & {"pipes", "gauge", "tower_crane"}:
        return "test_facility"
    if "airliner" in types or types & {"hangar", "control_tower"}:
        return "airfield"
    if "water" in types and ("sand" in kinds or types & {"palm_tree", "boat", "sailboat"}):
        return "beach"
    if types & {"building", "city"}:
        return "town"
    if "road" in types:
        return "road"
    if "field" in kinds or types & {"fence"} and "grass" in kinds:
        return "farm"
    return "nature"


def close_world(items: Sequence[Item], preset: str = "day") -> list[Item]:
    """The set's items plus what closes the world: ground everywhere, a horizon ring and sky life outdoors."""
    out = [dict(it) for it in items]
    types = {str(it.get("type")) for it in out}
    indoor = "room" in types
    if "ground" not in types:
        if indoor:
            out.insert(0, {"type": "ground", "kind": "floor", "size": [GROUND_SIZE], "z": -0.12, "blades": False,
                           "hills": 0.0})
        elif "water" in types:
            out.insert(0, {"type": "ground", "kind": "sand", "size": [GROUND_SIZE], "z": -0.6, "flat_radius": 170,
                           "blades": False})
        else:
            out.insert(0, {"type": "ground", "kind": "grass", "size": [GROUND_SIZE], "flat_radius": 60,
                           "blade_area": [-1, -1, 1, 1], "density": 1})
    land = next((it for it in out if it.get("type") == "ground"), {})  # a designed place sets these two flags
    if not indoor and not types & OUTDOOR_HORIZON and land.get("horizon") is not False:
        out.append({"type": "hills", "distance": 170, "count": 8})
    if not indoor and "clouds" not in types and preset not in NO_SKY and land.get("clouds") is not False:
        out.append({"type": "clouds", "count": 6})
    return out


RECT_TYPES = frozenset({"tank", "building", "box", "airliner"})


def _rects(items: Sequence[Item]) -> list[tuple[float, float, float, float]]:
    """Axis-aligned footprints (x0, y0, x1, y1) of the big rectangular items (a circle would block a whole yard)."""
    out = []
    for it in items:
        t = str(it.get("type"))
        at = it.get("at")
        if t not in RECT_TYPES or not (isinstance(at, (list, tuple)) and len(at) == 2):
            continue
        x, y = float(at[0]), float(at[1])
        if t == "airliner":
            L = float(it.get("length", 28.0))  # type: ignore[arg-type]
            hw, hd = L / 2, 0.1 * L  # the fuselage; props may stand under the high, thin wings
        else:
            size = it.get("size") or ([36, 10, 5] if t == "tank" else [10, 10, 9] if t == "building" else [1, 1, 1])
            hw, hd = float(size[0]) / 2 + (0.5 if t == "tank" else 0), float(size[1]) / 2 + (0.5 if t == "tank" else 0)  # type: ignore[index]
        out.append((x - hw - 0.4, y - hd - 0.4, x + hw + 0.4, y + hd + 0.4))
    return out


def _footprints(items: Sequence[Item]) -> list[tuple[float, float, float]]:
    out = []
    for it in items:
        t = str(it.get("type"))
        if t in NO_FOOTPRINT or t in RECT_TYPES:
            continue
        at = it.get("at") or it.get("center")
        if isinstance(at, (list, tuple)) and len(at) == 2:
            r = RADIUS.get(t, 0.8)
            hint = it.get("footprint")
            if isinstance(hint, (int, float)) and not isinstance(hint, bool):
                r = float(hint)
            if t in ("building", "box", "tank") and isinstance(it.get("size"), list) and it["size"]:
                r = max(float(v) for v in it["size"][:2]) / 2 + 0.5  # type: ignore[index, union-attr]
            out.append((float(at[0]), float(at[1]), r * float(it.get("scale", 1.0))))  # type: ignore[arg-type]
        elif t == "fence" and isinstance(it.get("start"), list) and isinstance(it.get("end"), list):
            (x0, y0), (x1, y1) = it["start"], it["end"]  # type: ignore[misc]
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2))
            out += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, 0.6) for k in range(n + 1)]
    return out


def _seg_dist(p: tuple[float, float], a: Sequence[float], b: Sequence[float]) -> float:
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    k = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - k * dx, p[1] - ay - k * dy)


class _Space:
    """Free ground for new props: keep-clear circles, camera corridors and placed footprints."""

    def __init__(self, views: Sequence[ShotView], items: Sequence[Item]) -> None:
        self.actors = [p for v in views for p in v.actors]
        self.corridors: list[tuple[Sequence[float], Sequence[float]]] = []
        self.cams: list[tuple[float, float]] = []
        for v in views:
            for k in sorted({*range(0, len(v.rows), 3), len(v.rows) - 1}):  # the whole camera path (glides)
                self.corridors.append((v.rows[k][0:2], v.aims[k][0:2]))
                self.cams.append((v.rows[k][0], v.rows[k][1]))
        self.taken = _footprints(items)
        self.rects = _rects(items)

    def free(self, x: float, y: float, r: float) -> bool:
        if any(math.hypot(x - ax, y - ay) < ACTOR_CLEAR + r for ax, ay in self.actors):
            return False
        if any(math.hypot(x - cx, y - cy) < r + 1.0 for cx, cy in self.cams):
            return False
        if any(_seg_dist((x, y), a, b) < CORRIDOR + 0.5 * r for a, b in self.corridors):
            return False
        if any(x0 - r < x < x1 + r and y0 - r < y < y1 + r for x0, y0, x1, y1 in self.rects):
            return False
        return all(math.hypot(x - tx, y - ty) > tr + r + 0.4 for tx, ty, tr in self.taken)

    def take(self, x: float, y: float, r: float) -> None:
        self.taken.append((x, y, r))


def _item(kind: str, extra: Item, x: float, y: float, rnd: random.Random, idx: str) -> Item:
    it: Item = {"type": kind, **{k: (list(v) if isinstance(v, list) else v) for k, v in extra.items()}}
    if kind == "fence":
        L = 8.0
        a = rnd.uniform(-0.25, 0.25)
        it["start"], it["end"] = [x - L / 2 * math.cos(a), y - L / 2 * math.sin(a)], [x + L / 2 * math.cos(a),
                                                                                       y + L / 2 * math.sin(a)]
    else:
        it["at"] = [round(x, 2), round(y, 2)]
    if kind in ("tree", "pine_tree", "palm_tree", "rock_big", "bush", "flowers", "shelf", "potted_plant"):
        it.setdefault("seed", rnd.randrange(1, 999))
    if kind not in ("fence", "building", "tree", "hills", "birds", "steam", "hangar", "control_tower"):
        it.setdefault("yaw", round(rnd.uniform(-15, 15), 1))  # props face the camera side (-Y), varied a little
        s = rnd.uniform(0.85, 1.15)
        if kind not in ("gauge", "counter", "poster", "warning_sign"):
            it.setdefault("scale", round(s, 2))
    if kind == "building":
        it.setdefault("size", [rnd.uniform(9, 16), rnd.uniform(8, 12), rnd.uniform(7, 16)])
        it["size"] = [round(float(v), 1) for v in it["size"]]  # type: ignore[union-attr]
    if kind == "birds":
        it["z"] = round(rnd.uniform(14, 24), 1)
    it["id"] = idx
    it["dressed"] = True
    return it


def _centre(views: Sequence[ShotView]) -> tuple[float, float]:
    pts = [p for v in views for p in v.actors] or [(a[0], a[1]) for v in views for a in v.aims]
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else (0.0, 0.0)


def _room_rect(items: Sequence[Item]) -> tuple[float, float, float, float] | None:
    for it in items:
        if it.get("type") == "room":
            w, d = (float(v) for v in (it.get("size") or [8, 8, 3.2])[:2])  # type: ignore[union-attr]
            return (-w / 2 + 0.5, -d / 2 + 0.5, w / 2 - 0.5, d / 2 - 0.2)
    return None


def _place_ring(space: _Space, rnd: random.Random, cx: float, cy: float, r0: float, r1: float, rad: float,
                tries: int = 60, rect: tuple[float, float, float, float] | None = None) -> tuple[float, float] | None:
    if rect is not None:  # indoors: anywhere inside the walls, the back half first (props face the open front)
        x0, y0, x1, y1 = rect
        for i in range(tries):
            lo = y0 + (y1 - y0) * (0.35 if i < tries // 2 else 0.0)
            x, y = rnd.uniform(x0 + rad, x1 - rad), rnd.uniform(lo + rad, y1 - rad)
            if space.free(x, y, rad):
                return x, y
        return None
    for _ in range(tries):
        a = math.radians(rnd.uniform(-115, 115))  # mostly behind (+Y) and beside the action, never in front of it
        r = rnd.uniform(r0, r1)
        x, y = cx + math.sin(a) * r, cy + math.cos(a) * r
        if space.free(x, y, rad):
            return x, y
    return None


def visible(row: Sequence[float], pos: Sequence[float], width: int, height: int, z: float = 0.6,
            boxes: Sequence[object] = ()) -> bool:
    """In the frame (and, given obstacle boxes, not hidden behind a tank, fuselage or building)."""
    from .plan import _ray_span, project

    x, y, d = project(row, (pos[0], pos[1], z), width, height)
    if not (d > 0.8 and math.isfinite(x) and -0.02 * width <= x <= 1.02 * width and 0 <= y <= height * 1.02):
        return False
    if boxes:
        v = (pos[0] - row[0], pos[1] - row[1], z - row[2])
        L = math.sqrt(sum(c * c for c in v))
        u = (v[0] / L, v[1] / L, v[2] / L)
        for b in boxes:
            sp = _ray_span(row[0:3], u, b)  # type: ignore[arg-type]
            if sp is not None and sp[0] < L - 0.3:
                return False
    return True


def _anchor(it: Item) -> tuple[float, float] | None:
    at = it.get("at") or it.get("center")
    if isinstance(at, (list, tuple)) and len(at) == 2:
        return float(at[0]), float(at[1])
    if isinstance(it.get("start"), list) and isinstance(it.get("end"), list):
        (x0, y0), (x1, y1) = it["start"], it["end"]  # type: ignore[misc]
        return (x0 + x1) / 2, (y0 + y1) / 2
    return None


STRUCTURES = frozenset({"tank", "airliner", "building", "room", "hangar", "fence", "control_tower", "tower_crane"})


def count_visible(view: ShotView, items: Sequence[Item]) -> int:
    """Props (not terrain, not the big structures of the place) whose anchor is in the middle frame, unhidden."""
    from .plan import set_obstacles

    row = view.rows[len(view.rows) // 2]
    boxes = set_obstacles(items)
    n = 0
    for it in items:
        if str(it.get("type")) in NO_FOOTPRINT | STRUCTURES:
            continue
        a = _anchor(it)
        if a is not None and visible(row, a, view.width, view.height, boxes=boxes):
            n += 1
    return n


def _frustum_point(view: ShotView, rnd: random.Random, d0: float, d1: float) -> tuple[float, float]:
    from .plan import camera_basis, frame_height_at

    row = view.rows[len(view.rows) // 2]
    f, r, _ = camera_basis(row)
    fl = math.hypot(f[0], f[1]) or 1.0
    fx, fy = f[0] / fl, f[1] / fl
    rl = math.hypot(r[0], r[1]) or 1.0
    rx, ry = r[0] / rl, r[1] / rl
    d = rnd.uniform(d0, d1)
    half_w = frame_height_at(row[6], d, view.width, view.height) * view.width / view.height / 2
    s = rnd.uniform(-0.9, 0.9) * half_w
    return row[0] + fx * d + rx * s, row[1] + fy * d + ry * s


def dress_film(sets: dict[str, tuple[list[Item], str | None, float]], views: Sequence[ShotView],
               presets: dict[str, str]) -> Dressing:
    """Dress every set used by `views`. sets: id -> (authored items, explicit dress kind or None, density)."""
    out = Dressing()
    by_set: dict[str, list[ShotView]] = {}
    for v in views:
        by_set.setdefault(v.set, []).append(v)
    for sid, (authored, explicit, density) in sets.items():
        items = close_world(authored, presets.get(sid, "day"))
        sviews = by_set.get(sid, [])
        kind = location_kind(sid, authored, explicit)
        out.items[sid] = items
        if kind == "none" or density <= 0 or not sviews:
            continue
        pal = PALETTES[kind]
        rnd = _rng("dress", sid)
        space = _Space(sviews, items)
        cx, cy = _centre(sviews)
        indoor = is_indoor(authored)
        rect = _room_rect(authored)
        added = 0

        def add(kind_extra: P, x: float, y: float, tag: str) -> bool:
            nonlocal added
            t, extra = kind_extra
            rad = RADIUS.get(t, 0.8) * float(extra.get("scale", 1.0))  # type: ignore[arg-type]
            if not space.free(x, y, rad):
                return False
            items.append(_item(t, extra, x, y, rnd, f"dress_{sid}_{tag}{added}"))
            space.take(x, y, rad)
            added += 1
            return True

        mid: list[P] = list(pal["mid"])  # type: ignore[arg-type]
        bg: list[P] = list(pal["bg"])  # type: ignore[arg-type]
        n_mid = round(8 * density)
        n_bg = 0 if indoor else round(6 * density)
        for i in range(n_mid):
            ke = mid[i % len(mid)] if i < len(mid) else rnd.choice(mid)
            rad = RADIUS.get(ke[0], 0.8)
            r0, r1 = (2.5, 6.5) if indoor else (3.0 + rad, 12.0 + rad)
            for _ in range(3):  # odd clusters of 3: a second piece next to the first, sometimes
                p = _place_ring(space, rnd, cx, cy, r0, r1, rad, rect=rect)
                if p is not None and add(ke, *p, "m"):
                    break
        for i in range(n_bg):
            ke = bg[i % len(bg)]
            rad = RADIUS.get(ke[0], 0.8)
            p = _place_ring(space, rnd, cx, cy, 14.0 + rad, 45.0 + rad, rad)
            if p is not None:
                add(ke, *p, "b")
        if not indoor:
            for ke in pal["env"]:  # type: ignore[union-attr]
                p = _place_ring(space, rnd, cx, cy, 6.0, 20.0, 0.6)
                if p is not None:
                    add(ke, *p, "e")
            veh = pal.get("vehicle")
            if isinstance(veh, tuple) and any(v.camera_type in WIDE_TYPES for v in sviews):
                t, extra = veh
                lane_y = cy + 16.0
                it = _item(t, extra, cx, lane_y, rnd, f"dress_{sid}_vehicle")
                it.pop("scale", None)
                it["yaw"] = 0.0
                out.vehicles[sid] = it
                items.append(it)
        # per-shot top-ups: every shot must read as a lived-in place
        for v in sviews:
            cls = "wide" if v.camera_type in WIDE_TYPES else "close"
            want = VISIBLE_TARGET[cls] if not indoor else min(VISIBLE_TARGET[cls], 5)  # a room holds fewer
            have = count_visible(v, items)
            srnd = _rng("top", sid, v.index)
            from .plan import set_obstacles

            boxes = set_obstacles(items)
            tries = 0
            small = [ke for ke in mid if RADIUS.get(ke[0], 0.8) <= 0.8] or mid
            while have < want and tries < 700:
                tries += 1
                ke = srnd.choice(mid if tries < 150 else small)  # crowded frames take the small props
                d0, d1 = (2.5, 18.0 if tries < 350 else 32.0) if cls == "wide" else (2.5, 12.0)
                x, y = _frustum_point(v, srnd, d0, d1)
                if rect is not None and not (rect[0] < x < rect[2] and rect[1] < y < rect[3]):
                    continue
                if not visible(v.rows[len(v.rows) // 2], (x, y), v.width, v.height, boxes=boxes):
                    continue  # ground under the frame edge (low cameras see ground only far away)
                if add(ke, x, y, f"s{v.index}_"):
                    have += 1
            out.log.append(f"set {sid} ({kind}) shot {v.index}: {have} props on screen (target {want})")
        # foreground parallax: one small prop at the frame edge, near the lens, in every third shot
        fgp: list[P] = list(pal["fg"])  # type: ignore[arg-type]
        for v in sviews:
            if v.index % FG_EVERY != 1 or v.camera_type in ("insert", "pov", "birdseye"):
                continue
            from .plan import camera_basis, frame_height_at

            row = v.rows[len(v.rows) // 2]
            f, r, _ = camera_basis(row)
            fl, rl = math.hypot(f[0], f[1]) or 1.0, math.hypot(r[0], r[1]) or 1.0
            aim = v.aims[len(v.aims) // 2]
            d = max(1.2, min(3.0, 0.55 * math.hypot(aim[0] - row[0], aim[1] - row[1])))  # in front of the subject
            half_w = frame_height_at(row[6], d, v.width, v.height) * v.width / v.height / 2
            spot = None
            for side in ((1, -1) if v.index % 2 else (-1, 1)):  # the frame edge; the other side when an actor is there
                x = row[0] + f[0] / fl * d + r[0] / rl * side * half_w * 0.85
                y = row[1] + f[1] / fl * d + r[1] / rl * side * half_w * 0.85
                if all(math.hypot(x - ax, y - ay) >= 0.9 for ax, ay in space.actors):
                    spot = (x, y)
                    break
            if spot is None:
                continue
            t, extra = _rng("fg", sid, v.index).choice(fgp)
            it = _item(t, extra, spot[0], spot[1], rnd, f"fg_{v.index}")
            it["scale"] = 1.0
            out.fg[v.index] = [it]
        # extras: people of this place, placed where the shots look; a person stays put for every later shot
        outfits = pal["outfits"]  # type: ignore[assignment]
        people: list[ExtraSpec] = []
        prnd = _rng("people", sid)

        def person(x: float, y: float) -> ExtraSpec:
            outfit, hat = prnd.choice(outfits)  # type: ignore[misc]
            look: dict[str, object] = {"style": "cartoon", "outfit": outfit, "seed": prnd.randrange(1, 999),
                                       "shirt": prnd.choice(SHIRTS),
                                       "hair": prnd.choice(("short", "bob", "curly", "ponytail", "spiky"))}
            if hat:
                look["headwear"] = hat
            prop = prnd.choice(EXTRA_PROPS)
            if prop:
                look["prop"] = prop
            return ExtraSpec(f"x_{sid}_{len(people)}", (round(x, 2), round(y, 2)), prnd.choice(EXTRA_POSES),
                             prnd.choice(EXTRA_ACTIONS), prnd.choice(("left", "right", "camera", "auto")), look,
                             round(prnd.uniform(1.65, 1.9), 2))

        for v in sviews:
            row = v.rows[len(v.rows) // 2]
            want = 0 if v.camera_type in ("insert", "pov") else (2 if v.camera_type in WIDE_TYPES else 1)
            want = 0 if not outfits else round(want * min(density, 1.5))
            seen = [e for e in people if visible(row, e.at, v.width, v.height, 1.0)]
            tries = 0
            while len(seen) < want and tries < 60:
                tries += 1
                d0, d1 = (6.0, 18.0) if v.camera_type in WIDE_TYPES else (4.5, 10.0)
                x, y = _frustum_point(v, prnd, d0, d1)
                if rect is not None and not (rect[0] < x < rect[2] and rect[1] < y < rect[3]):
                    continue
                if not space.free(x, y, 0.5) or not visible(row, (x, y), v.width, v.height, 1.0):
                    continue
                space.take(x, y, 0.6)
                people.append(person(x, y))
                seen.append(people[-1])
            if seen:
                out.extras[v.index] = seen[:3]
        out.log.append(f"set {sid} ({kind}): +{added} props, {len(people)} extras, "
                       f"{'vehicle' if sid in out.vehicles else 'no vehicle'}")
    return out


def vehicle_frames(item: Item, start_s: float, n: int, fps: float, speed: float = 3.0,
                   span: float = 120.0) -> list[list[float]]:
    """Mover rows [x, y, z, yaw] for a background vehicle driving along +X in film time (continuous over cuts)."""
    x0, y0 = (float(v) for v in item["at"])  # type: ignore[union-attr]
    rows = []
    for k in range(n):
        t = start_s + k / fps
        x = x0 - span / 2 + math.fmod(speed * t + span / 2, span)
        rows.append([round(x, 3), y0, 0.0, 0.0])
    return rows
