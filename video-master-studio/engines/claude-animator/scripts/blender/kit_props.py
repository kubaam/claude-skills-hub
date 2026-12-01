"""Procedural set-dressing kit for the toon world. Runs INSIDE Blender, next to build.py; no assets, all from code.

    import kit_props
    kit_props.register(EXTRA_BUILDERS, sys.modules[__name__])   # in build.py; dispatcher falls back to EXTRA_BUILDERS

Every builder is `fn(item, idx) -> root Empty` (so movers can animate it). Item fields shared by all builders:
`at` [x, y] (required), `z`, `yaw` (degrees), `scale`, `id` (root name, mover reference) and `color` (main colour field).
Conventions follow build.py: metres, Z up, fronts face -Y (vehicles point +X), toon materials via api.mat/painted/unlit,
inked closed meshes in collection 'set', thin parts (< 3 cm), foliage, water and glow in 'noink'.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from types import ModuleType

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

A: ModuleType  # the build module, bound by register()

Vec3 = tuple[float, float, float]
Builder = Callable[[dict, int], object]

CREAM, TERRA, OCHRE, TEAL, SAGE = "#efe3c8", "#c8643c", "#d9a441", "#4f8a8b", "#8fae7a"
BLUE, RED, IRON, STEEL, PLUM, GOLD = "#5a86b4", "#c4473a", "#3b3f45", "#9aa0a8", "#7a4a6a", "#e0b04a"
WOOD, DARK_WOOD, STONE = "#a8774a", "#6e4b30", "#a49a8a"
BOOK_COLORS = (TERRA, TEAL, OCHRE, CREAM, PLUM, SAGE, BLUE, RED)


# ------------------------------------------------------------------ item fields
def _f(item: dict, key: str, default: float) -> float:
    v = item.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        A.die(f"{item.get('type', 'kit item')}.{key} must be a number, got {v!r}")
    return float(v)


def _c(item: dict, key: str, default: str) -> str:
    v = str(item.get(key, default))
    A.srgb(v)  # dies with a clear message on a bad colour
    return v


def tone(c: str, k: float) -> str:
    """Same hue, k times the brightness (k < 1 darker), for a second flat colour field."""
    return "#%02x%02x%02x" % tuple(int(max(0.0, min(1.0, v * k)) * 255 + 0.5) for v in A.srgb(c))


# ------------------------------------------------------------------ cached materials
def _key(*parts: object) -> str:
    return "kit|" + "|".join(str(p) for p in parts) + "|" + str(A.WORLD.get("preset", "day"))


def M(color: str, sparkle: float = 0.0) -> bpy.types.Material:
    name = _key("m", color, sparkle)
    return bpy.data.materials.get(name) or A.mat(name, color, sparkle=sparkle)


def U(color: str, strength: float = 1.0) -> bpy.types.Material:
    name = _key("u", color, strength)
    return bpy.data.materials.get(name) or A.unlit(name, color, strength)


def P(c1: str, c2: str, scale: float, seams: str | None = None, seam_scale: tuple[float, float] = (1.0, 0.25),
      vertical: bool = False) -> bpy.types.Material:
    """api.painted; vertical=True turns the seam pattern onto vertical faces (bricks/planks on walls)."""
    name = _key("p", c1, c2, scale, seams, seam_scale, vertical)
    m = bpy.data.materials.get(name)
    if m is None:
        m = A.painted(name, c1, c2, scale, seams=seams, seam_scale=seam_scale)
        if vertical:
            for n in m.node_tree.nodes:
                if n.type == "MAPPING":
                    n.inputs["Rotation"].default_value = (math.pi / 2, 0.0, 0.0)  # brick rows follow z
    return m


def G(bottom: str, top: str, tint: float = 0.0) -> bpy.types.Material:
    name = _key("g", bottom, top, tint)
    return bpy.data.materials.get(name) or A.gradient_z(name, bottom, top, random_tint=tint)


def wood(c: str | None = None, seams: bool = False) -> bpy.types.Material:
    c1 = c or WOOD
    return P(c1, tone(c1, 1.1), 3.0, seams=tone(c1, 0.45) if seams else None, seam_scale=(2.0, 0.2), vertical=True)


def stone(c: str = STONE, seams: bool = True) -> bpy.types.Material:
    return P(c, tone(c, 1.1), 1.2, seams=tone(c, 0.55) if seams else None, seam_scale=(0.9, 0.42), vertical=True)


def water_mat(deep: str = "#3d8fbf", rim: str = "#a9dcec") -> bpy.types.Material:
    name = _key("water", deep, rim)
    m = bpy.data.materials.get(name)
    if m is None:
        m, nt = A._new_mat(name)
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        A.toon_finish(m, nt, A._mix_rgb(nt, lw.outputs["Facing"], A.lin(deep), A.lin(rim)), None, True, sparkle=1.0)
    return m


def night() -> bool:
    return A.WORLD.get("preset") == "night"


# ------------------------------------------------------------------ geometry
def _rad(rot: Sequence[float]) -> Euler:
    return Euler([math.radians(a) for a in rot])


def _mtx(at: Sequence[float] = (0, 0, 0), rot: Sequence[float] = (0, 0, 0),
         scale: Sequence[float] = (1, 1, 1)) -> Matrix:
    return Matrix.Translation(Vector(at)) @ _rad(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))


def _axis(p0: Sequence[float], p1: Sequence[float], sx: float, sy: float) -> Matrix:
    a, b = Vector(p0), Vector(p1)
    d = b - a
    return (Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
            @ Matrix.Diagonal((sx, sy, max(d.length, 1e-4), 1.0)))


class Kit:
    """One bmesh holding several closed pieces with their own materials -> one object, one ink shell per piece."""

    def __init__(self) -> None:
        self.bm = bmesh.new()
        self.mats: list[bpy.types.Material] = []
        self.thin = 1e9  # thinnest box/beam side: bevel is clamped below it (else the ink hull spikes)

    def tag(self, faces: Sequence[bmesh.types.BMFace], m: bpy.types.Material, smooth: bool = True) -> None:
        if m not in self.mats:
            self.mats.append(m)
        i = self.mats.index(m)
        for f in faces:
            f.material_index = i
            f.smooth = smooth

    def _tag_verts(self, verts: Sequence[bmesh.types.BMVert], m: bpy.types.Material, smooth: bool) -> None:
        self.tag(list({f for v in verts for f in v.link_faces}), m, smooth)

    def box(self, m: bpy.types.Material, size: Sequence[float], at: Sequence[float] = (0, 0, 0),
            rot: Sequence[float] = (0, 0, 0), base: bool = False) -> None:
        self.thin = min(self.thin, *size)
        lift = (0.0, 0.0, size[2] / 2) if base else (0.0, 0.0, 0.0)
        mt = _mtx(at, rot) @ Matrix.Translation(lift) @ Matrix.Diagonal((*size, 1.0))
        self._tag_verts(bmesh.ops.create_cube(self.bm, size=1.0, matrix=mt)["verts"], m, False)

    def cyl(self, m: bpy.types.Material, r1: float, r2: float, h: float, at: Sequence[float] = (0, 0, 0),
            rot: Sequence[float] = (0, 0, 0), seg: int = 16, base: bool = True, smooth: bool = True) -> None:
        mt = _mtx(at, rot) @ Matrix.Translation((0, 0, h / 2 if base else 0.0))
        v = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                                  depth=h, matrix=mt)["verts"]
        self._tag_verts(v, m, smooth)

    def sphere(self, m: bpy.types.Material, r: float, at: Sequence[float] = (0, 0, 0),
               scale: Sequence[float] = (1, 1, 1), rot: Sequence[float] = (0, 0, 0), seg: int = 20, rings: int = 10,
               smooth: bool = True) -> None:
        v = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r,
                                      matrix=_mtx(at, rot, scale))["verts"]
        self._tag_verts(v, m, smooth)

    def beam(self, m: bpy.types.Material, p0: Sequence[float], p1: Sequence[float], w: float,
             t: float | None = None) -> None:
        self.thin = min(self.thin, w, t or w)
        self._tag_verts(bmesh.ops.create_cube(self.bm, size=1.0, matrix=_axis(p0, p1, w, t or w))["verts"], m, False)

    def tube(self, m: bpy.types.Material, p0: Sequence[float], p1: Sequence[float], r: float, seg: int = 10) -> None:
        v = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=1.0, radius2=1.0,
                                  depth=1.0, matrix=_axis(p0, p1, r, r))["verts"]
        self._tag_verts(v, m, True)

    def path(self, m: bpy.types.Material, pts: Sequence[Sequence[float]], r: float, seg: int = 10) -> None:
        """Tube along a polyline with ball joints (handles, branches, bike bars)."""
        for a, b in zip(pts, pts[1:]):
            self.tube(m, a, b, r, seg)
        for p in pts[1:-1]:
            self.sphere(m, r, p, seg=seg, rings=max(4, seg // 2))

    def lathe(self, m: bpy.types.Material, prof: Sequence[tuple[float, float]], at: Sequence[float] = (0, 0, 0),
              rot: Sequence[float] = (0, 0, 0), seg: int = 24, loop: bool = False, smooth: bool = True,
              scale: Sequence[float] = (1, 1, 1)) -> None:
        """Revolve (radius, z) points around local Z. r == 0 makes a pole; loop=True joins last to first (torus)."""
        mt = _mtx(at, rot, scale)
        bm = self.bm
        rings: list[list[bmesh.types.BMVert]] = []
        for r, z in prof:
            if r <= 1e-6:
                rings.append([bm.verts.new(mt @ Vector((0.0, 0.0, z)))])
            else:
                rings.append([bm.verts.new(mt @ Vector((r * math.cos(a), r * math.sin(a), z)))
                              for a in (2 * math.pi * i / seg for i in range(seg))])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
        faces: list[bmesh.types.BMFace] = []
        for ra, rb in pairs:
            for i in range(seg):
                j = (i + 1) % seg
                if len(ra) == 1 and len(rb) > 1:
                    faces.append(bm.faces.new((ra[0], rb[i], rb[j])))
                elif len(rb) == 1 and len(ra) > 1:
                    faces.append(bm.faces.new((ra[i], rb[0], ra[j])))
                elif len(ra) > 1:
                    faces.append(bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
        if not loop:
            for ring in (rings[0], rings[-1]):
                if len(ring) > 1:
                    faces.append(bm.faces.new(ring))
        self.tag(faces, m, smooth)

    def torus(self, m: bpy.types.Material, major: float, minor: float, at: Sequence[float] = (0, 0, 0),
              rot: Sequence[float] = (0, 0, 0), seg: int = 24, tube_seg: int = 8) -> None:
        prof = [(major + minor * math.cos(a), minor * math.sin(a))
                for a in (2 * math.pi * i / tube_seg for i in range(tube_seg))]
        self.lathe(m, prof, at, rot, seg, loop=True)

    def prism(self, m: bpy.types.Material, pts: Sequence[tuple[float, float]], depth: float,
              at: Sequence[float] = (0, 0, 0), rot: Sequence[float] = (0, 0, 0), smooth: bool = False) -> None:
        """Polygon in the local XZ plane (x, z points), extruded `depth` along Y (centred)."""
        mt = _mtx(at, rot)
        bm = self.bm
        front = [bm.verts.new(mt @ Vector((x, -depth / 2, z))) for x, z in pts]
        back = [bm.verts.new(mt @ Vector((x, depth / 2, z))) for x, z in pts]
        faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((front[i], back[i], back[j], front[j])))
        self.tag(faces, m, smooth)

    def slab(self, m: bpy.types.Material, pts: Sequence[tuple[float, float]], z0: float, z1: float,
             at: Sequence[float] = (0, 0, 0), rot: Sequence[float] = (0, 0, 0)) -> None:
        """Polygon in the local XY plane extruded from z0 to z1 (rugs, ponds, decks)."""
        mt = _mtx(at, rot)
        bm = self.bm
        lo = [bm.verts.new(mt @ Vector((x, y, z0))) for x, y in pts]
        hi = [bm.verts.new(mt @ Vector((x, y, z1))) for x, y in pts]
        faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        self.tag(faces, m, False)

    def loft(self, rings: Sequence[Sequence[Sequence[float]]], mat_of: Callable[[int, int], bpy.types.Material],
             cap: bool = True, smooth: bool = True) -> None:
        """Closed loops of equal length joined ring to ring; mat_of(station, segment) picks each face's material."""
        bm = self.bm
        vs = [[bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        for s, (ra, rb) in enumerate(zip(vs, vs[1:])):
            n = len(ra)
            for i in range(n):
                j = (i + 1) % n
                self.tag([bm.faces.new((ra[i], ra[j], rb[j], rb[i]))], mat_of(s, i), smooth)
        if cap:
            self.tag([bm.faces.new(vs[0])], mat_of(0, -1), False)
            self.tag([bm.faces.new(list(reversed(vs[-1])))], mat_of(len(vs) - 2, -1), False)

    def obj(self, parent: bpy.types.Object | None, name: str, collection: str = "set", bevel: float = 0.0,
            loc: Sequence[float] = (0, 0, 0), rot: Sequence[float] = (0, 0, 0)) -> bpy.types.Object:
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])  # outward normals: the ink hull needs them
        bm.normal_update()
        sharp = math.radians(36)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > sharp:
                e.smooth = False  # auto-smooth by angle: boxes stay crisp, lathes stay round
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        A.coll(collection).objects.link(ob)
        ob.parent = parent
        ob.location = loc
        ob.rotation_euler = _rad(rot)
        bevel = min(bevel, self.thin * 0.3)
        if bevel > 0.0005:
            bv = ob.modifiers.new("bevel", "BEVEL")
            bv.width = bevel
            bv.segments = 2
            bv.limit_method = "ANGLE"
            bv.angle_limit = math.radians(40)
            if hasattr(bv, "harden_normals"):
                bv.harden_normals = True  # flat faces stay flat, only the rounded edge shades
        return ob


def _root(item: dict, idx: int, kind: str) -> bpy.types.Object:
    at = item.get("at")
    if not (isinstance(at, (list, tuple)) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)):
        A.die(f"{kind} item {idx} needs 'at': [x, y], got {at!r}")
    root = bpy.data.objects.new(str(item.get("id", f"{kind}{idx}")), None)
    A.coll("set").objects.link(root)
    root.location = (float(at[0]), float(at[1]), _f(item, "z", 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(_f(item, "yaw", 0.0)))
    s = _f(item, "scale", 1.0)
    if s <= 0:
        A.die(f"{kind}.scale must be > 0, got {s}")
    root.scale = (s, s, s)
    root["kit"] = kind
    return root


def _empty(parent: bpy.types.Object, name: str, loc: Sequence[float] = (0, 0, 0),
           rot: Sequence[float] = (0, 0, 0)) -> bpy.types.Object:
    e = bpy.data.objects.new(name, None)
    A.coll("set").objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_euler = _rad(rot)
    return e


def _text(parent: bpy.types.Object, name: str, text: str, size: float, color: str, loc: Sequence[float],
          rot: Sequence[float] = (90, 0, 0), strength: float = 1.0) -> bpy.types.Object:
    """Unlit text (sign faces stay readable in shade); default rotation faces -Y."""
    t = A.text_object(name, text, size, U(color, strength), extrude=0.004)
    t.parent = parent
    t.location = loc
    t.rotation_euler = _rad(rot)
    return t


def _fit(text: str, w: float, h: float) -> float:
    lines = text.split("\n")
    return min(h / (len(lines) * 1.3), w / max(1, max(len(s) for s in lines)) * 1.55)


def _light(parent: bpy.types.Object, name: str, kind: str, energy: float, color: Vec3,
           loc: Sequence[float], radius: float = 0.1) -> bpy.types.Object:
    L = bpy.data.lights.new(name, kind)
    L.energy = energy
    L.color = color
    if hasattr(L, "shadow_soft_size"):
        L.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, L)
    A.coll("lights").objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


DRIVE_ENV = {"sin": math.sin, "cos": math.cos, "max": max, "min": min, "fmod": math.fmod, "abs": abs,
             "sqrt": math.sqrt, "pi": math.pi}


def _drive(owner: bpy.types.bpy_struct, path: str, index: int, expr: str, fps: bool = False) -> None:
    """Animate owner.path[index] = expr(frame, fps), evaluated by build.Animator on every (sub)frame.

    Not a Blender driver: driver-animated objects under EEVEE motion blur crashed render_read_result in about 1 of
    3 renders (Blender 5.3, bisected 2026-11-25); the frame handler sets the same values without that crash. `frame`
    is the film frame (the shot's frame_offset added), so motion continues across cuts."""
    code = compile(expr, f"<kit drive {path}>", "eval")
    for name in code.co_names:
        if name not in DRIVE_ENV and name not in ("frame", "fps"):
            A.die(f"kit drive expression uses {name!r}: {expr}")
    A.DRIVEN.append((owner, path, index, code))


def _emission(m: bpy.types.Material) -> bpy.types.NodeSocket:
    for n in m.node_tree.nodes:
        if n.type == "EMISSION":
            return n.inputs["Strength"]
    A.die(f"material {m.name} has no emission node")
    raise AssertionError


def _wheel(k: Kit, at: Sequence[float], r: float, w: float, tyre: str = "#2a2b30", hub: str = "#c9c6bc") -> None:
    """Tyre + hubcap, axis along Y."""
    k.cyl(M(tyre), r, r, w, at, (90, 0, 0), seg=20, base=False)
    k.cyl(M(hub, 0.5), r * 0.55, r * 0.5, w + 0.03, at, (90, 0, 0), seg=16, base=False)


def _rock_bm(k: Kit, m: bpy.types.Material, r: float, at: Sequence[float], seed: int, squash: float = 0.65,
             moss: bpy.types.Material | None = None, subdiv: int = 2) -> None:
    res = bmesh.ops.create_icosphere(k.bm, subdivisions=subdiv, radius=r, matrix=Matrix.Identity(4))
    off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    for v in res["verts"]:
        n = v.co.normalized()
        v.co *= 1.0 + 0.28 * noise.noise(n * 1.6 + off) + 0.08 * noise.noise(n * 4.0 + off)
        v.co.z *= squash
        v.co.z = max(v.co.z, -r * 0.08)  # flat base sits on the ground
        v.co += Vector(at)
    faces = list({f for v in res["verts"] for f in v.link_faces})
    k.tag(faces, m, smooth=False)
    if moss is not None:
        for f in faces:
            f.normal_update()
        k.tag([f for f in faces if f.normal.z > 0.72], moss, smooth=False)


def _hull(k: Kit, L: float, B: float, D: float, bow_rise: float, transom: float, outer: bpy.types.Material,
          inner: bpy.types.Material, rim: bpy.types.Material, t: float = 0.05, keel: float = -0.15
          ) -> Callable[[float], tuple[float, float, float]]:
    """Open boat hull with wall thickness t (closed shell); returns station(s) -> (x, half-beam, sheer)."""
    def station(s: float) -> tuple[float, float, float]:
        if s < 0.42:
            b = 1 - (1 - transom) * ((0.42 - s) / 0.42) ** 2
        else:
            b = math.sqrt(max(0.0, 1 - ((s - 0.42) / 0.58) ** 2))
        return (-L / 2 + s * L, max(B / 2 * b, 0.025), D + bow_rise * s ** 2)

    n_sec, e = 8, 0.6
    rings: list[list[Vec3]] = []
    stations = [i / 16 for i in range(17)]
    for s in stations:
        x, b, zt = station(s)
        zb = keel + (D * 0.55) * max(0.0, (s - 0.72) / 0.28) ** 2 + 0.04 * max(0.0, 0.15 - s) / 0.15
        bi, zbi = max(b - t, 0.006), zb + t
        ring: list[Vec3] = []
        for j in range(n_sec + 1):
            a = math.pi * (j / n_sec - 0.5)
            sy = math.copysign(abs(math.sin(a)) ** e, a)
            ring.append((x, b * sy, zt - (zt - zb) * abs(math.cos(a)) ** e))
        for j in range(n_sec, -1, -1):
            a = math.pi * (j / n_sec - 0.5)
            sy = math.copysign(abs(math.sin(a)) ** e, a)
            ring.append((x, bi * sy, zt - (zt - zbi) * abs(math.cos(a)) ** e))
        rings.append(ring)

    def mat_of(_s: int, seg: int) -> bpy.types.Material:
        if seg < 0:
            return outer
        if seg < n_sec:
            return outer
        if seg == n_sec or seg == 2 * n_sec + 1:
            return rim
        return inner

    k.loft(rings, mat_of)
    return station


