"""Compile a brief (brief.py) into a complete film spec: the craft a weak writer model cannot do.

Deterministic: the same brief always gives the same spec. Rules encoded here (from look-research.md,
craft-playbook.md and the authoring guide):
- camera per beat (hook MCU, setup wide, doubt two-shot, escalation alternates env/insert/OTS/low, reveal MCU at
  night, payoff wide), never the same camera type twice in a row; an insert looks at the beat's story prop;
- every place is a set with its location palette (the set dresser and closed world fill the rest at render time),
  its big story objects behind the action and its story props beside the hero;
- every character gets a role look with a distinct colour and silhouette; acting = one pose or action per beat,
  plus a take on the word where a story prop changes;
- light per beat (studio indoors, night for the reveal), music mood per style, chapters for long form.
"""

from __future__ import annotations

import re

from dataclasses import replace

from .brief import ROLES, Beat, Brief, Prop
from .dress import GROUND_SIZE, RADIUS
from .plan import custom_extent

Json = dict[str, object]

SHIRTS: tuple[str, ...] = ("#2d6cdf", "#d9482f", "#2f9e44", "#7a3b8f", "#d9a441")
RECOLOUR = frozenset({"tshirt", "hoodie", "dress", "robe", "tunic"})  # outfits whose main colour is the shirt
INDOOR = frozenset({"office", "home"})
GROUND = {"airfield": "asphalt", "test_facility": "stone", "town": "asphalt", "road": "grass", "nature": "grass",
          "beach": "sand", "farm": "field", "underwater": "seabed"}
WORLD_OF: dict[str, str] = {"office": "studio", "home": "studio", "underwater": "underwater"}  # place kind -> light
MOOD = {"story": "curious", "explainer": "curious", "whatif": "mystery"}

# do -> (pose, action)
ACTS: dict[str, tuple[str, str]] = {
    "stand": ("stand", "none"), "talk": ("stand", "talk"), "explain": ("explain", "talk"), "point": ("point", "none"),
    "laugh": ("hands_hips", "none"), "mock": ("arms_crossed", "none"), "think": ("thinking_chin", "none"),
    "walk": ("stand", "walk"), "run": ("stand", "run"), "pump": ("stand", "pump"), "work": ("stand", "work"),
    "cheer": ("cheer", "none"), "shocked": ("surprised", "none"), "scared": ("scared", "none"),
    "sad": ("dejected", "none"), "angry": ("angry", "none"), "shrug": ("shrug", "none"),
    "facepalm": ("facepalm", "none"), "present": ("present", "none"), "wave": ("stand", "wave"),
    "fall": ("stand", "fall"), "carry": ("carry_box", "none"), "sneak": ("stand", "sneak"),
    "celebrate": ("celebrate_jump", "none"), "salute": ("salute", "none"), "phone": ("phone", "none"),
    "kneel": ("kneel", "none"), "hide": ("hide", "none"),
}
MOVES: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {  # do -> (from, to) on the stage
    "walk": ((-1.6, 0.0), (1.6, 0.2)), "run": ((-6.0, 0.0), (6.0, 0.3)), "sneak": ((-0.9, 0.0), (0.9, 0.1)),
}
REACT_ON_CHANGE = frozenset({"stand", "talk", "explain", "think", "point", "mock", "laugh"})
# preferred camera per beat, in order of preference; the first that differs from the previous shot wins
CAMERAS: dict[str, tuple[str, ...]] = {
    # the first frame shows the person WITH the thing the story is about (owner 2026-11-26: "at the start there
    # is only a character talking for a terribly long time"); the director cuts in on a word mid-line
    "hook": ("wide", "low", "mcu"),
    "bridge": ("wide", "env_move", "low"),
    "setup": ("wide", "two_shot", "low"),
    "doubt": ("two_shot", "reaction", "ots", "mcu"),
    "escalate": ("env_move", "insert", "ots", "low", "mcu"),
    "rehook": ("low", "wide", "mcu"),
    "reveal": ("mcu", "reaction", "low"),
    "payoff": ("low", "wide", "env_move"),  # a low hero angle keeps the payoff character big, story object behind
}
PROP_SPOT: dict[str, tuple[float, float]] = {"counter": (1.6, 1.4), "gauge": (-1.4, 1.1), "sign": (-2.3, 1.8)}
PROP_Z: dict[str, float] = {"counter": 1.75, "gauge": 1.3, "sign": 1.85}  # height of the readable face
INSERT_FROM: dict[str, tuple[float, float, float]] = {  # lens offset from the insert target, and its lens (mm)
    "counter": (0.5, -3.8, -0.1), "gauge": (-0.4, -3.0, 0.0), "sign": (-0.5, -4.2, -0.1), "crack": (0.4, -7.25, -0.25)}
