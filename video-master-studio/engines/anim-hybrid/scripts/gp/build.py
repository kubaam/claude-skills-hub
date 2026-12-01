"""Blender side of the gp-hybrid engine: builds the scene from a validated spec and renders PNG frames.

Run: blender -b --factory-startup --python build.py -- <spec.json> <frames_dir> [--stills 1,30,60]
Grease Pencil v3 strokes draw the 2D figures (on twos, with line boil) inside a toon-shaded 3D world whose
solids get an ink outline from the Line Art modifier, so 2D and 3D share one camera, one light and one render.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy  # type: ignore[import-not-found]

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gp import spec as S  # noqa: E402


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hex_color: str, linear: bool = True) -> tuple[float, float, float]:
    vals = tuple(int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(srgb_to_linear(v) for v in vals) if linear else vals  # type: ignore[return-value]


def reset_scene(film: S.Film) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = film.size
    sc.render.resolution_percentage = 100
    sc.render.fps = film.fps
    sc.frame_start, sc.frame_end = 1, film.frames
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "Standard"  # hex colours land on screen unchanged
    sc.eevee.taa_render_samples = 16
    world = bpy.data.worlds.new("World")
    world.color = rgb(film.background)
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*rgb(film.background), 1)
    bg.inputs[1].default_value = 1.0
    sc.world = world
    return sc


def toon_material(name: str, hex_color: str) -> bpy.types.Material:
    """Two-tone cel material: light ramp from Shader-to-RGB, emitted flat so the background stays exact."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    emit = nt.nodes.new("ShaderNodeEmission")
    base = rgb(hex_color)
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*(c * 0.62 for c in base), 1)
    ramp.color_ramp.elements[1].position = 0.18
    ramp.color_ramp.elements[1].color = (*base, 1)
    nt.links.new(diff.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], emit.inputs[0])
    nt.links.new(emit.outputs[0], out.inputs[0])
    return m


def flat_material(name: str, hex_color: str) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs[0].default_value = (*rgb(hex_color), 1)
    nt.links.new(emit.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def gp_material(name: str, stroke: str | None, fill: str | None) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    bpy.data.materials.create_gpencil_data(m)
    g = m.grease_pencil
    linear = g.bl_rna.properties["color"].subtype != "COLOR_GAMMA"
    g.show_stroke = stroke is not None
    if stroke:
        g.color = (*rgb(stroke, linear), 1)
    g.show_fill = fill is not None
    if fill:
        g.fill_color = (*rgb(fill, linear), 1)
    return m


def add_camera(film: S.Film, sc: bpy.types.Scene) -> None:
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    target = bpy.data.objects.new("CamTarget", None)
    sc.collection.objects.link(cam)
    sc.collection.objects.link(target)
    tr = cam.constraints.new("TRACK_TO")
    tr.target, tr.track_axis, tr.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    if film.mode == "flat":
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = film.ortho_scale
    cam_data.sensor_fit = "VERTICAL" if film.size[1] >= film.size[0] else "HORIZONTAL"
    for k in film.camera:
        f = 1 + round(k.t * film.fps)
        cam.location, target.location, cam_data.lens = k.loc, k.look, k.lens
        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
    sc.camera = cam


def add_light(sc: bpy.types.Scene) -> None:
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-35))
    sc.collection.objects.link(sun)


SHAPE_OPS = {
    "cube": lambda: bpy.ops.mesh.primitive_cube_add(size=1),
    "sphere": lambda: bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=32, ring_count=16),
    "cylinder": lambda: bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1, vertices=32),
    "cone": lambda: bpy.ops.mesh.primitive_cone_add(radius1=0.5, depth=1, vertices=32),
    "plane": lambda: bpy.ops.mesh.primitive_plane_add(size=1),
    "torus": lambda: bpy.ops.mesh.primitive_torus_add(major_radius=0.4, minor_radius=0.12),
}


def add_solids(film: S.Film, sc: bpy.types.Scene) -> bpy.types.Collection:
    col = bpy.data.collections.new("Solids")
    sc.collection.children.link(col)
    if film.mode == "3d" and film.ground:
        bpy.ops.mesh.primitive_plane_add(size=200)
        ground = bpy.context.active_object
        ground.data.materials.append(toon_material("ground", film.ground))
        sc.collection.objects.unlink(ground)
        col.objects.link(ground)
        ground["no_lineart"] = True
    for s in film.solids:
        SHAPE_OPS[s.shape]()
        ob = bpy.context.active_object
        ob.name = s.id
        bpy.ops.object.shade_smooth() if s.shape in ("sphere", "torus") else None
        ob.data.materials.append(toon_material(f"m_{s.id}", s.color))
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        col.objects.link(ob)
        ob.location, ob.scale = s.loc, s.scale
        f_in = 1 + round(s.t_in * film.fps)
        if s.t_in > 0:  # pop in with a small overshoot
            for df, k in ((0, 0.0), (5, 1.12), (8, 1.0)):
                ob.scale = tuple(v * k for v in s.scale)
                ob.keyframe_insert("scale", frame=f_in + df)
            if f_in > 1:
                ob.scale = (0, 0, 0)
                ob.keyframe_insert("scale", frame=1)
        held = [(f, fig) for f in range(1, film.frames + 1) if (fig := S.held_solid(film, s.id, (f - 1) / film.fps))]
        if held:  # a held prop rides the hand on every frame it is held, and stays where it was dropped
            if held[0][0] > 1:  # rest at its spec position until picked up
                ob.location = s.loc
                ob.keyframe_insert("location", frame=1)
            for f, fig in held:
                hx, hy, hz = S.hand_world(fig, (f - 1) / film.fps)
                ob.location = (hx, hy - 0.05, hz)
                ob.keyframe_insert("location", frame=f)
            for fc in getattr(ob.animation_data.action, "fcurves", []):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    return col