# ================================================================== furniture
def table(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "table")
    w, d, h = _f(item, "width", 1.4), _f(item, "depth", 0.8), _f(item, "height", 0.76)
    c = _c(item, "color", WOOD)
    k = Kit()
    k.box(wood(c), (w, d, 0.05), (0, 0, h - 0.025))
    k.box(wood(tone(c, 0.72)), (w - 0.16, d - 0.16, 0.09), (0, 0, h - 0.095))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(wood(tone(c, 0.72)), 0.048, 0.032, h - 0.05, (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0),
                  (0, 0, 45), seg=4)
    k.obj(root, f"{root.name}_body", bevel=0.012)
    return root


def chair(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "chair")
    c = _c(item, "color", TERRA)
    fw = wood(_c(item, "wood", WOOD))
    k = Kit()
    for sx in (-1, 1):
        k.box(fw, (0.045, 0.045, 0.44), (sx * 0.19, -0.19, 0), base=True)
        k.box(fw, (0.045, 0.045, 0.98), (sx * 0.19, 0.19, 0), base=True)
        k.box(fw, (0.03, 0.36, 0.035), (sx * 0.19, 0, 0.16))
    k.box(fw, (0.46, 0.46, 0.045), (0, 0, 0.45))
    k.box(fw, (0.44, 0.045, 0.11), (0, 0.19, 0.9))
    for sx in (-0.11, 0.0, 0.11):
        k.box(fw, (0.05, 0.03, 0.36), (sx, 0.19, 0.67))
    k.obj(root, f"{root.name}_frame", bevel=0.008)
    cush = Kit()
    cush.box(M(c), (0.42, 0.4, 0.06), (0, -0.01, 0.502))
    cush.obj(root, f"{root.name}_cushion", bevel=0.02)
    return root


def sofa(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "sofa")
    w, d = _f(item, "width", 2.0), 0.9
    c = _c(item, "color", TEAL)
    frame, cushion, pillow = M(tone(c, 0.82)), M(c), M(_c(item, "pillow", CREAM))
    k = Kit()
    k.box(frame, (w, d, 0.26), (0, 0, 0.1), base=True)
    for sx in (-1, 1):
        k.box(frame, (0.22, d, 0.56), (sx * (w / 2 - 0.11), 0, 0.1), base=True)
    k.box(frame, (w - 0.02, 0.2, 0.76), (0, d / 2 - 0.1, 0.1), base=True)
    cw = (w - 0.44) / 2 - 0.01
    for sx in (-1, 1):
        k.box(cushion, (cw, d - 0.23, 0.16), (sx * (cw / 2 + 0.005), -0.105, 0.36), base=True)
        k.box(cushion, (cw, 0.18, 0.42), (sx * (cw / 2 + 0.005), d / 2 - 0.3, 0.73), (-10, 0, 0))
    k.box(pillow, (0.36, 0.13, 0.36), (w / 2 - 0.46, -0.0, 0.7), (-14, 0, 18))
    k.obj(root, f"{root.name}_body", bevel=0.045)
    legs = Kit()
    for sx in (-1, 1):
        for sy in (-1, 1):
            legs.cyl(M(DARK_WOOD), 0.035, 0.025, 0.1, (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0), seg=10)
    legs.obj(root, f"{root.name}_legs")
    return root