INSERT_LENS: dict[str, float] = {"counter": 35.0, "gauge": 40.0, "sign": 35.0, "crack": 30.0}
PUMP_SPOT = (0.75, 0.05)
OTHER_AT = (2.2, 0.3)
OBJECT_X = (0.0, -15.0, 15.0)
# story objects up to this footprint radius stand 5.5 m apart, so the hero and the named one share a frame
# (live run: two tanks 15 m to the sides were specks behind a winch in every shot)
NEAR_X = (0.0, -3.4, 3.4)
NEAR_SLOT_MAX_R = 2.4
# height (m) of the tall catalogue objects: a tall object stands far enough back to be seen whole
OBJECT_HEIGHT: dict[str, float] = {"storage_tank": 15.0, "hangar": 10.0, "control_tower": 14.0, "tower_crane": 22.0,
                                   "building": 9.0, "wind_turbine": 30.0, "rocket": 14.0, "castle_wall": 6.5,
                                   "billboard": 7.0, "bridge": 6.0, "forest": 8.0, "palm_tree": 7.0, "pine_tree": 8.0}
TALL_M = 6.0  # objects taller than this get the stand-off and an establishing camera
STANDOFF_PER_M = 0.9  # gap between the stage and a tall object's near edge, per metre of its height
ESTABLISH_LENS = 24.0
ESTABLISH_FILL = 1.7  # frame height at the object / object height (the whole silhouette plus headroom)


def _look(role: str, index: int) -> Json:
    look: Json = {"style": "cartoon", "proportions": "cartoon", "seed": 3 + 4 * index, "accent": SHIRTS[(index + 2) % 5]}
    preset = dict(ROLES[role])
    height = preset.pop("height", None)
    look.update(preset)
    if preset.get("outfit") in RECOLOUR:
        look["shirt"] = SHIRTS[index % len(SHIRTS)]
    if height is not None:
        look["height_hint"] = height
    return look


def _cast(brief: Brief) -> Json:
    cast: Json = {}
    for i, (cid, role) in enumerate(brief.cast.items()):
        look = _look(role, i)
        height = look.pop("height_hint", None)
        member: Json = {"look": look}
        if height is not None:
            member["height"] = height
        cast[cid] = member
    return cast


def object_height(obj: str, custom: dict[str, tuple[dict[str, object], ...]] | None) -> float:
    parts = (custom or {}).get(obj)
    return custom_extent(list(parts))[1] if parts else OBJECT_HEIGHT.get(obj, 0.0)