def add_lineart(film: S.Film, sc: bpy.types.Scene, col: bpy.types.Collection) -> None:
    if not (film.lineart and film.solids):
        return
    gp = bpy.data.grease_pencils.new("LineArt")
    ob = bpy.data.objects.new("LineArt", gp)
    sc.collection.objects.link(ob)
    gp.layers.new("lines").use_lights = False
    ink = gp_material("lineart_ink", film.ink, None)
    gp.materials.append(ink)
    mod = ob.modifiers.new("lineart", "LINEART")
    mod.source_type = "COLLECTION"
    mod.source_collection = col
    mod.target_layer = "lines"
    mod.target_material = ink
    mod.radius = film.line_width * 0.7  # world units, a touch thinner than figure lines
    for o in col.objects:
        if o.get("no_lineart"):
            o.lineart.usage = "EXCLUDE"


def add_figures(film: S.Film, sc: bpy.types.Scene) -> None:
    pal = film.palette
    step = 2 if film.on_twos else 1
    for fig in film.figures:
        gp = bpy.data.grease_pencils.new(f"fig_{fig.id}")
        ob = bpy.data.objects.new(f"fig_{fig.id}", gp)
        sc.collection.objects.link(ob)
        mats = {
            "ink": gp_material(f"{fig.id}_ink", fig.color, None),
            "skin": gp_material(f"{fig.id}_skin", fig.color, pal["skin"]),
            "hair": gp_material(f"{fig.id}_hair", pal["hair"], pal["hair"]),
            "glasses": gp_material(f"{fig.id}_glasses", pal["glasses"], None),
            "brows": gp_material(f"{fig.id}_brows", pal["brows"], None),
            "outfit": gp_material(f"{fig.id}_outfit", pal["outfit"], None),
        }
        index = {}
        for i, (k, m) in enumerate(mats.items()):
            gp.materials.append(m)
            index[k] = i
        layer = gp.layers.new("ink")
        layer.use_lights = False  # flat 2D ink: the sun must not brighten the figure colours
        width = film.line_width * fig.height * 0.5
        for f in range(1, film.frames + 1, step):
            t = (f - 1) / film.fps
            x0, y0 = S.figure_pos(fig, t)
            strokes = S.figure_strokes(fig, t, f, film.boil)
            # fills first so lines sit on top of them
            strokes.sort(key=lambda st: st[2] not in ("skin", "hair"))
            drawing = layer.frames.new(f).drawing
            drawing.add_strokes([len(pts) for pts, *_ in strokes])
            for st, (pts, cyclic, mat, wm) in zip(drawing.strokes, strokes):
                st.cyclic = cyclic
                st.material_index = index[mat]
                for p, (x, z) in zip(st.points, pts):
                    p.position = (x0 + x, y0, z)
                    p.radius = width * wm
                    p.opacity = 1.0


def add_texts(film: S.Film, sc: bpy.types.Scene) -> None:
    for i, t in enumerate(film.texts):
        cu = bpy.data.curves.new(f"text{i}", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y = t.text, t.size, "CENTER", "CENTER"
        cu.extrude = 0.02 if film.mode == "3d" else 0.0
        ob = bpy.data.objects.new(f"text{i}", cu)
        ob.rotation_euler = (math.radians(90), 0, 0)  # stand up in the x-z plane, facing the camera
        ob.location = t.loc
        ob.data.materials.append(flat_material(f"text{i}", t.color))
        sc.collection.objects.link(ob)
        last = None
        for f in range(1, film.frames + 1):
            k = S.text_scale((f - 1) / film.fps, t.t0, t.t1)
            if k != last:
                ob.scale = (k, k, k)
                ob.keyframe_insert("scale", frame=f)
                last = k


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:]
    spec_path, frames_dir = Path(argv[0]), Path(argv[1])
    stills = [int(x) for x in argv[argv.index("--stills") + 1].split(",")] if "--stills" in argv else []
    film = S.parse_film(json.loads(spec_path.read_text(encoding="utf-8")))
    sc = reset_scene(film)
    add_camera(film, sc)
    add_light(sc)
    col = add_solids(film, sc)
    add_lineart(film, sc, col)
    add_figures(film, sc)
    add_texts(film, sc)
    frames_dir.mkdir(parents=True, exist_ok=True)
    if stills:
        for f in stills:
            sc.frame_set(min(max(1, f), film.frames))
            sc.render.filepath = str(frames_dir / f"still_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = str(frames_dir / "")
        bpy.ops.render.render(animation=True)
    print(f"GP_HYBRID_DONE frames={film.frames} out={frames_dir}")


main()