def bed(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bed")
    w, d = _f(item, "width", 1.6), _f(item, "length", 2.05)
    c = _c(item, "color", BLUE)
    fw = wood(_c(item, "wood", WOOD))
    k = Kit()
    k.box(fw, (w + 0.06, d, 0.22), (0, 0, 0.1), base=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(fw, (0.08, 0.08, 0.12), (sx * (w / 2 - 0.02), sy * (d / 2 - 0.05), 0), base=True)
    k.box(fw, (w + 0.14, 0.08, 1.05), (0, d / 2 + 0.04, 0), base=True)
    k.box(fw, (w + 0.14, 0.07, 0.5), (0, -d / 2 - 0.035, 0), base=True)
    k.obj(root, f"{root.name}_frame", bevel=0.015)
    soft = Kit()
    soft.box(M("#f4ecdc"), (w - 0.02, d - 0.06, 0.22), (0, 0, 0.32), base=True)
    dl = d * 0.68
    soft.box(M(c), (w + 0.04, dl, 0.28), (0, -d / 2 + 0.02 + dl / 2, 0.33), base=True)
    soft.box(M(tone(c, 1.25)), (w + 0.05, 0.14, 0.285), (0, -d / 2 + 0.02 + dl - 0.06, 0.33), base=True)
    for sx in (-1, 1):
        soft.box(M("#f8f4ec"), (0.62, 0.34, 0.15), (sx * 0.37, d / 2 - 0.3, 0.62), (-14, 0, 0))
    soft.obj(root, f"{root.name}_soft", bevel=0.05)
    return root


def desk_lamp(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "desk_lamp")
    c = _c(item, "color", RED)
    on = bool(item.get("on", True))
    k = Kit()
    k.cyl(M(c), 0.095, 0.085, 0.03, seg=24)
    joints = [(0.0, 0.0, 0.03), (0.06, 0.0, 0.27), (0.21, 0.0, 0.33)]
    k.path(M(STEEL, 0.5), joints, 0.016)
    for p in joints[1:]:
        k.sphere(M(c), 0.024, p)
    k.lathe(M(c), [(0, 0.035), (0.03, 0.03), (0.05, -0.02), (0.1, -0.13)], (0.23, 0, 0.33), (0, -35, 0), seg=24)
    k.obj(root, f"{root.name}_body")
    glow = Kit()
    axis = _rad((0, -35, 0)).to_matrix()
    pivot = Vector((0.23, 0, 0.33))
    glow.cyl(U("#fff1c4", 3.0 if on else 0.4), 0.092, 0.092, 0.004, pivot + axis @ Vector((0, 0, -0.132)),
             (0, -35, 0), base=False)  # glowing mouth of the solid shade
    glow.sphere(U("#fff8e0", 3.5 if on else 0.5), 0.03, pivot + axis @ Vector((0, 0, -0.12)), seg=12, rings=6)
    glow.obj(root, f"{root.name}_glow", "noink").visible_shadow = False
    if on and night():
        _light(root, f"{root.name}_light", "SPOT", 40.0, (1.0, 0.85, 0.6), (0.3, 0, 0.25), 0.05)
    return root


def shelf(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "shelf")
    w, h, d = _f(item, "width", 1.0), _f(item, "height", 1.8), 0.32
    bays = max(1, int(_f(item, "shelves", 3)) + 1)
    rnd = random.Random(int(_f(item, "seed", idx + 1)))
    fw, t = wood(_c(item, "color", WOOD)), 0.03
    k = Kit()
    for sx in (-1, 1):
        k.box(fw, (t, d, h), (sx * (w / 2 - t / 2), 0, 0), base=True)
    k.box(fw, (w + 0.02, d + 0.02, t), (0, 0, h - t / 2))
    k.box(fw, (w - 2 * t, d - 0.02, 0.08), (0, 0.01, 0), base=True)
    k.box(wood(tone(_c(item, "color", WOOD), 0.75)), (w - 2 * t, 0.02, h - t), (0, d / 2 - 0.01, 0), base=True)
    bay_h = (h - 0.08 - t) / bays
    for i in range(1, bays):
        k.box(fw, (w - 2 * t, d - 0.02, t), (0, 0, 0.08 + i * bay_h - t / 2))
    k.obj(root, f"{root.name}_case", bevel=0.006)
    books = Kit()
    for b in range(bays):
        z0 = 0.08 + b * bay_h + (0 if b == 0 else t / 2)
        top = bay_h - t - 0.02
        x, x_end = -w / 2 + t + 0.01, w / 2 - t - 0.01
        lean_at = rnd.uniform(x + 0.15, x_end - 0.1) if rnd.random() < 0.6 else 99.0
        while x < x_end - 0.03:
            bw = rnd.uniform(0.03, 0.06)
            if x + bw > x_end:
                break
            bh, bd = top * rnd.uniform(0.62, 0.92), rnd.uniform(0.2, 0.25)
            col = rnd.choice(BOOK_COLORS)
            if x <= lean_at < x + bw:  # a gap with one leaning book
                books.box(M(col), (bw, bd, bh), (x + 0.05 + bh * 0.13, -d / 2 + 0.03 + bd / 2, z0), (0, -15, 0),
                          base=True)
                x += 0.05 + bh * 0.3
                lean_at = 99.0
                continue
            books.box(M(col), (bw, bd, bh), (x + bw / 2, -d / 2 + 0.03 + bd / 2, z0), base=True)
            x += bw + 0.002
    books.obj(root, f"{root.name}_books", bevel=0.004)
    return root


def cabinet(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "cabinet")
    w, d, h = _f(item, "width", 0.9), _f(item, "depth", 0.45), _f(item, "height", 0.9)
    c = _c(item, "color", SAGE)
    body, door, panel = M(tone(c, 0.9)), M(c), M(tone(c, 1.12))
    k = Kit()
    k.box(M(tone(c, 0.55)), (w - 0.06, d - 0.06, 0.08), (0, 0, 0), base=True)
    bh = h - 0.08 - 0.035
    k.box(body, (w, d, bh), (0, 0, 0.08), base=True)
    k.box(wood(_c(item, "top", WOOD)), (w + 0.04, d + 0.03, 0.035), (0, 0.0, 0.08 + bh), base=True)
    dw, dh = w / 2 - 0.02, bh - 0.04
    knobs = Kit()
    for sx in (-1, 1):
        cx = sx * (dw / 2 + 0.006)
        k.box(door, (dw, 0.03, dh), (cx, -d / 2 - 0.012, 0.1), base=True)
        knobs.box(panel, (dw - 0.1, 0.012, dh - 0.12), (cx, -d / 2 - 0.033, 0.16), base=True)
    k.obj(root, f"{root.name}_body", bevel=0.008)
    for sx in (-1, 1):
        knobs.sphere(M(GOLD, 0.8), 0.02, (sx * 0.05, -d / 2 - 0.055, 0.08 + bh * 0.62), seg=12, rings=8)
    knobs.obj(root, f"{root.name}_knobs", "noink")
    return root


def door(item: dict, idx: int) -> bpy.types.Object:
    """Frame + hinged leaf; open 0..1 swings the leaf toward -Y about its left edge."""
    root = _root(item, idx, "door")
    w, h = _f(item, "width", 0.9), _f(item, "height", 2.05)
    opened = max(0.0, min(1.0, _f(item, "open", 0.0)))
    c = _c(item, "color", TERRA)
    fr = Kit()
    fm = M(_c(item, "frame", CREAM))
    for sx in (-1, 1):
        fr.box(fm, (0.1, 0.16, h + 0.1), (sx * (w / 2 + 0.05), 0, 0), base=True)
    fr.box(fm, (w + 0.2, 0.16, 0.1), (0, 0, h), base=True)
    fr.box(M("#8a8076"), (w, 0.16, 0.02), (0, 0, 0), base=True)
    fr.obj(root, f"{root.name}_frame", bevel=0.01)
    hinge = _empty(root, f"{root.name}_hinge", (-w / 2, 0, 0.02), (0, 0, -100 * opened))
    t = 0.05
    leaf = Kit()
    leaf.box(M(c), (w - 0.01, t, h - 0.03), (w / 2, 0, 0), base=True)
    leaf.obj(hinge, f"{root.name}_leaf", bevel=0.008)
    knob = Kit()
    pw = (w - 0.3) / 2
    for side in (-1, 1):
        for px in (-1, 1):
            for z0, ph in ((0.2, 0.6), (0.95, 0.9)):
                knob.box(M(tone(c, 1.12)), (pw, 0.012, ph), (w / 2 + px * (pw / 2 + 0.05), side * (t / 2 + 0.006), z0),
                         base=True)
    for side in (-1, 1):
        knob.tube(M(GOLD, 0.8), (w - 0.08, side * t / 2, 1.0), (w - 0.08, side * (t / 2 + 0.05), 1.0), 0.008)
        knob.sphere(M(GOLD, 0.8), 0.028, (w - 0.08, side * (t / 2 + 0.06), 1.0), seg=12, rings=8)
    knob.obj(hinge, f"{root.name}_knob", "noink")
    return root


def window(item: dict, idx: int) -> bpy.types.Object:
    """Wall-mountable: local y = 0 is the wall face, the window sticks out toward -Y; `sill` = bottom height."""
    root = _root(item, idx, "window")
    w, h, z0 = _f(item, "width", 1.2), _f(item, "height", 1.3), _f(item, "sill", 0.9)
    fm = M(_c(item, "color", CREAM))
    k = Kit()
    for sx in (-1, 1):
        k.box(fm, (0.08, 0.1, h), (sx * (w / 2 - 0.04), -0.05, z0), base=True)
    for z in (z0 + 0.04, z0 + h - 0.04):
        k.box(fm, (w, 0.1, 0.08), (0, -0.05, z))
    k.box(fm, (0.045, 0.06, h - 0.16), (0, -0.05, z0 + h / 2))
    k.box(fm, (w - 0.16, 0.06, 0.045), (0, -0.05, z0 + h / 2))
    k.box(fm, (w + 0.14, 0.18, 0.05), (0, -0.09, z0 - 0.025))
    glass = Kit()
    if item.get("shutters", False):
        sc = _c(item, "shutter_color", TEAL)
        for sx in (-1, 1):
            cx = sx * (w / 2 + w * 0.25 + 0.03)
            k.box(M(sc), (w * 0.5, 0.04, h), (cx, -0.02, z0), base=True)
            for zz in (z0 + 0.08, z0 + h / 2 + 0.03):
                glass.box(M(tone(sc, 1.15)), (w * 0.5 - 0.1, 0.012, h / 2 - 0.11), (cx, -0.046, zz), base=True)
    k.obj(root, f"{root.name}_frame", bevel=0.008)
    lit = night()
    glass.box(U("#ffd98a", 1.6) if lit else U("#a9cfe6", 1.0), (w - 0.12, 0.012, h - 0.12), (0, -0.05, z0 + h / 2))
    pw, ph = (w - 0.16) / 2, (h - 0.16) / 2
    streak = U("#fff2c8", 1.8) if lit else U("#e6f3fa", 1.0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * (pw / 2 + 0.02), z0 + h / 2 + sz * (ph / 2 + 0.02)
            glass.box(streak, (0.05, 0.004, min(pw, ph) * 0.75), (cx - 0.03, -0.059, cz), (0, 40, 0))
            glass.box(streak, (0.02, 0.004, min(pw, ph) * 0.45), (cx + 0.05, -0.059, cz - 0.02), (0, 40, 0))
    glass.obj(root, f"{root.name}_glass", "noink")
    return root


def rug(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "rug")
    w, d = _f(item, "width", 2.2), _f(item, "depth", 1.5)
    c = _c(item, "color", TERRA)
    k = Kit()
    k.box(M(c), (w, d, 0.012), (0, 0, 0.003), base=True)
    k.box(M(_c(item, "field", CREAM)), (w - 0.24, d - 0.24, 0.014), (0, 0, 0.003), base=True)
    k.box(M(c), (w - 0.44, d - 0.44, 0.016), (0, 0, 0.003), base=True)
    k.box(M(_c(item, "field", CREAM)), (w - 0.52, d - 0.52, 0.018), (0, 0, 0.003), base=True)
    r = min(w, d) * 0.3
    k.slab(M(_c(item, "accent", TEAL)), [(r * 1.3, 0), (0, r), (-r * 1.3, 0), (0, -r)], 0.003, 0.024)
    for sx in (-1, 1):
        for i in range(int(d / 0.06)):
            k.box(M(tone(c, 1.2)), (0.07, 0.022, 0.006), (sx * (w / 2 + 0.03), -d / 2 + 0.04 + i * 0.06, 0.003),
                  base=True)
    k.obj(root, f"{root.name}_rug", "noink")
    return root


def tv(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "tv")
    w, h = _f(item, "width", 1.1), _f(item, "height", 0.64)
    lift = _f(item, "stand_height", 0.0)
    on = bool(item.get("on", True))
    bez = M(_c(item, "color", "#2a2c31"))
    k = Kit()
    z0 = lift + 0.12
    k.box(bez, (w, 0.05, h), (0, 0, z0), base=True)
    k.box(bez, (w * 0.9, 0.08, h * 0.8), (0, 0.04, z0 + h * 0.1), base=True)
    k.box(bez, (0.08, 0.05, 0.14), (0, 0.03, lift), base=True)
    k.box(bez, (0.42, 0.22, 0.03), (0, 0.03, lift), base=True)
    k.obj(root, f"{root.name}_body", bevel=0.01)
    s = Kit()
    s.box(U("#6aaed6", 1.15) if on else U("#1e2633"), (w - 0.05, 0.004, h - 0.05), (0, -0.027, z0 + h / 2))
    glare = U("#bfe2f4", 1.2) if on else U("#3a4a5e")
    s.box(glare, (0.08, 0.004, h * 0.9), (-w * 0.22, -0.03, z0 + h / 2), (0, 32, 0))
    s.box(glare, (0.03, 0.004, h * 0.6), (-w * 0.12, -0.03, z0 + h / 2), (0, 32, 0))
    if on:
        s.box(U("#8fbf5a", 1.1), (w - 0.06, 0.004, h * 0.28), (0, -0.029, z0 + 0.03 + h * 0.14))
        s.cyl(U("#ffe9a0", 1.3), 0.07, 0.07, 0.004, (w * 0.28, -0.031, z0 + h * 0.68), (90, 0, 0), seg=20, base=False)
    s.obj(root, f"{root.name}_screen", "noink")
    return root


def laptop(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "laptop")
    c = _c(item, "color", "#8d939c")
    ang = _f(item, "open", 105.0)
    k = Kit()
    k.box(M(c, 0.4), (0.34, 0.24, 0.03), (0, 0, 0), base=True)
    k.obj(root, f"{root.name}_base", bevel=0.006)
    inset = Kit()
    inset.box(M("#2c2f35"), (0.3, 0.12, 0.004), (0, 0.035, 0.03), base=True)
    inset.box(M(tone(c, 1.12)), (0.1, 0.065, 0.003), (0, -0.075, 0.03), base=True)
    inset.obj(root, f"{root.name}_keys", "noink")
    hinge = _empty(root, f"{root.name}_hinge", (0, 0.12, 0.03), (90 - ang, 0, 0))
    lid = Kit()
    lid.box(M(c, 0.4), (0.34, 0.03, 0.235), (0, 0.015, 0), base=True)
    lid.obj(hinge, f"{root.name}_lid", bevel=0.006)
    scr = Kit()
    scr.box(U("#5f9fd0", 1.1), (0.31, 0.004, 0.2), (0, -0.002, 0.018), base=True)
    scr.box(U("#a9d4ee", 1.1), (0.03, 0.004, 0.18), (-0.06, -0.004, 0.028), (0, 30, 0), base=True)
    scr.cyl(M(CREAM), 0.025, 0.025, 0.004, (0, 0.032, 0.12), (90, 0, 0), seg=16, base=False)
    scr.obj(hinge, f"{root.name}_screen", "noink")
    return root


def phone_prop(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "phone_prop")
    lying = bool(item.get("lying", False))
    k = Kit()
    k.box(M(_c(item, "color", "#2a2c33"), 0.5), (0.075, 0.011, 0.155), (0, 0, 0), base=True)
    k.box(U(_c(item, "screen", "#6aaed6"), 1.2), (0.067, 0.002, 0.143), (0, -0.0062, 0.006), base=True)
    k.box(U("#bfe2f4", 1.2), (0.012, 0.002, 0.1), (-0.012, -0.0075, 0.03), (0, 25, 0), base=True)
    k.box(M("#141519"), (0.022, 0.002, 0.005), (0, -0.0075, 0.142), base=True)
    k.cyl(M("#141519"), 0.008, 0.008, 0.003, (0.022, 0.0065, 0.13), (90, 0, 0), seg=12, base=False)
    k.obj(root, f"{root.name}_phone", "noink", bevel=0.004, rot=(-90, 0, 0) if lying else (0, 0, 0),
          loc=(0, -0.0775, 0.0055) if lying else (0, 0, 0))
    return root


def mug(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "mug")
    c = _c(item, "color", TERRA)
    k = Kit()
    k.lathe(M(c), [(0, 0), (0.042, 0), (0.045, 0.005), (0.045, 0.1), (0.037, 0.1), (0.037, 0.085), (0, 0.085)], seg=28)
    k.obj(root, f"{root.name}_body")
    t = Kit()
    t.cyl(M("#5a3622"), 0.0375, 0.0375, 0.003, (0, 0, 0.086), seg=28)
    t.torus(M(c), 0.028, 0.008, (0.046, 0, 0.052), (90, 0, 0), seg=20, tube_seg=8)
    t.box(M(CREAM), (0.02, 0.004, 0.02), (0, -0.0455, 0.05), (0, 45, 0))
    t.obj(root, f"{root.name}_detail", "noink")
    return root


def bucket(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bucket")
    c = _c(item, "color", "#8f979f")
    k = Kit()
    k.lathe(M(c, 0.5), [(0, 0), (0.12, 0), (0.15, 0.29), (0.158, 0.29), (0.158, 0.31), (0.14, 0.31), (0.112, 0.03),
                        (0, 0.03)], seg=24)
    k.obj(root, f"{root.name}_body")
    d = Kit()
    for z in (0.06, 0.22):
        r = 0.12 + 0.03 * z / 0.29 + 0.004
        d.cyl(M(tone(c, 0.7)), r, r + 0.001, 0.018, (0, 0, z - 0.009), seg=24)
    if item.get("water", True):
        d.cyl(water_mat(), 0.132, 0.132, 0.004, (0, 0, 0.218), seg=24)
    arc = [(0.152 * math.cos(a), 0.0, 0.27 + 0.16 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))]
    d.path(M(IRON), arc, 0.005, seg=6)
    d.obj(root, f"{root.name}_detail", "noink")
    return root


def crate(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "crate")
    s = _f(item, "size", 0.8)
    c = _c(item, "color", WOOD)
    k = Kit()
    k.box(wood(c, seams=True), (s - 0.04, s - 0.04, s - 0.04), (0, 0, 0.02), base=True)
    e = wood(tone(c, 0.78))
    h, b = s / 2 - 0.04, 0.08
    for u in (-1, 1):
        for v in (-1, 1):
            k.box(e, (b, b, s), (u * h, v * h, 0), base=True)
            k.box(e, (s, b, b), (0, u * h, s / 2 + v * h))
            k.box(e, (b, s, b), (u * h, 0, s / 2 + v * h))
    diag = math.sqrt(2) * (s - 0.16)
    for sy in (-1, 1):
        k.box(e, (0.08, 0.03, diag), (0, sy * (s / 2 - 0.02), s / 2), (0, 45 * sy, 0))
    k.obj(root, f"{root.name}_crate", bevel=0.006)
    if item.get("text"):
        txt = str(item["text"])
        _text(root, f"{root.name}_text", txt, _fit(txt, s * 0.55, s * 0.2), "#3a2616", (0, -s / 2 - 0.012, s * 0.25))
    return root


CUSTOM_SHAPES = ("box", "cylinder", "cone", "sphere")
CUSTOM_MAX_PARTS = 60


CUSTOM_MAX_VALUE = 0.78  # brightest channel of a designed part (toon light multiplies it by up to 1.58)


def custom(item: dict, idx: int) -> bpy.types.Object:
    """Any object, described as parts: the answer to "the kit has no model for this story".

    parts: [{"shape": box|cylinder|cone|sphere, "size": [x, y, z] metres (full extents; a cylinder/cone uses x as
    its diameter and z as its height), "at": [x, y, z] of the part's base centre (y < 0 faces the camera),
    "color": "#rrggbb", "rot": [rx, ry, rz] degrees}]. The writer model designs it; brief.py validates it."""
    root = _root(item, idx, "custom")
    parts = item.get("parts", [{"shape": "box", "size": [1, 1, 1], "at": [0, 0, 0]}])  # default: a plain block
    if not isinstance(parts, list) or not 1 <= len(parts) <= CUSTOM_MAX_PARTS:
        A.die(f"custom item {idx} needs 1-{CUSTOM_MAX_PARTS} parts")
    k = Kit()
    for n, p in enumerate(parts):
        shape = p.get("shape")
        sx, sy, sz = (max(0.02, float(v)) for v in p.get("size", [1, 1, 1]))
        at = tuple(float(v) for v in p.get("at", [0, 0, 0]))
        rot = tuple(float(v) for v in p.get("rot", [0, 0, 0]))
        c = _c(p, "color", "#b8ab94")
        peak = max(A.srgb(c))
        if peak > CUSTOM_MAX_VALUE:  # a pure white part burns out to a blank shape under the day light
            c = tone(c, CUSTOM_MAX_VALUE / peak)
        m = P(c, tone(c, 1.1), 1.5)
        if shape == "box":
            k.box(m, (sx, sy, sz), at, rot, base=True)
        elif shape == "cylinder":
            k.cyl(m, sx / 2, sx / 2, sz, at, rot, seg=24)
        elif shape == "cone":
            k.cyl(m, sx / 2, 0.0, sz, at, rot, seg=24)
        elif shape == "sphere":
            k.sphere(m, 0.5, (at[0], at[1], at[2] + sz / 2), (sx, sy, sz), rot)
        else:
            A.die(f"custom item {idx} part {n}: shape {shape!r} is not one of {', '.join(CUSTOM_SHAPES)}")
    k.obj(root, f"{root.name}_parts")
    return root


def storage_tank(item: dict, idx: int) -> bpy.types.Object:
    """Giant riveted steel storage tank (oil, molasses, water, grain): plate rings, a domed roof, a ladder and an
    outlet pipe. `leak` 0..1 paints dark streaks running down from the seams."""
    root = _root(item, idx, "storage_tank")
    h, r = _f(item, "height", 15.0), _f(item, "radius", 9.0)
    c = _c(item, "color", "#8a5a3c")
    leak = _f(item, "leak", 0.0)
    k = Kit()
    k.cyl(P(c, tone(c, 1.12), 0.35), r, r, h, (0, 0, 0), seg=40, smooth=True)
    rings = max(3, round(h / 2.4))
    for i in range(1, rings):  # plate seams with rivet bands
        z = h * i / rings
        k.cyl(M(tone(c, 0.72), 0.5), r + 0.06, r + 0.06, 0.16, (0, 0, z - 0.08), seg=40, smooth=True)
    k.cyl(M(tone(c, 0.6), 0.5), r + 0.14, r + 0.14, 0.3, (0, 0, 0), seg=40, smooth=True)
    k.cyl(M(tone(c, 0.8)), r + 0.1, r * 0.25, h * 0.09, (0, 0, h), seg=40, smooth=True)
    k.obj(root, f"{root.name}_shell")
    d = Kit()
    for side in (-0.35, 0.35):  # ladder on the camera side (-y)
        d.tube(M(IRON, 0.5), (side, -r - 0.12, 0), (side, -r - 0.12, h + 0.6), 0.05, 6)
    for i in range(int(h / 0.6)):
        d.tube(M(IRON, 0.5), (-0.35, -r - 0.12, 0.4 + i * 0.6), (0.35, -r - 0.12, 0.4 + i * 0.6), 0.035, 6)
    d.tube(M(IRON, 0.5), (r * 0.55, -r * 0.83, 0.7), (r * 0.55, -r - 1.6, 0.7), 0.3, 12)
    d.torus(M(RED, 0.4), 0.42, 0.06, (r * 0.55, -r - 0.9, 1.25), (0, 0, 0), seg=16, tube_seg=6)
    d.obj(root, f"{root.name}_fittings")
    if leak > 0:
        s = Kit()
        dark = M(tone(c, 0.32), 0.6)
        rnd = random.Random(idx)
        for _ in range(max(1, round(9 * leak))):
            a = math.radians(rnd.uniform(-150, 150))
            z0 = h * rnd.uniform(0.3, 0.9)
            x, y = math.sin(a) * (r + 0.07), -abs(math.cos(a)) * (r + 0.07)
            s.box(dark, (0.22 + 0.3 * leak, 0.04, z0), (x, y, 0), base=True)
        s.obj(root, f"{root.name}_leaks", "noink")
    return root


def barrel(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "barrel")
    h = _f(item, "height", 0.9)
    c = _c(item, "color", "#9a6b42")
    re, rm = h * 0.29, h * 0.335

    def r_at(z: float) -> float:
        return re + (rm - re) * math.sin(math.pi * z / h)

    k = Kit()
    k.lathe(P(c, tone(c, 1.1), 2.5), [(0, 0.0)] + [(r_at(h * i / 10), h * i / 10) for i in range(11)] + [(0, h)],
            seg=18, smooth=False)
    for z in (0.1 * h, 0.3 * h, 0.7 * h, 0.9 * h):
        r = r_at(z) + 0.008
        k.cyl(M(IRON, 0.4), r, r, 0.045, (0, 0, z - 0.0225), seg=18, smooth=False)
    k.obj(root, f"{root.name}_barrel")
    lid = Kit()
    lid.cyl(M(tone(c, 0.7)), re - 0.03, re - 0.03, 0.004, (0, 0, h), seg=18)
    lid.cyl(M(IRON), 0.03, 0.03, 0.006, (re * 0.45, 0, h), seg=10)
    lid.obj(root, f"{root.name}_lid", "noink")
    return root


def ladder(item: dict, idx: int) -> bpy.types.Object:
    """style 'step' (A-frame, default) or 'straight' (leaning by `lean` degrees toward +Y)."""
    root = _root(item, idx, "ladder")
    style = str(item.get("style", "step"))
    if style not in ("step", "straight"):
        A.die(f"ladder.style must be step|straight, got {style!r}")
    c = _c(item, "color", "#b8bec6")
    rail, step = M(c, 0.5), M(_c(item, "accent", OCHRE))
    k = Kit()
    if style == "straight":
        h = _f(item, "height", 3.0)
        for sx in (-0.2, 0.2):
            k.box(rail, (0.06, 0.035, h), (sx, 0, 0), base=True)
        for i in range(1, int(h / 0.3)):
            k.tube(rail, (-0.2, 0, i * 0.3), (0.2, 0, i * 0.3), 0.02)
        k.obj(root, f"{root.name}_ladder", rot=(-_f(item, "lean", 15.0), 0, 0))
        return root
    h = _f(item, "height", 1.8)
    for sx in (-1, 1):
        k.beam(rail, (sx * 0.25, -0.42, 0), (sx * 0.19, 0, h), 0.065, 0.035)
        k.beam(rail, (sx * 0.24, 0.45, 0), (sx * 0.19, 0.04, h - 0.05), 0.05, 0.03)
    n = int(h / 0.32)
    for i in range(1, n + 1):
        z = i * h / (n + 1)
        y = -0.42 + 0.42 * z / h
        k.box(step, (0.4 - 0.06 * z / h, 0.11, 0.03), (0, y, z))
    for z in (0.35, 0.9):
        y = 0.45 - 0.41 * z / (h - 0.05)
        k.tube(rail, (-0.235 + 0.05 * z / h, y, z), (0.235 - 0.05 * z / h, y, z), 0.016)
    k.box(step, (0.48, 0.22, 0.07), (0, 0.02, h), base=True)
    k.obj(root, f"{root.name}_ladder", bevel=0.005)
    return root


def toolbox(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "toolbox")
    c = _c(item, "color", RED)
    k = Kit()
    k.box(M(c, 0.4), (0.5, 0.24, 0.2), (0, 0, 0), base=True)
    k.box(M(tone(c, 0.92), 0.4), (0.52, 0.26, 0.07), (0, 0, 0.212), base=True)
    k.box(M(IRON), (0.505, 0.245, 0.014), (0, 0, 0.199), base=True)
    for sx in (-1, 1):
        k.box(M(STEEL, 0.7), (0.05, 0.03, 0.07), (sx * 0.15, -0.13, 0.17), base=True)
        k.tube(M(IRON), (sx * 0.11, 0, 0.28), (sx * 0.11, 0, 0.34), 0.015)
    k.tube(M("#26272b"), (-0.125, 0, 0.345), (0.125, 0, 0.345), 0.02)
    k.obj(root, f"{root.name}_box", bevel=0.01)
    return root


# ================================================================== street
def street_lamp(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "street_lamp")
    c = _c(item, "color", "#33413f")
    pm = M(c, 0.3)
    h = _f(item, "height", 4.4)
    k = Kit()
    k.cyl(pm, 0.24, 0.2, 0.3, seg=8)
    k.cyl(pm, 0.17, 0.12, 0.5, (0, 0, 0.3), seg=8)
    k.cyl(pm, 0.085, 0.06, h - 0.8, (0, 0, 0.8), seg=12)
    for z in (0.85, h - 0.3):
        k.cyl(pm, 0.1, 0.1, 0.06, (0, 0, z), seg=12)
    arc = [(0.42 * (1 - math.cos(a)), 0.0, h + 0.42 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))]
    k.path(pm, [(0, 0, h - 0.1)] + arc, 0.045)
    hx, hz = 0.84, h - 0.05
    k.cyl(pm, 0.03, 0.03, 0.18, (hx, 0, hz - 0.18), seg=8)
    k.cyl(pm, 0.24, 0.05, 0.16, (hx, 0, hz - 0.34), seg=6)
    k.cyl(pm, 0.1, 0.13, 0.06, (hx, 0, hz - 0.78), seg=6)
    k.sphere(pm, 0.05, (hx, 0, hz - 0.82), seg=8, rings=5)
    lit = night() or bool(item.get("on", False))
    k.cyl(U("#ffe2a8", 6.0 if lit else 1.15), 0.12, 0.18, 0.4, (hx, 0, hz - 0.73), seg=6)
    k.obj(root, f"{root.name}_lamp")
    if lit:
        L = _light(root, f"{root.name}_light", "SPOT", 900.0, (1.0, 0.8, 0.55), (hx, 0, hz - 0.6), 0.2)
        L.data.spot_size = math.radians(110)
    return root


def traffic_light(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "traffic_light")
    state = str(item.get("state", "red"))
    if state not in ("red", "yellow", "green"):
        A.die(f"traffic_light.state must be red|yellow|green, got {state!r}")
    k = Kit()
    k.cyl(M("#5d636b", 0.4), 0.08, 0.07, 2.5, seg=12)
    k.cyl(M("#5d636b", 0.4), 0.16, 0.16, 0.08, seg=12)
    house = M(_c(item, "color", OCHRE))
    k.box(house, (0.36, 0.28, 1.0), (0, 0, 2.4), base=True)
    k.box(M(IRON), (0.5, 0.03, 1.12), (0, 0.16, 2.34), base=True)
    k.obj(root, f"{root.name}_pole", bevel=0.03)
    lamps = Kit()
    on_c = {"red": "#ff5a48", "yellow": "#ffc348", "green": "#5ee08a"}
    off_c = {"red": "#5a2622", "yellow": "#5a4a1e", "green": "#1f4a2e"}
    for i, name in enumerate(("red", "yellow", "green")):
        z = 3.22 - i * 0.31
        m = U(on_c[name], 2.4) if name == state else U(off_c[name], 1.0)
        lamps.cyl(m, 0.11, 0.11, 0.03, (0, -0.15, z), (90, 0, 0), seg=20, base=False)
        lamps.box(M("#26272b"), (0.27, 0.16, 0.03), (0, -0.22, z + 0.125), (-12, 0, 0))
    lamps.obj(root, f"{root.name}_lamps")
    return root


def bench(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bench")
    L = _f(item, "length", 1.8)
    iron = M(_c(item, "frame", "#33393f"), 0.3)
    slat = wood(_c(item, "color", "#b07a48"))
    prof = [(-0.25, 0.0), (-0.18, 0.0), (-0.14, 0.36), (0.11, 0.36), (0.15, 0.0), (0.22, 0.0), (0.18, 0.4),
            (0.31, 0.86), (0.25, 0.88), (0.12, 0.44), (-0.26, 0.44), (-0.21, 0.36)]
    k = Kit()
    for sx in (-1, 1):
        k.prism(iron, prof, 0.05, (sx * (L / 2 - 0.2), 0, 0), (0, 0, 90))
    k.obj(root, f"{root.name}_frame", bevel=0.008)
    s = Kit()
    for y in (-0.21, -0.11, -0.01, 0.09):
        s.box(slat, (L, 0.085, 0.035), (0, y, 0.44), base=True)
    for t in (0.22, 0.52, 0.82):
        s.box(slat, (L, 0.03, 0.095), (0, 0.13 + 0.13 * t - 0.035, 0.5 + 0.34 * t), (-21, 0, 0))
    s.obj(root, f"{root.name}_slats", bevel=0.008)
    return root


def mailbox(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "mailbox")
    c = _c(item, "color", BLUE)
    prof = [(-0.11, 0.0), (0.11, 0.0)] + [(0.11 * math.cos(a), 0.14 + 0.11 * math.sin(a))
                                          for a in (math.pi * i / 12 for i in range(13))]
    k = Kit()
    k.box(wood(DARK_WOOD), (0.09, 0.09, 1.0), (0, 0.05, 0), base=True)
    k.box(wood(DARK_WOOD), (0.26, 0.3, 0.04), (0, 0.05, 0.98), base=True)
    k.prism(M(c, 0.4), prof, 0.48, (0, 0.0, 1.02))
    door_prof = [(x * 1.04, z * 1.02) for x, z in prof]
    k.prism(M(tone(c, 0.82), 0.4), door_prof, 0.03, (0, -0.25, 1.015))
    k.obj(root, f"{root.name}_box", bevel=0.006)
    d = Kit()
    d.box(M(STEEL, 0.6), (0.05, 0.02, 0.03), (0, -0.275, 1.2))
    up = bool(item.get("flag", True))
    fx = 0.125
    if up:
        d.box(M(RED), (0.015, 0.03, 0.26), (fx, 0.1, 1.1), base=True)
        d.box(M(RED), (0.015, 0.12, 0.07), (fx, 0.06, 1.3), base=True)
    else:
        d.box(M(RED), (0.015, 0.26, 0.03), (fx, 0.0, 1.1), base=True)
        d.box(M(RED), (0.015, 0.07, 0.12), (fx, -0.12, 1.1), base=True)
    d.obj(root, f"{root.name}_flag", "noink")
    return root


def fire_hydrant(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "fire_hydrant")
    c = _c(item, "color", RED)
    cap = M(_c(item, "cap", CREAM), 0.4)
    k = Kit()
    k.lathe(M(c, 0.4), [(0, 0), (0.17, 0), (0.17, 0.05), (0.12, 0.07), (0.11, 0.1), (0.1, 0.5), (0.135, 0.5),
                        (0.135, 0.55), (0.11, 0.56), (0, 0.56)], seg=20)
    k.lathe(cap, [(0, 0.55), (0.105, 0.55), (0.1, 0.62), (0.07, 0.68), (0, 0.7)], seg=20)
    k.cyl(M(IRON), 0.035, 0.035, 0.045, (0, 0, 0.69), seg=5)
    for sx in (-1, 1):
        k.cyl(M(c, 0.4), 0.045, 0.045, 0.1, (sx * 0.1, 0, 0.37), (0, 90 * sx, 0), seg=14)
        k.cyl(cap, 0.055, 0.055, 0.035, (sx * 0.195, 0, 0.37), (0, 90, 0), seg=6, base=False)
    k.cyl(M(c, 0.4), 0.06, 0.06, 0.11, (0, -0.08, 0.3), (90, 0, 0), seg=14)
    k.cyl(cap, 0.07, 0.07, 0.04, (0, -0.2, 0.3), (90, 0, 0), seg=6, base=False)
    k.obj(root, f"{root.name}_body")
    return root


def trash_bin(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "trash_bin")
    c = _c(item, "color", "#4f7f6a")
    k = Kit()
    k.lathe(M(c, 0.3), [(0, 0), (0.24, 0), (0.27, 0.84), (0.25, 0.84), (0.25, 0.8), (0, 0.8)], seg=16, smooth=False)
    k.cyl(M(tone(c, 0.7), 0.3), 0.29, 0.29, 0.07, (0, 0, 0.82), seg=16, smooth=False)
    k.cyl(M(tone(c, 0.7), 0.3), 0.26, 0.26, 0.04, (0, 0, 0.12), seg=16, smooth=False)
    k.obj(root, f"{root.name}_bin")
    d = Kit()
    d.cyl(M("#202226"), 0.245, 0.245, 0.004, (0, 0, 0.885), seg=16)
    d.sphere(M(CREAM), 0.07, (0.09, -0.05, 0.9), seg=10, rings=6, smooth=False)
    d.sphere(M("#c9b28a"), 0.06, (-0.08, 0.06, 0.89), seg=10, rings=6, smooth=False)
    d.obj(root, f"{root.name}_trash", "noink")
    return root


def crosswalk(item: dict, idx: int) -> bpy.types.Object:
    """Zebra stripes across a road of `road_width` (crossing along local Y); `patch` False drops the asphalt."""
    root = _root(item, idx, "crosswalk")
    L, rw = _f(item, "length", 3.0), _f(item, "road_width", 7.0)
    k = Kit()
    z = 0.0
    if item.get("patch", True):
        k.box(P("#55575d", "#64666c", 0.3), (L + 0.8, rw, 0.02), (0, 0, 0.0), base=True)
        z = 0.02
    n = int(rw / 1.0)
    for i in range(n):
        k.box(M(_c(item, "color", "#efefe8")), (L, 0.5, 0.008), (0, -rw / 2 + 0.5 + i * (rw - 0.5) / max(1, n - 1)
                                                                 - 0.25, z), base=True)
    k.obj(root, f"{root.name}_stripes", "noink")
    return root


def bus_stop(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bus_stop")
    c = _c(item, "color", TEAL)
    fm = M("#4a5058", 0.3)
    k = Kit()
    for x in (-1.45, 1.45):
        for y in (-0.55, 0.6):
            k.box(fm, (0.08, 0.08, 2.4), (x, y, 0), base=True)
    k.box(M(c), (3.3, 1.6, 0.1), (0, 0.0, 2.42), (4, 0, 0), base=True)
    k.box(M(tone(c, 0.75)), (3.32, 1.62, 0.05), (0, 0.0, 2.4), (4, 0, 0), base=True)
    for z in (0.3, 2.25):
        k.box(fm, (2.9, 0.05, 0.05), (0, 0.6, z))
    k.box(wood("#b07a48"), (2.4, 0.38, 0.05), (0, 0.38, 0.45), base=True)
    for x in (-1.0, 1.0):
        k.box(fm, (0.05, 0.3, 0.45), (x, 0.4, 0), base=True)
    k.cyl(fm, 0.04, 0.04, 2.7, (-1.95, -0.4, 0), seg=10)
    k.cyl(M(RED), 0.3, 0.3, 0.05, (-1.95, -0.4, 2.55), (90, 0, 0), seg=24, base=False)
    k.box(M(CREAM), (0.4, 0.04, 0.55), (-1.95, -0.4, 1.35), base=True)
    k.obj(root, f"{root.name}_frame", bevel=0.01)
    g = Kit()
    g.box(U("#bcd8e8", 1.0), (2.85, 0.02, 1.9), (0, 0.6, 0.32), base=True)
    g.box(U("#e6f3fa", 1.0), (0.12, 0.004, 1.6), (-0.6, 0.588, 1.25), (0, 30, 0))
    g.box(U(_c(item, "poster", OCHRE), 1.0), (0.02, 1.05, 1.6), (1.45, 0.02, 0.45), base=True)
    g.obj(root, f"{root.name}_glass", "noink")
    _text(root, f"{root.name}_bus", "BUS", 0.18, CREAM, (-1.95, -0.432, 2.55))
    _text(root, f"{root.name}_ad", "SALE", 0.3, "#7a2e24", (1.425, 0.02, 1.3), (90, 0, -90))
    _text(root, f"{root.name}_tt", "8:15\n8:45\n9:15", 0.08, "#3b3f45", (-1.95, -0.424, 1.62))
    return root


def signpost(item: dict, idx: int) -> bpy.types.Object:
    """Pole with arrows: arrows = [{"text": "BEACH", "yaw": 30, "color": "#.."}, ...] (yaw 0 points +X)."""
    root = _root(item, idx, "signpost")
    arrows = item.get("arrows", [{"text": "BEACH", "yaw": 25}, {"text": "TOWN", "yaw": 160},
                                 {"text": "CAVE", "yaw": -35}])
    if not isinstance(arrows, list) or not all(isinstance(a, dict) for a in arrows):
        A.die("signpost.arrows must be a list of {text, yaw, color}")
    h = 1.9 + 0.38 * len(arrows)
    k = Kit()
    k.box(wood(DARK_WOOD), (0.11, 0.11, h), (0, 0, 0), base=True)
    k.cyl(wood(DARK_WOOD), 0.11, 0.01, 0.12, (0, 0, h), (0, 0, 45), seg=4)
    k.obj(root, f"{root.name}_pole", bevel=0.008)
    shape = [(0.07, -0.15), (0.95, -0.15), (1.17, 0.0), (0.95, 0.15), (0.07, 0.15)]
    palette = (TERRA, TEAL, OCHRE, SAGE, BLUE)
    for i, a in enumerate(arrows):
        z = h - 0.24 - i * 0.38
        holder = _empty(root, f"{root.name}_arrow{i}", (0, 0, z), (0, 0, float(a.get("yaw", 0))))
        ak = Kit()
        ak.prism(wood(str(a.get("color", palette[i % len(palette)]))), shape, 0.04)
        ak.obj(holder, f"{root.name}_board{i}", bevel=0.008)
        txt = str(a.get("text", ""))
        fs = _fit(txt, 0.84, 0.3)
        tc = str(a.get("text_color", CREAM))
        _text(holder, f"{root.name}_t{i}a", txt, fs, tc, (0.52, -0.026, 0))
        _text(holder, f"{root.name}_t{i}b", txt, fs, tc, (0.52, 0.026, 0), (90, 0, 180))
    return root


def billboard(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "billboard")
    w, h, post = _f(item, "width", 6.0), _f(item, "height", 3.0), _f(item, "post", 4.0)
    steel = M("#6a7078", 0.3)
    k = Kit()
    for sx in (-1, 1):
        k.box(steel, (0.25, 0.25, post + h * 0.6), (sx * w * 0.3, 0.12, 0), base=True)
    k.box(M(IRON), (w + 0.2, 0.25, h + 0.2), (0, 0.06, post - 0.1), base=True)
    k.box(steel, (w + 0.2, 0.7, 0.06), (0, -0.4, post - 0.25), base=True)
    for i in range(7):
        x = -w / 2 - 0.05 + i * (w + 0.1) / 6
        k.box(steel, (0.04, 0.04, 0.6), (x, -0.73, post - 0.2), base=True)
    k.box(steel, (w + 0.14, 0.04, 0.04), (0, -0.73, post + 0.4))
    for x in (-w * 0.33, 0, w * 0.33):
        k.path(steel, [(x, -0.07, post + h + 0.05), (x, -0.5, post + h + 0.25), (x, -0.85, post + h + 0.25)], 0.03)
        k.box(M(IRON), (0.35, 0.18, 0.1), (x, -0.85, post + h + 0.2), base=True)
    k.obj(root, f"{root.name}_frame")
    f = Kit()
    f.box(U(_c(item, "board", CREAM), 1.0), (w, 0.02, h), (0, -0.075, post), base=True)
    f.box(U(_c(item, "band", OCHRE), 1.0), (w, 0.022, h * 0.16), (0, -0.077, post), base=True)
    f.obj(root, f"{root.name}_face", "noink")
    txt = str(item.get("text", "BIG SALE"))
    _text(root, f"{root.name}_text", txt, _fit(txt, w * 0.9, h * 0.72), _c(item, "text_color", RED),
          (0, -0.095, post + h * 0.58))
    return root


# ================================================================== vehicles (point +X)
def truck(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "truck")
    c = _c(item, "color", RED)
    cargo = _c(item, "cargo", CREAM)
    k = Kit()
    k.box(M("#2e3035"), (6.6, 1.0, 0.3), (-0.3, 0, 0.55), base=True)
    k.box(M(c, 0.6), (1.75, 2.25, 2.0), (2.55, 0, 0.75), base=True)
    k.obj(root, f"{root.name}_cab", bevel=0.1)
    b = Kit()
    b.box(M(cargo), (4.6, 2.35, 2.6), (-0.85, 0, 0.85), base=True)
    b.box(M(_c(item, "stripe", TEAL)), (4.62, 2.37, 0.32), (-0.85, 0, 1.35), base=True)
    b.obj(root, f"{root.name}_cargo", bevel=0.04)
    d = Kit()
    for x in (2.75, -1.25, -2.35):
        for sy in (-1, 1):
            _wheel(d, (x, sy * 0.98, 0.5), 0.5, 0.36)
    d.box(M("#2e3035"), (0.25, 2.3, 0.3), (3.48, 0, 0.55), base=True)
    d.box(M("#3a3d44"), (0.06, 1.3, 0.55), (3.42, 0, 1.0), base=True)
    d.obj(root, f"{root.name}_chassis")
    g = Kit()
    glass = U("#3a4f66", 1.0)
    g.box(glass, (0.03, 1.95, 0.75), (3.43, 0, 1.85), base=True)
    for sy in (-1, 1):
        g.box(glass, (0.85, 0.03, 0.62), (2.65, sy * 1.128, 1.9), base=True)
        g.box(U("#fff4d0", 1.3), (0.03, 0.3, 0.18), (3.44, sy * 0.85, 0.95), base=True)
        g.box(U("#e05a3a", 1.2), (0.03, 0.2, 0.14), (-3.16, sy * 0.95, 1.0), base=True)
    g.box(U("#7a96b0", 1.0), (0.012, 0.18, 0.7), (3.45, -0.45, 2.2), (30, 0, 0))
    g.obj(root, f"{root.name}_glass", "noink")
    return root


def bus(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bus")
    L, W = _f(item, "length", 11.0), 2.5
    c = _c(item, "color", OCHRE)
    k = Kit()
    k.box(M(c, 0.5), (L, W, 2.85), (0, 0, 0.35), base=True)
    k.obj(root, f"{root.name}_body", bevel=0.18)
    s = Kit()
    s.box(M(_c(item, "stripe", "#2f3a3a")), (L + 0.01, W + 0.012, 0.12), (0, 0, 1.35), base=True)
    s.box(M(tone(c, 0.85)), (L - 0.4, W + 0.01, 0.06), (0, 0, 0.52), base=True)
    for x in (-L / 2 + 1.9, L / 2 - 1.8):
        for sy in (-1, 1):
            s.cyl(M("#26272b"), 0.62, 0.62, 0.03, (x, sy * (W / 2 + 0.003), 0.5), (90, 0, 0), seg=20, base=False)
            _wheel(s, (x, sy * (W / 2 - 0.15), 0.5), 0.5, 0.36)
    s.obj(root, f"{root.name}_trim")
    g = Kit()
    glass = U("#34485e", 1.0)
    g.box(glass, (L - 2.2, W + 0.02, 0.85), (-0.5, 0, 1.75), base=True)
    for i in range(8):
        x = -L / 2 + 0.9 + i * (L - 2.6) / 7
        g.box(M(c, 0.5), (0.12, W + 0.04, 0.85), (x, 0, 1.75), base=True)
    g.box(glass, (0.04, W - 0.3, 1.25), (L / 2 + 0.005, 0, 1.45), base=True)
    g.box(U("#8ea8c0", 1.0), (0.012, 0.3, 1.1), (L / 2 + 0.03, -0.5, 1.5), (0, 0, 0), base=True)
    g.box(glass, (1.0, 0.02, 2.0), (L / 2 - 1.1, -W / 2 - 0.012, 0.55), base=True)
    g.box(U("#2a2016", 1.0), (0.03, 1.6, 0.32), (L / 2 + 0.01, 0, 2.78), base=True)
    for sy in (-1, 1):
        g.box(U("#fff4d0", 1.3), (0.03, 0.34, 0.2), (L / 2 + 0.02, sy * 0.85, 0.85), base=True)
        g.box(U("#e05a3a", 1.2), (0.03, 0.22, 0.3), (-L / 2 - 0.02, sy * 0.95, 0.95), base=True)
    g.obj(root, f"{root.name}_glass", "noink")
    route = str(item.get("route", "42 CITY"))
    _text(root, f"{root.name}_route", route, _fit(route, 1.45, 0.26), "#ffc348", (L / 2 + 0.03, 0, 2.94), (90, 0, 90),
          1.4)
    return root


def _coach_profile(w: float, z0: float, z1: float, peak: float) -> list[tuple[float, float]]:
    return [(-w / 2, z0), (w / 2, z0)] + [(w / 2 * math.cos(a), z1 + peak * math.sin(a))
                                          for a in (math.pi * i / 12 for i in range(13))]


def train_car(item: dict, idx: int) -> bpy.types.Object:
    """Passenger coach on two bogies; wheels sit at local z 0 (on build.py rails use z 0.58)."""
    root = _root(item, idx, "train_car")
    L, W = _f(item, "length", 12.0), 2.8
    c = _c(item, "color", "#7a3b3a")
    k = Kit()
    k.prism(M(c, 0.4), [(-W / 2, 1.05), (W / 2, 1.05), (W / 2, 3.35), (-W / 2, 3.35)], L, rot=(0, 0, 90))
    k.prism(M("#4a4c52", 0.3), _coach_profile(W + 0.1, 3.3, 3.33, 0.5), L + 0.1, rot=(0, 0, 90))
    k.obj(root, f"{root.name}_body", bevel=0.03)
    t = Kit()
    t.box(M(_c(item, "band", CREAM)), (L + 0.01, W + 0.012, 0.9), (0, 0, 2.2), base=True)
    t.box(M("#2a2c30"), (L - 1.0, 2.2, 0.32), (0, 0, 0.75), base=True)
    for x in (-L / 2 + 2.3, L / 2 - 2.3):
        t.box(M("#2a2c30"), (2.7, 1.9, 0.36), (x, 0, 0.3), base=True)
        for dx in (-0.85, 0.85):
            for sy in (-1, 1):
                t.cyl(M("#3b3f45", 0.6), 0.45, 0.45, 0.12, (x + dx, sy * 0.78, 0.45), (90, 0, 0), seg=18, base=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.cyl(M(IRON), 0.15, 0.15, 0.35, (sx * L / 2, sy * 0.9, 1.25), (0, 90 * sx, 0), seg=12)
        t.box(M(tone(c, 0.8)), (0.03, 0.85, 1.9), (sx * (L / 2 + 0.01), 0, 1.15), base=True)
    t.obj(root, f"{root.name}_trim")
    g = Kit()
    n = max(2, int((L - 3.0) / 1.4))
    for i in range(n):
        x = -L / 2 + 1.5 + (i + 0.5) * (L - 3.0) / n
        g.box(U("#34485e", 1.0), (0.9, W + 0.03, 0.6), (x, 0, 2.35), base=True)
    for sx in (-1, 1):
        g.box(U("#34485e", 1.0), (0.75, W + 0.03, 1.7), (sx * (L / 2 - 0.75), 0, 1.25), base=True)
    g.obj(root, f"{root.name}_windows", "noink")
    return root


def locomotive(item: dict, idx: int) -> bpy.types.Object:
    """Steam locomotive, wheels on local z 0 (on build.py rails use z 0.58)."""
    root = _root(item, idx, "locomotive")
    c = _c(item, "color", "#2f4a44")
    red, black, brass = M(_c(item, "trim", RED), 0.4), M("#2a2c30", 0.4), M(GOLD, 0.8)
    body = M(c, 0.5)
    k = Kit()
    k.box(red, (8.4, 2.0, 0.4), (0, 0, 1.0), base=True)
    k.cyl(body, 0.85, 0.85, 4.7, (0.75, 0, 2.3), (0, 90, 0), seg=24, base=False)
    k.cyl(black, 0.9, 0.9, 1.0, (3.6, 0, 2.3), (0, 90, 0), seg=24, base=False)
    k.cyl(black, 0.74, 0.74, 0.1, (4.12, 0, 2.3), (0, 90, 0), seg=24, base=False)
    k.lathe(black, [(0, 0), (0.26, 0), (0.22, 0.55), (0.36, 0.95), (0.36, 1.05), (0, 1.05)], (3.55, 0, 2.95), seg=16)
    k.sphere(brass, 0.42, (1.7, 0, 3.05), (1, 1, 0.85), seg=16, rings=8)
    k.sphere(body, 0.34, (0.5, 0, 3.05), (1, 1, 0.8), seg=16, rings=8)
    for x in (0.0, 1.0, 2.4):
        k.cyl(brass, 0.875, 0.875, 0.08, (x, 0, 2.3), (0, 90, 0), seg=24, base=False)
    k.box(body, (2.2, 2.5, 2.3), (-2.6, 0, 1.4), base=True)
    k.box(black, (2.6, 2.8, 0.15), (-2.6, 0, 3.7), base=True)
    k.box(red, (0.22, 2.3, 0.45), (4.25, 0, 0.95), base=True)
    k.prism(red, [(0.0, 1.0), (0.0, 0.2), (0.75, 0.1)], 1.8, (4.36, 0, 0))
    for sy in (-1, 1):
        k.cyl(black, 0.14, 0.14, 0.32, (4.36, sy * 0.85, 1.17), (0, 90, 0), seg=12, base=False)
    k.cyl(black, 0.2, 0.2, 0.32, (4.05, 0, 3.4), (0, 90, 0), seg=16, base=False)
    k.obj(root, f"{root.name}_body", bevel=0.02)
    w = Kit()
    for x in (-1.0, 0.65, 2.3):
        for sy in (-1, 1):
            w.cyl(red, 0.75, 0.75, 0.14, (x, sy * 0.78, 0.75), (90, 0, 0), seg=24, base=False)
            w.cyl(black, 0.2, 0.2, 0.2, (x, sy * 0.8, 0.75), (90, 0, 0), seg=12, base=False)
    for sy in (-1, 1):
        w.box(M(STEEL, 0.8), (3.4, 0.05, 0.1), (0.65, sy * 0.93, 0.85))
        w.cyl(red, 0.42, 0.42, 0.12, (3.65, sy * 0.78, 0.42), (90, 0, 0), seg=18, base=False)
        w.cyl(black, 0.3, 0.3, 0.9, (3.0, sy * 0.95, 1.55), (0, 90, 0), seg=14, base=False)
    w.obj(root, f"{root.name}_wheels")
    g = Kit()
    for sy in (-1, 1):
        g.box(U("#34485e", 1.0), (0.04, 0.5, 0.55), (-1.48, sy * 0.75, 2.75), base=True)
    g.box(U("#34485e", 1.0), (1.0, 2.53, 0.8), (-2.45, 0, 2.5), base=True)
    g.cyl(U("#fff1c4", 1.6), 0.15, 0.15, 0.02, (4.22, 0, 3.4), (0, 90, 0), seg=16, base=False)
    g.obj(root, f"{root.name}_glass", "noink")
    return root


def boat(item: dict, idx: int) -> bpy.types.Object:
    """Rowboat; local z 0 is the waterline."""
    root = _root(item, idx, "boat")
    L, B = _f(item, "length", 4.0), _f(item, "beam", 1.45)
    c = _c(item, "color", TEAL)
    k = Kit()
    station = _hull(k, L, B, 0.55, 0.28, 0.72, M(c, 0.4), wood(_c(item, "inside", WOOD)), wood(CREAM), t=0.05)
    for s in (0.32, 0.6):
        x, b, zt = station(s)
        k.box(wood(DARK_WOOD), (0.22, 2 * b - 0.1, 0.04), (x, 0, zt - 0.2))
    k.obj(root, f"{root.name}_hull")
    o = Kit()
    for sy in (-1, 1):
        o.tube(wood(CREAM), (-1.2, sy * 0.55, 0.42), (1.3, sy * 0.62, 0.5), 0.022)
        o.box(wood(CREAM), (0.5, 0.15, 0.02), (1.45, sy * 0.63, 0.51), (0, -2, 2))
    o.obj(root, f"{root.name}_oars", "noink")
    return root


def sailboat(item: dict, idx: int) -> bpy.types.Object:
    """Small sloop; local z 0 is the waterline."""
    root = _root(item, idx, "sailboat")
    L, B, D = _f(item, "length", 6.5), 2.2, 0.85
    c = _c(item, "color", "#3f6b9a")
    k = Kit()
    station = _hull(k, L, B, D, 0.18, 0.75, M(c, 0.5), wood(WOOD), wood(CREAM), t=0.06, keel=-0.35)
    deck: list[tuple[float, float]] = []
    zd = D - 0.07
    for i in range(13):
        s = 0.45 + 0.55 * i / 12
        x, b, zt = station(s)
        deck.append((x, max(b - 0.04, 0.01)))
    k.slab(wood(CREAM), deck + [(x, -y) for x, y in reversed(deck)], zd - 0.05, zd)
    k.box(M(CREAM), (1.7, 1.25, 0.45), (0.1, 0, zd - 0.05), base=True)
    k.box(M(tone(c, 0.7)), (0.25, 0.16, 1.1), (0.0, 0, -0.9), base=True)
    k.obj(root, f"{root.name}_hull", bevel=0.015)
    mast_x, top = 0.35, D + 7.0
    r = Kit()
    r.cyl(M(STEEL, 0.6), 0.06, 0.045, top - zd + 0.4, (mast_x, 0, zd - 0.4), seg=10)
    r.tube(M(STEEL, 0.6), (mast_x, 0, D + 1.0), (-2.6, 0, D + 1.0), 0.05)
    r.obj(root, f"{root.name}_rig")
    s = Kit()
    bm = s.bm
    tack, head, clew = Vector((mast_x - 0.05, 0, D + 1.08)), Vector((mast_x - 0.05, 0, top - 0.1)), Vector((-2.5, 0, D + 1.08))

    def sail(p_tack: Vector, p_head: Vector, p_clew: Vector, belly: float, m: bpy.types.Material) -> None:
        n = 8
        grid = [[bm.verts.new(p_tack + v * (p_head - p_tack) * 0.985 + u * (1 - v * 0.985) * (p_clew - p_tack)
                              + Vector((0, belly * math.sin(math.pi * u) * (1 - v) ** 0.7, 0)))
                 for u in (i / n for i in range(n + 1))] for v in (j / n for j in range(n + 1))]
        faces = [bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
                 for j in range(n) for i in range(n)]
        s.tag(faces, m, smooth=True)

    sail(tack, head, clew, 0.35, M("#f4ecd8"))
    sail(Vector((L / 2 - 0.25, 0, D + 0.35)), Vector((mast_x + 0.1, 0.05, top - 1.3)), Vector((-0.7, 0.4, D + 0.7)),
         0.25, M(_c(item, "jib", "#d9874a")))
    s.obj(root, f"{root.name}_sails", "noink")
    pk = Kit()
    for x in (-0.3, 0.5):
        pk.cyl(U("#34485e", 1.0), 0.07, 0.07, 1.27, (x, 0, zd + 0.25), (90, 0, 0), seg=12, base=False)
    pk.obj(root, f"{root.name}_ports", "noink")
    return root


def bicycle(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bicycle")
    c = _c(item, "color", TEAL)
    fm = M(c, 0.6)
    R = 0.34
    rear, front = (-0.52, 0.0, R), (0.52, 0.0, R)
    bb, seat, head, head_lo = (-0.05, 0.0, 0.3), (-0.17, 0.0, 0.78), (0.38, 0.0, 0.8), (0.41, 0.0, 0.66)
    k = Kit()
    for p in (rear, front):
        k.torus(M("#2a2b30"), R - 0.02, 0.026, p, (90, 0, 0), seg=28, tube_seg=8)
    k.tube(fm, bb, seat, 0.019)
    k.tube(fm, seat, head, 0.019)
    k.tube(fm, bb, head_lo, 0.021)
    k.tube(fm, head_lo, head, 0.024)
    for sy in (-1, 1):
        k.tube(fm, (rear[0], sy * 0.05, R), (bb[0], sy * 0.03, bb[2]), 0.015)
        k.tube(fm, (rear[0], sy * 0.05, R), (seat[0], sy * 0.02, seat[2] - 0.03), 0.015)
        k.tube(fm, (head_lo[0], sy * 0.045, head_lo[2]), (front[0], sy * 0.05, R), 0.016)
    k.tube(M(STEEL, 0.6), seat, (-0.19, 0, 0.88), 0.014)
    k.sphere(M("#2a2b30"), 0.1, (-0.17, 0, 0.9), (1.3, 0.6, 0.35), seg=14, rings=8)
    k.path(M(STEEL, 0.6), [head, (0.36, 0, 0.95), (0.33, 0, 0.95)], 0.015)
    k.tube(M(STEEL, 0.6), (0.33, -0.25, 0.95), (0.33, 0.25, 0.95), 0.015)
    for sy in (-1, 1):
        k.cyl(M("#2a2b30"), 0.02, 0.02, 0.1, (0.33, sy * 0.25, 0.95), (-90 * sy, 0, 0), seg=10)
    for p in (rear, front):
        k.cyl(M(STEEL, 0.6), 0.04, 0.04, 0.12, p, (90, 0, 0), seg=12, base=False)
    k.obj(root, f"{root.name}_frame")
    t = Kit()
    for p in (rear, front):
        t.torus(M(STEEL, 0.6), R - 0.05, 0.008, p, (90, 0, 0), seg=28, tube_seg=6)
        for i in range(10):
            a = math.pi * i / 10 * 2
            t.tube(M("#c9ccd2"), p, (p[0] + math.cos(a) * (R - 0.05), 0, p[2] + math.sin(a) * (R - 0.05)), 0.003, 4)
    t.cyl(M(STEEL, 0.6), 0.1, 0.1, 0.012, (bb[0], -0.07, bb[2]), (90, 0, 0), seg=24, base=False)
    for sy, ang in ((-1, 30), (1, 210)):
        a = math.radians(ang)
        pe = (bb[0] + math.cos(a) * 0.17, sy * 0.1, bb[2] + math.sin(a) * 0.17)
        t.beam(M("#2a2b30"), (bb[0], sy * 0.09, bb[2]), pe, 0.03, 0.012)
        t.box(M("#2a2b30"), (0.09, 0.08, 0.025), (pe[0], sy * 0.14, pe[2]))
    t.obj(root, f"{root.name}_parts", "noink")
    return root


def rocket(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "rocket")
    c, accent = _c(item, "color", CREAM), _c(item, "accent", RED)
    body, red = M(c, 0.4), M(accent, 0.4)

    def r_at(z: float) -> float:
        return 0.6 + 0.22 * math.sin(math.pi * min(1.0, (z - 0.8) / 5.2) * 0.85)

    k = Kit()
    k.lathe(body, [(0, 0.8)] + [(r_at(0.8 + 4.4 * i / 10), 0.8 + 4.4 * i / 10) for i in range(11)] + [(0, 5.2)], seg=28)
    rn = r_at(5.2)
    k.lathe(red, [(0, 5.15)] + [(rn * math.cos(math.pi / 2 * i / 10) ** 0.8, 5.15 + 2.0 * i / 10)
                                for i in range(10)] + [(0, 7.2)], seg=28)
    k.lathe(M(IRON, 0.4), [(0, 0.85), (0.3, 0.85), (0.38, 0.55), (0.52, 0.2), (0, 0.2)], seg=24)
    rb = r_at(4.6) + 0.012
    k.cyl(red, rb, rb, 0.25, (0, 0, 4.5), seg=28)
    fin = [(0.0, 0.7), (0.0, 2.4), (0.85, 0.35), (0.85, -0.05), (0.55, 0.15)]
    for i in range(4):
        a = math.radians(45 + 90 * i)
        k.prism(red, [(x + r_at(1.5) - 0.08, z) for x, z in fin], 0.09, (0, 0, 0), (0, 0, math.degrees(a)))
    zp, yp = 3.7, -r_at(3.7)
    k.torus(M(STEEL, 0.7), 0.24, 0.05, (0, yp - 0.01, zp), (90, 0, 0), seg=24, tube_seg=8)
    k.obj(root, f"{root.name}_body", bevel=0.01)
    g = Kit()
    g.cyl(U("#6aaed6", 1.15), 0.22, 0.22, 0.02, (0, yp - 0.015, zp), (90, 0, 0), seg=24, base=False)
    g.box(U("#c9e6f5", 1.2), (0.05, 0.004, 0.25), (-0.06, yp - 0.03, zp + 0.03), (0, 35, 0))
    if item.get("flame", False):
        flame = U("#ff8a3a", 3.0)
        g.lathe(flame, [(0, 0.2), (0.48, 0.2), (0.4, -0.4), (0.2, -1.1), (0, -1.6)], seg=16)
        g.lathe(U("#ffe08a", 3.5), [(0, 0.19), (0.3, 0.19), (0.2, -0.5), (0, -0.95)], (0, -0.0, 0), seg=16)
    gob = g.obj(root, f"{root.name}_glow", "noink")
    gob.visible_shadow = False
    return root


# ================================================================== nature (foliage, water: noink)
def bush(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "bush")
    r = _f(item, "radius", 0.6)
    rnd = random.Random(int(_f(item, "seed", idx + 3)))
    m = G(_c(item, "color", "#3f7a2c"), _c(item, "top", "#8cc456"), 0.04)
    leaf = A.leaf_card()
    for i in range(int(_f(item, "blobs", 5))):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0.2, 0.7) * r if i else 0.0
        rr = r * rnd.uniform(0.55, 0.8) if i else r * 0.85
        k = Kit()
        res = bmesh.ops.create_icosphere(k.bm, subdivisions=3, radius=rr, matrix=Matrix.Identity(4))
        for v in res["verts"]:
            n = v.co.normalized()
            v.co += n * rr * 0.14 * math.sin(n.x * 6 + i) * math.cos(n.y * 5 + i)
        k.tag(list(k.bm.faces), m)
        blob = k.obj(root, f"{root.name}_blob{i}", "noink",
                     loc=(math.cos(a) * d, math.sin(a) * d, rr * 0.75 + rnd.uniform(0, 0.15) * r))
        blob.scale = (1.0, 1.0, 0.85)
        A.scatter(blob, leaf, density=_f(item, "leaf_density", 90), seed=idx * 31 + i, scale=(0.45, 0.8), tilt=1.4)
    if item.get("berries"):
        b = Kit()
        for i in range(14):
            a, z = rnd.uniform(0, math.tau), rnd.uniform(0.35, 1.0) * r * 1.2
            rho = r * 0.95 * math.sqrt(max(0.05, 1 - ((z - r * 0.8) / (r * 1.1)) ** 2))
            b.sphere(M(_c(item, "berries", "#d9534a")), 0.04 * r / 0.6, (math.cos(a) * rho, math.sin(a) * rho, z),
                     seg=8, rings=5)
        b.obj(root, f"{root.name}_berries", "noink")
    return root


def _flower_source(color: str) -> bpy.types.Object:
    name = f"kit_flower_{color}"
    ob = bpy.data.objects.get(name)
    if ob is not None:
        return ob
    k = Kit()
    k.cyl(M("#4f8a34"), 0.007, 0.006, 0.24, seg=6)
    k.sphere(M("#5f9a3c"), 0.05, (0.03, 0, 0.09), (1.0, 0.45, 0.12), (0, -30, 0), seg=8, rings=4)
    for i in range(5):
        a = 2 * math.pi * i / 5
        k.sphere(M(color), 0.04, (math.cos(a) * 0.035, math.sin(a) * 0.035, 0.245), (1.0, 0.55, 0.22),
                 (0, 0, math.degrees(a)), seg=10, rings=5)
    k.sphere(M(OCHRE if color != OCHRE else "#8a5a2a"), 0.022, (0, 0, 0.255), (1, 1, 0.6), seg=10, rings=5)
    return A.hidden_source(k.obj(None, name, "noink"))


def flowers(item: dict, idx: int) -> bpy.types.Object:
    """Scattered flower patch (geometry-nodes instances): radius, density (per m2), colors list."""
    root = _root(item, idx, "flowers")
    r = _f(item, "radius", 1.5)
    colors = item.get("colors", ["#e8836b", "#f0c35a", "#f4ecd8", "#9a7ab8"])
    if not isinstance(colors, list) or not colors:
        A.die("flowers.colors must be a non-empty list of #rrggbb")
    dens = _f(item, "density", 20.0) / len(colors)
    for i, col in enumerate(colors):
        A.srgb(str(col))
        k = Kit()
        bmesh.ops.create_circle(k.bm, cap_ends=True, segments=24, radius=r)
        k.tag(list(k.bm.faces), M("#5f9a3c"))
        patch = k.obj(root, f"{root.name}_patch{i}", "noink", loc=(0, 0, 0.005))
        A.scatter(patch, _flower_source(str(col)), density=dens, seed=idx * 17 + i * 5 + 1, scale=(0.7, 1.35),
                  tilt=0.2, keep_target=False)
    return root


def rock_big(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "rock_big")
    s = _f(item, "size", 1.4)
    c = _c(item, "color", STONE)
    seed = int(_f(item, "seed", idx + 1))
    k = Kit()
    moss = M(_c(item, "moss", "#7f9f5a")) if item.get("moss", True) else None
    _rock_bm(k, P(c, tone(c, 1.12), 1.5), s, (0, 0, 0), seed, 0.7, moss, subdiv=3)
    _rock_bm(k, P(c, tone(c, 1.12), 1.5), s * 0.38, (s * 1.0, -s * 0.35, 0), seed + 7, 0.6)
    _rock_bm(k, P(c, tone(c, 1.12), 1.5), s * 0.22, (-s * 0.85, -s * 0.5, 0), seed + 13, 0.6)
    k.obj(root, f"{root.name}_rock")
    return root


def _catmull(pts: Sequence[tuple[float, float]], step: float) -> list[Vector]:
    p = [Vector((x, y, 0.0)) for x, y in pts]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out: list[Vector] = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int((c - b).length / step))
        for j in range(n):
            t = j / n
            out.append(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return out


def _strip(k: Kit, m: bpy.types.Material, line: Sequence[Vector], w0: float, w1: float, z: float) -> None:
    """Flat ribbon between lateral offsets w0..w1 (left of the flow direction), facing up."""
    bm = k.bm
    rows = []
    for i, p in enumerate(line):
        t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.y, t.x, 0.0))
        rows.append((bm.verts.new(p + nrm * w0 + Vector((0, 0, z))), bm.verts.new(p + nrm * w1 + Vector((0, 0, z)))))
    faces = [bm.faces.new((a0, b0, b1, a1)) for (a0, a1), (b0, b1) in zip(rows, rows[1:])]
    k.tag(faces, m, smooth=False)


def river(item: dict, idx: int) -> bpy.types.Object:
    """Curved toon water strip with sandy banks; path = local [[x, y], ...] centre line, width in m."""
    root = _root(item, idx, "river")
    path = item.get("path", [[-11, -1.5], [-5, 1.2], [1, -0.8], [6, 1.5], [11, 0.0]])
    if not isinstance(path, list) or len(path) < 2:
        A.die("river.path needs >= 2 [x, y] points")
    w = _f(item, "width", 3.6)
    line = _catmull([(float(x), float(y)) for x, y in path], 0.4)
    k = Kit()
    _strip(k, water_mat(_c(item, "color", "#4f9cc4"), "#b4e2f0"), line, -w / 2, w / 2, 0.03)
    _strip(k, water_mat(tone(_c(item, "color", "#4f9cc4"), 0.72), "#7fc0dc"), line, -w * 0.25, w * 0.25, 0.034)
    bank = M(_c(item, "bank", "#d8bf8a"))
    for sgn in (-1, 1):
        _strip(k, bank, line, sgn * (w / 2 - 0.15), sgn * (w / 2 + 0.7), 0.015)
    rnd = random.Random(idx + 5)
    foam = M("#e6f2f6")
    for _ in range(int(len(line) / 3)):
        i = rnd.randrange(1, len(line) - 2)
        t = (line[i + 1] - line[i - 1]).normalized()
        off = Vector((-t.y, t.x, 0)) * rnd.uniform(-w * 0.38, w * 0.38)
        k.box(foam, (rnd.uniform(0.5, 1.1), 0.07, 0.004), line[i] + off + Vector((0, 0, 0.037)),
              (0, 0, math.degrees(math.atan2(t.y, t.x))))
    k.obj(root, f"{root.name}_water", "noink")
    pebbles = Kit()
    for _ in range(int(len(line) / 4)):
        i = rnd.randrange(0, len(line) - 1)
        t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        side = rnd.choice((-1, 1)) * (w / 2 + rnd.uniform(0.2, 0.6))
        _rock_bm(pebbles, P(STONE, tone(STONE, 1.1), 2.0), rnd.uniform(0.12, 0.25),
                 line[i] + Vector((-t.y, t.x, 0)) * side, rnd.randint(1, 999))
    pebbles.obj(root, f"{root.name}_pebbles")
    return root


def bridge(item: dict, idx: int) -> bpy.types.Object:
    """style 'stone' (arched, default) or 'wood' (humped plank deck); spans local X, width along Y."""
    root = _root(item, idx, "bridge")
    style = str(item.get("style", "stone"))
    if style not in ("stone", "wood"):
        A.die(f"bridge.style must be stone|wood, got {style!r}")
    span, w, rise = _f(item, "span", 8.0), _f(item, "width", 3.0), _f(item, "rise", 1.7)
    half = span / 2 + 1.4
    k = Kit()
    if style == "stone":
        sm = stone(_c(item, "color", "#b8ab94"))

        def top(x: float) -> float:
            return rise + 0.55 + 0.45 * math.cos(math.pi * x / (2 * half))

        arch = [(span / 2 * 0.82 * math.cos(a), rise * math.sin(a)) for a in (math.pi * i / 16 for i in range(17))]
        tops = [(x, top(x) * (1 - (abs(x) / half) ** 6) + 0.25) for x in (half - 2 * half * i / 16 for i in range(17))]
        prof = [(-half - 0.6, 0.0), (-span / 2 * 0.82, 0.0)] + list(reversed(arch))[1:-1] + [(span / 2 * 0.82, 0.0),
                                                                                               (half + 0.6, 0.0)]
        prof += [(half + 0.6, 0.25)] + tops + [(-half - 0.6, 0.25)]
        k.prism(sm, prof, w)
        cap = stone(tone(_c(item, "color", "#b8ab94"), 0.85))
        for sy in (-1, 1):
            band = [(x, z) for x, z in tops]
            par = band + [(x, z + 0.5) for x, z in reversed(band)]
            k.prism(cap, par, 0.3, (0, sy * (w / 2 - 0.15), 0))
        k.box(cap, (0.5, w + 0.08, 0.55), (0, 0, rise - 0.12), base=True)
        k.obj(root, f"{root.name}_bridge", bevel=0.02)
        return root
    pw = wood(_c(item, "color", "#9a6b42"))
    beam_w = wood(DARK_WOOD)
    n = 22

    def deck_z(x: float) -> float:
        return 0.35 + rise * 0.6 * math.cos(math.pi * x / (2 * half))

    for i in range(n):
        x = -half + (i + 0.5) * 2 * half / n
        slope = math.degrees(math.atan(-rise * 0.6 * math.pi / (2 * half) * math.sin(math.pi * x / (2 * half))))
        k.box(pw, (2 * half / n - 0.03, w, 0.07), (x, 0, deck_z(x)), (0, -slope, 0))
    pts = [(-half + 2 * half * i / 12, 0.0) for i in range(13)]
    for sy in (-1, 1):
        y = sy * (w / 2 - 0.12)
        for (x0, _), (x1, _) in zip(pts, pts[1:]):
            k.beam(beam_w, (x0, y, deck_z(x0) - 0.12), (x1, y, deck_z(x1) - 0.12), 0.16, 0.14)
            k.beam(beam_w, (x0, y, deck_z(x0) + 0.95), (x1, y, deck_z(x1) + 0.95), 0.08, 0.08)
        for x, _ in pts:
            k.box(beam_w, (0.1, 0.1, 1.0), (x, y, deck_z(x) - 0.05), base=True)
        for x in (-half, half):
            k.box(beam_w, (0.22, 0.22, deck_z(x) + 0.3), (x, y, -0.3), base=True)
    k.obj(root, f"{root.name}_bridge", bevel=0.01)
    return root


def pond(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "pond")
    R = _f(item, "radius", 2.4)
    seed = int(_f(item, "seed", idx + 2))
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, math.tau) for _ in range(2)]

    def rad(a: float) -> float:
        return R * (1 + 0.14 * math.sin(3 * a + ph[0]) + 0.07 * math.sin(5 * a + ph[1]))

    ang = [2 * math.pi * i / 40 for i in range(40)]
    k = Kit()
    k.slab(M(_c(item, "bank", "#b9a072")), [(math.cos(a) * rad(a) * 1.14, math.sin(a) * rad(a) * 1.14) for a in ang],
           0.0, 0.012)
    k.slab(water_mat(_c(item, "color", "#4f9cc4"), "#b4e2f0"), [(math.cos(a) * rad(a), math.sin(a) * rad(a))
                                                                 for a in ang], 0.0, 0.025)
    for i in range(3):
        a, d = rnd.uniform(0, math.tau), rnd.uniform(0.2, 0.6) * R
        k.cyl(M("#6faa4a"), 0.26, 0.26, 0.01, (math.cos(a) * d, math.sin(a) * d, 0.026), seg=14)
        if i == 0:
            k.sphere(M("#f4c6d0"), 0.07, (math.cos(a) * d + 0.05, math.sin(a) * d, 0.06), (1, 1, 0.7), seg=10, rings=6)
    ra = rnd.uniform(0, math.tau)
    for j in range(9):
        a = ra + rnd.uniform(-0.35, 0.35)
        d = rad(a) * rnd.uniform(0.92, 1.05)
        p = (math.cos(a) * d, math.sin(a) * d, 0.0)
        hgt = rnd.uniform(0.6, 1.1)
        k.cyl(M("#5f8a3c"), 0.012, 0.008, hgt, p, (rnd.uniform(-8, 8), rnd.uniform(-8, 8), 0), seg=5)
        if j % 2 == 0:
            k.cyl(M("#7a4e2e"), 0.025, 0.025, 0.14, (p[0], p[1], hgt * 0.8), seg=8)
    k.obj(root, f"{root.name}_water", "noink")
    rocks = Kit()
    sm = P(STONE, tone(STONE, 1.1), 2.0)
    for i in range(14):
        a = 2 * math.pi * i / 14 + rnd.uniform(-0.1, 0.1)
        d = rad(a) * 1.08
        _rock_bm(rocks, sm, rnd.uniform(0.15, 0.32), (math.cos(a) * d, math.sin(a) * d, 0), seed * 10 + i, 0.55)
    rocks.obj(root, f"{root.name}_stones")
    return root


def palm_tree(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "palm_tree")
    h, lean = _f(item, "height", 6.0), _f(item, "lean", 1.2)
    rnd = random.Random(int(_f(item, "seed", idx + 4)))
    k = Kit()
    n = 11
    pts = [(lean * (i / n) ** 2, 0.0, h * i / n) for i in range(n + 1)]
    b1, b2 = M("#8a6a48"), M("#a8845a")
    for i in range(n):
        r0 = 0.22 - 0.08 * i / n
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        d = p1 - p0
        rot = d.to_track_quat("Z", "Y").to_euler()
        k.cyl(b1 if i % 2 else b2, r0, r0 * 0.86, d.length * 1.04, tuple(p0), tuple(math.degrees(a) for a in rot),
              seg=10)
    k.obj(root, f"{root.name}_trunk")
    top = Vector(pts[-1])
    nuts = Kit()
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.4
        nuts.sphere(M("#6b4a2a"), 0.13, top + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, -0.12)), seg=12, rings=8)
    nuts.obj(root, f"{root.name}_coconuts")
    f = Kit()
    greens = (M("#4f8a30"), M("#6fa844"))
    bm = f.bm
    for j in range(9):
        a = 2 * math.pi * j / 9 + rnd.uniform(-0.15, 0.15)
        L = rnd.uniform(2.2, 2.8) * h / 6
        up = rnd.uniform(0.25, 0.6)
        dirh = Vector((math.cos(a), math.sin(a), 0.0))
        side = Vector((-dirh.y, dirh.x, 0.0))
        rib = [top + dirh * (L * s) + Vector((0, 0, L * (up * s - (0.6 + up) * s * s))) for s in
               (i / 12 for i in range(13))]
        f.path(greens[0], rib[:8], 0.025, seg=5)
        for i in range(1, 12):
            ln = 0.75 * math.sin(math.pi * i / 12) ** 0.8 * L / 2.5
            for sg in (-1, 1):
                tip = rib[i] + side * sg * ln + Vector((0, 0, -0.22 * ln)) + dirh * 0.12 * ln
                face = bm.faces.new((bm.verts.new(rib[i]), bm.verts.new(rib[i + 1]), bm.verts.new(tip)))
                f.tag([face], greens[(i + (sg > 0)) % 2], smooth=False)
    f.obj(root, f"{root.name}_fronds", "noink")
    return root