def establishing(brief: Brief, place: str) -> Json | None:
    """A camera that shows the place's tallest object whole, the stage in the foreground; None without one."""
    best: tuple[float, list[float], float] | None = None
    for item in _object_items(place, brief.objects.get(place, ()), {}, brief.custom):
        name = str(item.get("id") if item["type"] == "custom" else item["type"])
        h = object_height(name, brief.custom)
        at = item.get("at")
        if h > TALL_M and isinstance(at, list) and (best is None or h > best[0]):
            parts = brief.custom.get(name)
            r = custom_extent(list(parts))[0] if parts else RADIUS.get(name, 2.0)
            best = (h, [float(at[0]), float(at[1])], r)
    if best is None:
        return None
    h, (ox, oy), r = best
    depth = ESTABLISH_FILL * h * ESTABLISH_LENS / 24.0  # portrait frame height at depth d = d * 24 / lens
    face = oy - r  # aim at the near face: a target inside the object reads as "hidden" to the visibility gate
    return {"type": "wide", "look_at": [ox, round(face, 2), round(h * 0.45, 2)],
            "from": [round(ox + 0.25 * depth, 2), round(face - depth, 2), 1.7], "lens": ESTABLISH_LENS,
            "move": "push_in"}


# views of the story object for a shot without people: (side offset, fill, lens mm, camera height / object
# height, move). The lens always stays outside the object and frames it whole or as a clear close part.
OBJECT_VIEWS: tuple[tuple[float, float, float, float, str], ...] = (
    (0.30, 1.7, 24.0, 0.25, "push_in"), (-0.35, 1.35, 28.0, 0.55, "glide_right"), (0.12, 1.15, 35.0, 0.35, "push_in"),
    (-0.2, 2.0, 24.0, 0.15, "glide_left"))


def object_view(brief: Brief, place: str, n: int, item: Json | None = None) -> Json | None:
    """Camera on `item` (default: the place's first story object), the n-th of a cycle of outside views; None when
    the place has no object. Used for every shot nobody stands in (under water, in the sky, an empty machine)."""
    items = _object_items(place, brief.objects.get(place, ()), {}, brief.custom)
    if not items:
        return None
    item = item or items[0]
    name = str(item.get("id") if item["type"] == "custom" else item["type"])
    at = item.get("at")
    if not isinstance(at, list):
        return None
    parts = brief.custom.get(name)
    r = custom_extent(list(parts))[0] if parts else RADIUS.get(name, 2.0)
    h = max(object_height(name, brief.custom), 2.0)
    side, fill, lens, up, move = OBJECT_VIEWS[n % len(OBJECT_VIEWS)]
    size = max(h, 1.2 * r)  # a long low object (a submarine) is framed by its length, a tower by its height
    depth = fill * size * lens / 24.0
    ox, oy = float(at[0]), float(at[1])
    face = oy - r
    return {"type": "wide", "look_at": [round(ox, 2), round(face, 2), round(h * 0.5, 2)],
            "from": [round(ox + side * depth, 2), round(face - depth, 2), round(max(1.2, up * h), 2)],
            "lens": lens, "move": move}


SMALL_M = 1.6  # a thing smaller than this cannot be read 4 m behind the stage: it stands beside the hero
SMALL_CATALOGUE = frozenset({"crate", "barrel", "laptop", "trophy", "tv", "podium", "snowman", "bench", "ladder",
                             "cannon", "campfire", "bicycle", "windsock"})
NEAR_SPOTS: tuple[tuple[float, float], ...] = ((-1.3, 0.8), (-2.3, 1.2), (-3.2, 0.9))


def is_small(obj: str, custom: dict[str, tuple[dict[str, object], ...]] | None) -> bool:
    parts = (custom or {}).get(obj)
    if parts:
        r, h = custom_extent(list(parts))
        return max(2 * r, h) < SMALL_M
    return obj in SMALL_CATALOGUE


