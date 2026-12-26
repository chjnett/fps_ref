"""Villains: MPFB (MakeHuman, CC0 assets) body + clothes, own procedural clips, GLB export.
Blender -b -P blender/build_villain.py -- <gunman|rusher|boss> [preview.png]
Needs the MPFB extension with the makehuman_system_assets pack. Faces are fictional."""
import bpy, bmesh, math, os, sys, importlib
from mathutils import Vector, Matrix, Quaternion
args = sys.argv[sys.argv.index("--") + 1:]
KIND = args[0]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = dict(
    gunman=dict(macro=dict(age=.55, muscle=.68, weight=.48, height=.62, proportions=.6), skin="middleage_asian_male/middleage_asian_male.mhmat", hair="short02", cloth="male_elegantsuit01", shoes="shoes01",
                face=[("eyebrows-left-down", .5), ("eyebrows-right-down", .5), ("chin-width-incr", .3), ("mouth-compression", .4), ("head-fat-decr", .3)]),
    rusher=dict(macro=dict(age=.42, muscle=.6, weight=.42, height=.72, proportions=.55), skin="young_asian_male/young_asian_male.mhmat", hair="short04", cloth="male_casualsuit05", shoes="shoes03",
                face=[("eyebrows-left-down", .7), ("eyebrows-right-down", .7), ("mouth-parling", .5), ("head-fat-decr", .4)]),
    boss=dict(macro=dict(age=.68, muscle=.60, weight=1.0, height=.70, proportions=.45), skin="old_asian_male/old_asian_male.mhmat", hair="short01", cloth="male_casualsuit03", shoes="shoes04",
              face=[("eyebrows-left-down", .6), ("eyebrows-right-down", .6), ("mouth-parling", .9), ("head-fat-incr", .5), ("chin-width-incr", .4)]),
    # fully original comic villain: the music teacher who grades your danso (bamboo flute) test
    teacher=dict(gender=0.0, macro=dict(age=.55, muscle=.55, weight=.42, height=.66, proportions=.6), skin="middleage_asian_female/middleage_asian_female.mhmat", hair="bob01", cloth="male_elegantsuit01", shoes="shoes01",
                 face=[("eyebrows-left-down", .5), ("eyebrows-right-down", .5), ("mouth-compression", .4), ("chin-width-decr", .3)]),
)[KIND]

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
EXT = "bl_ext.user_default.mpfb"
if EXT not in bpy.context.preferences.addons: bpy.ops.preferences.addon_enable(module=EXT)
svc = lambda m, c: getattr(importlib.import_module(f"{EXT}.services.{m}"), c)
Human, Target, Loc = svc("humanservice", "HumanService"), svc("targetservice", "TargetService"), svc("locationservice", "LocationService")
D = Loc.get_user_data()
m = Target.get_default_macro_info_dict(); m.update(gender=CFG.get("gender", 1.0), **CFG["macro"]); m["race"] = dict(asian=1.0, caucasian=0.0, african=0.0)
body = Human.create_human(macro_detail_dict=m, scale=.1, feet_on_ground=True); body.name = "Body"
for t, v in CFG["face"]:
    p = Target.target_full_path(t)
    if p: Target.load_target(body, p, weight=v)
    else: print("no target", t)
rig = Human.add_builtin_rig(body, "game_engine"); rig.name = "Rig"
Human.set_character_skin(os.path.join(D, "skins", CFG["skin"]), body, skin_type="MAKESKIN")
OB = {"Body": body}
for name, kind, path in (("Eyes", "Eyes", "eyes/low-poly/low-poly.mhclo"), ("Brows", "Eyebrows", "eyebrows/eyebrow001/eyebrow001.mhclo"), ("Hair", "Hair", f"hair/{CFG['hair']}/{CFG['hair']}.mhclo"),
                         ("Suit", "Clothes", f"clothes/{CFG['cloth']}/{CFG['cloth']}.mhclo"), ("Shoes", "Clothes", f"clothes/{CFG['shoes']}/{CFG['shoes']}.mhclo")):
    OB[name] = Human.add_mhclo_asset(os.path.join(D, path), body, asset_type=kind, subdiv_levels=0, material_type="MAKESKIN"); OB[name].name = name
bpy.context.view_layer.update()