def pine_tree(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "pine_tree")
    h = _f(item, "height", 6.5)
    tiers = max(2, int(_f(item, "tiers", 4)))
    snow = bool(item.get("snow", False))
    k = Kit()
    k.cyl(wood("#6b4a30"), h * 0.035, h * 0.025, h * 0.3, seg=10)
    k.obj(root, f"{root.name}_trunk")
    f = Kit()
    m = G(_c(item, "color", "#2f5e34"), _c(item, "top", "#6f9e4a"))
    sm = M("#f4f7fa")
    bm = f.bm
    for t in range(tiers):
        frac = t / tiers
        z0 = h * (0.18 + 0.62 * frac)
        th = h * (0.42 - 0.18 * frac)
        r = h * (0.3 - 0.2 * frac)
        N = 14
        apex = bm.verts.new((0, 0, z0 + th))
        mid = bm.verts.new((0, 0, z0 + th * 0.18))
        ring = []
        for i in range(N):
            a = 2 * math.pi * i / N
            rr = r * (1.0 if i % 2 == 0 else 0.82)
            ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z0 - (0.06 * th if i % 2 == 0 else 0))))
        faces = []
        for i in range(N):
            j = (i + 1) % N
            faces.append(bm.faces.new((apex, ring[i], ring[j])))
            faces.append(bm.faces.new((mid, ring[j], ring[i])))
        f.tag(faces, m, smooth=False)
        if snow:
            f.cyl(sm, r * 0.38, 0.02, th * 0.38, (0, 0, z0 + th * 0.64), seg=N, smooth=False)
    f.obj(root, f"{root.name}_needles", "noink")
    return root