def _object_items(place: str, objects: tuple[str, ...], crack_ids: dict[str, str],
                  custom: dict[str, tuple[dict[str, object], ...]] | None = None) -> list[Json]:
    """Big story objects behind the stage (+y), spread left/right; an airliner sits in a tank when both are listed.
    Small ones stand beside the hero (live run: a rifle 4 m behind the actor was not in any frame)."""
    items: list[Json] = []
    tank_at: tuple[float, float] | None = None
    slot = 0
    near = 0
    jet_at: tuple[float, float] | None = None
    objects = tuple("tank" if o == "test_pool" else o for o in objects)  # brief name -> set item type
    for obj in sorted(objects, key=lambda o: o != "tank"):  # the tank first: an airliner goes inside it
        parts = (custom or {}).get(obj)
        r = custom_extent(list(parts))[0] if parts else RADIUS.get(obj, 2.0)
        tall = object_height(obj, custom)
        spread = OBJECT_X if r > NEAR_SLOT_MAX_R else NEAR_X
        at = (spread[slot % len(spread)], round(3.5 + r * (0.6 if obj in ("airliner", "tank") else 1.0), 2))
        if tall > TALL_M:  # demo: a 15 m tank 3.5 m behind the actors was a brown wall in every frame
            at = (at[0], round(max(3.5, STANDOFF_PER_M * tall) + r, 2))
        small = is_small(obj, custom)
        if small:
            at = NEAR_SPOTS[near % len(NEAR_SPOTS)]
            near += 1
            slot -= 1  # a near thing takes no slot behind the stage
        if obj == "airliner":
            if jet_at is None and tank_at is None:
                jet_at = at
                slot += 1
            continue  # added below, inside the tank when there is one
        slot += 1
        item: Json = {"type": obj, "at": list(at)}
        if parts:  # a writer-designed object: the kit has no model for it
            item = {"type": "custom", "id": obj, "at": list(at), "parts": [dict(p) for p in parts],
                    "footprint": round(max(0.8, r), 2)}
        if obj == "tank":
            item.update({"size": [36, 18, 1.6], "level": 1.45})
            tank_at = at
        items.append(item)
    if "airliner" in objects:
        in_tank = tank_at is not None
        spot = tank_at or jet_at or (0.0, 13.1)
        jet: Json = {"type": "airliner", "length": 30, "yaw": 0, "windows": "square", "at": list(spot),
                     "z": 0.25 if in_tank else 0.0}
        if place in crack_ids:
            jet.update({"id": crack_ids[place], "crack": 4, "crack_len": 0})
        items.append(jet)
    return items


def object_words(name: str) -> tuple[str, ...]:
    return tuple(w for w in name.lower().split("_") if len(w) >= 3)


def named_object(brief: Brief, b: Beat) -> Json | None:
    """The set item of the place's object this line names (the first one named); None when it names none."""
    low = b.text.lower()
    best: tuple[int, int, Json] | None = None  # (-words matched, first position, item)
    for item in _object_items(b.place, brief.objects.get(b.place, ()), {}, brief.custom):
        name = str(item.get("id") if item["type"] == "custom" else item["type"])
        hits = [m.start() for w in object_words(name) for m in [re.search(rf"\b{re.escape(w)}", low)] if m]
        key = (-len(hits), min(hits)) if hits else None
        if key is not None and (best is None or key < best[:2]):
            best = (key[0], key[1], item)  # "the sealed steel tank" picks sealed_steel_tank over open_steel_tank
    return best[2] if best else None


SUBJECT_LENS = 24.0
SUBJECT_MIN_M = 6.0  # lens to a far object: the actor in front of it stays whole in the frame
PORTRAIT = 9 / 16  # frame width / frame height


def subject_view(brief: Brief, item: Json) -> Json | None:
    """A camera that shows the hero (at the stage origin) together with the object the line names: the object whole
    behind or beside the actor (live run: 0 of 8 shots showed what their line said, a face or a bush filled them)."""
    at = item.get("at")
    if not isinstance(at, list):
        return None
    name = str(item.get("id") if item["type"] == "custom" else item["type"])
    parts = brief.custom.get(name)
    r = custom_extent(list(parts))[0] if parts else RADIUS.get(name, 0.6 if name in SMALL_CATALOGUE else 2.0)
    h = max(object_height(name, brief.custom), 1.0)
    ox, oy = float(at[0]), float(at[1])
    if is_small(name, brief.custom):  # beside the hero: one close frame around both
        mx = ox / 2
        return {"type": "wide", "look_at": [round(mx, 2), round(oy / 2, 2), 1.05],
                "from": [round(mx + 0.4, 2), -4.4, 1.45], "lens": 28.0, "move": "push_in"}
    # hero (origin) and object side by side, seen from the front: the lens aims between them and stands back just
    # far enough for both (live storyboard: a lens on the hero-object axis lost the hero behind the guard's pull-in)
    face = oy - r
    width = abs(ox) + 2 * r + 1.4
    depth = max(SUBJECT_MIN_M, width / PORTRAIT * 24.0 / SUBJECT_LENS, 1.25 * max(h, 1.8))
    mx, my = ox / 2, face / 2
    return {"type": "wide", "look_at": [round(mx, 2), round(my, 2), round(max(1.0, 0.45 * h), 2)],
            "from": [round(mx, 2), round(my - depth, 2), 1.6], "lens": SUBJECT_LENS, "move": "push_in"}


