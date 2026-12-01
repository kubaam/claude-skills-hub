"""Runs INSIDE Blender. Builds a toon-shaded 3D world with 2D character cards, purely from code, and renders it.

    blender -b --factory-startup -noaudio -P build.py -- PLAN.json OUT_DIR [--stills 1,40,80] [--blend out.blend]

PLAN.json comes from stickstudio.blender (host side). Every mesh, material, sky and light is generated here; the
characters are RGBA card sequences drawn by stickstudio.figure (light-following shading baked in). Animation is
applied by a frame_change_pre handler that reads per-frame arrays from the plan (sub-frames interpolated for motion
blur), so the same code works across Blender 4.x/5.x action APIs.

Look rules (references/look-research.md): toon two-step light (day lit [1.58,1.5,1.33] / shade [.30,.29,.36]),
fog = horizon colour, gradient sky, ~3 px near-black ink on set geometry only (no ink on cards, terrain, foliage).
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

FONT_CANDIDATES = ("C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
CARD_BOX = (-0.75, 0.75, -0.05, 1.25)  # card extent in character heights: x0, x1, z0 (below ground), z1

# light presets: sky top/horizon (sRGB hex), toon lit/shade multipliers, sun az/el, fog distances (m)
PRESETS: dict[str, dict[str, object]] = {
    "day": {"top": "#3e7fd2", "horizon": "#b8d0ec", "lit": (1.58, 1.5, 1.33), "shade": (0.30, 0.29, 0.36),
            "az": 75.0, "el": 48.0, "fog": (25.0, 300.0), "sun": 3.0, "card": (1.0, 1.0, 1.0)},
    "golden": {"top": "#8a6f8a", "horizon": "#ffc47c", "lit": (1.65, 1.25, 0.85), "shade": (0.27, 0.26, 0.50),
               "az": 6.0, "el": 7.0, "fog": (50.0, 360.0), "sun": 3.0, "card": (1.05, 0.93, 0.82)},
    "overcast": {"top": "#8ea3b8", "horizon": "#d6dde4", "lit": (1.25, 1.25, 1.25), "shade": (0.55, 0.56, 0.62),
                 "az": 60.0, "el": 60.0, "fog": (20.0, 220.0), "sun": 1.5, "card": (0.95, 0.96, 1.0)},
    "night": {"top": "#050a1e", "horizon": "#1b2a52", "lit": (0.75, 0.85, 1.25), "shade": (0.10, 0.12, 0.24),
              "az": 220.0, "el": 35.0, "fog": (15.0, 160.0), "sun": 1.2, "card": (0.62, 0.68, 0.95)},
    "studio": {"top": "#9fb7d0", "horizon": "#e8eef4", "lit": (1.45, 1.42, 1.36), "shade": (0.42, 0.42, 0.48),
               "az": 40.0, "el": 50.0, "fog": (60.0, 400.0), "sun": 3.0, "card": (1.0, 1.0, 1.0)},
    # under the sea: no sky, blue-green water all around, light from straight above, haze a few metres out
    "underwater": {"top": "#0c5a86", "horizon": "#0a3f63", "lit": (0.72, 1.12, 1.28), "shade": (0.14, 0.30, 0.44),
                   "az": 75.0, "el": 80.0, "fog": (5.0, 70.0), "sun": 2.2, "card": (0.78, 0.95, 1.06)},
}
WORLD: dict[str, object] = {}  # resolved preset for the current build, read by the material factory
STATES: dict[str, dict[str, object]] = {}  # object name -> {channel: setter(value)}; story props (kit_props._state)
DRIVEN: list[tuple[object, str, int, object]] = []  # kit_props._drive: (owner, property, index, compiled expr)
GROUND_PALETTES: dict[str, tuple[str, str]] = {
    "grass": ("#5d8f3a", "#77a848"), "dirt": ("#9a7a52", "#b08d60"), "sand": ("#d8bf8a", "#e8d3a2"),
    "snow": ("#e8eef5", "#f8fbff"), "asphalt": ("#55575d", "#64666c"), "floor": ("#a07c58", "#b48c64"),
    "field": ("#c9ad62", "#dcc377"), "stone": ("#a49a8a", "#b8ae9c"), "seabed": ("#3c6b6e", "#4f8783")}
VOID_GRID = (12, 21)  # camera rays per frame (x, y) for the closed-world check
VOID_RANGE = 5000.0


# ------------------------------------------------------------------ utilities
def die(msg: str) -> None:
    print(f"[build] ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(2)


def srgb(c: str | list[float] | tuple[float, ...]) -> tuple[float, float, float]:
    if isinstance(c, str):
        s = c.lstrip("#")
        if len(s) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in s):
            die(f"bad colour {c!r}; use #rrggbb")
        return (int(s[0:2], 16) / 255, int(s[2:4], 16) / 255, int(s[4:6], 16) / 255)
    return (float(c[0]), float(c[1]), float(c[2]))


def lin(c: str | list[float] | tuple[float, ...]) -> tuple[float, float, float, float]:
    def f(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = srgb(c)
    return (f(r), f(g), f(b), 1.0)


def coll(name: str) -> bpy.types.Collection:
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def side_len(v: object) -> float:
    """Square plane side from a set item's `size`: a number or, as film.schema.json allows, a 1-3 item list."""
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, (list, tuple)) and v and all(isinstance(x, (int, float)) for x in v):
        return float(max(v))
    die(f"size must be a number or a list of numbers, got {v!r}")
    raise AssertionError  # die exits


def mesh_obj(name: str, bm: bmesh.types.BMesh, material: bpy.types.Material | None, collection: str = "set",
             smooth: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    if material is not None:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    coll(collection).objects.link(ob)
    return ob


def bm_cylinder(r1: float, r2: float, depth: float, seg: int = 16, base_at_origin: bool = True) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    if base_at_origin:
        bmesh.ops.translate(bm, vec=(0, 0, depth / 2), verts=bm.verts)
    return bm


def bm_sphere(r: float, seg: int = 24, rings: int = 12) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    return bm


def bm_box(sx: float, sy: float, sz: float, base_at_origin: bool = True) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if base_at_origin:
        bmesh.ops.translate(bm, vec=(0, 0, sz / 2), verts=bm.verts)
    return bm


def sock(node: bpy.types.Node, name: str, kind: str | None = None, out: bool = False) -> bpy.types.NodeSocket:
    for s in (node.outputs if out else node.inputs):
        if s.name == name and (kind is None or s.type == kind):
            return s
    die(f"node {node.bl_idname} has no {'output' if out else 'input'} {name!r} ({kind})")
    raise AssertionError


# ------------------------------------------------------------------ toon material factory
def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt


def _math(nt: bpy.types.NodeTree, op: str, a: bpy.types.NodeSocket | float, b: bpy.types.NodeSocket | float = 0.0
          ) -> bpy.types.NodeSocket:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def _mix_rgb(nt: bpy.types.NodeTree, fac: bpy.types.NodeSocket | float, a: bpy.types.NodeSocket | tuple,
             b: bpy.types.NodeSocket | tuple, blend: str = "MIX") -> bpy.types.NodeSocket:
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend
    f = sock(n, "Factor", "VALUE")
    if isinstance(fac, bpy.types.NodeSocket):
        nt.links.new(fac, f)
    else:
        f.default_value = fac
    for name, v in (("A", a), ("B", b)):
        s = sock(n, name, "RGBA")
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, s)
        else:
            s.default_value = v
    return sock(n, "Result", "RGBA", out=True)


def toon_finish(m: bpy.types.Material, nt: bpy.types.NodeTree, albedo: bpy.types.NodeSocket,
                emission: bpy.types.NodeSocket | None = None, fog: bool = True, sparkle: float = 0.0) -> bpy.types.Material:
    """Two-step toon light: incoming light (sun + sky, with shadows) x crease AO -> shade/lit ramp -> x albedo -> rim -> fog -> emission."""
    lit, shade = WORLD["lit"], WORLD["shade"]
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2r.outputs["Color"], bw.inputs[0])

    # Grounded contact/crease shading via Ambient Occlusion (0.58 + 0.42 * AO)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.only_local = False
    ao.inputs["Distance"].default_value = 0.55
    ao_mul = _math(nt, "MULTIPLY", ao.outputs["AO"], 0.42)
    ao_scaled = _math(nt, "ADD", ao_mul, 0.58)
    lit_in = _math(nt, "MULTIPLY", bw.outputs[0], ao_scaled)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    e0, e1 = ramp.color_ramp.elements[0], ramp.color_ramp.elements[1]
    e0.position, e1.position = 0.16, 0.30
    e0.color = (*shade, 1.0)  # type: ignore[assignment]
    e1.color = (*lit, 1.0)  # type: ignore[assignment]
    nt.links.new(lit_in, ramp.inputs["Fac"])
    col = _mix_rgb(nt, 1.0, albedo, ramp.outputs["Color"], "MULTIPLY")

    # Subtle horizon-tinted Fresnel rim highlight on silhouettes
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    rim_mr = nt.nodes.new("ShaderNodeMapRange")
    rim_mr.interpolation_type = "SMOOTHSTEP"
    rim_mr.inputs["From Min"].default_value = 0.72
    rim_mr.inputs["From Max"].default_value = 0.94
    rim_mr.inputs["To Max"].default_value = 0.22
    nt.links.new(lw.outputs["Facing"], rim_mr.inputs["Value"])
    col = _mix_rgb(nt, rim_mr.outputs["Result"], col, lin(str(WORLD["horizon"])), "ADD")

    if sparkle > 0:  # glints: tight specular sparkle, "the world sparkles"
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.08
        g2r = nt.nodes.new("ShaderNodeShaderToRGB")
        nt.links.new(gl.outputs[0], g2r.inputs[0])
        gbw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(g2r.outputs["Color"], gbw.inputs[0])
        step = _math(nt, "GREATER_THAN", gbw.outputs[0], 2.5)
        col = _mix_rgb(nt, _math(nt, "MULTIPLY", step, sparkle), col, (3.0, 3.0, 2.8, 1.0))
    if emission is not None:
        col = _mix_rgb(nt, 1.0, col, emission, "ADD")
    if fog:
        cam = nt.nodes.new("ShaderNodeCameraData")
        mr = nt.nodes.new("ShaderNodeMapRange")
        f0, f1 = WORLD["fog"]  # type: ignore[misc]
        mr.inputs["From Min"].default_value = f0
        mr.inputs["From Max"].default_value = f1
        mr.inputs["To Max"].default_value = 0.92
        nt.links.new(cam.outputs["View Distance"], mr.inputs["Value"])
        col = _mix_rgb(nt, mr.outputs["Result"], col, lin(str(WORLD["horizon"])))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    # Emission alone would not receive shadows; the ramp already encodes light and shadow (Shader to RGB).
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def mat(name: str, color: str, emit: str | None = None, emit_strength: float = 0.0, sparkle: float = 0.0,
        fog: bool = True) -> bpy.types.Material:
    m, nt = _new_mat(name)
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = lin(color)
    e = None
    if emit:
        en = nt.nodes.new("ShaderNodeRGB")
        r, g, b, _ = lin(emit)
        en.outputs[0].default_value = (r * emit_strength, g * emit_strength, b * emit_strength, 1.0)
        e = en.outputs[0]
    return toon_finish(m, nt, rgb.outputs[0], e, fog, sparkle)


