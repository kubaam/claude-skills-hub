# Apply one shot of story.json to the base scene and render it (port of the repo's per-frame posing in world.ts/cast.ts).
#   blender -b blender/pisa_base.blend -P blender/shot.py -- <prj> <shot id> [render|stills:f1,f2,..] [percent]
# Writes out/frames/s<id>/f_####.png (beauty with ink + fog) and out/frames/s<id>/coc/coc_####.png (lens-blur map).
import bpy, json, math, os, sys, hashlib
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(__file__))
import world as Wd

argv = sys.argv[sys.argv.index("--") + 1:]
PRJ, SID = argv[0], int(argv[1])
MODE = argv[2] if len(argv) > 2 else "render"
PCT = int(argv[3]) if len(argv) > 3 else 100
ST = json.load(open(os.path.join(PRJ, "story.json")))
SH = next(s for s in ST["shots"] if s["id"] == SID)
D = ST["per_shot"][str(SID)]
nxt = next((s for s in ST["shots"] if s["id"] == SID + 1), None)
A = SH["a"]; B = SH["b"] + (nxt.get("xfade", 0) if nxt else 0)
s = bpy.context.scene; s.frame_start, s.frame_end = A, B
s.render.resolution_percentage = PCT
SU = 0.00216  # metres per design unit (cast.ts)
OUT = os.path.join(PRJ, "out", "frames", f"s{SID:02d}")
FR = range(A, B + 1)


def smoother(x):
    x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)


def track(keys, f, ease=True):
    """keys [(frame, value or dict)] -> value at f (smootherstep between keys)"""
    keys = sorted(keys, key=lambda k: k[0])
    if f <= keys[0][0]: return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f < f1:
            u = (f - f0) / max(1, f1 - f0); u = smoother(u) if ease else u
            if isinstance(v0, dict): return {k: v0[k] + (v1[k] - v0[k]) * u for k in v0}
            if isinstance(v0, (list, tuple)): return [v0[i] + (v1[i] - v0[i]) * u for i in range(len(v0))]
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def step(keys, f):
    v = keys[0][1]
    for k in sorted(keys, key=lambda k: k[0]):
        if k[0] <= f: v = k[1]
    return v


def key(ob, path, f, idx=-1):
    ob.keyframe_insert(path, frame=f, index=idx)