def _rgb(hex_colour: str) -> tuple[float, float, float]:
    return tuple(int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))  # type: ignore[return-value]


def look_world(look: dict[str, object], preset: str) -> Json:
    """World settings from a designed look: sky colours, haze, and toon light tinted by the horizon colour."""
    hz = _rgb(str(look["sky_horizon"]))
    peak = max(hz) or 1.0
    tint = [0.6 + 0.4 * c / peak for c in hz]
    b = float(look["light"])  # type: ignore[arg-type]
    haze = float(look["haze_m"])  # type: ignore[arg-type]
    lit = [round((0.35 + 1.2 * b) * t, 3) for t in tint]
    return {"preset": preset, "top": look["sky_top"], "horizon": look["sky_horizon"],
            "fog": [round(max(4.0, haze * 0.08), 1), haze], "lit": lit, "shade": [round(v * 0.22, 3) for v in lit],
            "card": [round((0.5 + 0.5 * b) * t, 3) for t in tint], "sun_elevation": look["sun_height"]}


def free_space(brief: Brief, place: str) -> bool:
    """Things move freely up and down here (water, air, space): the place kind or its designed look says so."""
    return brief.places.get(place) == "underwater" or bool(brief.looks.get(place, {}).get("floating"))


def _sets(brief: Brief) -> Json:
    crack_ids = {b.place: b.prop.id for b in brief.beats if b.prop is not None and b.prop.kind == "crack"}
    props: dict[str, dict[str, Prop]] = {}
    for b in brief.beats:
        if b.prop is not None and b.prop.kind != "crack":
            props.setdefault(b.place, {}).setdefault(b.prop.id, b.prop)
    pumps = {b.place for b in brief.beats if b.do == "pump" or (len(b.who) > 1 and b.other_do == "pump")}
    sets: Json = {}
    for pid, kind in brief.places.items():
        items: list[Json] = []
        if kind in INDOOR:
            items.append({"type": "room", "size": [9, 7, 3.2]})
        else:
            # the closed-world size: a smaller authored ground stops close_world from adding its own (a hole far out)
            look = brief.looks.get(pid)
            if look is not None:  # a designed place: its own colours, an open horizon unless it has hills
                items.append({"type": "ground", "kind": GROUND.get(kind, "grass"), "size": [GROUND_SIZE],
                              "blades": False, "colors": [look["ground"], look["ground2"]],
                              "hills": 1.0 if look["hills"] else 0.0, "horizon": bool(look["hills"]),
                              "clouds": bool(look["clouds"])})
            else:
                items.append({"type": "ground", "kind": GROUND.get(kind, "grass"), "size": [GROUND_SIZE],
                              "blades": kind in ("nature", "farm")})
        items += _object_items(pid, brief.objects.get(pid, ()), crack_ids, brief.custom)
        for n, (prop_id, prop) in enumerate(props.get(pid, {}).items()):
            x, y = PROP_SPOT[prop.kind]
            x += n * 0.4 if prop.kind == "counter" else 0.0
            item: Json = {"type": prop.kind, "id": prop_id, "at": [x, y], "yaw": -12 if x > 0 else 12}
            if prop.kind == "counter":
                item.update({"label": prop.label or "COUNT", "value": 0})
            elif prop.kind == "gauge":
                item["value"] = 0.1
            else:
                item.update({"text": prop.label, "size": [1.8, 0.9]})
            items.append(item)
        if pid in pumps:
            items.append({"type": "hand_pump", "id": f"pump_{pid}", "at": list(PUMP_SPOT), "yaw": 40, "rate": 1.1})
        look = None if kind in INDOOR else brief.looks.get(pid)
        preset = WORLD_OF.get(kind, "day")
        sets[pid] = {"world": look_world(look, preset) if look is not None else {"preset": preset},
                     "dress": kind if look is None or look["scenery"] else "none", "items": items}
    return sets