# ---------- freeze shape + masks into plain skinned meshes with simple glTF materials
def images(ob):
    ims = [n.image for s in ob.material_slots if s.material and s.material.use_nodes for n in walk(s.material.node_tree) if n.type == "TEX_IMAGE" and n.image]
    pick = lambda *k: next((i for i in ims if any(x in (i.filepath + i.name).lower() for x in k)), None)
    nrm = pick("normal", "_nrm"); ao = pick("_ao"); dif = next((i for i in ims if i not in (nrm, ao)), None)
    return dif, nrm
def walk(nt):
    for n in nt.nodes:
        yield n
        if n.type == "GROUP" and n.node_tree: yield from walk(n.node_tree)
SIZE = dict(Body=1024, Suit=1024, Hair=512, Shoes=512, Brows=256, Eyes=256)
for name, ob in OB.items():
    dif, nrm = images(ob)
    if name == "Eyes": dif = bpy.data.images.load(os.path.join(D, "eyes/materials/brown_eye.png"))
    for md in ob.modifiers:
        if md.type in ("ARMATURE", "SUBSURF"): md.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear(); ob.shape_key_clear() if ob.data.shape_keys else None; ob.data = me
    me.transform(ob.matrix_basis) if ob.parent is None else None
    bones = {b.name for b in rig.data.bones}
    bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.active
    if name == "Body":                                     # drop leftover helper geometry (no bone weight) and whatever the suit hides
        gi = {g.index for g in ob.vertex_groups if g.name in bones}
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not any(k in gi and w > 0 for k, w in v[dl].items())], context="VERTS")
    bm.to_mesh(me); bm.free()
    for g in list(ob.vertex_groups):
        if g.name not in bones: ob.vertex_groups.remove(g)
    for v in me.color_attributes[:] if hasattr(me.color_attributes, "__getitem__") else []: me.color_attributes.remove(v)
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    me.shade_smooth()
    mt = bpy.data.materials.new(f"{KIND}_{name}"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear()
    p = nt.nodes.new("ShaderNodeBsdfPrincipled"); out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(p.outputs[0], out.inputs[0])
    p.inputs["Roughness"].default_value = dict(Body=.52, Suit=.82, Hair=.5, Shoes=.38, Brows=.8, Eyes=.08)[name]
    def tex(im, noncol=False):
        im = im.copy(); w, h = im.size; s = SIZE[name] / max(w, h)
        if s < 1: im.scale(int(w * s), int(h * s))
        if noncol: im.colorspace_settings.name = "Non-Color"
        im.name = f"{KIND}_{name}{'_n' if noncol else ''}"; im.pack(); n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; return n
    if dif:
        t = tex(dif); nt.links.new(t.outputs[0], p.inputs["Base Color"])
        if name in ("Hair", "Brows"): nt.links.new(t.outputs[1], p.inputs["Alpha"])
    if nrm:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex(nrm, True).outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"])
    me.materials.clear(); me.materials.append(mt); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    ob.parent = rig; ob.matrix_world = Matrix.Identity(4) if ob is not body else ob.matrix_world
    a = ob.modifiers.new("arm", "ARMATURE"); a.object = rig
    me.calc_loop_triangles(); print("DONE", name, len(me.loop_triangles), "tris", "tex", bool(dif), bool(nrm), flush=True)

# ---------- pose maths: own forward kinematics + two-bone IK, no constraints to bake
BN = [b.name for b in rig.data.bones]; PAR = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
REST = {b.name: b.matrix_local.copy() for b in rig.data.bones}; TAIL = {b.name: b.tail_local.copy() for b in rig.data.bones}
HEAD = lambda n: REST[n].to_translation()
HT = max((v.co.z for v in OB["Body"].data.vertices)); K = HT / 1.78
print("DONE height", round(HT, 3))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
rot = lambda ax, d: Quaternion(ax, math.radians(d))
def euler(x=0, y=0, z=0): return rot(Z, z) @ rot(Y, y) @ rot(X, x)     # degrees; faces -Y, so +x leans back, -x... see use

SIDE = {}
for s in "lr":
    wrist, tip, thumb = HEAD(f"hand_{s}"), HEAD(f"middle_01_{s}"), HEAD(f"thumb_02_{s}")
    d = (tip - wrist).normalized(); t = (thumb - wrist); t = (t - d * t.dot(d)).normalized(); n = d.cross(t)
    palm = n if (n.dot(HEAD(f"middle_03_{s}") - tip - d * (HEAD(f"middle_03_{s}") - tip).dot(d)) >= 0) else -n      # fingers rest slightly curled toward the palm
    SIDE[s] = dict(d=d, t=t, palm=palm, L1=(HEAD(f"lowerarm_{s}") - HEAD(f"upperarm_{s}")).length, L2=(wrist - HEAD(f"lowerarm_{s}")).length,
                   T1=(HEAD(f"calf_{s}") - HEAD(f"thigh_{s}")).length, T2=(HEAD(f"foot_{s}") - HEAD(f"calf_{s}")).length)

class Pose:
    def __init__(self): self.P = {}; self.q = {}; self.off = Vector()
    def fk(self, n):
        if n in self.P: return self.P[n]
        p = PAR[n]; base = self.fk(p) @ (REST[p].inverted() @ REST[n]) if p else REST[n].copy()
        if n == "pelvis": base = Matrix.Translation(self.off) @ base
        if n in self.q: base = self.world_rot(base, self.q[n], REST[n], p)
        self.P[n] = base; return base
    def world_rot(self, M, q, rest, p):                       # q is given in body axes, carried along by the parent
        pr = (self.fk(p) @ REST[p].inverted()).to_quaternion() if p else Quaternion()
        R = (pr @ q @ pr.inverted()).to_matrix().to_4x4(); t = Matrix.Translation(M.to_translation()); return t @ R @ t.inverted() @ M
    def swing(self, n, child_rest, target):                   # aim bone at target with the least twist
        M = self.fk(n); t = M.to_translation(); cur = (M @ REST[n].inverted() @ child_rest - t).normalized(); R = cur.rotation_difference((target - t).normalized()).to_matrix().to_4x4()
        self.P[n] = Matrix.Translation(t) @ R @ Matrix.Translation(-t) @ M
    def ik(self, a, b, c, target, hint, l1, l2):
        s = self.fk(a).to_translation(); v = target - s; d = max(.05, min(v.length, (l1 + l2) * .998)); u = v.normalized(); target = s + u * d
        ca = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))); h = (hint - u * hint.dot(u)).normalized()
        mid = s + u * l1 * ca + h * l1 * math.sqrt(1 - ca * ca)
        self.swing(a, HEAD(b), mid); self.swing(b, HEAD(c), target)
    def arm(self, s, target, d, t, hint):
        """wrist at target, hand pointing along d, thumb side along t"""
        S = SIDE[s]; self.ik(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", target, hint, S["L1"], S["L2"])
        d = d.normalized(); t = (t - d * t.dot(d)).normalized()
        A = Matrix((S["d"], S["t"], S["d"].cross(S["t"]))).transposed(); B = Matrix((d, t, d.cross(t))).transposed(); R = (B @ A.inverted()).to_quaternion()
        fa = f"lowerarm_{s}"; M = self.fk(fa); ax = (self.fk(f"hand_{s}").to_translation() - M.to_translation()).normalized()
        cur = (self.fk(f"hand_{s}") @ REST[f"hand_{s}"].inverted()).to_quaternion(); dq = R @ cur.inverted()
        if dq.w < 0: dq.negate()
        tw = 2 * math.atan2(Vector((dq.x, dq.y, dq.z)).dot(ax), dq.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi   # share wrist twist with the forearm
        c = M.to_translation(); self.P[fa] = Matrix.Translation(c) @ Quaternion(ax, tw * .55).to_matrix().to_4x4() @ Matrix.Translation(-c) @ M
        self.P.pop(f"hand_{s}", None); h = self.fk(f"hand_{s}").to_translation()
        self.P[f"hand_{s}"] = Matrix.Translation(h) @ (R @ REST[f"hand_{s}"].to_quaternion()).to_matrix().to_4x4()
    def leg(self, s, ankle, pitch=0, yaw=0, hint=None):
        S = SIDE[s]; self.ik(f"thigh_{s}", f"calf_{s}", f"foot_{s}", ankle, hint or (-Y + X * (.12 if s == "l" else -.12)), S["T1"], S["T2"]); f = self.fk(f"foot_{s}").to_translation()
        self.P[f"foot_{s}"] = Matrix.Translation(f) @ (euler(pitch, 0, yaw) @ REST[f"foot_{s}"].to_quaternion()).to_matrix().to_4x4()
    def curl(self, s, deg, thumb=25, index=None):
        S = SIDE[s]; ax = S["d"].cross(S["palm"])
        for f in ("index", "middle", "ring", "pinky"):
            for j in (1, 2, 3): self.q[f"{f}_0{j}_{s}"] = Quaternion(ax, math.radians((index if f == "index" and index is not None else deg) * (.9, 1.15, .75)[j - 1]))
        for j in (2, 3): self.q[f"thumb_0{j}_{s}"] = Quaternion(S["t"].cross(S["palm"]) + ax * .6, math.radians(thumb))
    def basis(self):
        out = {}
        for n in BN:
            p = PAR[n]; loc = (self.fk(p) @ (REST[p].inverted() @ REST[n])).inverted() @ self.fk(n) if p else REST[n].inverted() @ self.fk(n)
            out[n] = (loc.to_translation(), loc.to_quaternion())
        return out

wave = lambda t, ph=0: math.sin(2 * math.pi * (t + ph))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
ANK = {s: HEAD(f"foot_{s}") for s in "lr"}; SH = HEAD("upperarm_r").z; CH = HEAD("spine_03")
FWD = -Y                                                    # characters face -Y (glTF +Z)

def gait(P, t, stride, lift, lean, bounce, width=1.0):
    """t in 0..1; one full cycle; feet slide back linearly in stance so in-game speed = 2*stride/duration"""
    P.off = Vector((wave(t) * .018, 0, -.045 - bounce * .5 + bounce * .5 * wave(2 * t, .12))) * K; P.q["pelvis"] = euler(lean, wave(t) * 2.5, wave(t, .02) * 7)
    P.q["spine_02"] = euler(0, 0, -wave(t, .02) * 6); P.q["spine_03"] = euler(0, 0, -wave(t, .02) * 5)
    for s, ph in (("l", 0), ("r", .5)):
        u = (t + ph) % 1; duty = .5 if stride > .5 else .58
        if u < duty: y, z, p = -stride + 2 * stride * u / duty, 0, (12 * (1 - u / duty * 4) if u < duty * .25 else -28 * ss(.7, 1, u / duty))
        else: v = (u - duty) / (1 - duty); e = v * v * (3 - 2 * v); y, z, p = stride - 2 * stride * e, math.sin(math.pi * v) * lift * (1.35 - .7 * v), -38 * math.sin(math.pi * min(1, v * 1.15)) + 12 * v
        a = ANK[s]; P.leg(s, Vector((a.x * .8 * width, a.y + y * K, a.z + z * K + max(0, -p) * .0016 * K)), p)
def stance(P, crouch=.05, stag=.14, wide=1.25, sway=0):
    P.off = Vector((sway * .012, 0, -crouch)) * K
    P.leg("l", ANK["l"] + Vector((ANK["l"].x * (wide - 1), -stag * K, 0)), 0, 8); P.leg("r", ANK["r"] + Vector((ANK["r"].x * (wide - 1), stag * K, 0)), 0, -22)
def aim(P, kick=0, low=0, tremble=0):
    """isosceles pistol hold; weapon barrel = hand direction, weapon up = thumb side"""
    P.curl("r", 62, 30, 38); P.curl("l", 58, 20)
    up = CH.z + (.20 - .30 * low + .05 * kick) * K; f = FWD * (.52 - .10 * low - .06 * kick) * K; pitch = (kick * 16 - low * 38 + tremble)
    d = Quaternion(X, math.radians(-pitch)) @ FWD; tt = Quaternion(X, math.radians(-pitch)) @ Z
    P.arm("r", Vector((-.015 * K, CH.y, up)) + f, d, tt, Vector((-.7, .1, -1)))
    P.arm("l", Vector((.055 * K, CH.y + .005, up - .045 * K)) + f, (d + Vector((-.75, 0, .12))), tt + Vector((-.3, 0, 0)), Vector((.8, .1, -1)))
def club(P, wrist, shaft, d, two=True):
    P.curl("r", 72, 35); P.arm("r", wrist, d, shaft, Vector((-1, .5, -.4)))
    if two: P.curl("l", 72, 35); P.arm("l", wrist - shaft.normalized() * .10 * K + d.normalized() * .005, d, shaft, Vector((1, .5, -.4)))
def baton(P, off, shaft, d, left=True):
    """one-handed fencing hold on the flute, off hand tucked behind the back"""
    w = P.fk("spine_03").to_translation() + Vector(off) * K; P.curl("r", 70, 35); P.arm("r", w, Vector(d), Vector(shaft), Vector((-1, .4, -.6)))
    if left: h = P.fk("upperarm_l").to_translation(); P.curl("l", 40); P.arm("l", h + Vector((-.02, .17, -.38)) * K, Vector((-.8, .2, -.3)), Vector((0, .2, 1)), Vector((1, .6, -.2)))
def loose(P, s, sw=0, out=.12):
    sg = 1 if s == "l" else -1; P.curl(s, 28, 10); h = P.fk(f"upperarm_{s}").to_translation()
    P.arm(s, h + Vector((sg * out, -.10 - .28 * sw, -.50 + .10 * abs(sw))) * K, Vector((0, -.35 - sw, -1)), Vector((-sg * .1, -1, .2)), Vector((sg * .3, 1, 0)))

def c_idle(t):
    P = Pose(); b = wave(t); P.q["spine_02"] = euler(b * .9); P.q["neck_01"] = euler(-b * .6, 0, wave(t, .3) * 3); stance(P, .06, sway=b)
    if KIND == "gunman": aim(P, 0, .75 + b * .03)
    elif KIND == "teacher": baton(P, (-.20, -.34, .02 + b * .01), (.12, -.75, .75), (.25, -1, -.15))
    elif KIND == "rusher": w = P.fk("spine_03").to_translation() + Vector((-.24, -.16, .02 + b * .008)) * K; club(P, w, Vector((-.25, .55, 1)), Vector((.1, -1, .25)))
    else: boss_mic(P, 0, t)
    return P
def c_walk(t):
    P = Pose(); gait(P, t, .33, .10, 4, .03)
    if KIND == "gunman": aim(P, 0, .12 + wave(2 * t) * .03)
    elif KIND == "teacher": baton(P, (-.22, -.30, .0), (.1, -.6, .8), (.2, -1, -.1))
    elif KIND == "rusher": w = P.fk("spine_03").to_translation() + Vector((-.24, -.14, 0)) * K; club(P, w, Vector((-.25, .5, 1)), Vector((.1, -1, .25)))
    else: boss_mic(P, 0, t)
    return P
def c_run(t):
    P = Pose(); gait(P, t, .62, .24, 13, .07); P.q["neck_01"] = euler(-8)
    if KIND == "gunman":
        P.curl("r", 62, 30); h = P.fk("upperarm_r").to_translation(); sw = -wave(t); P.arm("r", h + Vector((-.06, -.22 - .16 * sw, -.30 + .08 * sw)) * K, Vector((.1, -1, .2)), Z, Vector((-.5, 1, -.3)))
        h = P.fk("upperarm_l").to_translation(); P.curl("l", 50); P.arm("l", h + Vector((.06, -.22 + .16 * sw, -.30 - .08 * sw)) * K, Vector((-.1, -1, .2)), Z, Vector((.5, 1, -.3)))
    elif KIND == "teacher": baton(P, (-.26, -.22, .02 + wave(2 * t) * .02), (-.1, .5, .9), (.1, -1, .4))
    else: w = P.fk("spine_03").to_translation() + Vector((-.22, -.10, .20 + wave(2 * t) * .02)) * K; club(P, w, Vector((-.2, .75, .85)), Vector((.05, -.8, .7)))
    return P
def c_aim(t): P = Pose(); b = wave(t); P.q["spine_02"] = euler(3 + b * .5); stance(P, .07, .18, sway=b); aim(P, 0, .015 * b); return P
def c_shoot(t):
    P = Pose(); k = ss(0, .08, t) * (1 - ss(.10, .8, t)); P.q["spine_02"] = euler(3 - 4 * k); P.q["neck_01"] = euler(-1.5 * k); stance(P, .07, .18); aim(P, k); return P
def c_swing(t):
    P = Pose(); w = ss(0, .34, t) * (1 - ss(.36, .52, t)); h = ss(.36, .52, t) * (1 - ss(.72, 1, t))
    P.q["spine_01"] = euler(-9 * w + 16 * h); P.q["spine_02"] = euler(-9 * w + 16 * h, 0, -14 * w + 22 * h); P.q["neck_01"] = euler(8 * w - 14 * h); stance(P, .06 + .08 * h, .16 + .12 * h)
    c = P.fk("spine_03").to_translation(); rest = Vector((-.24, -.16, .02)); up = Vector((-.10, -.05, .46)); dn = Vector((.05, -.52, -.12)); r = 1 - w - h
    pos = c + (rest * r + up * w + dn * h) * K; sh = Vector((-.25, .55, 1)) * r + Vector((-.1, .95, .45)) * w + Vector((.1, -1, -.12)) * h; d = Vector((.1, -1, .25)) * r + Vector((0, -.3, 1)) * w + Vector((.05, -.35, -1)) * h
    club(P, pos, sh, d); return P
def c_hit(t):
    P = c_idle.__globals__["Pose"](); k = ss(0, .18, t) * (1 - ss(.25, 1, t)); P.q["spine_01"] = euler(-8 * k, 0, 9 * k); P.q["spine_02"] = euler(-12 * k, 0, 12 * k); P.q["neck_01"] = euler(12 * k, 8 * k); stance(P, .06 + .05 * k, .14); P.off.y += .05 * k
    if KIND == "gunman": aim(P, k * .8, .4 * k)
    elif KIND == "teacher": baton(P, (-.26, -.26, -.06 * k), (-.2, -.4, .8), (.1, -1, -.2))
    elif KIND == "rusher": w = P.fk("spine_03").to_translation() + Vector((-.24, -.16 - .1 * k, .02 - .1 * k)) * K; club(P, w, Vector((-.25 - .4 * k, .55, 1)), Vector((.1, -1, .25)))
    else: boss_mic(P, 0, 0)
    return P
def fall(t, back):
    """knees go first, then the torso drops; arms trail behind"""
    P = Pose(); s = 1 if back else -1; k = ss(0, .42, t); f = ss(.18, .72, t) ** 1.4; b = ss(.72, .80, t) * (1 - ss(.80, .95, t))
    hip = HEAD("pelvis").z; P.off = Vector((0, s * (.10 * k + .34 * f) * K, -(hip * .42) * k * (1 - f) - (hip - .115 * K) * f + b * .02))
    P.q["pelvis"] = euler(-s * (8 * k * (1 - f) + 88 * f) if back else (6 * k * (1 - f) + 88 * f), 0, 10 * f); P.q["spine_02"] = euler(s * 10 * k * (1 - f)); P.q["neck_01"] = euler((14 * k - 26 * f) * s, 0, 24 * f); P.q["head"] = euler(0, 0, 16 * f)
    for q, sg in (("l", 1), ("r", -1)):
        a = ANK[q]; y = a.y + (-s * .22 * f * K if back else .52 * f * K) + (.05 * sg) * K; P.leg(q, Vector((a.x * (1 + .5 * f), y, a.z + (0 if back else .02 * f * K))), 0 if back else -62 * f, 24 * sg * f, Vector((sg * (.2 + .9 * f), -1 + .4 * f, .35)))
        P.curl(q, 34, 10); h = P.fk(f"upperarm_{q}").to_translation(); fl = max(.05 * K, .0)
        tgt = h + Vector((sg * (.16 + .30 * f), -.22 * (1 - f) + (-s * -.10) * f, -.42 * (1 - f) + 0 * f)) * K; tgt.z = max(fl, tgt.z * (1 - f) + fl * f) if f > .5 else tgt.z
        P.arm(q, tgt, Vector((sg * (.2 + .8 * f), -.4, -1 + f)), Vector((0, -1, .3)) if not f > .5 else Vector((0, s * 1.0, .2)), Vector((sg * .6, .6, -.2 + .8 * f)))
    return P
def boss_mic(P, shout, t):
    P.curl("r", 68, 32); h = P.fk("head").to_translation(); P.arm("r", h + Vector((-.055, -.205 - .02 * shout, -.075 + .01 * wave(t))) * K, Vector((.35, .55, .65)), Vector((.05, .55, .85)), Vector((-1, -.1, -.6)))
    P.curl("l", 22, 5) if shout else P.curl("l", 45); h = P.fk("upperarm_l").to_translation()
    a = Vector((.14, -.12, -.48)) * (1 - shout) + Vector((.34 + .05 * wave(3 * t), -.34, .16 + .06 * wave(3 * t, .25))) * shout
    P.arm("l", h + a * K, Vector((.1, -.3, -1)) * (1 - shout) + Vector((.35, -.5, .8)) * shout, Vector((-.1, -1, .2)) * (1 - shout) + Vector((-.6, -.1, .6)) * shout, Vector((.9, .5, -.4)))
def c_shout(t):
    P = Pose(); b = wave(3 * t); P.q["spine_01"] = euler(-5 + b * 1.5); P.q["spine_02"] = euler(-7 + b * 2, 0, wave(t) * 8); P.q["neck_01"] = euler(-6 + 3 * b); stance(P, .08 + .012 * b, .14, 1.6); boss_mic(P, 1, t); return P

def keyed(keys, t):
    """smooth blend through [(time, values...)]"""
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]: u = ss(a[0], b[0], t); return [[x + (y - x) * u for x, y in zip(p, q)] for p, q in zip(a[1:], b[1:])]
    return keys[-1][1:]
GUARD = ((-.20, -.34, .02), (.12, -.75, .75), (.25, -1, -.15), (0, 0, 0))
def c_combo(t):                                            # two quick cuts: outside-in, then the backhand
    off, sh, d, tw = keyed([(0, *GUARD), (.20, (-.40, -.10, .26), (-.5, .75, .55), (-.3, -.6, .8), (-8, 0, -26)), (.36, (.16, -.46, -.02), (.85, -.55, -.1), (.3, -1, -.2), (12, 0, 24)),
        (.54, (.24, -.26, .22), (.7, .5, .6), (.7, -.5, .4), (-4, 0, 30)), (.70, (-.38, -.44, .0), (-.75, -.65, .0), (-.5, -.9, -.1), (13, 0, -26)), (1, *GUARD)], t)
    P = Pose(); P.q["spine_01"] = euler(tw[0] * .6, 0, tw[2] * .6); P.q["spine_02"] = euler(tw[0] * .6, 0, tw[2] * .8); P.q["neck_01"] = euler(-tw[0] * .5, 0, -tw[2] * .8); k = ss(.2, .36, t) * (1 - ss(.72, 1, t)); stance(P, .08 + .06 * k, .16 + .16 * k); baton(P, off, sh, d); return P
def c_parry(t):                                            # flicks the flute across the body
    off, sh, d, tw = keyed([(0, *GUARD), (.35, (.10, -.36, .16), (.55, -.25, .8), (.2, -1, .2), (-4, 0, 16)), (1, *GUARD)], t)
    P = Pose(); P.q["spine_02"] = euler(tw[0], 0, tw[2]); stance(P, .07, .15); baton(P, off, sh, d); return P
def c_bang(t):                                             # raps the flute on a pole at the right-hand side; contact at t = .45
    off, sh, d, tw = keyed([(0, *GUARD), (.27, (-.24, -.12, .30), (.25, .35, .95), (-.75, -.55, .35), (-5, 0, 12)), (.45, (-.40, -.26, .10), (-.95, -.22, .22), (-.25, -.95, -.15), (4, 0, -24)), (.60, (-.34, -.26, .16), (-.60, -.25, .75), (-.4, -.9, .0), (1, 0, -14)), (1, *GUARD)], t)
    P = Pose(); P.q["spine_01"] = euler(tw[0], 0, tw[2] * .5); P.q["spine_02"] = euler(0, 0, tw[2] * .5); P.q["neck_01"] = euler(0, 0, -tw[2] * .9); stance(P, .06, .12, 1.3); baton(P, off, sh, d); return P
def c_blow(t):                                             # plays it: right hand low, left hand high, lips on the end
    b = wave(t); P = Pose(); P.q["spine_02"] = euler(-3 + b * 2, 0, wave(t, .2) * 5); P.q["neck_01"] = euler(5 + b * 2.5); stance(P, .05, .10, 1.1, sway=b)
    h = P.fk("head").to_translation(); lips = h + Vector((0, -.135, .012)) * K; ax = Vector((-.10, -.62, -.78)).normalized(); lo, hi = lips + ax * .295 * K, lips + ax * .15 * K
    P.curl("r", 46, 24); P.curl("l", 46, 24); P.arm("r", lo + Vector((-.055, .055, -.02)) * K, Vector((.75, -.6, .25)), -ax, Vector((-1, .1, -.55))); P.arm("l", hi + Vector((.06, .05, -.02)) * K, Vector((-.75, -.6, .25)), -ax, Vector((1, .1, -.55))); return P

CLIPS = {"Idle": (c_idle, 2.4, 1), "Walk": (c_walk, 1.0 if KIND != "boss" else 1.15, 1), "Hit": (c_hit, .42, 0), "DieBack": (lambda t: fall(t, True), 1.15, 0), "DieFwd": (lambda t: fall(t, False), 1.15, 0)}
if KIND == "gunman": CLIPS.update(Run=(c_run, .66, 1), Aim=(c_aim, 2.0, 1), Shoot=(c_shoot, .34, 0))
if KIND == "rusher": CLIPS.update(Run=(c_run, .60, 1), Swing=(c_swing, .85, 0))
if KIND == "teacher": CLIPS.update(Run=(c_run, .62, 1), Combo=(c_combo, 1.05, 0), Parry=(c_parry, .30, 0), Blow=(c_blow, 1.6, 1), Bang=(c_bang, .70, 0))
if KIND == "boss": CLIPS.update(Shout=(c_shout, 1.6, 1))

FPS = 30; sc.render.fps = FPS; pb = rig.pose.bones; rig.animation_data_create()
for b in pb: b.rotation_mode = "QUATERNION"
def apply_pose(P, f=None, last=None):
    for n, (l, q) in P.basis().items():
        if last is not None:
            if n in last and last[n].dot(q) < 0: q.negate()
            last[n] = q.copy()
        pb[n].location, pb[n].rotation_quaternion = l, q
        if f is not None:
            pb[n].keyframe_insert("rotation_quaternion", frame=f)
            if n == "pelvis": pb[n].keyframe_insert("location", frame=f)
# weapon socket: -Y of the socket = barrel / +Z = up, pinned to the right palm
S = SIDE["r"]; sock = bpy.data.objects.new("weapon", None); sc.collection.objects.link(sock)
c = HEAD("hand_r").lerp(HEAD("middle_01_r"), .82) + S["palm"] * .030 * K
fwd, up = S["d"], S["t"]; M4 = Matrix((up.cross(-fwd) * 1.0, -fwd, up)).transposed().to_4x4(); M4.translation = c
sock.parent, sock.parent_type, sock.parent_bone = rig, "BONE", "hand_r"; bpy.context.view_layer.update(); sock.matrix_world = M4

if len(args) > 1:                                          # contact sheet for eyeballing poses
    for i, a in enumerate(((-3, -4, 4), (4, -2, 3), (0, 4, 4))):
        li = bpy.data.lights.new("l", "AREA"); li.energy, li.size = (320, 160, 220)[i], 3; o = bpy.data.objects.new("l", li); o.location = a; o.rotation_euler = (Vector((0, 0, 1)) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
    sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 300, 400; n = 0
    for nm, (fn, dur, _) in CLIPS.items():
        for t in ((.1, .6) if nm not in ("DieBack", "DieFwd", "Swing", "Combo", "Bang") else (.35, .5, 1.0) if nm not in ("Combo", "Bang") else (.2, .36, .70) if nm == "Combo" else (.27, .45, .60)):
            apply_pose(fn(t)); lo = nm.startswith("Die"); cam.location = (2.6, -3.6, 1.5); cam.rotation_euler = (Vector((0, 0, .85 if not lo else .6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = args[1].replace(".png", f"_{n:02d}.png"); bpy.ops.render.render(write_still=True); n += 1
    apply_pose(c_idle(0)); cam.data.lens = 85; h = HT * .93; cam.location = (.5, -1.4, h + .03); cam.rotation_euler = (Vector((0, -.05, h)) - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = args[1].replace(".png", f"_{n:02d}.png"); bpy.ops.render.render(write_still=True)
    print("DONE preview", n + 1); sys.exit(0)

for nm, (fn, dur, loop) in CLIPS.items():
    act = bpy.data.actions.new(nm); rig.animation_data.action = act; N = round(dur * FPS); last = {}
    for f in range(N + 1): apply_pose(fn(f / N if not (loop and f == N) else 0.0), f, last)
    tr = rig.animation_data.nla_tracks.new(); tr.name = nm; st = tr.strips.new(nm, 0, act); st.name = nm
    if act.slots and not st.action_slot: st.action_slot = act.slots[0]
    rig.animation_data.action = None
out = os.path.join(ROOT, "demo", KIND + ".glb")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True,
    export_image_format="WEBP", export_image_quality=85, export_cameras=False, export_lights=False, export_def_bones=False)
print("DONE", out, os.path.getsize(out) // 1000, "KB")