def snowman(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "snowman")
    sn = M(_c(item, "color", "#f2f5f8"))
    k = Kit()
    k.sphere(sn, 0.42, (0, 0, 0.38), seg=24, rings=12)
    k.sphere(sn, 0.3, (0, 0, 0.98), seg=24, rings=12)
    k.sphere(sn, 0.21, (0, 0, 1.42), seg=24, rings=12)
    k.cyl(M("#e07a3a"), 0.035, 0.004, 0.2, (0, -0.19, 1.43), (90, 0, 0), seg=10)
    hat = M("#2a2b30")
    k.cyl(hat, 0.24, 0.24, 0.03, (0, 0, 1.58), (-8, 0, 0), seg=24)
    k.cyl(hat, 0.15, 0.16, 0.24, (0, 0, 1.59), (-8, 0, 0), seg=24)
    scarf = M(_c(item, "scarf", RED))
    k.torus(scarf, 0.2, 0.055, (0, 0, 1.24), seg=24, tube_seg=8)
    k.box(scarf, (0.1, 0.05, 0.3), (0.1, -0.22, 1.1), (6, 0, -8))
    for sx in (-1, 1):
        k.path(wood("#6b4a30"), [(sx * 0.27, 0, 1.06), (sx * 0.55, 0, 1.24), (sx * 0.78, 0.02, 1.42)], 0.02, seg=6)
    k.obj(root, f"{root.name}_body")
    d = Kit()
    coal = M("#1c1d20")
    for sx in (-1, 1):
        d.sphere(coal, 0.022, (sx * 0.07, -0.19, 1.49), seg=8, rings=5)
        d.tube(wood("#6b4a30"), (sx * 0.55, 0, 1.24), (sx * 0.62, 0, 1.36), 0.01, 5)
    for z, y in ((1.02, -0.3), (0.88, -0.285), (0.55, -0.4)):
        d.sphere(coal, 0.03, (0, y, z), seg=8, rings=5)
    d.cyl(M(RED), 0.155, 0.16, 0.05, (0, 0, 1.61), (-8, 0, 0), seg=24)
    d.sphere(sn, 0.7, (0, 0, 0.0), (1, 1, 0.18), seg=24, rings=10)
    d.obj(root, f"{root.name}_detail", "noink")
    return root