def _actor(cid: str, do: str, feel: str, at: tuple[float, float], facing: str) -> Json:
    pose, action = ACTS[do]
    a: Json = {"id": cid, "at": list(at), "expr": feel}
    if do in MOVES:
        (fx, fy), (tx, ty) = MOVES[do]
        a["at"], a["to"] = [at[0] + fx, at[1] + fy], [at[0] + tx, at[1] + ty]
    else:
        a["pose"] = pose
        a["facing"] = facing
    if action != "none":
        a["action"] = action
    return a


def _prop_point(brief: Brief, b: Beat) -> list[float] | None:
    """World point an insert camera looks at: the beat's story prop (or the crack on the airliner)."""
    if b.prop is None:
        return None
    if b.prop.kind == "crack":
        for item in _object_items(b.place, brief.objects.get(b.place, ()), {b.place: b.prop.id}):
            at = item["at"]
            if item["type"] == "airliner" and isinstance(at, list):
                return [float(at[0]) - 2.3, float(at[1]) - 1.75, 2.95]  # crack window 4 on the near side
        return None
    px, py = PROP_SPOT[b.prop.kind]
    return [px, py, PROP_Z[b.prop.kind]]


def _camera(beat: Beat, kind: str, look: list[float] | None, place_objects: tuple[str, ...]) -> Json:
    cam: Json = {"type": kind}
    if kind == "insert" and look is not None and beat.prop is not None:
        # an explicit lens a few metres in front of the readable face: a preset insert sits 1.8 m from the point,
        # inside the tank water for a crack on a sunk plane, or behind a dressed barrel for a counter
        ox, oy, oz = INSERT_FROM[beat.prop.kind]
        cam.update({"look_at": look, "from": [round(look[0] + ox, 2), round(look[1] + oy, 2), round(look[2] + oz, 2)],
                    "lens": INSERT_LENS[beat.prop.kind], "move": "push_in"})
    elif not beat.who:
        cam["type"] = "env_move" if kind != "wide" else "wide"
        cam["look_at"] = [0.0, 12.0, 2.5] if place_objects else [0.0, 2.0, 1.2]
    else:
        cam["look_at"] = beat.who[0]
    return cam


def _pick_camera(b: Beat, prev: str | None, has_prop: bool) -> str:
    prefs = list(CAMERAS[b.beat])
    if b.beat == "escalate" and has_prop:
        prefs.remove("insert")
        prefs.insert(0, "insert")
    two = len(b.who) > 1
    usable = [c for c in prefs if (c not in ("two_shot", "ots") or two) and (c != "insert" or has_prop)
              and (c not in ("mcu", "reaction") or b.who)]
    for c in usable:
        if c != prev:
            return c
    return usable[0] if usable else "wide"


def _light(b: Beat) -> str | None:
    """Per-shot light override (None = the set's preset)."""
    if b.light != "auto":
        return b.light
    if b.beat == "reveal":
        return "night"
    return None


def _light_for(brief: Brief, b: Beat) -> str | None:
    """Under water the place's own light always wins (a day or night sky would put the sea floor in the open air)."""
    # under water and in a designed place the place decides the light, not the beat
    return None if brief.places.get(b.place) == "underwater" or b.place in brief.looks else _light(b)


