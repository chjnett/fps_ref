"""Ordinary passengers for the crowd: one light mesh, one small texture and a set of clips per person. All faces are fictional.
./run.sh build_passenger --factory-startup <m1..m4|w1..w4> [preview.png]   ->  build/crowd/<id>.glb
Runs the head and the clip/export tail of build_villain.py unchanged. The game (demo/src/crowd.js) draws them instanced and recolours clothes and hair:
vertex colour R = top, G = trousers, B = hair; those texels are stored grey with a mean of .5."""
import os, sys
_user = sys.argv[sys.argv.index("--") + 1:]; WHO = _user[0]
sys.argv = ["blender", "--", WHO, *_user[1:]]
_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_villain.py"); _src = open(_f, encoding="utf8").read()
def _cut(a, b): i = _src.index(a) if a else 0; return _src[i:_src.index(b, i) if b else None]
Y, MI, OL = ("young_asian_%s/young_asian_%s.mhmat", "middleage_asian_%s/middleage_asian_%s.mhmat", "old_asian_%s/old_asian_%s.mhmat"); sk = lambda s, g: s % (g, g)
PEOPLE = dict(                                               # adults only: MakeHuman age .5 = 25 years, below that the body turns into a child's
    m1=dict(macro=dict(age=0.60, muscle=.5, weight=.55, height=0.56, proportions=.5), skin=sk(MI, "male"), hair="short02", cloth="male_elegantsuit01", shoes="shoes01", face=[("head-fat-incr", .3)]),
    m2=dict(macro=dict(age=0.52, muscle=.5, weight=.45, height=0.62, proportions=.55), skin=sk(Y, "male"), hair="short03", cloth="male_casualsuit01", shoes="shoes05", face=[("chin-width-decr", .4)], phone=1),
    m3=dict(macro=dict(age=0.90, muscle=.40, weight=.50, height=0.50, proportions=.4), skin=sk(OL, "male"), hair="short01", cloth="male_casualsuit03", shoes="shoes04", face=[("head-fat-decr", .4)]),
    m4=dict(macro=dict(age=0.50, muscle=.45, weight=.40, height=0.58, proportions=.55), skin=sk(Y, "male"), hair="short04", cloth="male_casualsuit05", shoes="shoes06", face=[("head-fat-incr", .25)], phone=1),
    w1=dict(gender=0., macro=dict(age=0.50, muscle=.45, weight=.40, height=0.58, proportions=.6), skin=sk(Y, "female"), hair="long01", cloth="male_casualsuit05", shoes="shoes05", face=[("chin-width-decr", .4)], phone=1),
    w2=dict(gender=0., macro=dict(age=0.54, muscle=.45, weight=.42, height=0.62, proportions=.6), skin=sk(Y, "female"), hair="ponytail01", cloth="male_elegantsuit01", shoes="shoes03", face=[("head-fat-decr", .2)]),
    w3=dict(gender=0., macro=dict(age=0.76, muscle=.45, weight=.72, height=0.50, proportions=.4), skin=sk(MI, "female"), hair="afro01", cloth="male_casualsuit03", shoes="shoes04", face=[("head-fat-incr", .5)]),
    w4=dict(gender=0., macro=dict(age=0.50, muscle=.42, weight=.46, height=0.54, proportions=.55), skin=sk(Y, "female"), hair="bob01", cloth="male_casualsuit01", shoes="shoes06", face=[("head-fat-incr", .2)], phone=1))
exec(compile(_cut(None, "\nCLIPS = {").replace(")[KIND]", ")\nCFG.update(PEOPLE)\nCFG = CFG[KIND]", 1), _f, "exec"))
import numpy as np

# ---------- a phone in the right hand
S_ = SIDE["r"]
if CFG.get("phone"):
    c = HEAD("hand_r").lerp(HEAD("middle_01_r"), 1.0) + S_["palm"] * .024 * K; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); R4 = Matrix((S_["t"], S_["d"], S_["palm"])).transposed().to_4x4(); R4.translation = c
    bm.transform(R4 @ Matrix.Diagonal((.074, .152, .009, 1))); uvp = bm.loops.layers.uv.new("UVMap"); me = bpy.data.meshes.new("Phone"); bm.to_mesh(me); bm.free(); ph = bpy.data.objects.new("Phone", me); sc.collection.objects.link(ph)
    for nm_, col in (("Phone", (.02, .02, .025)), ("Screen", (.62, .74, .86))):
        m_ = bpy.data.materials.new(nm_); m_.use_nodes = True; next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*col, 1); me.materials.append(m_)
    for f in me.polygons: f.material_index = 1 if f.normal.dot(S_["palm"]) > .9 else 0
    ph.vertex_groups.new(name="hand_r").add(range(8), 1, "REPLACE"); ph.parent = rig; ph.modifiers.new("arm", "ARMATURE").object = rig; OB["Phone"] = ph