def unlit(name: str, color: str, strength: float = 1.0) -> bpy.types.Material:
    """Flat colour that ignores light: sign faces (stay readable), glowing bulbs, windows."""
    m, nt = _new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def painted(name: str, c1: str, c2: str, scale: float, detail: float = 3.0, seams: str | None = None,
            seam_scale: tuple[float, float] = (1.0, 0.25), sparkle: float = 0.0) -> bpy.types.Material:
    """Few flat colour fields (low-frequency noise posterised) + optional thin dark seams (planks/bricks/tiles)."""
    m, nt = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = lin(c1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = lin(c2)
    mid = ramp.color_ramp.elements.new(0.45)
    r1, g1, b1, _ = lin(c1)
    r2, g2, b2, _ = lin(c2)
    mid.color = ((r1 + r2) / 2, (g1 + g2) / 2, (b1 + b2) / 2, 1.0)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    albedo = ramp.outputs["Color"]
    if seams:
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Brick Width"].default_value = seam_scale[0]
        br.inputs["Row Height"].default_value = seam_scale[1]
        br.inputs["Color1"].default_value = (1, 1, 1, 1)
        br.inputs["Color2"].default_value = (1, 1, 1, 1)
        br.inputs["Mortar"].default_value = lin(seams)
        mp = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], br.inputs["Vector"])
        albedo = _mix_rgb(nt, 1.0, albedo, br.outputs["Color"], "MULTIPLY")
    return toon_finish(m, nt, albedo, None, True, sparkle)


def gradient_z(name: str, bottom: str, top: str, random_tint: float = 0.0) -> bpy.types.Material:
    """Colour by local height (grass, leaves) with per-instance variation via Object Info.Random."""
    m, nt = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = lin(bottom)
    ramp.color_ramp.elements[1].color = lin(top)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    albedo = ramp.outputs["Color"]
    if random_tint:
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        hue = nt.nodes.new("ShaderNodeHueSaturation")
        nt.links.new(_math(nt, "MULTIPLY_ADD", oi.outputs["Random"], random_tint) if False else
                     _math(nt, "ADD", _math(nt, "MULTIPLY", oi.outputs["Random"], random_tint), 0.5 - random_tint / 2),
                     hue.inputs["Hue"])
        nt.links.new(_math(nt, "ADD", _math(nt, "MULTIPLY", oi.outputs["Random"], 0.35), 0.82), hue.inputs["Value"])
        nt.links.new(albedo, hue.inputs["Color"])
        albedo = hue.outputs["Color"]
    return toon_finish(m, nt, albedo)


def facade(name: str, wall: str, glass: str, cols: float, rows: float, lit: float, seed: int) -> bpy.types.Material:
    """Window grid from object coordinates; at night a random subset of windows glows."""
    m, nt = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    xy = _math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"])

    def grid(src: bpy.types.NodeSocket, freq: float, width: float) -> bpy.types.NodeSocket:
        return _math(nt, "LESS_THAN", _math(nt, "FRACT", _math(nt, "MULTIPLY", src, freq)), width)

    win = _math(nt, "MULTIPLY", grid(xy, cols, 0.55), grid(sep.outputs["Z"], rows, 0.6))
    albedo = _mix_rgb(nt, win, lin(wall), lin(glass))
    emission = None
    if lit > 0:
        snap = nt.nodes.new("ShaderNodeVectorMath")
        snap.operation = "SNAP"
        snap.inputs[1].default_value = (1 / cols, 1 / cols, 1 / rows)
        nt.links.new(tc.outputs["Object"], snap.inputs[0])
        off = nt.nodes.new("ShaderNodeVectorMath")
        off.operation = "ADD"
        off.inputs[1].default_value = (seed * 1.37, seed * 2.11, 0.0)
        nt.links.new(snap.outputs[0], off.inputs[0])
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = "3D"
        nt.links.new(off.outputs[0], wn.inputs["Vector"])
        on = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", wn.outputs["Value"], lit), win)
        emission = _mix_rgb(nt, on, (0, 0, 0, 1), (2.2, 1.5, 0.75, 1))
    return toon_finish(m, nt, albedo, emission, True, 0.0)


# ------------------------------------------------------------------ geometry nodes scatter
def scatter(target: bpy.types.Object, instance: bpy.types.Object, density: float, seed: int,
            scale: tuple[float, float], tilt: float = 0.25, keep_target: bool = True) -> None:
    ng = bpy.data.node_groups.new(f"scatter_{target.name}", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = ng.nodes
    gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    dist = n.new("GeometryNodeDistributePointsOnFaces")
    sock(dist, "Density").default_value = density
    sock(dist, "Seed").default_value = seed
    inst = n.new("GeometryNodeInstanceOnPoints")
    oi = n.new("GeometryNodeObjectInfo")
    sock(oi, "Object").default_value = instance
    rv = n.new("FunctionNodeRandomValue")
    rv.data_type = "FLOAT_VECTOR"
    sock(rv, "Min", "VECTOR").default_value = (-tilt, -tilt, 0.0)
    sock(rv, "Max", "VECTOR").default_value = (tilt, tilt, 6.2832)
    sock(rv, "Seed", "INT").default_value = seed + 1
    rs = n.new("FunctionNodeRandomValue")
    rs.data_type = "FLOAT"
    sock(rs, "Min", "VALUE").default_value = scale[0]
    sock(rs, "Max", "VALUE").default_value = scale[1]
    sock(rs, "Seed", "INT").default_value = seed + 2
    L = ng.links.new
    L(gi.outputs[0], sock(dist, "Mesh"))
    L(sock(dist, "Points", out=True), sock(inst, "Points"))
    L(sock(oi, "Geometry", out=True), sock(inst, "Instance"))
    L(sock(rv, "Value", "VECTOR", out=True), sock(inst, "Rotation"))
    L(sock(rs, "Value", "VALUE", out=True), sock(inst, "Scale"))
    if keep_target:
        join = n.new("GeometryNodeJoinGeometry")
        L(gi.outputs[0], join.inputs[0])
        L(sock(inst, "Instances", out=True), join.inputs[0])
        L(join.outputs[0], go.inputs[0])
    else:
        L(sock(inst, "Instances", out=True), go.inputs[0])
    target.modifiers.new("scatter", "NODES").node_group = ng


def hidden_source(ob: bpy.types.Object) -> bpy.types.Object:
    coll("sources").objects.link(ob)
    for c in list(ob.users_collection):
        if c.name != "sources":
            c.objects.unlink(ob)
    ob.hide_render = True
    ob.location = (0, 0, -1000)
    return ob


# ------------------------------------------------------------------ world / lighting
def ground_tone(items: list[dict]) -> str:
    """Colour of the set's ground (first ground kind, room floor, water, else grass) for the world below the horizon."""
    for it in items:
        if it.get("type") == "ground":
            if it.get("colors"):
                return str(it["colors"][0])
            return GROUND_PALETTES.get(str(it.get("kind", "grass")), GROUND_PALETTES["grass"])[0]
    types = {it.get("type") for it in items}
    if "room" in types:
        return "#a77c50"
    if "water" in types:
        return "#3d8fbf"
    return GROUND_PALETTES["grass"][0]


def setup_world(w: dict, tone: str = "#5d8f3a") -> None:
    preset = str(w.get("preset", "day"))
    if preset not in PRESETS:
        die(f"unknown world preset {preset!r}; known: {', '.join(PRESETS)}")
    WORLD.clear()
    WORLD.update(PRESETS[preset])
    for k in ("top", "horizon"):
        if k in w:
            WORLD[k] = str(w[k])
    for k in ("fog", "lit", "shade", "card"):  # a designed place brings its own haze and toon light
        if k in w:
            WORLD[k] = tuple(float(v) for v in w[k])
    WORLD["preset"] = preset
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.02
    mr.inputs["From Max"].default_value = 0.32
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].color = lin(str(WORLD["horizon"]))
    ramp.color_ramp.elements[1].color = lin(str(WORLD["top"]))
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    # closed world: below the horizon the background is hazy ground, never sky (a camera that sees past the last
    # mesh shows land, not a hole); horizon colour at the horizon, the ground tone 7 deg down
    low = nt.nodes.new("ShaderNodeMapRange")
    low.inputs["From Min"].default_value = -0.003
    low.inputs["From Max"].default_value = -0.12
    nt.links.new(sep.outputs["Z"], low.inputs["Value"])
    hazy = tuple(0.55 * a + 0.45 * b for a, b in zip(lin(tone)[:3], lin(str(WORLD["horizon"]))[:3])) + (1.0,)
    below = _mix_rgb(nt, low.outputs["Result"], ramp.outputs["Color"], hazy)
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(below, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = float(w.get("sun_strength", WORLD["sun"]))
    sun.angle = math.radians(2.0)
    sob = bpy.data.objects.new("sun", sun)
    az = math.radians(float(w.get("sun_azimuth", WORLD["az"])))
    el = math.radians(float(w.get("sun_elevation", WORLD["el"])))
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))  # toward the sun
    sob.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    coll("lights").objects.link(sob)
    WORLD["sun_dir"] = tuple(d)