def _change(b: Beat) -> list[Json]:
    p = b.prop
    if p is None or p.value is None or p.on_word is None or p.kind == "sign":
        return []
    if p.kind == "crack":
        to: Json = {"rip": 1} if p.value >= 1 else {"crack_len": round(p.value, 3)}
        return [{"id": p.id, "at": f"word:{p.on_word}", "dur": 0 if p.value >= 1 else 1.5, "to": to}]
    value: float | int = int(p.value) if p.kind == "counter" else round(p.value, 3)
    return [{"id": p.id, "at": f"word:{p.on_word}", "dur": 1.2 if p.kind == "counter" else 0.8, "to": {"value": value}}]


# what the line says the story object does -> how it moves in the shot. Verb stems, matched at word starts.
MOTION_VERBS: dict[str, tuple[str, ...]] = {
    "down": ("sink", "sank", "drop", "descend", "dive", "dove", "plunge", "fall", "fell", "lower", "land", "touch",
             "settle", "crash", "plummet", "submerge", "go down", "goes down"),
    "up": ("rise", "rose", "rising", "lift", "ascend", "climb", "float", "surface", "launch", "take off",
           "takes off", "soar", "pop", "bob", "shoot up", "shoots up"),
}
# on land or at the surface only these verbs lift or drop a thing (a submarine that "rises to the surface" in a
# harbour must not fly); under water every motion verb applies
OPEN_AIR_VERBS = frozenset({"launch", "take off", "takes off", "soar", "shoot up", "shoots up", "fall", "fell",
                            "crash", "plummet", "drop", "land"})
MOTION_LIFT = 0.55  # share of the object's size it travels in one shot (it stays inside the object view)


def motion_of(text: str, underwater: bool = True) -> str | None:
    """'down', 'up' or None: the movement a line gives the story object (the first motion verb wins)."""
    low = " " + re.sub(r"[^a-z ]+", " ", text.lower()) + " "
    hits = [(low.find(" " + stem), kind) for kind, stems in MOTION_VERBS.items() for stem in stems
            if " " + stem in low and (underwater or stem in OPEN_AIR_VERBS)]
    return min(hits)[1] if hits else None


def _motion(brief: Brief, b: Beat) -> list[Json]:
    """State changes that move the place's story object as the line says (a vessel sinks, a rocket rises)."""
    kind = motion_of(b.text, free_space(brief, b.place))
    items = _object_items(b.place, brief.objects.get(b.place, ()), {}, brief.custom)
    if kind is None or not items or "id" not in items[0]:
        return []
    item = items[0]
    name = str(item["id"])
    parts = brief.custom.get(name)
    if not parts:
        return []
    r, h = custom_extent(list(parts))
    travel = round(MOTION_LIFT * max(h, 1.2 * r), 2)
    if kind == "down":  # it starts high and comes down onto its place
        return [{"id": name, "at": 0.0, "dur": 0.0, "to": {"z": travel}},
                {"id": name, "at": 0.25, "dur": 2.6, "to": {"z": 0.0}}]
    return [{"id": name, "at": 0.0, "dur": 0.0, "to": {"z": 0.0}},
            {"id": name, "at": 0.25, "dur": 2.6, "to": {"z": travel}}]