# ---------- thin out, mark regions, join
su = OB["Suit"].data; belt = HEAD("pelvis").z + .085 * K
WANT = dict(Body=1500, Suit=1250, Hair=620, Shoes=260, Brows=60, Eyes=120, Phone=99)
for name, ob in OB.items():
    me = ob.data; me.calc_loop_triangles(); n = len(me.loop_triangles); bpy.context.view_layer.objects.active = ob; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
    if n > WANT[name] * 1.1:
        d = ob.modifiers.new("dec", "DECIMATE"); d.ratio = WANT[name] / n; d.use_collapse_triangulate = True; bpy.ops.object.modifier_move_to_index(modifier="dec", index=0); bpy.ops.object.modifier_apply(modifier="dec")
    me = ob.data; at = me.color_attributes.new("Region", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = at
    for f in me.polygons:
        r = (0, 0, 0)
        if name == "Suit": r = (0, 1, 0) if f.center.z < belt and abs(f.center.x) < .24 * K else (1, 0, 0)
        if name in ("Hair", "Brows"): r = (0, 0, 1)
        for l in f.loop_indices: at.data[l].color = (*r, 1)
    for u in me.uv_layers: u.name = "Old"
bpy.ops.object.select_all(action="DESELECT")
for ob in OB.values(): ob.select_set(True)
body = OB["Body"]; bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); me = body.data; body.name = "Person"

# ---------- one atlas: every island gets room for its size, the head more
uv = me.uv_layers.new(name="UVMap"); me.uv_layers.active = uv; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
me = body.data; uv = me.uv_layers["UVMap"]; hz = HEAD("neck_01").z + .03 * K; names = [m.name for m in me.materials]
for f in me.polygons:
    nm = names[f.material_index]; k = 1.0
    if nm.endswith("_Body") and f.center.z > hz: k = 2.0
    elif nm.endswith("_Eyes") or nm.endswith("_Brows"): k = 1.6
    elif nm.endswith("_Hair"): k = .75
    if k != 1:
        for l in f.loop_indices: uv.uv[l].vector = uv.uv[l].vector * k
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, shape_method="CONCAVE", margin_method="FRACTION", margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
PXA = 768; sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.device = "CPU"; b = sc.render.bake; b.margin = 6; b.margin_type = "EXTEND"; maps = {}
for m in me.materials:
    nt = m.node_tree; pr = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and not n.inputs[0].is_linked: q = nt.nodes.new("ShaderNodeUVMap"); q.uv_map = "Old"; nt.links.new(q.outputs[0], n.inputs[0]); break