# ================================================================== special
def podium(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "podium")
    c = _c(item, "color", CREAM)
    k = Kit()
    steps = ((0.0, 0.9, "1", GOLD), (-1.02, 0.6, "2", "#b8bec6"), (1.02, 0.42, "3", "#c08050"))
    for x, h, _, top in steps:
        k.box(M(c), (1.0, 1.0, h), (x, 0, 0), base=True)
        k.box(M(top, 0.6), (1.04, 1.04, 0.07), (x, 0, h - 0.035), base=True)
    k.obj(root, f"{root.name}_steps", bevel=0.02)
    for x, h, label, top in steps:
        _text(root, f"{root.name}_n{label}", label, 0.42, tone(top, 0.75), (x, -0.507, h * 0.47))
    return root


def trophy(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "trophy")
    gold = M(_c(item, "color", GOLD), 0.9)
    k = Kit()
    k.box(wood(DARK_WOOD), (0.3, 0.3, 0.12), (0, 0, 0), base=True)
    k.box(wood(DARK_WOOD), (0.24, 0.24, 0.05), (0, 0, 0.12), base=True)
    k.lathe(gold, [(0, 0.17), (0.09, 0.17), (0.09, 0.19), (0.035, 0.22), (0.028, 0.3), (0.06, 0.33), (0.03, 0.35),
                   (0.06, 0.37), (0.14, 0.43), (0.17, 0.54), (0.175, 0.6), (0.155, 0.6), (0.15, 0.55), (0, 0.45)],
            seg=28)
    for sx in (-1, 1):
        arc = [(sx * (0.15 + 0.09 * math.sin(a)), 0.0, 0.5 + 0.08 * math.cos(a)) for a in
               (math.pi * i / 8 for i in range(9))]
        k.path(gold, arc, 0.018, seg=8)
    k.obj(root, f"{root.name}_cup")
    p = Kit()
    p.box(M(GOLD, 0.9), (0.18, 0.004, 0.07), (0, -0.152, 0.025), base=True)
    p.obj(root, f"{root.name}_plaque", "noink")
    if item.get("text"):
        txt = str(item["text"])
        _text(root, f"{root.name}_text", txt, _fit(txt, 0.16, 0.06), "#4a3410", (0, -0.157, 0.06))
    return root


def bank_vault(item: dict, idx: int) -> bpy.types.Object:
    """Wall block with a round steel door; open 0..1 swings it toward -Y about its left hinge."""
    root = _root(item, idx, "bank_vault")
    opened = max(0.0, min(1.0, _f(item, "open", 0.0)))
    steel, dark, brass = M(_c(item, "color", STEEL), 0.7), M("#5d636b", 0.5), M(GOLD, 0.8)
    k = Kit()
    k.box(stone("#b9b2a6", True), (3.4, 0.8, 3.4), (0, 0.4, 0), base=True)
    k.lathe(dark, [(1.12, -0.12), (1.38, -0.12), (1.38, 0.05), (1.12, 0.05)], (0, 0.0, 1.6), (90, 0, 0), seg=40,
            loop=True)
    for sz in (1.0, 2.2):
        k.box(dark, (0.35, 0.3, 0.4), (-1.3, -0.2, sz), base=True)
    k.obj(root, f"{root.name}_frame", bevel=0.01)
    hole = Kit()
    hole.cyl(U("#141218", 1.0), 1.12, 1.12, 0.01, (0, -0.002, 1.6), (90, 0, 0), seg=40, base=False)
    hole.obj(root, f"{root.name}_hole", "noink")
    hinge = _empty(root, f"{root.name}_hinge", (-1.25, -0.12, 1.6), (0, 0, -105 * opened))
    d = Kit()
    cx = 1.25
    d.cyl(steel, 1.1, 1.1, 0.42, (cx, -0.21, 0), (90, 0, 0), seg=40, base=False)
    d.cyl(M(tone(_c(item, "color", STEEL), 0.85), 0.7), 0.8, 0.8, 0.46, (cx, -0.21, 0), (90, 0, 0), seg=40, base=False)
    for i in range(12):
        a = 2 * math.pi * i / 12
        d.cyl(brass, 0.06, 0.06, 0.5, (cx + math.cos(a) * 0.95, -0.21, math.sin(a) * 0.95), (90, 0, 0), seg=10,
              base=False)
    d.cyl(dark, 0.13, 0.13, 0.2, (cx, -0.52, 0), (90, 0, 0), seg=16, base=False)
    for i in range(3):
        a = math.pi * i / 3
        d.beam(brass, (cx - math.cos(a) * 0.45, -0.6, -math.sin(a) * 0.45),
               (cx + math.cos(a) * 0.45, -0.6, math.sin(a) * 0.45), 0.045)
    d.torus(brass, 0.45, 0.035, (cx, -0.6, 0), (90, 0, 0), seg=32, tube_seg=8)
    d.cyl(dark, 0.12, 0.12, 1.9, (0.0, -0.21, -0.95), seg=14)
    d.obj(hinge, f"{root.name}_door")
    return root


def cannon(item: dict, idx: int) -> bpy.types.Object:
    """Barrel on a wooden carriage pointing +X; pitch = barrel elevation in degrees."""
    root = _root(item, idx, "cannon")
    pitch = _f(item, "pitch", 10.0)
    iron = M(_c(item, "color", "#3b3f45"), 0.5)
    k = Kit()
    cheek = [(-0.75, 0.15), (0.45, 0.15), (0.45, 0.55), (0.1, 0.62), (0.05, 0.75), (-0.3, 0.68), (-0.35, 0.5),
             (-0.75, 0.4)]
    for sy in (-1, 1):
        k.prism(wood("#8a5a32"), cheek, 0.1, (0, sy * 0.24, 0))
    k.box(wood("#8a5a32"), (0.9, 0.4, 0.08), (-0.2, 0, 0.18), base=True)
    k.tube(M(IRON), (0.25, -0.55, 0.42), (0.25, 0.55, 0.42), 0.045)
    for sy in (-1, 1):
        k.torus(wood(DARK_WOOD), 0.37, 0.05, (0.25, sy * 0.48, 0.42), (90, 0, 0), seg=24, tube_seg=8)
        k.cyl(wood(DARK_WOOD), 0.1, 0.1, 0.14, (0.25, sy * 0.48, 0.42), (90, 0, 0), seg=12, base=False)
        for i in range(6):
            a = math.pi * i / 6
            k.beam(wood(DARK_WOOD), (0.25 - math.cos(a) * 0.36, sy * 0.48, 0.42 - math.sin(a) * 0.36),
                   (0.25 + math.cos(a) * 0.36, sy * 0.48, 0.42 + math.sin(a) * 0.36), 0.045, 0.04)
    k.obj(root, f"{root.name}_carriage", bevel=0.008)
    pivot = _empty(root, f"{root.name}_barrel_pivot", (0.05, 0, 0.72), (0, -pitch, 0))
    b = Kit()
    b.lathe(iron, [(0, -0.62), (0.06, -0.6), (0.07, -0.55), (0.03, -0.5), (0.17, -0.45), (0.18, -0.38), (0.16, 0.0),
                   (0.17, 0.03), (0.17, 0.07), (0.13, 0.1), (0.115, 0.85), (0.135, 0.9), (0.135, 0.97), (0.07, 0.97),
                   (0.07, 0.85), (0, 0.85)], rot=(0, 90, 0), seg=24)
    b.tube(iron, (0, -0.22, 0), (0, 0.22, 0), 0.05)
    b.obj(pivot, f"{root.name}_barrel")
    balls = Kit()
    for x, y, z in ((-1.0, -0.12, 0.1), (-1.0, 0.12, 0.1), (-1.2, 0.0, 0.1), (-1.07, 0.0, 0.27)):
        balls.sphere(iron, 0.1, (x, y, z), seg=14, rings=8)
    balls.obj(root, f"{root.name}_balls")
    return root


def castle_wall(item: dict, idx: int) -> bpy.types.Object:
    """Crenellated stone wall along local X with optional round towers (towers: true)."""
    root = _root(item, idx, "castle_wall")
    L, H, T = _f(item, "length", 10.0), _f(item, "height", 4.5), 1.6
    c = _c(item, "color", "#b8ab94")
    sm = stone(c)
    k = Kit()
    k.box(stone(tone(c, 0.88)), (L + 0.3, T + 0.35, 0.6), (0, 0, 0), base=True)
    k.box(sm, (L, T, H), (0, 0, 0), base=True)
    n = max(2, int(L / 1.4))
    for i in range(n):
        x = -L / 2 + 0.45 + i * (L - 0.9) / (n - 1)
        k.box(sm, (0.75, 0.45, 0.75), (x, -T / 2 + 0.225, H), base=True)
    k.box(sm, (L, 0.3, 0.35), (0, T / 2 - 0.15, H), base=True)
    towers = bool(item.get("towers", True))
    tr, th = 1.7, H + 2.4
    if towers:
        for sx in (-1, 1):
            x = sx * (L / 2 + tr * 0.6)
            k.cyl(sm, tr + 0.1, tr, th, (x, 0, 0), seg=16)
            k.cyl(sm, tr + 0.25, tr + 0.25, 0.35, (x, 0, th - 0.1), seg=16)
            for j in range(10):
                a = 2 * math.pi * j / 10
                k.box(sm, (0.6, 0.4, 0.65), (x + math.cos(a) * (tr + 0.05), math.sin(a) * (tr + 0.05), th + 0.25),
                      (0, 0, math.degrees(a) + 90), base=True)
    k.obj(root, f"{root.name}_wall", bevel=0.02)
    extra = Kit()
    slit = U("#1c1a20", 1.0)
    for i in range(3):
        x = -L / 2 + L * (i + 0.5) / 3
        extra.box(slit, (0.14, 0.02, 0.7), (x, -T / 2 - 0.006, H * 0.55), base=True)
    if towers:
        for sx in (-1, 1):
            x = sx * (L / 2 + tr * 0.6)
            extra.box(slit, (0.14, 0.02, 0.8), (x, -tr - 0.01, th * 0.6), base=True)
            extra.box(slit, (0.14, 0.02, 0.8), (x, -tr - 0.01, th * 0.3), base=True)
    extra.obj(root, f"{root.name}_slits", "noink")
    if towers:
        roofs = Kit()
        for sx in (-1, 1):
            x = sx * (L / 2 + tr * 0.6)
            roofs.cyl(M(_c(item, "roof", "#b04a32")), tr - 0.05, 0.02, 3.0, (x, 0, th + 0.3), seg=16)
            roofs.cyl(M(IRON), 0.03, 0.03, 0.8, (x, 0, th + 3.1), seg=6)
        roofs.obj(root, f"{root.name}_roofs")
        flags = Kit()
        for sx in (-1, 1):
            x = sx * (L / 2 + tr * 0.6)
            flags.prism(M(_c(item, "flag", OCHRE)), [(0, 0), (0.7, 0.2), (0, 0.4)], 0.02, (x + 0.03, 0, th + 3.45))
        flags.obj(root, f"{root.name}_flags", "noink")
    return root