def compose(brief: Brief) -> Json:
    """The full film spec (a dict that spec.parse accepts) for a validated brief."""
    shots: list[Json] = []
    established: set[str] = set()
    views: dict[str, int] = {}  # place -> object views used so far
    prev_type = ""  # the camera type the previous shot really got (after the overrides below)
    prev: str | None = None
    last_hero = next((b.who[0] for b in brief.beats if b.who), next(iter(brief.cast), None))
    for b in brief.beats:
        if not b.who and not brief.objects.get(b.place) and (b.prop is None or b.prop.kind == "sign") and last_hero:
            # nothing to look at (an empty room): the last hero carries the line (live run: an empty office wide)
            b = replace(b, who=(last_hero,), do="think" if b.do == "stand" else b.do)
        if b.who:
            last_hero = b.who[0]
        cam_type = _pick_camera(b, prev_type or prev, b.prop is not None and b.prop.kind != "sign")
        prev = cam_type
        actors: list[Json] = []
        if b.who:
            two = len(b.who) > 1
            hero = _actor(b.who[0], b.do, b.feel, (0.0, 0.0), "right" if two else "camera")
            if b.do == "pump":
                hero["facing"] = "right"
            if b.prop is not None and b.prop.on_word and b.do in REACT_ON_CHANGE:
                hero["keys"] = [{"at": f"word:{b.prop.on_word}", "pose": "point", "expr": "shocked", "take": "snap"}]
            actors.append(hero)
            if two:
                # an insert looks at a prop on the +x side: the second actor stands on the other side, never on the
                # lens-to-prop line (live Emu War run: the farmer hid the counter)
                other_at = (-OTHER_AT[0], OTHER_AT[1]) if cam_type == "insert" else OTHER_AT
                actors.append(_actor(b.who[1], b.other_do, b.other_feel, other_at,
                                     "right" if cam_type == "insert" else "left"))
        camera = _camera(b, cam_type, _prop_point(brief, b), brief.objects.get(b.place, ()))
        if cam_type not in ("mcu", "insert") and b.place not in established:  # any open shot can establish
            wide = establishing(brief, b.place)  # the first wide of a place shows its big story object whole
            if wide is not None:
                if prev_type == "wide":
                    wide["type"] = "env_move"
                camera = wide
                established.add(b.place)
        moves = _motion(brief, b)
        if moves and cam_type == "insert":
            cam_type = "wide"  # a line in which the object moves shows the object, not the counter board
            camera = _camera(b, cam_type, None, brief.objects.get(b.place, ()))
        if (not b.who or moves) and cam_type != "insert":  # the story object is the subject
            # the thing this line names, else the place's first object (live: every sea shot showed the winch)
            view = object_view(brief, b.place, views.get(b.place, 0), named_object(brief, b))
            if view is not None:
                view["type"] = "env_move" if prev_type == "wide" else "wide"  # never the same camera twice in a row
                camera = view
                views[b.place] = views.get(b.place, 0) + 1
                established.add(b.place)
        if b.who and not moves and cam_type != "insert":
            # the person WITH the thing the line names; the hook always shows the place's story object
            item = named_object(brief, b)
            if item is None and b.beat == "hook":
                first = _object_items(b.place, brief.objects.get(b.place, ()), {}, brief.custom)
                item = first[0] if first else None
            view = subject_view(brief, item) if item is not None else None
            if view is not None:
                view["type"] = "env_move" if prev_type == "wide" else "wide"
                camera = view
                established.add(b.place)
        prev_type = str(camera["type"])
        shot: Json = {"text": b.text, "set": b.place, "beat": b.beat, "camera": camera, "actors": actors}
        light = _light_for(brief, b)
        if light is not None:
            shot["light"] = light
        changes = _change(b) + moves
        if changes:
            shot["changes"] = changes
        if b.chapter:
            shot["chapter"] = {"title": b.chapter}
        shots.append(shot)
    sources = "; ".join(f"{f.claim} ({', '.join(s.url for s in f.sources)})" for f in brief.facts)
    return {
        "title": brief.title,
        "style": "explainer" if brief.style == "explainer" else "story",
        "format": {"kind": brief.format, "width": 1080, "height": 1920, "fps": 30},
        "fact_source": sources,
        "quality": "preview",
        "voice": {"enabled": True, "voice": brief.voice, "rate": "auto"},
        "music": {"enabled": True, "mood": MOOD[brief.style], "seed": 4},
        "captions": {"enabled": True, "keywords": []},
        "cast": _cast(brief),
        "sets": _sets(brief),
        "shots": shots,
    }