def finish_curves(idb, interp="LINEAR"):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    try:
        curves = ad.action.fcurves
    except AttributeError:  # Blender 5 layered actions
        curves = [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
    for fc in curves:
        cst = fc.data_path.endswith("hide_render") or fc.data_path.endswith("hide_viewport")
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT" if cst else interp


# ---------------- light preset (scene props read by the toon shaders) ----------------
vl = s.view_layers[0]
for k in ["look_lit", "look_shade", "look_lift", "sky_top", "sky_hor"]:
    if k in vl: del vl[k]


def look_vals(name):
    P = Wd.LOOK[name]
    return {"look_lit": list(P["lit"]), "look_shade": list(P["shade"]), "look_lift": list(P["lift"]),
            "sky_top": list(Wd.hexc(P["sky_top"])[:3]), "sky_hor": list(Wd.hexc(P["sky_hor"])[:3])}


sun = bpy.data.objects["SUN"]


def apply_look(name, f=None, sun_rot=None):
    for k, v in look_vals(name).items():
        s[k] = v
        if f is not None: s.keyframe_insert(f'["{k}"]', frame=f)
    P = Wd.LOOK[name]
    sun.rotation_euler = sun_rot or (math.radians(90 - P["el"]), 0, math.radians(P["az"]))
    sun.data.color = P["sun"]
    sun.data.energy = {"day": 3.2, "golden": 2.6, "night": 1.4}[name]
    if f is not None:
        key(sun, "rotation_euler", f); sun.data.keyframe_insert("color", frame=f); sun.data.keyframe_insert("energy", frame=f)


def rel_sun(name):
    c0 = D["cam"][0]; fx_, fy_ = c0["look"][0] - c0["pos"][0], c0["look"][1] - c0["pos"][1]
    psi = math.degrees(math.atan2(fy_, fx_))
    yaw_t = {"day": psi - 48, "golden": psi + 158, "night": psi - 62}[name]   # direction the light travels
    P = Wd.LOOK[name]
    return (math.radians(90 - P["el"]), 0, math.radians(yaw_t - 90))


apply_look(SH["light"], sun_rot=rel_sun(SH["light"]))
if "timelapse" in D:  # sky cycles day -> golden -> night -> day, three times, sun swinging round
    l0, l1 = D["timelapse"]; cyc = ["day", "golden", "night"]; n = 9
    apply_look(SH["light"], l0)
    for i in range(1, n + 1):
        f = int(l0 + (l1 - l0) * i / n); nm = cyc[i % 3] if i < n else "day"
        P = Wd.LOOK[nm]
        apply_look(nm, f, (math.radians(90 - P["el"]), 0, math.radians(P["az"] + 120 * i)))
    for ob in bpy.data.objects:
        if ob.get("cloud"):
            p0 = ob.location.copy(); key(ob, "location", l0)
            ang = math.radians(70); ob.location = (p0.x * math.cos(ang) - p0.y * math.sin(ang), p0.x * math.sin(ang) + p0.y * math.cos(ang), p0.z)
            key(ob, "location", l1)
    finish_curves(s); finish_curves(sun); finish_curves(sun.data)

# fog colour = horizon colour of the light preset; fog amount per light
tree = s.compositing_node_group
hor = Wd.hexc(Wd.LOOK[SH["light"]]["sky_hor"])
tree.nodes["FOGCOL"].outputs[0].default_value = hor
tree.nodes["FOGAMT"].outputs[0].default_value = {"day": 0.5, "golden": 0.42, "night": 0.3}[SH["light"]]
fo = tree.nodes["COC"]; fo.directory = os.path.join(OUT, "coc") + os.sep; fo.file_name = "coc_"

# ---------------- camera (baked per frame, quaternion, roll, kicks via lens shift) ----------------
cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")); s.collection.objects.link(cam); s.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.1; cam.data.clip_end = 2000
cam.rotation_mode = "QUATERNION"
CAMK = {c["f"]: c for c in D["cam"]}
kicks = [(k[0], k[1]) for k in ST["kicks"] if A - 8 <= k[0] <= B]
prevq = None
for f in FR:
    c = CAMK.get(f) or CAMK[max(k for k in CAMK if k <= f)]
    pos, look = Vector(c["pos"]), Vector(c["look"])
    q = (look - pos).to_track_quat("-Z", "Y")
    q = q @ Quaternion((0, 0, 1), math.radians(c["roll"]))
    if prevq is not None and prevq.dot(q) < 0: q.negate()
    prevq = q
    cam.location = pos; cam.rotation_quaternion = q
    # vertical sensor 36 mm: the story's lens values are horizontal-equivalent for a 9:16 frame -> keep as given
    cam.data.lens = c["lens"] * 1.0
    sx = sy = 0.0
    for kf, st in kicks:
        i = f - kf
        if 0 <= i < 7:
            amp = st * (1 - i / 7) * (1 if i % 2 == 0 else -1)
            sx += amp * 0.6 / 1920; sy += amp * 0.8 / 1920
    cam.data.shift_x, cam.data.shift_y = sx, sy
    key(cam, "location", f); key(cam, "rotation_quaternion", f); cam.data.keyframe_insert("lens", frame=f)
    cam.data.keyframe_insert("shift_x", frame=f); cam.data.keyframe_insert("shift_y", frame=f)
finish_curves(cam); finish_curves(cam.data)


def cam_at(f):
    c = CAMK.get(f) or CAMK[max(k for k in CAMK if k <= f)]
    return Vector(c["pos"]), Vector(c["look"])


# ---------------- tower ----------------
TOWER = bpy.data.objects["TOWER"]
STS = [bpy.data.objects[f"ST_{k}"] for k in range(8)]
GEO = [bpy.data.objects[f"ST_{k}_geo"] for k in range(8)]
COLG = [bpy.data.objects.get(f"ST_{k}_cols") for k in range(8)]
tk = sorted(D["tower"], key=lambda k: k[0])


def backout(x):
    x = min(1, max(0, x)); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def storey_scale(k, f):
    """storey k height factor: steps at each key, popping up over 8 f with a small overshoot (staggered 3 f per storey)"""
    prev = tk[0][1]["storeys"]
    if f < tk[0][0] or len(tk) == 1: return 1.0 if prev > k else 0.0
    sc = 1.0 if prev > k else 0.0
    for kf, st in tk[1:]:
        n = st["storeys"]
        if kf <= f and n > prev and prev <= k < n:
            sc = backout((f - kf - 3 * (k - int(prev))) / 8)
        elif kf <= f and n <= k: sc = 0.0
        prev = n
    return sc


for f in FR:
    stt = track([(k[0], {kk: v for kk, v in k[1].items() if kk != "storeys"}) for k in tk], f)
    TOWER.rotation_euler = (0, math.radians(stt["lean"]), 0); TOWER.location = (0, 0, -stt["sink"])
    key(TOWER, "rotation_euler", f, 1); key(TOWER, "location", f, 2)
    for k in range(8):
        sc = storey_scale(k, f)
        STS[k].scale = (1, 1, max(0.001, sc)); key(STS[k], "scale", f, 2)
        STS[k].rotation_euler = (0, -math.radians(stt["bend"]) if k >= 3 else 0, 0); key(STS[k], "rotation_euler", f, 1)
        GEO[k].hide_render = sc < 0.01; key(GEO[k], "hide_render", f)
        if COLG[k]: COLG[k].hide_render = sc < 0.01; key(COLG[k], "hide_render", f)
for ob in [TOWER] + STS + GEO + [c for c in COLG if c]: finish_curves(ob)

# ---------------- props ----------------
pobs = {}
for ob in bpy.data.objects:
    if ob.get("prop"): pobs.setdefault(ob["prop"], []).append(ob)
P = D.get("props", {})
for name, keys in P.items():
    if name == "mattress_dent":
        mt = bpy.data.objects["mattress"]; kb = mt.data.shape_keys.key_blocks["dent"]
        for f in FR: kb.value = track(keys, f); kb.keyframe_insert("value", frame=f)
        finish_curves(mt.data.shape_keys); continue
    if name == "cavity":
        cv = bpy.data.objects["cavity"]; cv.hide_render = False
        for f in FR:
            v = max(0.02, track(keys, f)); cv.scale = (1.9 * v, .45 * v, 1.0 * v + .02); key(cv, "scale", f)
        finish_curves(cv); continue
    for ob in pobs.get(name, []):
        for f in FR:
            ob.hide_render = step(keys, f) <= 0; key(ob, "hide_render", f)
        finish_curves(ob)
if "buckets" in P:  # three buckets ride up out of the hole, swing aside, staggered
    f0 = P["buckets"][0][0]
    for ob in pobs["buckets"]:
        if "bucket" not in ob: continue
        k = ob["bucket"]
        for f in FR:
            u = ((f - f0 - 12 * k) % 36) / 36 if f >= f0 + 12 * k else -1
            if u < 0: ob.location = (-11.0, -1.0, -1.2)
            else: ob.location = (-11.0 - 2.2 * smoother(max(0, u - .5) * 2), -1.0, -1.2 + 3.6 * smoother(min(1, u * 1.6)))
            key(ob, "location", f)
        finish_curves(ob)
if "goo" in P:
    g = bpy.data.objects["goo"]; f0 = P["goo"][1][0]
    for f in FR:
        v = smoother((f - f0) / 30); g.scale = (0.75 + 0.25 * v, 0.75 + 0.25 * v, 1); key(g, "scale", f)
    finish_curves(g)
if "trench_water" in P:
    w = bpy.data.objects["trench_water"]; f0 = P["trench_water"][1][0]
    for f in FR:
        w.location.z = -0.25 + 0.27 * smoother((f - f0) / 10); key(w, "location", f, 2)
    finish_curves(w)

# ---------------- cut-away ----------------
front = list(bpy.data.collections["GROUND_FRONT"].all_objects)
cut = list(bpy.data.collections["CUTAWAY"].all_objects)
for ob in front:
    if D["cut_away"]: ob.hide_render = True
for ob in cut:
    if not D["cut_away"] and ob.name != "cavity": ob.hide_render = True
    if not D["cut_away"] and ob.name == "cavity": ob.hide_render = True

# ---------------- sight-line culling (build.ts): hide houses/trees that block any camera ray of this shot ----------------
def seg_dist(p, a, b):
    ab = b - a; t = max(0, min(1, (p - a).dot(ab) / max(1e-9, ab.length_squared))); return (a + ab * t - p).length


roots = [o for o in bpy.data.objects if o.name.startswith("house") and o.type == "EMPTY"]
trees = [o for o in bpy.data.objects if o.name.startswith("tree") and o.name.endswith("_f")]
hidden = 0
for r in roots + trees:
    pr = r.matrix_world.translation + Vector((0, 0, 4))
    block = False
    for f in range(A, B + 1, 4):
        cp, lk = cam_at(f)
        tgt = cp + (lk - cp).normalized() * 40
        if seg_dist(pr, cp, tgt) < 8.0 or (pr - cp).length < 9: block = True; break
    if block:
        hidden += 1
        obs = [r] + list(r.children_recursive) if r.type == "EMPTY" else [r] + [o for o in bpy.data.objects if o.name == r.name.replace("_f", "_t")]
        for o in obs: o.hide_render = True
print("culled", hidden)

# ---------------- cast (camera-facing cards with sprite sequences) ----------------
NOINK = bpy.data.collections["NOINK"]
SPR = os.path.join(PRJ, "out", "sprites", f"s{SID:02d}")


def seq_material(name, folder, n):
    first = os.path.join(folder, "0001.png")
    img = bpy.data.images.load(first); img.source = "SEQUENCE"; img.name = name
    m = Wd.toon(name, tex=img, card=True, alpha=True)
    try:
        m.use_transparent_shadow = True
    except Exception:
        pass
    it = m.node_tree.nodes[m["img_node"]]
    it.image_user.frame_start = A; it.image_user.frame_duration = n; it.image_user.frame_offset = 0
    it.image_user.use_auto_refresh = True; it.image_user.use_cyclic = False
    it.interpolation = "Linear"
    return m


def card(name, w, h, z0, mat):
    ob = Wd.plane(name, w, h, (0, 0, 0), mat, NOINK, vertical=True)
    for v in ob.data.vertices: v.co.z += z0
    return ob


def face_cam(ob, f, flip=False):
    cp, lk = cam_at(f)
    d = cp - lk
    ob.rotation_euler = (0, 0, math.atan2(d.x, -d.y)); ob.scale.x = -1 if flip else 1
    key(ob, "rotation_euler", f, 2); key(ob, "scale", f, 0)


contact_mat = bpy.data.materials.new("contact"); contact_mat.use_nodes = True
_N = contact_mat.node_tree.nodes; [ _N.remove(n) for n in list(_N) ]
_t = _N.new("ShaderNodeBsdfTransparent"); _t.inputs[0].default_value = (0.35, 0.33, 0.45, 1)
_o = _N.new("ShaderNodeOutputMaterial"); contact_mat.node_tree.links.new(_t.outputs[0], _o.inputs[0])
contact_mat.surface_render_method = "BLENDED"

meta = json.load(open(os.path.join(SPR, "meta.json"))) if os.path.exists(os.path.join(SPR, "meta.json")) else {}
for act in D["actors"]:
    aid = act["id"]; folder = os.path.join(SPR, aid)
    if not os.path.isdir(folder): print("no sprites for", aid); continue
    n = len([x for x in os.listdir(folder) if x.endswith(".png")])
    kpx = meta.get("k", 1.2)
    m = seq_material(f"spr_{aid}", folder, n)
    ob = card(f"A_{aid}", 600 * SU, 1000 * SU, -25 * SU, m)
    par = act.get("parent")
    if par: ob.parent = bpy.data.objects[par]
    sh = None
    if not par:
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=0.42)
        sh = Wd.mesh_obj(f"C_{aid}", bm, contact_mat, NOINK); sh.scale = (1.0, 0.55, 1)
    for f in FR:
        p = track(act["pos"], f, ease=False)
        ob.location = p; key(ob, "location", f)
        face_cam(ob, f, act.get("flip", False))
        if sh is not None:
            sh.location = (p[0], p[1], 0.04 + max(0, p[2] - 0.0) * 0); key(sh, "location", f)
    finish_curves(ob)
    if sh is not None: finish_curves(sh)

for i, fx in enumerate(D.get("fx", [])):
    kname, f0, nfr, pos, size = fx
    folder = os.path.join(SPR, f"fx{i}")
    if not os.path.isdir(folder): continue
    n = len([x for x in os.listdir(folder) if x.endswith(".png")])
    m = seq_material(f"fx_{SID}_{i}", folder, n)
    ob = card(f"FX_{i}", size, size, -size / 2, m); ob.location = pos
    for f in FR:
        ob.hide_render = not (f0 <= f < f0 + nfr); key(ob, "hide_render", f); face_cam(ob, f)
    finish_curves(ob)

# clouds face the camera
for ob in bpy.data.objects:
    if ob.get("cloud"):
        k = ob.constraints.new("TRACK_TO"); k.target = cam; k.track_axis = "TRACK_NEGATIVE_Y"; k.up_axis = "UP_Z"

# ---------------- depth of field keys (CoC map for AE) ----------------
def target_pos(t, f):
    if t == "tower": return Vector((0, 0, 9))
    act = next(a for a in D["actors"] if a["id"] == t)
    p = Vector(track(act["pos"], f, ease=False))
    if act.get("parent"): p = bpy.data.objects[act["parent"]].matrix_world @ p
    return p + Vector((0, 0, 1.75))


dk = sorted(D["dof"], key=lambda k: k[0])
FOC, CIN = tree.nodes["FOCUS"].outputs[0], tree.nodes["CINF"].outputs[0]
for f in FR:
    cur = dk[0]; prev = dk[0]
    for k in dk:
        if k[0] <= f: prev, cur = cur, k
    u = smoother((f - cur[0]) / 15) if cur is not dk[0] else 1
    cp, lk = cam_at(f); fw = (lk - cp).normalized()
    fa = max(1.0, (target_pos(prev[1], f) - cp).dot(fw)); fb = max(1.0, (target_pos(cur[1], f) - cp).dot(fw))
    FOC.default_value = fa + (fb - fa) * u
    CIN.default_value = (prev[2] + (cur[2] - prev[2]) * u) * PCT / 100
    FOC.keyframe_insert("default_value", frame=f); CIN.keyframe_insert("default_value", frame=f)
finish_curves(tree)

# ---------------- render ----------------
os.makedirs(OUT, exist_ok=True)
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"; s.render.image_settings.color_depth = "8"
s.render.filepath = os.path.join(OUT, "f_")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PRJ, "blender", f"shot_{SID:02d}.blend"))
if MODE == "render":
    bpy.ops.render.render(animation=True)
elif MODE.startswith("stills:"):
    for f in [int(x) for x in MODE.split(":")[1].split(",")]:
        s.frame_set(f); s.render.filepath = os.path.join(OUT, f"still_{f:04d}.png"); bpy.ops.render.render(write_still=True)
print("SHOT DONE", SID, A, B)