def tent(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "tent")
    w, L, h = _f(item, "width", 1.9), _f(item, "length", 2.3), _f(item, "height", 1.35)
    c = _c(item, "color", TERRA)
    k = Kit()
    k.prism(M(c), [(-w / 2, 0), (w / 2, 0), (0, h)], L, rot=(0, 0, 0))
    k.box(M(tone(c, 0.8)), (0.08, L + 0.02, 0.08), (0, 0, h - 0.06), (0, 45, 0))
    k.obj(root, f"{root.name}_canvas")
    d = Kit()
    dw, dh = w * 0.42, h * 0.72
    d.prism(U("#2a1f24", 1.0), [(-dw / 2, 0), (dw / 2, 0), (0, dh)], 0.01, (0, -L / 2 - 0.006, 0.0))
    for sx in (-1, 1):
        d.tube(M(tone(c, 1.15)), (sx * dw * 0.55, -L / 2 - 0.03, 0.05), (sx * dw * 0.12, -L / 2 - 0.03, dh * 0.92),
               0.04, 8)
    d.slab(M("#5a5f52"), [(-w / 2 - 0.1, -L / 2 - 0.15), (w / 2 + 0.1, -L / 2 - 0.15), (w / 2 + 0.1, L / 2 + 0.1),
                          (-w / 2 - 0.1, L / 2 + 0.1)], 0.002, 0.008)
    rope = M("#e8dcc0")
    for sy in (-1, 1):
        top = (0, sy * (L / 2 + 0.08), h + 0.08)
        d.tube(M(DARK_WOOD), (0, sy * (L / 2 + 0.08), 0), top, 0.022, 6)
        peg = (0, sy * (L / 2 + 0.9), 0.04)
        d.tube(rope, top, peg, 0.006, 4)
        d.box(M(DARK_WOOD), (0.04, 0.04, 0.1), peg, base=False)
    for sx in (-1, 1):
        for sy in (-0.35, 0.35):
            p0 = (sx * w * 0.3, sy * L, h * 0.42)
            d.tube(rope, p0, (sx * (w / 2 + 0.6), sy * L, 0.03), 0.006, 4)
    d.obj(root, f"{root.name}_detail", "noink")
    return root


def campfire(item: dict, idx: int) -> bpy.types.Object:
    """Stone ring, crossed logs, unlit flames + warm light; flicker (0..1) animates flames and light via drivers."""
    root = _root(item, idx, "campfire")
    amp = max(0.0, _f(item, "flicker", 0.25))
    rnd = random.Random(idx + 9)
    k = Kit()
    sm = P("#8f8a82", "#a39e96", 2.0)
    for i in range(10):
        a = 2 * math.pi * i / 10
        _rock_bm(k, sm, rnd.uniform(0.12, 0.16), (math.cos(a) * 0.5, math.sin(a) * 0.5, 0), idx * 20 + i, 0.6)
    bark = wood("#6b4a30")
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        p0 = (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.05)
        k.tube(bark, p0, (math.cos(a) * 0.04, math.sin(a) * 0.04, 0.38), 0.055, 8)
    k.obj(root, f"{root.name}_base")
    em = Kit()
    em.cyl(U("#c2401f", 2.0), 0.3, 0.3, 0.01, (0, 0, 0.01), seg=16)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        p = (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.05)
        em.cyl(M("#e6cf9e"), 0.05, 0.05, 0.01, p, (0, 0, 0), seg=8)
    em.obj(root, f"{root.name}_embers", "noink")
    tongues = ((0.0, 0.0, 1.0, "#ff8a3a", 0.0), (0.12, 0.06, 0.72, "#ff8a3a", 1.3), (-0.11, 0.05, 0.78, "#ff8a3a", 2.1),
               (0.03, -0.09, 0.62, "#ffc04a", 0.7), (-0.06, -0.12, 0.45, "#fff0b0", 2.6))
    for i, (x, y, s, col, ph) in enumerate(tongues):
        m = bpy.data.materials.get(_key("flame", col, idx)) or A.unlit(_key("flame", col, idx), col, 2.4)
        f = Kit()
        f.lathe(m, [(0, 0), (0.12, 0.08), (0.15, 0.2), (0.1, 0.38), (0.04, 0.52), (0, 0.64)], seg=10,
                scale=(s, s, s))
        fob = f.obj(root, f"{root.name}_flame{i}", "noink", loc=(x, y, 0.08), rot=(rnd.uniform(-8, 8), x * 60, 0))
        fob.visible_shadow = False
        if amp > 0:
            _drive(fob, "scale", 2, f"1+{amp:.3f}*sin(frame*{0.9 + 0.17 * i:.3f}+{ph})*sin(frame*0.37+{ph * 2})")
    if amp > 0:
        for col in ("#ff8a3a", "#ffc04a", "#fff0b0"):
            m = bpy.data.materials.get(_key("flame", col, idx))
            if m is not None:
                _drive(_emission(m), "default_value", -1, f"2.4*(1+{amp * 0.6:.3f}*sin(frame*1.7)*sin(frame*0.53+1))")
    L = _light(root, f"{root.name}_light", "POINT", 120.0 if night() else 40.0, (1.0, 0.62, 0.3), (0, 0, 0.5), 0.3)
    if amp > 0:
        base = L.data.energy
        _drive(L.data, "energy", -1, f"{base}*(1+{amp:.3f}*sin(frame*1.3)*sin(frame*0.61+2))")
    return root


def tower_crane(item: dict, idx: int) -> bpy.types.Object:
    """Lattice tower crane; slew (deg) turns the jib, trolley = hook distance along the jib, hook = hook height."""
    root = _root(item, idx, "tower_crane")
    H = _f(item, "height", 22.0)
    y_col = M(_c(item, "color", "#e0a83a"), 0.3)
    s = 0.8
    k = Kit()
    k.box(M("#9a968c"), (4.0, 4.0, 0.8), (0, 0, 0), base=True)
    corners = [(-s, -s), (s, -s), (s, s), (-s, s)]
    for x, y in corners:
        k.box(y_col, (0.16, 0.16, H - 0.8), (x, y, 0.8), base=True)
    n = int((H - 0.8) / 1.6)
    step = (H - 0.8) / n
    for i in range(n):
        z0, z1 = 0.8 + i * step, 0.8 + (i + 1) * step
        for f in range(4):
            (ax, ay), (bx, by) = corners[f], corners[(f + 1) % 4]
            k.beam(y_col, (ax, ay, z0), (bx, by, z0), 0.08)
            if i % 2 == 0:
                k.beam(y_col, (ax, ay, z0), (bx, by, z1), 0.07)
            else:
                k.beam(y_col, (bx, by, z0), (ax, ay, z1), 0.07)
    k.obj(root, f"{root.name}_mast")
    slew = _empty(root, f"{root.name}_slew", (0, 0, H), (0, 0, _f(item, "slew", 0.0)))
    u = Kit()
    u.box(y_col, (3.0, 2.4, 0.5), (0, 0, 0), base=True)
    u.box(M(CREAM), (1.4, 1.3, 1.5), (1.4, -1.5, 0.2), base=True)
    apex = (0, 0, 6.0)
    for x, y in corners:
        u.beam(y_col, (x, y, 0.5), apex, 0.13)
    jl, cl = _f(item, "jib", 20.0), 7.0
    jx = [1.0 + jl * i / 10 for i in range(11)]
    for sy in (-0.6, 0.6):
        u.beam(y_col, (1.0, sy, 0.5), (1.0 + jl, sy * 0.4, 0.5), 0.12)
    u.beam(y_col, (1.0, 0, 1.9), (1.0 + jl, 0, 0.9), 0.12)
    for i, x in enumerate(jx):
        t = i / 10
        zt = 1.9 - t
        wy = 0.6 - 0.2 * t
        u.beam(y_col, (x, -wy, 0.5), (x, wy, 0.5), 0.07)
        for sy in (-1, 1):
            u.beam(y_col, (x, sy * wy, 0.5), (x, 0, zt), 0.07)
            if i < 10:
                xn = jx[i + 1]
                u.beam(y_col, (x, sy * wy, 0.5), (xn, 0, 1.9 - (i + 1) / 10), 0.06)
    for sy in (-0.6, 0.6):
        u.box(y_col, (cl, 0.15, 0.35), (-cl / 2, sy, 0.3), base=True)
    for i in range(4):
        u.box(M("#9a968c"), (0.9, 1.8, 1.5), (-cl + 0.5 + i * 0.95, 0, -0.7), base=True)
    u.beam(y_col, apex, (1.0 + jl * 0.65, 0, 1.9 - 0.65), 0.06)
    for sy in (-0.6, 0.6):
        u.beam(y_col, apex, (-cl + 0.3, sy, 0.6), 0.06)
    u.obj(slew, f"{root.name}_upper")
    g = Kit()
    g.box(U("#34485e", 1.0), (1.42, 1.0, 0.7), (1.4, -1.5, 0.95), base=True)
    g.box(U("#34485e", 1.0), (0.9, 1.32, 0.7), (1.4, -1.5, 0.95), base=True)
    g.obj(slew, f"{root.name}_cab_glass", "noink")
    tx, hz = 1.0 + max(0.1, min(0.95, _f(item, "trolley", 12.0) / jl)) * jl, _f(item, "hook", 8.0) - H
    hk = Kit()
    hk.box(M(IRON), (1.0, 1.2, 0.3), (tx, 0, 0.2), base=True)
    hk.box(y_col, (0.6, 0.35, 0.55), (tx, 0, hz), base=True)
    hk.box(M(IRON), (0.62, 0.37, 0.12), (tx, 0, hz + 0.2), base=True)
    hk.obj(slew, f"{root.name}_trolley")
    cab = Kit()
    for sy in (-0.12, 0.12):
        cab.tube(M("#2a2b30"), (tx, sy, 0.2), (tx, sy, hz + 0.55), 0.012, 5)
    hook = [(tx + 0.12 * math.sin(a), 0, hz - 0.22 + 0.12 * math.cos(a)) for a in
            (math.pi * 1.4 * i / 8 for i in range(9))]
    cab.path(M(IRON), [(tx, 0, hz)] + hook, 0.02, seg=6)
    cab.obj(slew, f"{root.name}_cable", "noink")
    return root


def wind_turbine(item: dict, idx: int) -> bpy.types.Object:
    """Rotor faces -Y; spin = rotor angle in degrees (static), rpm > 0 adds a frame driver for movers' shots."""
    root = _root(item, idx, "wind_turbine")
    H = _f(item, "height", 32.0)
    R = _f(item, "blade", 14.0)
    white = M(_c(item, "color", "#eeeae2"), 0.3)
    red = M(_c(item, "accent", RED), 0.3)
    k = Kit()
    k.cyl(M("#a7a398"), 1.9, 1.9, 0.5, seg=20)
    k.lathe(white, [(0, 0.5), (1.15, 0.5), (0.9, H * 0.5), (0.62, H - 0.2), (0, H - 0.2)], seg=24)
    k.obj(root, f"{root.name}_tower")
    nac = Kit()
    nac.box(white, (1.9, 4.6, 1.9), (0, 0.5, H - 0.4), base=True)
    nac.obj(root, f"{root.name}_nacelle", bevel=0.35)
    door = Kit()
    door.box(M("#5d636b"), (0.9, 0.02, 2.0), (0, -1.16, 0.5), base=True)
    door.obj(root, f"{root.name}_door", "noink")
    hub = (0.0, -1.85, H + 0.55)
    rotor = _empty(root, f"{root.name}_rotor", hub, (0, _f(item, "spin", 0.0), 0))
    rpm = _f(item, "rpm", 0.0)
    if rpm > 0:
        spin0 = math.radians(_f(item, "spin", 0.0))
        _drive(rotor, "rotation_euler", 1, f"{spin0:.4f}+frame*{rpm:.3f}*6.2832/60/fps", fps=True)
    r = Kit()
    r.lathe(white, [(0, 0), (0.85, 0), (0.8, 0.6), (0.5, 1.2), (0, 1.55)], rot=(90, 0, 0), seg=24)
    stations = [0.5 + (R - 0.5) * i / 14 for i in range(15)]
    for b in range(3):
        rings: list[list[Vec3]] = []
        rot = Matrix.Rotation(math.radians(120 * b), 4, "Y")
        for rr in stations:
            u = (rr - 0.5) / (R - 0.5)
            chord = 0.7 + 1.1 * math.sin(math.pi * min(u * 3.5, 1.0) / 2) if u < 0.29 else 1.8 - 1.45 * (u - 0.29) / 0.71
            th = max(0.07, 0.42 * (1 - u) + 0.05)
            tw = math.radians(14 * (1 - u))
            ring = []
            for j in range(8):
                a = 2 * math.pi * j / 8
                x = chord * (0.5 * math.cos(a) - 0.15)
                y = th * 0.5 * math.sin(a) * (1.0 if math.cos(a) < 0.3 else 0.6)
                xr, yr = x * math.cos(tw) - y * math.sin(tw), x * math.sin(tw) + y * math.cos(tw)
                ring.append(tuple(rot @ Vector((xr, yr - 0.3, rr))))
            rings.append(ring)
        r.loft(rings, lambda s, _seg: red if s >= 12 else white)
    r.obj(rotor, f"{root.name}_blades")
    return root


# ------------------------------------------------------------------ set dressing + living props (dress.py palettes)
ORANGE, YELLOW, GREEN, LEAF = "#e8742a", "#f2c230", "#4f8a3a", "#5f9c45"


def _state(root: bpy.types.Object, channel: str, setter: Callable[[float], None], value: float) -> None:
    """Register an animatable story state (plan 'states': gauge needle, counter digits, crack length, rip) and set
    its initial value."""
    A.STATES.setdefault(root.name, {})[channel] = setter
    setter(value)


def traffic_cone(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "traffic_cone")
    c = _c(item, "color", ORANGE)
    k = Kit()
    k.box(M(tone(c, 0.8)), (0.38, 0.38, 0.04), (0, 0, 0), base=True)
    k.cyl(M(c, 0.4), 0.15, 0.035, 0.66, (0, 0, 0.04), seg=18)
    k.obj(root, f"{root.name}_cone", bevel=0.006)
    band = Kit()
    band.cyl(M("#f4f4ee"), 0.106, 0.084, 0.1, (0, 0, 0.3), seg=18)
    band.obj(root, f"{root.name}_band", "noink")
    return root


def windsock(item: dict, idx: int) -> bpy.types.Object:
    """Pole with a striped sock that swings in the wind (drivers: never static)."""
    root = _root(item, idx, "windsock")
    h = _f(item, "height", 5.0)
    gust = _f(item, "wind", 1.0)
    k = Kit()
    k.cyl(M("#d9d9d2", 0.4), 0.05, 0.04, h, seg=10)
    k.obj(root, f"{root.name}_pole")
    pivot = _empty(root, f"{root.name}_pivot", (0, 0, h - 0.15))
    s = Kit()
    stripes = (ORANGE, "#f4f4ee", ORANGE, "#f4f4ee", ORANGE)
    for i, col in enumerate(stripes):
        r0, r1 = 0.32 - i * 0.045, 0.32 - (i + 1) * 0.045
        s.cyl(M(col), r0, r1, 0.42, (0.05 + i * 0.42, 0, 0), (0, 90, 0), seg=14, base=True)
    sock = s.obj(pivot, f"{root.name}_sock", "noink", rot=(0, 8, 0))
    _drive(pivot, "rotation_euler", 2, f"{0.35 * gust:.3f}*sin(frame*0.045+{idx})+{0.12 * gust:.3f}*sin(frame*0.17)")
    _drive(sock, "rotation_euler", 1, f"0.14+{0.12 * gust:.3f}*sin(frame*0.21+{idx * 0.7:.2f})")
    return root


def hangar(item: dict, idx: int) -> bpy.types.Object:
    """Arched aircraft hangar, open dark door facing -Y."""
    root = _root(item, idx, "hangar")
    w, d, h = _f(item, "width", 24.0), _f(item, "depth", 28.0), _f(item, "height", 10.0)
    c = _c(item, "color", "#b9c0c4")
    arch = [(w / 2 * math.cos(math.pi * i / 16), h * math.sin(math.pi * i / 16)) for i in range(17)]
    k = Kit()
    k.prism(P(c, tone(c, 1.06), 0.6, seams=tone(c, 0.72), seam_scale=(4.0, 0.25), vertical=True), arch, d,
            (0, d / 2, 0))
    k.obj(root, f"{root.name}_shell", bevel=0.05)
    door = Kit()
    door.prism(U("#1d2226", 1.0), [(x * 0.62, z * 0.78) for x, z in arch], 0.06, (0, -0.02, 0))
    door.obj(root, f"{root.name}_door", "noink")
    _text(root, f"{root.name}_num", str(item.get("text", f"HANGAR {idx % 9 + 1}")), h * 0.08, "#2b3a4a",
          (0, -0.06, h * 0.86))
    return root


def control_tower(item: dict, idx: int) -> bpy.types.Object:
    """Airport control tower: shaft, glass cab, roof and a blinking red beacon."""
    root = _root(item, idx, "control_tower")
    h = _f(item, "height", 14.0)
    c = _c(item, "color", "#d8d4c8")
    k = Kit()
    k.cyl(M(c), 1.6, 1.3, h, seg=20)
    k.cyl(M(tone(c, 0.8)), 2.6, 2.6, 0.4, (0, 0, h), seg=20)
    k.cyl(M(tone(c, 0.7)), 2.9, 2.4, 0.5, (0, 0, h + 2.4), seg=20)
    k.cyl(M("#3a3f45"), 0.06, 0.06, 1.6, (0, 0, h + 2.9), seg=8)
    k.obj(root, f"{root.name}_body", bevel=0.04)
    g = Kit()
    g.cyl(U("#7fb4d6" if not night() else "#ffe7a8", 1.0), 2.45, 2.45, 2.0, (0, 0, h + 0.4), seg=20)
    g.obj(root, f"{root.name}_glass", "noink")
    lamp = bpy.data.materials.get(_key("beacon", idx)) or A.unlit(_key("beacon", idx), "#ff3b30", 3.0)
    b = Kit()
    b.sphere(lamp, 0.16, (0, 0, h + 4.6), seg=10, rings=6)
    b.obj(root, f"{root.name}_beacon", "noink")
    _drive(_emission(lamp), "default_value", -1, "3.0*max(0, sin(frame*0.21))")
    return root


def pipes(item: dict, idx: int) -> bpy.types.Object:
    """Industrial pipe run along local X: two parallel pipes on stands, flanges and a red valve wheel."""
    root = _root(item, idx, "pipes")
    L = _f(item, "length", 6.0)
    c = _c(item, "color", "#8a949c")
    k = Kit()
    for z, r in ((0.6, 0.12), (1.0, 0.08)):
        k.tube(M(c, 0.6), (-L / 2, 0, z), (L / 2, 0, z), r, 14)
        for x in (-L / 2, -L / 6, L / 6, L / 2):
            k.cyl(M(tone(c, 0.7)), r * 1.45, r * 1.45, 0.06, (x, 0, z), (0, 90, 0), seg=14, base=False)
    for x in (-L / 2 + 0.4, L / 2 - 0.4):
        k.box(M("#4a4f55"), (0.08, 0.3, 1.0), (x, 0, 0), base=True)
    k.obj(root, f"{root.name}_run")
    v = Kit()
    v.torus(M(RED, 0.4), 0.16, 0.025, (0, -0.2, 1.0), (90, 0, 0), seg=18, tube_seg=6)
    v.tube(M("#4a4f55"), (0, -0.08, 1.0), (0, -0.2, 1.0), 0.02, 6)
    v.obj(root, f"{root.name}_valve")
    return root


def gauge(item: dict, idx: int) -> bpy.types.Object:
    """Round pressure gauge on a post (z sets the dial height). State 'value' 0..1 swings the needle."""
    root = _root(item, idx, "gauge")
    hgt = _f(item, "height", 1.3)
    r = _f(item, "radius", 0.28)
    k = Kit()
    k.cyl(M("#4a4f55"), 0.04, 0.04, hgt - r, seg=8)
    k.cyl(M(_c(item, "color", "#3b3f45"), 0.6), r * 1.12, r * 1.12, 0.08, (0, 0.0, hgt), (90, 0, 0), seg=28,
          base=False)
    k.obj(root, f"{root.name}_body")
    face = Kit()
    face.cyl(U("#f6f3e6", 1.0), r, r, 0.01, (0, -0.045, hgt), (90, 0, 0), seg=28, base=False)
    face.cyl(U(RED, 1.0), r * 0.08, r * 0.08, 0.012, (r * 0.62, -0.05, hgt + r * 0.36), (90, 0, 0), seg=10,
             base=False)
    for i in range(9):
        a = math.radians(-120 + 30 * i)
        face.box(U("#2a2a2a", 1.0), (0.014, 0.004, r * 0.16), (math.sin(a) * r * 0.8, -0.05, hgt + math.cos(a) * r * 0.8),
                 (0, math.degrees(a), 0))
    face.obj(root, f"{root.name}_face", "noink")
    hub = _empty(root, f"{root.name}_hub", (0, -0.06, hgt))
    n = Kit()
    n.box(U("#c4231a", 1.0), (0.018, 0.008, r * 0.86), (0, 0, r * 0.3))
    n.cyl(U("#2a2a2a", 1.0), 0.03, 0.03, 0.012, (0, 0, 0), (90, 0, 0), seg=10, base=False)
    needle = n.obj(hub, f"{root.name}_needle", "noink")

    def set_value(v: float) -> None:
        needle.rotation_euler = (0.0, math.radians(-120 + 240 * max(0.0, min(1.0, v))), 0.0)

    _state(root, "value", set_value, _f(item, "value", 0.15))
    return root


def hand_pump(item: dict, idx: int) -> bpy.types.Object:
    """Lever pump on a base; 'rate' > 0 strokes per second (driver), else state 'value' 0..1 = lever position."""
    root = _root(item, idx, "hand_pump")
    c = _c(item, "color", BLUE)
    k = Kit()
    k.box(M("#4a4f55"), (0.6, 0.45, 0.12), (0, 0, 0), base=True)
    k.cyl(M(c, 0.5), 0.12, 0.12, 0.9, (0, 0, 0.12), seg=14)
    k.tube(M(c, 0.5), (0.12, 0, 0.75), (0.45, 0, 0.75), 0.04, 8)
    k.obj(root, f"{root.name}_body", bevel=0.01)
    pivot = _empty(root, f"{root.name}_pivot", (0, 0, 1.05))
    lever = Kit()
    lever.tube(M("#2a2b30"), (0, 0, 0), (-0.9, 0, 0), 0.03, 8)
    lever.sphere(M(RED, 0.4), 0.06, (-0.92, 0, 0), seg=10, rings=6)
    arm = lever.obj(pivot, f"{root.name}_lever")
    rate = _f(item, "rate", 0.0)
    if rate > 0:
        _drive(pivot, "rotation_euler", 1, f"0.35*sin(frame*{2 * math.pi * rate:.4f}/fps)", fps=True)
    else:
        def set_value(v: float) -> None:
            pivot.rotation_euler = (0.0, math.radians(-25 + 50 * max(0.0, min(1.0, v))), 0.0)

        _state(root, "value", set_value, _f(item, "value", 0.0))
    arm.visible_shadow = True
    return root


def warning_sign(item: dict, idx: int) -> bpy.types.Object:
    """Yellow triangle warning sign on a post (text under the '!')."""
    root = _root(item, idx, "warning_sign")
    s = _f(item, "size", 0.7)
    k = Kit()
    k.cyl(M("#8a9098"), 0.03, 0.03, 1.2, seg=8)
    k.prism(M(_c(item, "color", YELLOW)), [(-s / 2, 0), (s / 2, 0), (0, s * 0.87)], 0.03, (0, 0, 1.2))
    k.obj(root, f"{root.name}_sign")
    _text(root, f"{root.name}_mark", "!", s * 0.45, "#1d1d1d", (0, -0.02, 1.2 + s * 0.33))
    if item.get("text"):
        txt = str(item["text"])
        p = Kit()
        p.box(M("#f4f4ee"), (s * 1.1, 0.02, s * 0.3), (0, 0, 0.82))
        p.obj(root, f"{root.name}_plate")
        _text(root, f"{root.name}_text", txt, _fit(txt, s * 1.0, s * 0.24), "#1d1d1d", (0, -0.015, 0.82))
    return root


def potted_plant(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "potted_plant")
    h = _f(item, "height", 1.1)
    rnd = random.Random(idx * 13 + 5)
    k = Kit()
    k.lathe(M(_c(item, "color", TERRA)), [(0, 0), (0.16, 0), (0.22, 0.34), (0.24, 0.36), (0.2, 0.36), (0, 0.33)],
            seg=18)
    k.obj(root, f"{root.name}_pot", bevel=0.005)
    leaves = Kit()
    for i in range(7):
        a = rnd.uniform(0, math.tau)
        r = rnd.uniform(0.05, 0.2)
        leaves.sphere(M(rnd.choice((GREEN, LEAF, "#6fae4f"))), rnd.uniform(0.14, 0.22) * h,
                      (math.cos(a) * r, math.sin(a) * r, 0.36 + rnd.uniform(0.25, 0.75) * h * 0.7),
                      (1, 1, 1.2), seg=10, rings=6)
    leaves.obj(root, f"{root.name}_leaves", "noink")
    return root


def poster(item: dict, idx: int) -> bpy.types.Object:
    """Wall poster (z = bottom edge height): coloured band, title text, a simple chart."""
    root = _root(item, idx, "poster")
    w, h = _f(item, "width", 0.9), _f(item, "height", 1.2)
    c = _c(item, "color", TEAL)
    k = Kit()
    k.box(M("#f6f1e2"), (w, 0.02, h), (0, 0, 0), base=True)
    k.obj(root, f"{root.name}_paper")
    b = Kit()
    b.box(U(c, 1.0), (w * 0.9, 0.006, h * 0.22), (0, -0.012, h * 0.72), base=True)
    for i, f in enumerate((0.35, 0.55, 0.8)):
        b.box(U(tone(c, 0.7), 1.0), (w * 0.14, 0.006, h * 0.4 * f), (-w * 0.25 + i * w * 0.25, -0.012, h * 0.12),
              base=True)
    b.obj(root, f"{root.name}_print", "noink")
    txt = str(item.get("text", "SAFETY FIRST"))
    _text(root, f"{root.name}_title", txt, _fit(txt, w * 0.84, h * 0.16), "#ffffff", (0, -0.02, h * 0.83))
    return root


def baggage_cart(item: dict, idx: int) -> bpy.types.Object:
    root = _root(item, idx, "baggage_cart")
    rnd = random.Random(idx * 3 + 1)
    k = Kit()
    k.box(M(_c(item, "color", "#5d6770"), 0.4), (2.2, 1.2, 0.12), (0, 0, 0.32), base=True)
    for sx in (-1, 1):
        k.box(M("#3a3f45"), (2.2, 0.05, 0.5), (0, sx * 0.6, 0.44), base=True)
    k.tube(M("#3a3f45"), (1.1, 0, 0.36), (1.7, 0, 0.36), 0.03)
    k.obj(root, f"{root.name}_frame", bevel=0.01)
    for x in (-0.75, 0.75):
        for y in (-0.5, 0.5):
            _wheel(k := Kit(), (x, y, 0.16), 0.16, 0.08)
            k.obj(root, f"{root.name}_wheel")
    bags = Kit()
    for i in range(5):
        col = rnd.choice((RED, TEAL, OCHRE, BLUE, PLUM, "#2f3136"))
        sx, sy, sz = rnd.uniform(0.4, 0.7), rnd.uniform(0.25, 0.4), rnd.uniform(0.3, 0.5)
        bags.box(M(col), (sx, sy, sz), (-0.7 + (i % 3) * 0.7, -0.25 + (i // 3) * 0.5, 0.44), base=True)
    bags.obj(root, f"{root.name}_bags", bevel=0.03)
    return root


def counter(item: dict, idx: int) -> bpy.types.Object:
    """Digital counter board on legs. State 'value' rolls the digits (3,055 -> 3,057); 'label' above them."""
    root = _root(item, idx, "counter")
    w, hgt = _f(item, "width", 1.6), _f(item, "height", 1.6)
    k = Kit()
    k.box(M("#2a2d33", 0.4), (w, 0.16, w * 0.42), (0, 0, hgt), base=True)
    for sx in (-1, 1):
        k.box(M("#4a4f55"), (0.06, 0.06, hgt), (sx * (w / 2 - 0.12), 0, 0), base=True)
    k.obj(root, f"{root.name}_board", bevel=0.01)
    scr = Kit()
    scr.box(U("#0f1510", 1.0), (w * 0.9, 0.01, w * 0.24), (0, -0.085, hgt + w * 0.06), base=True)
    scr.obj(root, f"{root.name}_screen", "noink")
    label = str(item.get("label", "CYCLES"))
    _text(root, f"{root.name}_label", label, _fit(label, w * 0.8, w * 0.1), "#f2c230", (0, -0.09, hgt + w * 0.35))
    digits = _text(root, f"{root.name}_digits", "0", w * 0.17, "#7dff6a", (0, -0.095, hgt + w * 0.18), strength=2.2)

    def set_value(v: float) -> None:
        digits.data.body = f"{int(round(v)):,}"

    _state(root, "value", set_value, _f(item, "value", 0.0))
    return root


def birds(item: dict, idx: int) -> bpy.types.Object:
    """A small flock circling high above `at` (z = height), wings flapping (drivers)."""
    root = _root(item, idx, "birds")
    root.location.z = _f(item, "z", 18.0)
    n = int(_f(item, "count", 5))
    R = _f(item, "radius", 9.0)
    ink = M("#2a2830")
    for i in range(n):
        ph = 2 * math.pi * i / n + idx
        e = _empty(root, f"{root.name}_b{i}")
        rr = R * (0.7 + 0.3 * (i % 3) / 2)
        w = 0.011 + 0.002 * (i % 3)
        _drive(e, "location", 0, f"{rr:.2f}*cos(frame*{w:.4f}+{ph:.3f})")
        _drive(e, "location", 1, f"{rr * 0.6:.2f}*sin(frame*{w:.4f}+{ph:.3f})")
        _drive(e, "location", 2, f"{0.8 * (i % 2):.2f}+0.4*sin(frame*0.05+{ph:.3f})")
        _drive(e, "rotation_euler", 2, f"frame*{w:.4f}+{ph + math.pi / 2:.3f}")
        for side in (-1, 1):
            k = Kit()
            k.prism(ink, [(0, 0), (0.42, 0.06), (0.36, -0.02)], 0.06, (0, 0, 0), (0, 0, 90 if side > 0 else -90))
            wing = k.obj(e, f"{root.name}_b{i}_{side}", "noink")
            _drive(wing, "rotation_euler", 1, f"{side * 0.5:.2f}*sin(frame*0.9+{ph:.3f})")
    return root


def steam(item: dict, idx: int) -> bpy.types.Object:
    """Rising steam/smoke puffs (z = vent height); loops forever with drivers."""
    root = _root(item, idx, "steam")
    root.location.z = _f(item, "z", 0.0)
    H = _f(item, "height", 3.0)
    size = _f(item, "size", 0.5)
    m = U(_c(item, "color", "#eef2f4"), 1.0)
    for i in range(6):
        ph = i / 6
        e = _empty(root, f"{root.name}_p{i}")
        k = Kit()
        k.sphere(m, size, seg=12, rings=8)
        puff = k.obj(e, f"{root.name}_puff{i}", "noink")
        puff.visible_shadow = False
        q = f"fmod(frame*0.012+{ph:.3f}, 1.0)"
        _drive(e, "location", 2, f"{H:.2f}*{q}")
        _drive(e, "location", 0, f"0.35*sin(frame*0.03+{i})*{q}")
        for ax in range(3):
            _drive(e, "scale", ax, f"max(0.08, (0.35+0.9*{q})*(1.0-{q}*{q}))")  # never 0: EEVEE crashes on a zero-scale object
    return root


def flagpole(item: dict, idx: int) -> bpy.types.Object:
    """Pole with a flag that waves (drivers on two hinged panels)."""
    root = _root(item, idx, "flagpole")
    h = _f(item, "height", 6.0)
    c = _c(item, "color", RED)
    k = Kit()
    k.cyl(M("#d9d9d2", 0.5), 0.05, 0.035, h, seg=10)
    k.sphere(M(GOLD, 0.8), 0.07, (0, 0, h), seg=10, rings=6)
    k.obj(root, f"{root.name}_pole")
    hinge = _empty(root, f"{root.name}_hinge", (0, 0, h - 0.6))
    a = Kit()
    a.box(M(c), (0.6, 0.02, 0.7), (0.32, 0, 0))
    pa = a.obj(hinge, f"{root.name}_flag_a", "noink")
    hinge2 = _empty(pa, f"{root.name}_hinge2", (0.62, 0, 0))
    b = Kit()
    b.box(M(_c(item, "color2", "#f4f4ee")), (0.6, 0.02, 0.7), (0.3, 0, 0))
    pb_ = b.obj(hinge2, f"{root.name}_flag_b", "noink")
    _drive(hinge, "rotation_euler", 2, f"0.25*sin(frame*0.16+{idx})")
    _drive(hinge2, "rotation_euler", 2, f"0.45*sin(frame*0.16+{idx}-1.1)")
    pb_.visible_shadow = True
    return root


def worker_lamp(item: dict, idx: int) -> bpy.types.Object:
    """Blinking amber work light on a short post (construction / test-site life)."""
    root = _root(item, idx, "worker_lamp")
    k = Kit()
    k.cyl(M("#3a3f45"), 0.04, 0.04, 1.0, seg=8)
    k.box(M("#3a3f45"), (0.3, 0.3, 0.06), (0, 0, 0), base=True)
    k.obj(root, f"{root.name}_post")
    lamp = bpy.data.materials.get(_key("worklamp", idx)) or A.unlit(_key("worklamp", idx), "#ffb020", 3.0)
    b = Kit()
    b.sphere(lamp, 0.09, (0, 0, 1.08), seg=10, rings=6)
    b.obj(root, f"{root.name}_bulb", "noink")
    _drive(_emission(lamp), "default_value", -1, f"3.0*max(0, sin(frame*0.33+{idx}))")
    return root


def emus(item: dict, idx: int) -> bpy.types.Object:
    """A mob of cartoon emus (count, radius) that never stand still: they strut back and forth, bob and peck."""
    root = _root(item, idx, "emus")
    n = int(_f(item, "count", 7))
    R = _f(item, "radius", 4.0)
    rnd = random.Random(idx * 17 + 3)
    body_m, leg_m = M(_c(item, "color", "#5a4a3c")), M("#3b302a")
    face_m, eye_m = M("#7da6c9"), U("#f6f3e6", 1.0)
    for i in range(n):
        x0, y0 = rnd.uniform(-R, R), rnd.uniform(-R * 0.6, R * 0.6)
        s = rnd.uniform(0.85, 1.1)
        e = _empty(root, f"{root.name}_e{i}", (x0, y0, 0))
        e.scale = (s, s, s)
        ph, sp = rnd.uniform(0, 6.28), rnd.uniform(0.02, 0.05)
        _drive(e, "location", 0, f"{x0:.2f}+{rnd.uniform(0.8, 2.2):.2f}*sin(frame*{sp:.3f}+{ph:.2f})")
        _drive(e, "rotation_euler", 2, f"1.5708*sin(frame*{sp:.3f}+{ph:.2f}+1.5708)")
        k = Kit()
        k.sphere(body_m, 0.42, (0, 0, 1.05), (1.25, 0.8, 0.85), seg=14, rings=8)
        for sy in (-0.12, 0.12):
            k.tube(leg_m, (0.0, sy, 0.8), (0.05, sy, 0.0), 0.035, 6)
        k.obj(e, f"{root.name}_body{i}")
        neck = _empty(e, f"{root.name}_neck{i}", (0.42, 0, 1.2))
        h = Kit()
        h.tube(face_m, (0, 0, 0), (0.18, 0, 0.62), 0.06, 8)
        h.sphere(face_m, 0.11, (0.2, 0, 0.66), seg=10, rings=6)
        h.cyl(M("#3b302a"), 0.035, 0.01, 0.14, (0.3, 0, 0.64), (0, 90, 0), seg=6)
        h.obj(neck, f"{root.name}_head{i}")
        dot = Kit()
        for sy in (-0.09, 0.09):
            dot.sphere(eye_m, 0.035, (0.26, sy, 0.7), seg=8, rings=4)
        dot.obj(neck, f"{root.name}_eyes{i}", "noink")
        _drive(neck, "rotation_euler", 1, f"0.35*max(0, sin(frame*{0.11 + 0.02 * (i % 3):.3f}+{ph:.2f}))")
    return root


BUILDERS: dict[str, Builder] = {
    # furniture / indoor
    "table": table, "chair": chair, "sofa": sofa, "bed": bed, "desk_lamp": desk_lamp, "shelf": shelf,
    "cabinet": cabinet, "door": door, "window": window, "rug": rug, "tv": tv, "laptop": laptop,
    "phone_prop": phone_prop, "mug": mug, "bucket": bucket, "crate": crate, "barrel": barrel, "storage_tank": storage_tank, "custom": custom, "ladder": ladder,
    "toolbox": toolbox,
    # street
    "street_lamp": street_lamp, "traffic_light": traffic_light, "bench": bench, "mailbox": mailbox,
    "fire_hydrant": fire_hydrant, "trash_bin": trash_bin, "crosswalk": crosswalk, "bus_stop": bus_stop,
    "signpost": signpost, "billboard": billboard,
    # vehicles
    "truck": truck, "bus": bus, "train_car": train_car, "locomotive": locomotive, "boat": boat,
    "sailboat": sailboat, "bicycle": bicycle, "rocket": rocket,
    # nature
    "bush": bush, "flowers": flowers, "rock_big": rock_big, "river": river, "bridge": bridge, "pond": pond,
    "palm_tree": palm_tree, "pine_tree": pine_tree, "snowman": snowman,
    # special
    "podium": podium, "trophy": trophy, "bank_vault": bank_vault, "cannon": cannon, "castle_wall": castle_wall,
    "tent": tent, "campfire": campfire, "tower_crane": tower_crane, "wind_turbine": wind_turbine,
    # dressing + living props (stickstudio/dress.py palettes; gauge, counter, hand_pump have story states)
    "traffic_cone": traffic_cone, "windsock": windsock, "hangar": hangar, "control_tower": control_tower,
    "pipes": pipes, "gauge": gauge, "hand_pump": hand_pump, "warning_sign": warning_sign,
    "potted_plant": potted_plant, "poster": poster, "baggage_cart": baggage_cart, "counter": counter,
    "birds": birds, "steam": steam, "flagpole": flagpole, "worker_lamp": worker_lamp, "emus": emus,
}


def register(builders: dict[str, Builder], api: ModuleType) -> None:
    """Bind the build module and add every kit builder to `builders` (existing names are not overwritten)."""
    global A
    A = api
    for name, fn in BUILDERS.items():
        builders.setdefault(name, fn)
