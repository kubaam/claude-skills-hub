"""
bespoke_blender_lib.py — Pure-3D Blender 4.x / 5.3 shader, lighting, bevel, boolean cutaway & camera DOF toolkit.

NOT a premade scene or reusable stage: every video script authored with this library
creates its own bespoke story world, props, architecture, and choreography in bpy,
reusing only clean rendering plumbing (saves boilerplate tokens without capping visual quality).

Compatible with Blender 5.3 Eevee Next (raytracing + Fast GI) and Cycles.
"""
from __future__ import annotations

import math
from typing import Sequence

import bpy
from mathutils import Vector


def srgb_to_linear(hex_col: str) -> tuple[float, float, float, float]:
    s = hex_col.lstrip("#")
    r, g, b = (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)
    conv = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (conv(r), conv(g), conv(b), 1.0)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cinematic_eevee(
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    samples: int = 32,
    motion_blur: float = 0.35,
    use_raytracing: bool = True,
) -> bpy.types.Scene:
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.use_motion_blur = motion_blur > 0
    if hasattr(sc.render, "motion_blur_shutter"):
        sc.render.motion_blur_shutter = motion_blur

    ee = sc.eevee
    for attr, val in (
        ("taa_render_samples", samples),
        ("use_shadows", True),
        ("shadow_ray_count", 2),
        ("shadow_step_count", 6),
        ("use_fast_gi", True),
        ("fast_gi_method", "AMBIENT_OCCLUSION"),
        ("use_raytracing", use_raytracing),
        ("use_bokeh_jittered", True),
        ("bokeh_max_size", 48.0),
    ):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except (TypeError, ValueError):
                pass

    vs = sc.view_settings
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            vs.view_transform = vt
            break
        except (TypeError, ValueError):
            continue
    for lk in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            vs.look = lk
            break
        except (TypeError, ValueError):
            continue

    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    return sc


def _set_bsdf(bsdf: bpy.types.Node, name_options: Sequence[str], value: object) -> None:
    for k in name_options:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = value
            return