# ------------------------------------------------------------------ set pieces
def ground(item: dict, quality: float) -> None:
    kind = str(item.get("kind", "grass"))
    palettes = GROUND_PALETTES
    if kind not in palettes:
        die(f"unknown ground kind {kind!r}; known: {', '.join(palettes)}")
    size = side_len(item.get("size", 600))
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=120, y_segments=120, size=size / 2)
    flat = float(item.get("flat_radius", 45))
    rnd = random.Random(int(item.get("seed", 1)))
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    hills = float(item.get("hills", 1.0))
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        k = max(0.0, (r - flat) / (size / 2 - flat)) ** 1.3
        h = (math.sin(v.co.x * 0.018 + ph[0]) * math.cos(v.co.y * 0.015 + ph[1]) * 14
             + math.sin(v.co.x * 0.05 + ph[2]) * math.sin(v.co.y * 0.045 + ph[3]) * 4)
        v.co.z = k * max(h, -2.0) * hills
    c1, c2 = (str(c) for c in item["colors"][:2]) if item.get("colors") else palettes[kind]
    ob = mesh_obj("ground", bm, painted(f"ground_{kind}_{c1}", c1, c2, 0.05), collection="noink")
    ob.location.z = float(item.get("z", 0.0))
    if kind in ("grass", "field") and item.get("blades", True):
        x0, y0, x1, y1 = (float(v) for v in item.get("blade_area", [-20, -20, 20, 20]))
        bmp = bmesh.new()
        bmesh.ops.create_grid(bmp, x_segments=1, y_segments=1, size=0.5)
        bmesh.ops.scale(bmp, vec=(x1 - x0, y1 - y0, 1), verts=bmp.verts)
        pob = mesh_obj("grass_patch", bmp, None, collection="noink")
        pob.location = ((x0 + x1) / 2, (y0 + y1) / 2, ob.location.z + 0.002)
        tones = {"grass": ("#3d6e26", "#9ccc55"), "field": ("#9c8640", "#e8cf78")}[kind]
        scatter(pob, grass_clump(kind, tones), density=float(item.get("density", 70)) * quality, seed=3,
                scale=(0.6, 1.4), tilt=0.18, keep_target=False)


def grass_clump(kind: str, tones: tuple[str, str]) -> bpy.types.Object:
    bm = bmesh.new()
    rnd = random.Random(5)
    for _ in range(7):
        a = rnd.uniform(0, math.tau)
        h = rnd.uniform(0.12, 0.26)
        lean = rnd.uniform(-0.05, 0.05)
        ox, oy = rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03)
        w = 0.012
        ca, sa = math.cos(a), math.sin(a)
        v1 = bm.verts.new((ox - w * ca, oy - w * sa, 0))
        v2 = bm.verts.new((ox + w * ca, oy + w * sa, 0))
        v3 = bm.verts.new((ox + lean * sa + w * 0.5 * ca, oy - lean * ca + w * 0.5 * sa, h * 0.6))
        v4 = bm.verts.new((ox + lean * 1.8 * sa, oy - lean * 1.8 * ca, h))
        bm.faces.new((v1, v2, v3))
        bm.faces.new((v1, v3, v4))
    ob = mesh_obj(f"blade_{kind}", bm, gradient_z(f"blade_{kind}", *tones, random_tint=0.05), collection="noink")
    return hidden_source(ob)


def road(item: dict) -> None:
    (x0, y0), (x1, y1) = item["start"], item["end"]
    width = float(item.get("width", 7.0))
    length = math.hypot(x1 - x0, y1 - y0)
    yaw = math.atan2(y1 - y0, x1 - x0)
    ob = mesh_obj("road", bm_box(length, width, 0.04), painted("asphalt", "#5a5c62", "#6a6c72", 0.3),
                  collection="noink", smooth=False)
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, float(item.get("z", 0.0)))
    ob.rotation_euler = (0, 0, yaw)
    white, yellow = mat("line_white", "#efefe8"), mat("line_yellow", "#f0c030")
    for side in (-1, 1):
        lm = mesh_obj("edge_line", bm_box(length, 0.15, 0.006), white, collection="noink", smooth=False)
        lm.parent = ob
        lm.location = (0, side * (width / 2 - 0.35), 0.04)
    dash = mesh_obj("center_dash", bm_box(3.0, 0.14, 0.006), yellow, collection="noink", smooth=False)
    dash.parent = ob
    dash.location = (-length / 2 + 1.5, 0, 0.04)
    arr = dash.modifiers.new("dashes", "ARRAY")
    arr.count = max(1, int(length / 6))
    arr.relative_offset_displace = (2.0, 0, 0)


def leaf_card() -> bpy.types.Object:
    if "leaf_src" in bpy.data.objects:
        return bpy.data.objects["leaf_src"]
    bm = bmesh.new()
    s = 0.26  # rounded leaf: 8-point ellipse, slightly cupped
    vs = [bm.verts.new((math.cos(a) * s * 0.36, math.sin(a) * s * 0.5, 0.03 * (1 - abs(math.sin(a)))))
          for a in (i * math.tau / 8 for i in range(8))]
    bm.faces.new(vs)
    ob = mesh_obj("leaf_src", bm, gradient_z("leaf", "#5a9a34", "#b4e06a", random_tint=0.06), collection="noink",
                  smooth=False)
    return hidden_source(ob)


def tree(item: dict, quality: float, idx: int) -> None:
    x, y = (float(v) for v in item["at"])
    h = float(item.get("height", 6.0))
    seed = int(item.get("seed", idx + 1))
    rnd = random.Random(seed)
    bark = painted(f"bark{idx}", "#6b4a30", "#7d5a3c", 2.0)
    trunk = mesh_obj(f"trunk{idx}", bm_cylinder(h * 0.06, h * 0.035, h * 0.62, 14), bark)
    trunk.location = (x, y, float(item.get("z", 0.0)))
    canopy = mat(f"canopy{idx}", "#4f8a30")
    leaf = leaf_card()
    for i in range(int(item.get("clusters", 7))):
        r = h * rnd.uniform(0.17, 0.26)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
        for v in bm.verts:
            n = v.co.normalized()
            v.co += n * r * 0.16 * math.sin(n.x * 7 + seed + i) * math.cos(n.y * 5 + i)
        blob = mesh_obj(f"canopy{idx}_{i}", bm, canopy, collection="noink")  # ink on leaves reads as shards
        a = rnd.uniform(0, math.tau)
        rr = h * rnd.uniform(0.0, 0.2) if i else 0.0
        blob.location = (x + math.cos(a) * rr, y + math.sin(a) * rr, trunk.location.z + h * rnd.uniform(0.62, 0.82))
        if quality > 0.3:
            scatter(blob, leaf, density=float(item.get("leaf_density", 120)) * quality, seed=seed * 10 + i,
                    scale=(0.7, 1.3), tilt=1.4, keep_target=True)


def forest(item: dict, quality: float, start_idx: int) -> int:
    cx, cy = (float(v) for v in item.get("center", [0, 0]))
    radius = float(item.get("radius", 70))
    inner = float(item.get("inner_radius", 20))
    count = int(item.get("count", 30))
    rnd = random.Random(int(item.get("seed", 7)))
    clear = [(float(a), float(b), float(r)) for a, b, r in item.get("keep_clear", [])]
    made = tries = 0
    while made < count and tries < count * 30:
        tries += 1
        a = rnd.uniform(0, math.tau)
        r = rnd.uniform(inner, radius)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        if any(math.hypot(x - a2, y - b2) < r2 for a2, b2, r2 in clear):
            continue
        tree({"at": [x, y], "height": rnd.uniform(5, 9), "seed": rnd.randint(1, 10_000), "clusters": 5,
              "leaf_density": 70}, quality * 0.5, start_idx + made)
        made += 1
    return made


PALETTE_WALLS = ("#d9b48c", "#e8d8b8", "#c98f64", "#b8664a", "#e2c48a", "#c9b9a2")
PALETTE_ROOFS = ("#b04a32", "#8a3a2a", "#6a5a52", "#a85a3a")


def building(item: dict, idx: int, night: bool) -> None:
    x, y = (float(v) for v in item["at"])
    w, d, hgt = (float(v) for v in item.get("size", [10, 10, 9]))
    rnd = random.Random(idx * 7 + 3)
    wall = str(item.get("color", rnd.choice(PALETTE_WALLS)))
    m = facade(f"facade{idx}", wall, "#4a6680", cols=1 / 2.6, rows=1 / 3.0,
               lit=float(item.get("lit", 0.45 if night else 0.0)), seed=idx)
    ob = mesh_obj(f"building{idx}", bm_box(w, d, hgt), m, smooth=False)
    ob.location = (x, y, float(item.get("z", 0.0)))
    ob.rotation_euler = (0, 0, math.radians(float(item.get("yaw", 0))))
    roof_kind = str(item.get("roof", "gable" if hgt < 14 else "flat"))
    roof_m = mat(f"roofm{idx}", str(item.get("roof_color", rnd.choice(PALETTE_ROOFS))))
    if roof_kind == "gable":
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((-w / 2 - 0.3, -d / 2 - 0.3, 0), (w / 2 + 0.3, -d / 2 - 0.3, 0),
                                       (w / 2 + 0.3, 0, d * 0.45), (-w / 2 - 0.3, 0, d * 0.45),
                                       (-w / 2 - 0.3, d / 2 + 0.3, 0), (w / 2 + 0.3, d / 2 + 0.3, 0))]
        bm.faces.new((v[0], v[1], v[2], v[3]))
        bm.faces.new((v[3], v[2], v[5], v[4]))
        bm.faces.new((v[0], v[3], v[4]))
        bm.faces.new((v[1], v[5], v[2]))
        roof = mesh_obj(f"roof{idx}", bm, roof_m, smooth=False)
    else:
        roof = mesh_obj(f"roof{idx}", bm_box(w * 1.03, d * 1.03, 0.5), roof_m, smooth=False)
    roof.parent = ob
    roof.location = (0, 0, hgt)


def city(item: dict, night: bool, start_idx: int) -> int:
    cx, cy = (float(v) for v in item.get("center", [0, 60]))
    nx, ny = int(item.get("blocks_x", 6)), int(item.get("blocks_y", 3))
    spacing = float(item.get("spacing", 16))
    rnd = random.Random(int(item.get("seed", 3)))
    lo, hi = item.get("height_range", [7, 30])
    n = 0
    for i in range(nx):
        for j in range(ny):
            building({"at": [cx + (i - (nx - 1) / 2) * spacing, cy + j * spacing],
                      "size": [spacing * 0.72, spacing * 0.72, rnd.uniform(float(lo), float(hi))]}, start_idx + n, night)
            n += 1
    return n


def water_albedo(nt: bpy.types.NodeTree, deep: str, rim: str) -> bpy.types.NodeSocket:
    """Water that never reads as sky: deep teal body, a muted grazing-angle rim (a light rim at grazing angles made
    demo v3's tank look like open sky under the plane) and thin posterised ripple highlights."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.3
    body = _mix_rgb(nt, lw.outputs["Facing"], lin(deep), lin(rim))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 0.35
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.9
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    return _mix_rgb(nt, ramp.outputs["Color"], body, lin("#d6f1f5"))


def water(item: dict) -> bpy.types.Object:
    size = side_len(item.get("size", 300))
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=size / 2)
    m, nt = _new_mat("water")
    albedo = water_albedo(nt, str(item.get("color", "#1f6f8c")), str(item.get("rim", "#3f93ad")))
    toon_finish(m, nt, albedo, None, True, sparkle=1.0)
    ob = mesh_obj("water", bm, m, collection="noink")
    ob.location = (float(item.get("x", 0)), float(item.get("y", 0)), float(item.get("level", 0)))
    oc = ob.modifiers.new("ocean", "OCEAN")
    oc.geometry_mode = "GENERATE"
    oc.resolution = 9
    oc.spatial_size = int(min(size, 200))
    oc.repeat_x = oc.repeat_y = max(1, int(size / oc.spatial_size))
    oc.wave_scale = float(item.get("waves", 0.6))
    oc.choppiness = 0.8
    return ob


def mountains(item: dict) -> None:
    dist = float(item.get("distance", 350))
    rnd = random.Random(int(item.get("seed", 11)))
    m = mat("mountain", str(item.get("color", "#7f8fa8")))
    snow = mat("snowcap", "#f2f5f8")
    count = int(item.get("count", 9))
    for i in range(count):
        a = math.radians(float(item.get("arc_from", -60)) + i * float(item.get("arc_span", 120)) / max(1, count - 1))
        r = dist * rnd.uniform(0.9, 1.15)
        hgt = rnd.uniform(60, 140) * float(item.get("scale", 1.0))
        ob = mesh_obj(f"mountain{i}", bm_cylinder(hgt * rnd.uniform(1.1, 1.6), hgt * 0.05, hgt, 7), m,
                      collection="noink", smooth=False)
        ob.location = (math.sin(a) * r, math.cos(a) * r, -2)
        if item.get("snow", True):
            cap = mesh_obj(f"cap{i}", bm_cylinder(hgt * 0.3, hgt * 0.05, hgt * 0.27, 7), snow, collection="noink",
                           smooth=False)
            cap.parent = ob
            cap.location = (0, 0, hgt * 0.74)


def hills(item: dict) -> None:
    rnd = random.Random(int(item.get("seed", 5)))
    m = mat("hill", str(item.get("color", "#6f9a45")))
    for i in range(int(item.get("count", 7))):
        a = math.radians(rnd.uniform(-80, 80))
        r = float(item.get("distance", 140)) * rnd.uniform(0.8, 1.2)
        rad = rnd.uniform(30, 70)
        ob = mesh_obj(f"hill{i}", bm_sphere(rad, 32, 16), m, collection="noink")
        ob.location = (math.sin(a) * r, math.cos(a) * r, -rad * 0.72)
        ob.scale = (1.0, 1.0, 0.6)


def fence(item: dict, idx: int) -> None:
    (x0, y0), (x1, y1) = item["start"], item["end"]
    length = math.hypot(x1 - x0, y1 - y0)
    yaw = math.atan2(y1 - y0, x1 - x0)
    wood = painted(f"fencewood{idx}", "#8a6a48", "#9a7a56", 3)
    n = max(2, int(length / float(item.get("spacing", 2.5))) + 1)
    post = mesh_obj(f"fencepost{idx}", bm_box(0.1, 0.1, 1.2), wood, smooth=False)
    post.location = (x0, y0, float(item.get("z", 0)))
    post.rotation_euler = (0, 0, yaw)
    arr = post.modifiers.new("posts", "ARRAY")
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (length / (n - 1), 0, 0)
    arr.count = n
    for hz in (0.5, 0.95):
        rail_ob = mesh_obj(f"fencerail{idx}_{hz}", bm_box(length, 0.05, 0.1, base_at_origin=False), wood, smooth=False)
        rail_ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, float(item.get("z", 0)) + hz)
        rail_ob.rotation_euler = (0, 0, yaw)


def text_object(name: str, text: str, size: float, material: bpy.types.Material, extrude: float = 0.02) -> bpy.types.Object:
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = extrude
    for f in FONT_CANDIDATES:
        if os.path.isfile(f):
            cu.font = bpy.data.fonts.load(f, check_existing=True)
            break
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(material)
    coll("noink").objects.link(ob)
    return ob


def sign(item: dict, idx: int) -> None:
    """Board on posts; the face is unlit so it stays readable (numbers on props carry the story)."""
    x, y = (float(v) for v in item["at"])
    w, hh = (float(v) for v in item.get("size", [2.4, 1.2]))
    post_h = float(item.get("post", 1.4))
    root = bpy.data.objects.new(f"sign{idx}", None)
    coll("set").objects.link(root)
    root.location = (x, y, float(item.get("z", 0)))
    root.rotation_euler = (0, 0, math.radians(float(item.get("yaw", 0))))
    for sx in (-w * 0.35, w * 0.35):
        p = mesh_obj(f"signpost{idx}", bm_box(0.09, 0.09, post_h + hh), mat(f"spm{idx}", "#5a5048"), smooth=False)
        p.parent = root
        p.location = (sx, 0.06, 0)
    board = mesh_obj(f"signboard{idx}", bm_box(w, 0.08, hh), unlit(f"sbm{idx}", str(item.get("board", "#f4ead2")), 0.95),
                     smooth=False)
    board.parent = root
    board.location = (0, 0, post_h)
    lines = str(item.get("text", "")).split("\n")
    fs = min(hh / (len(lines) * 1.3), w / max(1, max(len(s) for s in lines)) * 1.55)
    txt = text_object(f"signtext{idx}", "\n".join(lines), fs, unlit(f"stm{idx}", str(item.get("text_color", "#b8262d"))))
    txt.parent = root
    txt.location = (0, -0.05, post_h + hh / 2)
    txt.rotation_euler = (math.radians(90), 0, 0)
    if item.get("bulbs", False):
        bulb = unlit(f"bulb{idx}", "#ffe08a", 4.0)
        n = int(2 * (w + hh) / 0.25)
        for k in range(n):
            t = k / n * 2 * (w + hh)
            if t < w:
                bx, bz = -w / 2 + t, hh
            elif t < w + hh:
                bx, bz = w / 2, hh - (t - w)
            elif t < 2 * w + hh:
                bx, bz = w / 2 - (t - w - hh), 0.0
            else:
                bx, bz = -w / 2, t - 2 * w - hh
            b = mesh_obj(f"bulb{idx}_{k}", bm_sphere(0.045, 8, 6), bulb, collection="noink")
            b.parent = root
            b.location = (bx, -0.06, post_h + bz)


def box(item: dict, idx: int) -> bpy.types.Object:
    sx, sy, sz = (float(v) for v in item.get("size", [1, 1, 1]))
    kind = str(item.get("material", "wood"))
    mats = {"wood": lambda: painted(f"boxwood{idx}", "#b0844e", "#c0945c", 3, seams="#3a2616", seam_scale=(2.0, 0.25)),
            "metal": lambda: mat(f"boxmetal{idx}", str(item.get("color", "#8a9098")), sparkle=0.6),
            "plain": lambda: mat(f"boxplain{idx}", str(item.get("color", "#cccccc"))),
            "stone": lambda: painted(f"boxstone{idx}", "#b0a690", "#c2b8a2", 2, seams="#5a5040", seam_scale=(0.6, 0.3))}
    if kind not in mats:
        die(f"unknown box material {kind!r}; known: {', '.join(mats)}")
    ob = mesh_obj(str(item.get("id", f"box{idx}")), bm_box(sx, sy, sz), mats[kind](), smooth=False)
    x, y = (float(v) for v in item["at"])
    ob.location = (x, y, float(item.get("z", 0)))
    ob.rotation_euler = (0, 0, math.radians(float(item.get("yaw", 0))))
    return ob


def car(item: dict, idx: int) -> bpy.types.Object:
    paint = mat(f"paint{idx}", str(item.get("color", "#d24a3a")), sparkle=0.8)
    glass = mat(f"glass{idx}", "#2a3a4a", sparkle=1.0)
    tyre = mat(f"tyre{idx}", "#222226")
    root = bpy.data.objects.new(str(item.get("id", f"car{idx}")), None)
    coll("set").objects.link(root)
    body = mesh_obj(f"carbody{idx}", bm_box(4.4, 1.85, 0.75), paint, smooth=False)
    body.parent = root
    body.location = (0, 0, 0.35)
    bv = body.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments = 0.12, 3
    cabin = mesh_obj(f"carcabin{idx}", bm_box(2.3, 1.65, 0.62), glass, smooth=False)
    cabin.parent = root
    cabin.location = (-0.2, 0, 1.1)
    bc = cabin.modifiers.new("bevel", "BEVEL")
    bc.width, bc.segments = 0.15, 3
    for fx_ in (-1.35, 1.35):
        for fy in (-0.9, 0.9):
            wh = mesh_obj(f"wheel{idx}", bm_cylinder(0.36, 0.36, 0.26, 20, base_at_origin=False), tyre)
            wh.parent = root
            wh.location = (fx_, fy, 0.36)
            wh.rotation_euler = (math.radians(90), 0, 0)
    head = unlit(f"hl{idx}", "#fff4d0", float(item.get("lights", 1.2)))
    for sy in (-0.6, 0.6):
        hl = mesh_obj(f"headlight{idx}", bm_box(0.05, 0.35, 0.14), head, collection="noink", smooth=False)
        hl.parent = root
        hl.location = (2.21, sy, 0.6)
    x, y = (float(v) for v in item["at"])
    root.location = (x, y, float(item.get("z", 0)))
    root.rotation_euler = (0, 0, math.radians(float(item.get("yaw", 0))))
    return root


def rail(item: dict, idx: int) -> None:
    (x0, y0), (x1, y1) = item["start"], item["end"]
    length = math.hypot(x1 - x0, y1 - y0)
    yaw = math.atan2(y1 - y0, x1 - x0)
    bed = mesh_obj(f"ballast{idx}", bm_box(length, 3.2, 0.25), painted(f"ballast{idx}", "#8c867c", "#9c968c", 6),
                   collection="noink", smooth=False)
    bed.location = ((x0 + x1) / 2, (y0 + y1) / 2, float(item.get("z", 0)))
    bed.rotation_euler = (0, 0, yaw)
    steel = mat(f"steel{idx}", "#9a9ca2", sparkle=1.0)
    for side in (-0.72, 0.72):
        r = mesh_obj(f"rail{idx}", bm_box(length, 0.08, 0.16), steel, smooth=False)
        r.parent = bed
        r.location = (0, side, 0.42)
    t = mesh_obj(f"tie{idx}", bm_box(0.25, 2.6, 0.16), painted(f"tie{idx}", "#6a4a30", "#7a5a3c", 4), smooth=False)
    t.parent = bed
    t.location = (-length / 2 + 0.3, 0, 0.26)
    arr = t.modifiers.new("ties", "ARRAY")
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (0.65, 0, 0)
    arr.count = max(1, int(length / 0.65))


def room(item: dict) -> None:
    w, d, hgt = (float(v) for v in item.get("size", [8, 8, 3.2]))
    wall = painted("room_wall", str(item.get("wall", "#e9dcc4")), str(item.get("wall2", "#f0e4cc")), 0.4)
    floor = painted("room_floor", "#a77c50", "#b68a5c", 1.0, seams="#4a3020", seam_scale=(3.0, 0.2))
    fl = mesh_obj("floor", bm_box(w, d, 0.05), floor, smooth=False)
    fl.location = (0, 0, -0.05)
    apron = mesh_obj("floor_apron", bm_box(60.0, 60.0, 0.04), floor, collection="noink", smooth=False)
    apron.location = (0, d / 2 - 30.0, -0.09)  # the hall continues toward the camera: no edge, no void
    # ceiling over the room and the camera: a wide vertical two-shot otherwise sees open sky above the walls
    ceiling = mesh_obj("ceiling", bm_box(60.0, 60.0, 0.05), unlit("room_ceiling", str(item.get("ceiling", "#e4d9c2")), 1.0),
                       collection="noink", smooth=False)
    ceiling.location = (0, d / 2 - 30.0, hgt)
    ceiling.visible_shadow = False  # the sun keeps lighting the set through it
    panel = unlit("ceiling_light", "#fffaf0", 1.5)  # glowing office light rows: the ceiling reads as a ceiling
    for row in range(12):
        y = d / 2 - 1.6 - row * 2.6
        for col in (-1, 0, 1):
            lp = mesh_obj(f"ceiling_light{row}_{col}", bm_box(1.4, 0.45, 0.03), panel, collection="noink", smooth=False)
            lp.location = (col * w / 3, y, hgt - 0.03)
            lp.visible_shadow = False
    for name, size, loc in (("wall_back", (w, 0.1, hgt), (0, d / 2, 0)), ("wall_left", (0.1, d, hgt), (-w / 2, 0, 0)),
                            ("wall_right", (0.1, d, hgt), (w / 2, 0, 0))):
        mesh_obj(name, bm_box(*size), wall, smooth=False).location = loc
    win = mesh_obj("window", bm_box(w * 0.35, 0.02, hgt * 0.4), unlit("window_m", "#dfefff", 1.6), smooth=False)
    win.location = (w * 0.15, d / 2 - 0.06, hgt * 0.35)


def lamp_post(item: dict, idx: int, night: bool) -> None:
    x, y = (float(v) for v in item["at"])
    p = mesh_obj(f"lamppost{idx}", bm_cylinder(0.09, 0.07, 5.5, 10), mat(f"lamp{idx}", "#3c4248"))
    p.location = (x, y, float(item.get("z", 0)))
    head = mesh_obj(f"lamphead{idx}", bm_box(0.7, 0.3, 0.15), unlit(f"lh{idx}", "#ffe0a8", 6.0 if night else 0.9),
                    smooth=False)
    head.parent = p
    head.location = (0.3, 0, 5.5)
    if night:
        L = bpy.data.lights.new(f"lamp{idx}", "SPOT")
        L.energy = 900
        L.color = (1.0, 0.8, 0.55)
        L.spot_size = math.radians(110)
        lo = bpy.data.objects.new(f"lamp{idx}", L)
        lo.location = (x + 0.3, y, 5.4)
        coll("lights").objects.link(lo)


def rocks(item: dict, idx: int) -> None:
    rnd = random.Random(int(item.get("seed", idx)))
    cx, cy = (float(v) for v in item.get("center", [0, 0]))
    m = painted(f"rock{idx}", "#9a948a", "#aaa49a", 2)
    for i in range(int(item.get("count", 6))):
        lo, hi = item.get("size_range", [0.3, 1.2])
        r = rnd.uniform(float(lo), float(hi))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for v in bm.verts:
            v.co *= 1 + 0.25 * math.sin(v.co.x * 9 + i) * math.cos(v.co.y * 7)
            v.co.z *= 0.6
        o = mesh_obj(f"rock{idx}_{i}", bm, m, smooth=False)
        a, d = rnd.uniform(0, math.tau), rnd.uniform(0, float(item.get("radius", 6)))
        o.location = (cx + math.cos(a) * d, cy + math.sin(a) * d, 0)


CLOUDS: list[tuple[bpy.types.Object, float]] = []  # (piece, base x): drift in the animator
CLOUD_DRIFT = 0.035  # metres per film frame (~1 m/s at 260 m: slow, but never frozen)


def clouds(item: dict) -> None:
    rnd = random.Random(int(item.get("seed", 9)))
    m = mat("cloud", "#ffffff", fog=False)
    for i in range(int(item.get("count", 8))):
        a = math.radians(rnd.uniform(-70, 70))
        r = float(item.get("distance", 260)) * rnd.uniform(0.8, 1.2)
        cx, cy, cz = math.sin(a) * r, math.cos(a) * r, rnd.uniform(60, 110)
        for k in range(5):
            s = rnd.uniform(9, 18)
            o = mesh_obj(f"cloud{i}_{k}", bm_sphere(s, 16, 8), m, collection="noink")
            o.location = (cx + rnd.uniform(-20, 20), cy + rnd.uniform(-6, 6), cz + rnd.uniform(-3, 5))
            o.scale = (1.4, 1.0, 0.6)
            CLOUDS.append((o, o.location.x))


def _fuselage(L: float, r: float, seg: int = 32) -> bmesh.types.BMesh:
    """Closed lathe along +x (nose): raised tail tip, straight cabin tube (axis z=r), rounded nose."""
    # (x / L, radius / r, axis z / r) stations from tail tip to nose tip
    prof = ((-0.52, 0.10, 1.55), (-0.47, 0.42, 1.35), (-0.41, 0.80, 1.1), (-0.36, 1.0, 1.0), (0.30, 1.0, 1.0),
            (0.37, 0.95, 0.97), (0.42, 0.80, 0.93), (0.455, 0.55, 0.88), (0.475, 0.25, 0.85))
    bm = bmesh.new()
    rings = []
    for fx, fr, fz in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append(bm.verts.new((fx * L, math.cos(a) * fr * r, fz * r + math.sin(a) * fr * r)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def airliner(item: dict, idx: int) -> bpy.types.Object:
    """Procedural jet airliner: lathed fuselage with rounded nose, cockpit glass, swept wings, fin, window row.

    windows: "square" (sharp corners) or "round"; crack: index of a window that shows a corner crack."""
    L = float(item.get("length", 28.0))
    r = L * 0.06
    body_m = mat(f"jetbody{idx}", str(item.get("color", "#f1f1ec")), sparkle=0.5)
    stripe_m = mat(f"jetstripe{idx}", str(item.get("stripe", "#2f5fb3")))
    glass = unlit(f"jetglass{idx}", "#24313f", 1.0)
    root = bpy.data.objects.new(str(item.get("id", f"jet{idx}")), None)
    coll("set").objects.link(root)

    def along_x(o: bpy.types.Object, x: float) -> None:
        o.parent = root
        o.rotation_euler = (0, math.radians(90), 0)
        o.location = (x, 0, r)

    body = mesh_obj(f"fuselage{idx}", _fuselage(L, r), body_m)  # one lathed mesh: no ink seams at nose/tail joins
    body.parent = root
    for side in (-1, 1):  # cockpit windscreen
        cw = mesh_obj(f"cockpit{idx}_{side}", bm_box(r * 0.5, 0.01, r * 0.22, base_at_origin=False), glass,
                      collection="noink", smooth=False)
        cw.parent = root
        cz = r * 1.38
        cw.location = (L * 0.415, side * math.sqrt(max(r * r * 0.82 ** 2 - (cz - r * 0.935) ** 2, 0.01)) * 1.03, cz)
        cw.rotation_euler = (0, math.radians(-12), side * math.radians(-28))
    stripe = mesh_obj(f"jetstripe{idx}", bm_cylinder(r * 1.01, r * 1.01, L * 0.62, 32, base_at_origin=False), stripe_m)
    along_x(stripe, -L * 0.03)  # inside the straight tube section
    stripe.scale = (0.18, 1.0, 1.0)  # thin band (local X of the rotated tube is world Z)
    for side in (-1, 1):
        bm = bmesh.new()
        v = [bm.verts.new(q) for q in ((L * 0.08, 0, 0), (-L * 0.1, 0, 0), (-L * 0.2, side * L * 0.42, 0),
                                       (-L * 0.12, side * L * 0.42, 0))]
        bm.faces.new(v if side > 0 else list(reversed(v)))
        bm.normal_update()  # a new face has a zero normal: solidify would extrude by nothing
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=r * 0.12)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])  # inward normals would turn the hull ink shell black
        w = mesh_obj(f"wing{idx}_{side}", bm, body_m, smooth=False)
        w.parent = root
        w.location = (0, 0, r * 0.55)
    bm = bmesh.new()
    v = [bm.verts.new(q) for q in ((-L * 0.32, 0, 0), (-L * 0.44, 0, 0), (-L * 0.47, 0, L * 0.17), (-L * 0.41, 0, L * 0.17))]
    bm.faces.new(v)
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=r * 0.1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    fin = mesh_obj(f"fin{idx}", bm, stripe_m, smooth=False)
    fin.parent = root
    fin.location = (0, r * 0.05, r * 1.7)  # centre the solidified slab on the fuselage axis
    shape = str(item.get("windows", "round"))
    if shape not in ("round", "square"):
        die(f"airliner windows must be round|square, got {shape!r}")
    n = int(item.get("window_count", 14))
    crack = item.get("crack")
    ws = r * 0.32
    rip_x = -L * 0.26 + int(crack) * (L * 0.5) / max(1, n - 1) if crack is not None else 0.0
    torn: list[bpy.types.Object] = []  # windows the rip removes
    segs: list[bpy.types.Object] = []
    for side in (-1, 1):
        for k in range(n):
            x = -L * 0.26 + k * (L * 0.5) / max(1, n - 1)
            if shape == "round":
                bm = bmesh.new()
                bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=ws / 2)
                bmesh.ops.scale(bm, vec=(0.8, 1.0, 1.0), verts=bm.verts)
            else:
                bm = bm_box(ws, ws, 0.004, base_at_origin=False)
            wob = mesh_obj(f"window{idx}_{side}_{k}", bm, glass, collection="noink", smooth=False)
            wob.parent = root
            wob.location = (x, side * (r * 1.005), r * 1.25)
            wob.rotation_euler = (math.radians(90), 0, 0)
            if crack is not None and side == -1 and abs(x - rip_x) < r * 0.8:
                torn.append(wob)
            if crack is not None and int(crack) == k and side == -1:
                segs = _crack(root, idx, k, x, r, ws)
    rip_parts = _rip(root, idx, rip_x, r, body_m) if crack is not None or item.get("rip") else []

    def set_crack(v: float) -> None:  # 0..1 of the crack drawn, from the window corner outward
        shown = round(max(0.0, min(1.0, v)) * len(segs))
        for i, ob in enumerate(segs):
            ob.hide_render = i >= shown

    def set_rip(v: float) -> None:
        for ob in rip_parts:
            ob.hide_render = v < 0.5
        for ob in torn:
            ob.hide_render = v >= 0.5

    STATES[root.name] = {"crack_len": set_crack, "rip": set_rip}
    set_crack(float(item.get("crack_len", 1.0 if crack is not None else 0.0)))
    set_rip(1.0 if item.get("rip") else 0.0)
    x, y = (float(v) for v in item["at"])
    root.location = (x, y, float(item.get("z", 0.0)))
    root.rotation_euler = (0, 0, math.radians(float(item.get("yaw", 0))))
    return root


def _skin_y(r: float, z: float, out: float = 1.012) -> float:
    """-y of the fuselage skin (tube of radius r, axis at z=r) at height z, pushed `out` times off the surface."""
    return -math.sqrt(max(r * r - (z - r) ** 2, 0.0)) * out


def _crack(root: bpy.types.Object, idx: int, k: int, x: float, r: float, ws: float) -> list[bpy.types.Object]:
    """A thick zig-zag crack from the window's top-right corner (side -1), readable on a phone-size insert.
    Returns the segments in growth order (main branch outward, then the side branch)."""
    ink = unlit(f"crack{idx}", "#0b0a0c", 1.0)
    rnd = random.Random(idx * 31 + k)
    made: list[bpy.types.Object] = []

    def branch(start: tuple[float, float], steps: int, thick: float, up: float) -> None:
        pts = [start]
        for i in range(steps):
            px, pz = pts[-1]
            zig = 1 if i % 2 == 0 else -1
            pts.append((px + rnd.uniform(0.09, 0.15) * r, pz + up * r + zig * rnd.uniform(0.02, 0.05) * r))
        for j, ((ax, az), (bx, bz)) in enumerate(zip(pts, pts[1:])):
            w = thick * (1 - 0.55 * j / steps)  # tapers toward the tip
            seg = mesh_obj(f"crackseg{idx}", bm_box(math.hypot(bx - ax, bz - az) + w, 0.01, w, base_at_origin=False),
                           ink, collection="noink", smooth=False)
            seg.parent = root
            seg.location = ((ax + bx) / 2, _skin_y(r, (az + bz) / 2, 1.045), (az + bz) / 2)  # in front of the window plane
            seg.rotation_euler = (0, -math.atan2(bz - az, bx - ax), 0)
            made.append(seg)

    corner = (x + ws * 0.42, r * 1.25 + ws * 0.42)
    branch(corner, 7, r * 0.05, 0.05)
    branch((corner[0] + 0.2 * r, corner[1] + 0.06 * r), 3, r * 0.03, -0.06)
    return made


def _rip(root: bpy.types.Object, idx: int, cx: float, r: float, body_m: bpy.types.Material) -> list[bpy.types.Object]:
    """Jagged dark hole in the cabin wall (side -1) with skin flaps peeled outward; returns its objects."""
    hole_m = unlit(f"riphole{idx}", "#17131d", 1.0)
    rnd = random.Random(idx * 7 + 3)
    cz, rx, rz = r * 1.15, r * 0.95, r * 0.5
    rim: list[tuple[float, float, float]] = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        k = 1.0 if i % 2 == 0 else rnd.uniform(0.55, 0.75)
        px, pz = cx + math.cos(a) * rx * k, cz + math.sin(a) * rz * k
        rim.append((px, _skin_y(r, pz, 1.016), pz))
    bm = bmesh.new()
    centre = bm.verts.new((cx, _skin_y(r, cz, 1.016), cz))
    vs = [bm.verts.new(q) for q in rim]
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((centre, b, a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    hole = mesh_obj(f"riphole{idx}", bm, hole_m, collection="noink", smooth=False)
    hole.parent = root
    parts = [hole]
    for i in range(0, 18, 3):  # a peeled flap on every third spike
        a, b = rim[i], rim[(i + 1) % 18]
        tip = (a[0] + (a[0] - cx) * 0.35, a[1] - 0.45 * r * rnd.uniform(0.6, 1.0), a[2] + (a[2] - cz) * 0.35)
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(q) for q in (a, b, tip)])
        bm.normal_update()
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=r * 0.03)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        flap = mesh_obj(f"ripflap{idx}_{i}", bm, body_m, smooth=False)
        flap.parent = root
        parts.append(flap)
    return parts


def tank(item: dict, idx: int) -> None:
    """Open concrete test tank with water inside (size = inner width, depth, wall height)."""
    w, d, hgt = (float(v) for v in item.get("size", [36, 10, 5]))
    x, y = (float(v) for v in item["at"])
    wall = painted(f"tankwall{idx}", "#a9a49a", "#bab5aa", 1.5, seams="#6a665e", seam_scale=(3.0, 0.5))
    t = 0.5
    for name, size, loc in (("n", (w + 2 * t, t, hgt), (0, d / 2 + t / 2, 0)), ("s", (w + 2 * t, t, hgt), (0, -d / 2 - t / 2, 0)),
                            ("e", (t, d, hgt), (w / 2 + t / 2, 0, 0)), ("w", (t, d, hgt), (-w / 2 - t / 2, 0, 0))):
        o = mesh_obj(f"tank{idx}_{name}", bm_box(*size), wall, smooth=False)
        o.location = (x + loc[0], y + loc[1], 0)
    level = float(item.get("level", hgt * 0.8))
    m, nt = _new_mat(f"tankwater{idx}")
    albedo = water_albedo(nt, str(item.get("color", "#1c6a84")), str(item.get("rim", "#3a8ea8")))
    toon_finish(m, nt, albedo, None, True, sparkle=1.0)
    wat = mesh_obj(f"tankwater{idx}", bm_box(w, d, 0.05), m, collection="noink", smooth=False)
    wat.location = (x, y, level)


# ------------------------------------------------------------------ character cards
def card(ch: dict, idx: int) -> tuple[bpy.types.Object, bpy.types.Object]:
    H = float(ch.get("height", 1.8))
    x0, x1, z0, z1 = CARD_BOX
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new((x0 * H, 0, z0 * H)), bm.verts.new((x1 * H, 0, z0 * H)),
          bm.verts.new((x1 * H, 0, z1 * H)), bm.verts.new((x0 * H, 0, z1 * H))]
    face = bm.faces.new(vs)
    for loop, (u, v) in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    first = Path(ch["card_dir"]) / "card_0001.png"
    if not first.is_file():
        die(f"card sequence missing: {first}")
    m, nt = _new_mat(f"card{idx}")
    img = bpy.data.images.load(str(first))
    img.source = "SEQUENCE"
    img.alpha_mode = "STRAIGHT"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Cubic"
    tex.image_user.frame_duration = int(ch["frames"])
    tex.image_user.frame_start = 1
    tex.image_user.use_auto_refresh = True
    tint = WORLD["card"]
    col = _mix_rgb(nt, 1.0, tex.outputs["Color"], (*tint, 1.0), "MULTIPLY")  # type: ignore[misc]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "DITHERED"), ("use_transparent_shadow", True)):
        if hasattr(m, attr):
            setattr(m, attr, val)
    ob = mesh_obj(f"card{idx}", bm, m, collection="cards", smooth=False)
    # contact shadow: soft dark ellipse on the ground under the feet
    sm, snt = _new_mat(f"contact{idx}")
    tc = snt.nodes.new("ShaderNodeTexCoord")
    grad = snt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    snt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    a = _math(snt, "MULTIPLY", _math(snt, "POWER", grad.outputs["Fac"], 0.8), 0.55)
    tr2 = snt.nodes.new("ShaderNodeBsdfTransparent")
    sh = snt.nodes.new("ShaderNodeEmission")
    sh.inputs["Color"].default_value = (0.03, 0.025, 0.05, 1)
    mx = snt.nodes.new("ShaderNodeMixShader")
    snt.links.new(a, mx.inputs["Fac"])
    snt.links.new(tr2.outputs[0], mx.inputs[1])
    snt.links.new(sh.outputs[0], mx.inputs[2])
    so = snt.nodes.new("ShaderNodeOutputMaterial")
    snt.links.new(mx.outputs[0], so.inputs["Surface"])
    if hasattr(sm, "surface_render_method"):
        sm.surface_render_method = "BLENDED"
    bm2 = bmesh.new()
    bmesh.ops.create_circle(bm2, cap_ends=True, segments=24, radius=1.0)
    shadow = mesh_obj(f"contact{idx}", bm2, sm, collection="cards", smooth=False)
    shadow.scale = (H * 0.2, H * 0.08, 1)
    shadow.visible_shadow = False
    return ob, shadow


# ------------------------------------------------------------------ per-frame application
def lerp_list(arr: list[list[float]], f: float) -> list[float]:
    f = min(max(f, 0.0), len(arr) - 1.0)
    i = int(math.floor(f))
    j = min(i + 1, len(arr) - 1)
    k = f - i
    return [x + (y - x) * k for x, y in zip(arr[i], arr[j])]


class Animator:
    def __init__(self, plan: dict, cards: list[tuple[bpy.types.Object, bpy.types.Object]], camera: bpy.types.Object,
                 movers: list[tuple[bpy.types.Object, list[list[float]]]], waters: list[bpy.types.Object],
                 shells: list[Shell] | None = None) -> None:
        self.plan, self.cards, self.camera, self.movers, self.waters = plan, cards, camera, movers, waters
        self.shells = shells or []
        self.fps = float(plan["fps"])

    def __call__(self, scene: bpy.types.Scene, *_: object) -> None:
        f = scene.frame_current + scene.frame_subframe - 1  # plan arrays are 0-based
        cv = lerp_list(self.plan["camera"]["frames"], f)
        pos, tgt = Vector(cv[0:3]), Vector(cv[3:6])
        q = (tgt - pos).to_track_quat("-Z", "Y")
        if len(cv) > 7 and cv[7]:
            q = q @ Quaternion((0, 0, 1), math.radians(cv[7]))
        self.camera.matrix_world = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
        self.camera.data.lens = cv[6]
        for mod, centre, scale in self.shells:  # constant on-screen ink width through push-ins and pull-outs
            mod.thickness = ink_thickness(centre, scale, pos, cv[6], self.plan)
        if len(cv) > 8:
            self.camera.data.dof.use_dof = cv[8] > 0
            self.camera.data.dof.aperture_fstop = max(cv[8], 0.5) if cv[8] > 0 else 16
            self.camera.data.dof.focus_distance = cv[9] if len(cv) > 9 and cv[9] > 0 else (tgt - pos).length
        for ch, (ob, shadow) in zip(self.plan["characters"], self.cards):
            p = lerp_list(ch["track"], f)
            x, y, z = p[0], p[1], p[2]
            vis = p[3] if len(p) > 3 else 1.0
            ob.location = (x, y, z)
            ob.rotation_euler = (0, 0, math.atan2(pos.x - x, -(pos.y - y)))  # billboard: local -Y faces the lens
            ob.hide_render = vis < 0.5
            shadow.location = (x, y, z + 0.012)
            shadow.hide_render = vis < 0.5
        for ob, arr in self.movers:
            v = lerp_list(arr, f)
            ob.location = (v[0], v[1], v[2])
            ob.rotation_euler = (0, 0, math.radians(v[3]))
        for w in self.waters:
            w.modifiers["ocean"].time = f / self.fps
        off = float(self.plan.get("frame_offset", 0))
        if DRIVEN:
            import kit_props

            env = dict(kit_props.DRIVE_ENV, frame=f + 1 + off, fps=self.fps)
            for owner, path, index, code in DRIVEN:
                v = float(eval(code, {"__builtins__": {}}, env))  # noqa: S307 - expressions written in kit_props.py
                if index >= 0:
                    getattr(owner, path)[index] = v
                else:
                    setattr(owner, path, v)
        for ob, x0 in CLOUDS:
            ob.location.x = x0 + (f + off) * CLOUD_DRIFT
        for st in self.plan.get("states", []):
            setter = STATES.get(str(st["id"]), {}).get(str(st["channel"]))
            if setter is None:
                die(f"state {st['channel']!r} on {st['id']!r}: no such animatable object/channel; known: "
                    f"{ {k: list(v) for k, v in STATES.items()} }")
            # whole frames only: a text body or a visibility change between motion-blur sub-steps changes the
            # mesh topology inside one EEVEE render and crashed render_read_result (bisected 2026-11-25)
            setter(lerp_list([[v] for v in st["frames"]], float(scene.frame_current - 1))[0])  # type: ignore[operator]


# ------------------------------------------------------------------ render settings
def setup_render(plan: dict, out_dir: Path) -> None:
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    final = plan.get("quality", "preview") == "final"
    sc.render.resolution_x = int(plan["width"])
    sc.render.resolution_y = int(plan["height"])
    sc.render.resolution_percentage = 100
    sc.render.fps = int(plan["fps"])
    sc.frame_start = 1
    sc.frame_end = int(plan["frame_count"])
    ee = sc.eevee
    for attr, val in (("taa_render_samples", 32 if final else 20), ("use_shadows", True),
                      ("shadow_ray_count", 2 if final else 1), ("shadow_step_count", 6 if final else 4),
                      ("use_fast_gi", True), ("fast_gi_method", "AMBIENT_OCCLUSION"),
                      ("fast_gi_resolution", "0.5"), ("use_raytracing", False)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except (TypeError, ValueError):
                pass
    mb = float(plan.get("camera", {}).get("motion_blur", 0.35))
    sc.render.use_motion_blur = mb > 0
    if hasattr(sc.render, "motion_blur_shutter"):
        sc.render.motion_blur_shutter = mb
    vs = sc.view_settings
    vs.view_transform = "Standard"  # toon colours are authored in display space; no filmic roll-off
    vs.look = "None"
    vs.exposure = float(plan.get("world", {}).get("exposure", 0.0))
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = str(out_dir / "frame_")
    sc.render.film_transparent = False
    if plan.get("ink", True) == "freestyle":
        setup_ink(sc, int(plan["height"]))  # slow (CPU view map over all geometry); final-only option


INK_PX = 2.6  # world ink width on screen (reference: ~3 px at 1080 wide)
Shell = tuple[bpy.types.Modifier, Vector, float]  # solidify modifier, object centre, max world scale


def ink_thickness(centre: Vector, scale: float, cam_pos: Vector, lens: float, plan: dict, px: float = INK_PX) -> float:
    """Shell thickness that lands at ~px screen pixels for an object at `centre` seen from cam_pos."""
    h_px = max(int(plan["height"]), int(plan["width"]))
    sensor = 24.0 if int(plan["height"]) > int(plan["width"]) else 36.0
    d = max((centre - cam_pos).length, 0.5)
    return px * d * sensor / (lens * h_px) / scale


def hull_ink(plan: dict, px: float = INK_PX) -> list[Shell]:
    """Inverted-hull ink on set geometry: a flipped, backface-culled black shell around each object.

    Shell thickness is re-solved every frame (Animator) from the object's distance to the lens, so lines stay at
    ~px pixels through push-ins (measured reference: ~3 px at 1080 wide, nearly constant with distance). GPU-cheap,
    unlike Freestyle (~76 s/frame here)."""
    ink, _ = _new_mat("ink_hull")
    em = ink.node_tree.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin("#0b0a0c")
    out = ink.node_tree.nodes.new("ShaderNodeOutputMaterial")
    ink.node_tree.links.new(em.outputs[0], out.inputs["Surface"])
    ink.use_backface_culling = True
    if hasattr(ink, "use_backface_culling_shadow"):
        ink.use_backface_culling_shadow = True
    first = plan["camera"]["frames"][0]
    shells: list[Shell] = []
    bpy.context.view_layer.update()
    for ob in list(coll("set").all_objects):
        if ob.type != "MESH" or ob.data is None:
            continue
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        centre = sum(corners, Vector()) / 8
        scale = max(ob.matrix_world.to_scale()) or 1.0
        ob.data.materials.append(ink)
        mod = ob.modifiers.new("ink", "SOLIDIFY")
        mod.thickness = ink_thickness(centre, scale, Vector(first[0:3]), first[6], plan, px)
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = len(ob.data.materials) - 1
        mod.use_even_offset = True
        if hasattr(mod, "use_quality_normals"):
            mod.use_quality_normals = True
        shells.append((mod, centre, scale))
    return shells


def setup_ink(sc: bpy.types.Scene, height: int) -> None:
    """Freestyle ink on set geometry only: silhouettes, borders of depth jumps, creases from 35 deg."""
    try:
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = 1.0
        vl = bpy.context.view_layer
        fs = vl.freestyle_settings
        fs.crease_angle = math.radians(145)
        ls = fs.linesets.active if fs.linesets.active is not None else fs.linesets.new("ink")
        ls.select_by_visibility = True
        ls.select_by_edge_types = True
        ls.select_by_collection = True
        ls.collection = coll("set")
        ls.collection_negation = "INCLUSIVE"
        ls.select_silhouette = True
        ls.select_border = True
        ls.select_crease = True
        ls.select_external_contour = True
        ls.select_contour = False
        ls.select_material_boundary = False
        st = ls.linestyle
        st.color = (0.004, 0.0035, 0.005)
        st.thickness = 3.0 * height / 1920
        st.thickness_position = "CENTER"
        st.caps = "ROUND"
    except (AttributeError, TypeError, RuntimeError) as exc:
        print(f"[build] WARNING: Freestyle ink unavailable ({exc}); rendering without world ink", flush=True)
        sc.render.use_freestyle = False


def setup_camera(plan: dict) -> bpy.types.Object:
    cam = bpy.data.cameras.new("cam")
    cam.sensor_width = 36
    cam.sensor_fit = "VERTICAL" if int(plan["height"]) > int(plan["width"]) else "HORIZONTAL"
    cam.clip_start = 0.05
    cam.clip_end = 3000
    ob = bpy.data.objects.new("cam", cam)
    coll("cameras").objects.link(ob)
    bpy.context.scene.camera = ob
    return ob


# ------------------------------------------------------------------ main
BUILDERS = ("ground", "road", "tree", "forest", "building", "city", "water", "mountains", "hills", "fence", "sign",
            "box", "car", "rail", "room", "lamp_post", "rocks", "clouds", "airliner", "tank")
EXTRA_BUILDERS: dict[str, object] = {}  # kit_props.py set dressing: fn(item, idx) -> root Empty (mover target)


def _register_kit() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # -P does not put the script's folder on sys.path
    import kit_props

    kit_props.register(EXTRA_BUILDERS, sys.modules[__name__])  # type: ignore[arg-type]


def build(plan: dict, out_dir: Path) -> Animator:
    if not EXTRA_BUILDERS:
        _register_kit()
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    quality = 1.0 if plan.get("quality") == "final" else 0.4
    STATES.clear()
    CLOUDS.clear()
    DRIVEN.clear()
    setup_world(plan.get("world", {}), ground_tone(list(plan.get("set", []))))
    WORLD["frame_offset"] = int(plan.get("frame_offset", 0))
    night = WORLD["preset"] == "night"
    for name in ("set", "noink", "cards"):
        coll(name)
    movers: list[tuple[bpy.types.Object, list[list[float]]]] = []
    waters: list[bpy.types.Object] = []
    named: dict[str, bpy.types.Object] = {}
    tree_i = bld_i = 0
    for i, item in enumerate(plan.get("set", [])):
        kind = item.get("type")
        if kind == "ground":
            ground(item, quality)
        elif kind == "road":
            road(item)
        elif kind == "tree":
            tree(item, quality, tree_i)
            tree_i += 1
        elif kind == "forest":
            tree_i += forest(item, quality, tree_i)
        elif kind == "building":
            building(item, bld_i, night)
            bld_i += 1
        elif kind == "city":
            bld_i += city(item, night, bld_i)
        elif kind == "water":
            waters.append(water(item))
        elif kind == "mountains":
            mountains(item)
        elif kind == "hills":
            hills(item)
        elif kind == "fence":
            fence(item, i)
        elif kind == "sign":
            sign(item, i)
        elif kind == "box":
            named[str(item.get("id", f"box{i}"))] = box(item, i)
        elif kind == "car":
            named[str(item.get("id", f"car{i}"))] = car(item, i)
        elif kind == "rail":
            rail(item, i)
        elif kind == "room":
            room(item)
        elif kind == "lamp_post":
            lamp_post(item, i, night)
        elif kind == "rocks":
            rocks(item, i)
        elif kind == "clouds":
            clouds(item)
        elif kind == "airliner":
            named[str(item.get("id", f"jet{i}"))] = airliner(item, i)
        elif kind == "tank":
            tank(item, i)
        elif isinstance(kind, str) and kind in EXTRA_BUILDERS:
            named[str(item.get("id", f"{kind}{i}"))] = EXTRA_BUILDERS[kind](item, i)  # type: ignore[operator]
        else:
            die(f"unknown set type {kind!r} (item {i}); known: {', '.join((*BUILDERS, *EXTRA_BUILDERS))}")
    for mv in plan.get("movers", []):
        ref = str(mv["id"])
        if ref not in named:
            die(f"mover references unknown set id {ref!r}; known: {', '.join(named) or '(none)'}")
        movers.append((named[ref], mv["frames"]))
    cards = [card(ch, i) for i, ch in enumerate(plan.get("characters", []))]
    cam = setup_camera(plan)
    setup_render(plan, out_dir)
    shells: list[Shell] = []
    if plan.get("ink", True) in (True, "hull"):
        shells = hull_ink(plan)
        print(f"[build] hull ink on {len(shells)} objects", flush=True)
    anim = Animator(plan, cards, cam, movers, waters, shells)
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(anim)
    return anim


NEAR_HIT_M = 60.0  # downward hits closer than this get no fog: their colour must never match the sky


OCCLUDED_SHARE = 0.7  # the aim ray hitting something before 70 % of the way: a prop stands in front of the subject


def world_check(sc: bpy.types.Scene, ground_r: float, target: Vector | None = None) -> tuple[list[float], str]:
    """[void, ground, sky, cam_z, occluded]: share of camera rays that look below the horizon at a spot where ground
    should be but hit nothing (a hole in the world), that look down, and that look up into empty sky; occluded = 1
    when the ray from the lens to the shot's target hits a solid well before the target; plus a row-major cell
    mask (top row first): 'n' a near downward hit, 's' sky, '.' anything else (for the sky-lookalike colour gate)."""
    cam = sc.camera
    dg = bpy.context.evaluated_depsgraph_get()
    corners = [Vector(v) for v in cam.data.view_frame(scene=sc)]  # top-right, bottom-right, bottom-left, top-left
    rot = cam.matrix_world.to_3x3()
    org = cam.matrix_world.translation.copy()
    nx, ny = VOID_GRID
    void = down = sky = 0
    mask: list[str] = []
    for j in range(ny):
        v = (j + 0.5) / ny
        left = corners[3].lerp(corners[2], v)
        right = corners[0].lerp(corners[1], v)
        for i in range(nx):
            d = (rot @ left.lerp(right, (i + 0.5) / nx)).normalized()
            res = sc.ray_cast(dg, org, d, distance=VOID_RANGE)
            hit = res[0]
            cell = "."
            if d.z < -1e-3:
                down += 1
                expect = org.z / -d.z if org.z > 0 else 0.0
                if not hit and (org.z <= 0.02 or expect < 0.8 * ground_r):
                    void += 1
                if hit and (res[1] - org).length < NEAR_HIT_M:
                    cell = "n"
            elif not hit:
                sky += 1
                cell = "s"
            mask.append(cell)
    n = float(nx * ny)
    occluded = 0.0
    if target is not None and (target - org).length > 0.3:
        to = target - org
        d = to.normalized()
        start, left = org.copy(), to.length
        for _ in range(8):  # character cards are not solids: step through them (demo v5: the kid stood on the line)
            res = sc.ray_cast(dg, start, d, distance=left)
            if not res[0] or not res[4].name.startswith(("card", "shadow")):
                break
            step = (res[1] - start).length + 0.02
            start, left = start + d * step, left - step
            if left <= 0:
                res = (False,)
                break
        if res[0] and (res[1] - org).length < OCCLUDED_SHARE * to.length:
            occluded = 1.0
    return [round(void / n, 4), round(down / n, 4), round(sky / n, 4), round(org.z, 3), occluded], "".join(mask)


def _ground_radius(plan: dict) -> float:
    sizes = [side_len(it.get("size", 600)) / 2 for it in plan.get("set", []) if it.get("type") == "ground"]
    return max(sizes, default=0.0)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) < 2:
        die("usage: blender -b -P build.py -- PLAN.json OUT_DIR [--stills 1,2] [--blend file.blend]")
    plan = json.loads(Path(argv[0]).read_text("utf-8"))
    out_dir = Path(argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    stills: list[int] = []
    blend: str | None = None
    check_only = "--check" in argv
    rest = argv[2:]
    for i, a in enumerate(rest):
        if a == "--stills":
            stills = [int(s) for s in rest[i + 1].split(",") if s]
        if a == "--blend":
            blend = rest[i + 1]
    anim = build(plan, out_dir)
    sc = bpy.context.scene
    if blend:
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    if stills:
        checks: dict[str, list[float]] = {}
        gr = _ground_radius(plan)
        for fr in [] if check_only else stills:
            if not 1 <= fr <= sc.frame_end:
                die(f"still frame {fr} outside 1..{sc.frame_end}")
            sc.frame_set(fr)
            anim(sc)
            sc.render.filepath = str(out_dir / f"still_{fr:04d}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[build] still {fr} -> {sc.render.filepath}", flush=True)
        # ray casts only after the last render: an evaluated depsgraph between renders crashed EEVEE in
        # render_read_result in ~1 of 3 runs (Blender 5.3, reproduced 2026-11-25); afterwards it is harmless.
        # Every 15th frame (+ the last): a ray cast against a forest of instances costs seconds per frame.
        checked = stills if check_only or len(stills) <= 3 else sorted({*stills[::15], stills[-1]})
        masks: dict[str, str] = {}
        for fr in checked:
            sc.frame_set(fr)
            anim(sc)
            target = Vector(lerp_list(plan["camera"]["frames"], fr - 1)[3:6])
            checks[str(fr)], masks[str(fr)] = world_check(sc, gr, target)
        # merged: a resumed render keeps the frames checked before the crash
        for name, new in (("world_check.json", checks), ("world_mask.json", masks)):
            wc = out_dir / name
            old = json.loads(wc.read_text("utf-8")) if wc.is_file() else {}
            wc.write_text(json.dumps(old | new), "utf-8")
    else:
        sc.frame_set(1)
        bpy.ops.render.render(animation=True)
    print("[build] done", flush=True)


if __name__ == "__main__":
    main()