me.uv_layers["UVMap"].active_render = True
def bake(key):
    im = bpy.data.images.new(key, PXA, PXA, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    for m in me.materials:
        nt = m.node_tree; pr = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); em = nt.nodes.new("ShaderNodeEmission"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t
        if key == "reg": a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Region"; nt.links.new(a.outputs[0], em.inputs[0])
        else:
            inp = pr.inputs["Base Color" if key == "col" else "Alpha"]
            if inp.is_linked: nt.links.new(inp.links[0].from_socket, em.inputs[0])
            else: v = inp.default_value; em.inputs[0].default_value = tuple(v) if key == "col" else (v, v, v, 1)
        nt.links.new(em.outputs[0], out.inputs[0])
    bpy.ops.object.bake(type="EMIT", margin=6); a = np.empty(PXA * PXA * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(PXA, PXA, 4)[..., :3]
col, alp, reg = bake("col"), bake("alp")[..., 0], bake("reg")
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.clip(v, 1e-9, None) ** (1 / 2.4) - .055)
g = srgb(np.clip(col, 0, 1)); lum = g @ np.array([.3, .59, .11], np.float32)
for i in range(3):
    m = (reg[..., i] > .5) & (alp > .5)
    if m.any(): g[reg[..., i] > .5] = np.clip(.5 + (lum[reg[..., i] > .5] - lum[m].mean()) * min(2.2, .13 / max(.03, lum[m].std())), .04, 1)[:, None]
im = bpy.data.images.new(WHO, PXA, PXA, alpha=True); px = np.dstack([g, alp]).astype(np.float32); im.colorspace_settings.name = "sRGB"; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
mt = bpy.data.materials.new("person"); mt.use_nodes = True; nt = mt.node_tree; pr = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.links.new(t.outputs[0], pr.inputs["Base Color"]); nt.links.new(t.outputs[1], pr.inputs["Alpha"]); pr.inputs["Roughness"].default_value = .75
me.materials.clear(); me.materials.append(mt); me.polygons.foreach_set("material_index", [0] * len(me.polygons)); me.uv_layers.remove(me.uv_layers["Old"]); me.shade_smooth()
far = body.copy(); far.data = me.copy(); far.name = "Far"; sc.collection.objects.link(far); bpy.ops.object.select_all(action="DESELECT"); far.select_set(True); bpy.context.view_layer.objects.active = far
d = far.modifiers.new("dec", "DECIMATE"); d.ratio = .27; bpy.ops.object.modifier_move_to_index(modifier="dec", index=0); bpy.ops.object.modifier_apply(modifier="dec")
for o in (body, far): o.data.calc_loop_triangles(); print("DONE", WHO, o.name, len(o.data.loop_triangles), "tris", len(o.data.vertices), "verts", flush=True)

# ---------- poses. Seated clips have their origin on the floor under the hips, the person facing -Y
F_ = FEMALE = CFG.get("gender", 1.) < .5; HIP = HEAD("pelvis").z
def sit(P, lean=0, spread=.10, fwd=.43):
    P.off = Vector((0, 0, .43 + .105 * K - HIP)); P.q["pelvis"] = euler(-7); P.q["spine_02"] = euler(7 + lean)
    for s, sg in (("l", 1), ("r", -1)): P.leg(s, Vector((sg * spread * K, -fwd * K, ANK[s].z)), 0, 6 * sg, Vector((sg * .05, -.5, 1)))
def phone_hand(P, out=.02, up=-.17, f=.27):
    """right hand holds the phone in front of the chest, screen towards the face"""
    c = P.fk("spine_03").to_translation(); P.curl("r", 38, 26); P.arm("r", c + Vector((-out - .02, -f, up)) * K, Vector((.25, -.62, .62)), Vector((-.95, -.2, .1)), Vector((-.7, .5, -1)))
def lap(P, s, x=.09, y=-.30):
    sg = 1 if s == "l" else -1; h = P.fk("pelvis").to_translation(); P.curl(s, 24, 8); P.arm(s, h + Vector((sg * x, y, .115)) * K, Vector((-sg * .35, -1, -.15)), Vector((-sg * 1, .2, .25)), Vector((sg * .8, .5, -.4)))
def c_sit(t):                                               # looks at the phone, or at nothing in particular
    P = Pose(); b = wave(t); sit(P, b * .6, .085 if F_ else .125); ph = CFG.get("phone"); P.q["neck_01"] = euler(17 if ph else 4 + b, 0, 0 if ph else wave(t, .3) * 9); P.q["head"] = euler(12 if ph else 0)
    phone_hand(P) if ph else lap(P, "r"); lap(P, "l"); return P
def c_doze(t):                                              # chin on the chest, slowly tipping over and catching it
    P = Pose(); k = ss(0, .8, t) * (1 - ss(.86, .94, t)); sit(P, 3 + 5 * k, .10); P.q["neck_01"] = euler(20 + 9 * k, 0, 0); P.q["head"] = euler(12 + 6 * k, 5 * k, 0); lap(P, "l", .05, -.24); lap(P, "r", .05, -.27); return P
def cover(P, t, j):
    """both hands over the back of the head"""
    h = P.fk("head").to_translation(); R = (P.fk("head") @ REST["head"].inverted()).to_quaternion()
    for s, sg in (("l", 1), ("r", -1)): P.curl(s, 30, 10); P.arm(s, h + R @ Vector((sg * .115, .02, .135 + .004 * j)) * K, R @ Vector((-sg * .75, .55, .35)), R @ Vector((-sg * .2, -1, .5)), Vector((sg * 1, -.7, -.2)))
def c_sitduck(t):
    P = Pose(); j = wave(4 * t); sit(P, 0, .09); P.q["pelvis"] = euler(10); P.q["spine_01"] = euler(17 + .5 * j); P.q["spine_02"] = euler(20); P.q["spine_03"] = euler(10 + .8 * j, 0, .8 * wave(5 * t)); P.q["neck_01"] = euler(16); P.q["head"] = euler(14); cover(P, t, j); return P
def c_duck(t):
    P = Pose(); j = wave(4 * t); P.off = Vector((.003 * wave(5 * t), .10, -.56)) * K; P.q["pelvis"] = euler(20); P.q["spine_01"] = euler(12); P.q["spine_02"] = euler(14 + .5 * j); P.q["spine_03"] = euler(9 + .8 * j); P.q["neck_01"] = euler(12); P.q["head"] = euler(12)
    P.leg("l", ANK["l"] + Vector((.03, -.16, 0)) * K, 0, 8, -Y_ + X * .22); P.leg("r", ANK["r"] + Vector((-.02, .14, .075)) * K, -44, -10, -Y_ - X * .25); cover(P, t, j); return P
Y_ = Vector((0, 1, 0))
def c_strap(t):                                             # one hand on a handle .27 m ahead and 1.55 m up, whatever the body height; phone people use the left one
    P = Pose(); b = wave(t); stance(P, .02, .07, 1.35, sway=b); P.q["pelvis"] = euler(1.5, b * 1.2); ph = CFG.get("phone"); P.q["neck_01"] = euler(15 if ph else 8 + b, 0, 0 if ph else wave(t, .2) * 7); P.q["head"] = euler(10 if ph else 0); s, sg = ("l", 1) if ph else ("r", -1)
    P.curl(s, 78, 36); P.arm(s, Vector((sg * .035, -.265, 1.545)), Vector((-sg * .05, -.12, 1)), Vector((-sg * .9, .3, 0)), Vector((sg * .9, .2, -.8))); phone_hand(P) if ph else loose(P, "l"); return P
def c_wait(t):                                              # on the platform
    P = Pose(); b = wave(t); stance(P, .015, .05, 1.1, sway=b * 1.4); ph = CFG.get("phone"); P.q["spine_02"] = euler(1 + b * .7); P.q["neck_01"] = euler(14 if ph else b, 0, 0 if ph else wave(t, .3) * 16); P.q["head"] = euler(9 if ph else 0)
    phone_hand(P) if ph else loose(P, "r"); loose(P, "l"); return P
def c_go(t): P = Pose(); gait(P, t, .33, .10, 3, .03); loose(P, "l", .5 * wave(t) * -1); loose(P, "r", .5 * wave(t)); return P
def c_flee(t):                                              # hunched, one arm over the head
    P = Pose(); gait(P, t, .56, .22, 15, .06); P.q["neck_01"] = euler(4); sw = wave(t); h = P.fk("upperarm_l").to_translation(); P.curl("l", 50); P.arm("l", h + Vector((.05, -.20 + .18 * sw, -.30 - .06 * sw)) * K, Vector((-.1, -1, .2)), Vector((0, 0, 1)), Vector((.5, 1, -.3)))
    c = P.fk("head").to_translation(); P.curl("r", 30, 10); P.arm("r", c + Vector((-.13, -.05, .17)) * K, Vector((.8, .3, .35)), Vector((.1, -1, .4)), Vector((-1, -.6, .1))); return P
CLIPS = {"Sit": (c_sit, 3.2, 1), "Doze": (c_doze, 4.2, 1), "SitDuck": (c_sitduck, 1.2, 1), "Duck": (c_duck, 1.2, 1), "Strap": (c_strap, 2.8, 1), "Wait": (c_wait, 3.2, 1), "Go": (c_go, 1.0, 1), "Flee": (c_flee, .64, 1)}
os.makedirs(ROOT + "/build/crowd", exist_ok=True)
tail = _cut("FPS = 30;", None).replace("FPS = 30;", "FPS = 15;").replace('os.path.join(ROOT, "demo", KIND + ".glb")', 'os.path.join(ROOT, "build", "crowd", KIND + ".glb")').replace("export_def_bones=False)", 'export_def_bones=False, export_vertex_color="ACTIVE", export_tangents=False)')
if len(args) > 1:
    far.hide_render = True; exec(compile(_cut("FPS = 30;", "\nif len(args) > 1:"), _f, "exec"))
    for i, a in enumerate(((-3, -4, 4), (4, -2, 3), (0, 4, 4))): li = bpy.data.lights.new("l", "AREA"); li.energy, li.size = (320, 160, 220)[i], 3; o = bpy.data.objects.new("l", li); o.location = a; o.rotation_euler = (Vector((0, 0, 1)) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    sc.world = bpy.data.worlds.new("w"); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 300, 400
    for n, (nm, (fn, *_)) in enumerate(CLIPS.items()): apply_pose(fn(.3)); cam.location = (2.6, -3.6, 1.5); cam.rotation_euler = (Vector((0, 0, .85)) - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = args[1].replace(".png", f"_{n:02d}.png"); bpy.ops.render.render(write_still=True)
    sys.exit(0)
exec(compile(tail, _f, "exec"))