def mat_glossy_cutaway(
    name: str,
    hex_color: str,
    roughness: float = 0.16,
    subsurface: float = 0.12,
    coat: float = 0.75,
    metallic: float = 0.05,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Rich @zackdfilms-style glossy / translucent / clearcoat Principled shader."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(hex_color)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), subsurface)
    if emission_hex and emission_strength > 0:
        _set_bsdf(bsdf, ("Emission Color", "Emission"), srgb_to_linear(emission_hex))
        _set_bsdf(bsdf, ("Emission Strength",), emission_strength)
    return m


def mat_lowpoly_bevel(
    name: str,
    hex_color: str,
    roughness: float = 0.62,
    metallic: float = 0.0,
) -> bpy.types.Material:
    """@LowPolyShorts / @kubefilms24 crisp tactile matte-satin material (pair with apply_bevel)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(hex_color)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.45)
    return m


def mat_fern_fresnel(
    name: str,
    base_hex: str = "#0c121e",
    rim_hex: str = "#38bdf8",
    rim_strength: float = 2.4,
) -> bpy.types.Material:
    """@fern-tv atmospheric dark mannequin / silhouette shader with luminous Fresnel rim."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(base_hex)
    bsdf.inputs["Roughness"].default_value = 0.42

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = srgb_to_linear(rim_hex)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = rim_strength
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])

    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(bsdf.outputs["BSDF"], add.inputs[0])
    nt.links.new(em.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def apply_bevel(obj: bpy.types.Object, width: float = 0.025, segments: int = 2) -> bpy.types.Object:
    """Bevel hard mesh edges so highlights catch cleanly (zero razor-sharp primitive CGI)."""
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(30.0)
    return obj


def add_boolean_cutaway(
    target_obj: bpy.types.Object,
    cutter_center: tuple[float, float, float] = (0.9, -0.9, 0.4),
    cutter_size: tuple[float, float, float] = (2.0, 2.0, 2.0),
    cap_mat: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Slice a clean @zackdfilms cross-section out of target_obj using a hidden boolean cutter."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=cutter_center)
    cutter = bpy.context.active_object
    cutter.name = f"{target_obj.name}_cut"
    cutter.scale = cutter_size
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    cutter.hide_viewport = True
    if cap_mat is not None:
        cutter.data.materials.append(cap_mat)

    mod = target_obj.modifiers.new("Cutaway", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    return cutter


def setup_three_point_rig(preset: str = "zack_cutaway", volumetric_density: float = 0.0) -> None:
    """Set up studio/world sky + key/fill/rim area lights (+ optional Principled Volume haze)."""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)

    configs = {
        "zack_cutaway": {
            "world": "#0a1426", "world_str": 0.45,
            "key": ("#fff7ed", 280.0, (4.0, -4.5, 5.2), 2.8),
            "fill": ("#38bdf8", 85.0, (-4.5, -2.5, 2.8), 4.0),
            "rim": ("#f8fafc", 220.0, (-2.5, 4.5, 4.0), 2.2),
        },
        "lowpoly_sun": {
            "world": "#2b4c7e", "world_str": 0.65,
            "key": ("#ffd89b", 340.0, (5.5, -5.0, 6.0), 1.8),
            "fill": ("#7dd3fc", 95.0, (-5.0, -3.0, 3.0), 4.5),
            "rim": ("#fb923c", 200.0, (-3.0, 5.0, 3.5), 2.5),
        },
        "fern_noir": {
            "world": "#020409", "world_str": 0.15,
            "key": ("#e2e8f0", 180.0, (3.2, -3.5, 5.5), 1.4),
            "fill": ("#0ea5e9", 70.0, (-4.5, -2.0, 2.2), 3.8),
            "rim": ("#38bdf8", 320.0, (0.5, 4.8, 3.8), 1.8),
        },
    }
    cfg = configs.get(preset, configs["zack_cutaway"])
    if bg:
        bg.inputs["Color"].default_value = srgb_to_linear(str(cfg["world"]))
        bg.inputs["Strength"].default_value = float(cfg["world_str"])

    for role in ("key", "fill", "rim"):
        hex_c, power, loc, sz = cfg[role]
        ldata = bpy.data.lights.new(f"light_{role}", type="AREA")
        ldata.color = srgb_to_linear(hex_c)[:3]
        ldata.energy = power
        ldata.size = sz
        lobj = bpy.data.objects.new(f"light_{role}", ldata)
        lobj.location = loc
        direction = Vector((0, 0, 1.0)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lobj)

    if volumetric_density > 0.0:
        bpy.ops.mesh.primitive_cube_add(size=24.0, location=(0, 0, 4.0))
        vol_box = bpy.context.active_object
        vol_box.name = "VolumetricAtmosphere"
        vm = bpy.data.materials.new("VolumeScatter")
        vm.use_nodes = True
        vnt = vm.node_tree
        vnt.nodes.clear()
        vout = vnt.nodes.new("ShaderNodeOutputMaterial")
        pv = vnt.nodes.new("ShaderNodeVolumePrincipled")
        pv.inputs["Density"].default_value = volumetric_density
        pv.inputs["Anisotropy"].default_value = 0.45
        vnt.links.new(pv.outputs["Volume"], vout.inputs["Volume"])
        vol_box.data.materials.append(vm)


def create_dof_camera(
    location: tuple[float, float, float],
    target: tuple[float, float, float] = (0.0, 0.0, 1.0),
    lens_mm: float = 45.0,
    fstop: float = 2.4,
) -> bpy.types.Object:
    """Create a camera aimed at target with real optical bokeh depth of field."""
    cdata = bpy.data.cameras.new("Camera")
    cdata.lens = lens_mm
    cdata.dof.use_dof = True
    cdata.dof.aperture_fstop = fstop
    cdata.dof.focus_distance = (Vector(target) - Vector(location)).length

    cam = bpy.data.objects.new("Camera", cdata)
    cam.location = location
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam
