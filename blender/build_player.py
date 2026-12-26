"""The player's own body for the third-person view: an ordinary late-night commuter with a backpack.
./run.sh build_player --factory-startup [preview.png]   ->  demo/player.glb
Runs the head and the export tail of build_villain.py unchanged (same MPFB body, same pose maths, same exporter);
only the person, the backpack and the clips are defined here.
Clips come in two layers that thirdperson.js mixes separately:
  legs  Stand Crouch Step  Run|Walk|Cr + F|L|R   (backwards = the same clips played in reverse)
  torso Ready Aim Kick ReloadTac ReloadEmpty     whole body: DieBack DieFwd"""
import os, sys
_user = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.argv = ["blender", "--", "player", *_user]
_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_villain.py"); _src = open(_f, encoding="utf8").read()
def _cut(a, b):                                             # slice between two markers; fails loudly if build_villain.py was reorganised
    i = _src.index(a) if a else 0; return _src[i:_src.index(b, i) if b else None]
PERSON = '''    player=dict(macro=dict(age=.44, muscle=.56, weight=.47, height=.63, proportions=.62), skin="young_asian_male/young_asian_male.mhmat", hair="short02", cloth="male_casualsuit01", shoes="shoes05",
                face=[("head-fat-incr", .12), ("chin-width-decr", .3), ("mouth-compression", .15), ("eyebrows-left-up", .25), ("eyebrows-right-up", .25)]),
)[KIND]'''
exec(compile(_cut(None, "\nCLIPS = {").replace(")[KIND]", PERSON, 1), _f, "exec"))

# ---------- shirt and trousers share one texture; give each its own material so the game can colour them
su = OB["Suit"].data; belt = HEAD("pelvis").z + .085 * K
pants = su.materials[0].copy(); pants.name = "player_Pants"; su.materials.append(pants)
for f in su.polygons:
    if f.center.z < belt and abs(f.center.x) < .24 * K: f.material_index = 1            # sleeves hang below the belt in the rest pose, but further out

# ---------- backpack: the part of this character the player looks at all the time
import numpy as np, random
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
bvh = BVHTree.FromPolygons([v.co.copy() for v in su.vertices], [p.vertices[:] for p in su.polygons]); kd = KDTree(len(su.vertices))
for v in su.vertices: kd.insert(v.co, v.index)
kd.balance(); random.seed(4)
def weave(name, base, amp, n=256):
    y, x = np.mgrid[0:n, 0:n]; r = np.random.default_rng(3); w = np.where(((x // 2 + y // 2) % 2) == 0, 1 + amp, 1 - amp) * (1 + r.normal(0, amp * .6, (n, n)))
    im = bpy.data.images.new(name, n, n); a = np.ones((n, n, 4)); a[..., :3] = np.clip(np.array(base)[None, None] * w[..., None], 0, 1); im.pixels.foreach_set(a.ravel().astype(np.float32)); im.pack(); return im
def material(name, col, rough, im=None):
    m = bpy.data.materials.new("player_" + name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough
    if im: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.links.new(t.outputs[0], p.inputs["Base Color"])
    return m
BAGM = [material("Bag", (.03, .05, .06), .86, weave("player_bag", (.20, .25, .27), .16)), material("Trim", (.012, .012, .014), .6), material("Strip", (.62, .64, .62), .28), material("Tag", (.75, .20, .03), .5)]
bb = bmesh.new(); uvl = bb.loops.layers.uv.new("UVMap")
back = max(h[0].y for z in np.linspace(HEAD("spine_02").z, HEAD("spine_03").z + .12 * K, 9) if (h := bvh.ray_cast(Vector((0, .6, z)), Vector((0, -1, 0))))[0]); top = HEAD("neck_01").z - .035 * K
def pillow(cx, cy, cz, w, d, h, mat, e=.30, puff=0, n=22, m=16):
    """soft box: a superellipsoid, flatter than a sphere and rounder than a cube"""
    sg = lambda v, p: math.copysign(abs(v) ** p, v); rows = []
    for j in range(m + 1):
        ph = -math.pi / 2 + math.pi * j / m; row = []
        for i in range(n):
            th = 2 * math.pi * i / n; c = sg(math.cos(ph), e); x, y, z = c * sg(math.cos(th), e), c * sg(math.sin(th), e), sg(math.sin(ph), e)
            y *= 1 - .22 * max(0, z) if y > 0 else 1; k = 1 + puff * (random.random() - .5); row.append(bb.verts.new((cx + x * w / 2 * k, cy + y * d / 2 * k, cz + z * h / 2)))
        rows.append(row)
    for j in range(m):
        for i in range(n):
            q = [rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i]]
            try: f = bb.faces.new(q)
            except ValueError: continue
            f.material_index = mat; f.smooth = True
W, D_, Hh = .30 * K, .155 * K, .43 * K; cy = back + D_ / 2 - .022 * K; cz = top - Hh / 2
pillow(0, cy, cz, W, D_, Hh, 0, .34, .012); pillow(0, cy + D_ * .5, cz - Hh * .17, W * .80, .075 * K, Hh * .50, 0, .32, .012)
def bar(p, q, wx, th, mat, up=Vector((0, 1, 0))):
    d = (q - p).normalized(); s = d.cross(up).normalized() * wx / 2; u = up * th / 2; V_ = [bb.verts.new(o + a * s + b * u) for o in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for ix in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): f = bb.faces.new([V_[i] for i in ix]); f.material_index = mat
yo = cy + D_ * .5 + .0375 * K; zp = cz - Hh * .17
bar(Vector((-W * .33, yo - .003, zp + .045 * K)), Vector((W * .33, yo - .003, zp + .045 * K)), .022 * K, .006, 2); bar(Vector((-W * .36, yo - .010, zp + .088 * K)), Vector((W * .36, yo - .010, zp + .088 * K)), .007 * K, .008, 1)
bar(Vector((W * .25, yo + .001, zp + .086 * K)), Vector((W * .25, yo + .003, zp + .050 * K)), .010 * K, .004, 3)
for s in (-1, 1): bar(Vector((s * .035 * K, cy - .03 * K, top - .004)), Vector((s * .030 * K, cy - .03 * K, top + .035 * K)), .020 * K, .006, 1)
bar(Vector((-.036 * K, cy - .03 * K, top + .034 * K)), Vector((.036 * K, cy - .03 * K, top + .034 * K)), .020 * K, .006, 1, Vector((0, 1, 0)))
nbag = len(bb.verts); bb.verts.ensure_lookup_table()
for s in (-1, 1):                                           # shoulder straps: a ribbon laid on the shirt, front -> over the shoulder -> back
    pts = []; x0 = .088 * K; za = HEAD("spine_03").z - .06 * K; sh = bvh.ray_cast(Vector((s * x0, -.01, 2)), Vector((0, 0, -1)))[0].z
    for k in range(9): u = k / 8; h = bvh.ray_cast(Vector((s * (x0 + .045 * K * (1 - u) ** 2), -.8, za + (sh - .03 * K - za) * u)), Vector((0, 1, 0))); pts.append((h[0], h[1]))
    yf = pts[-1][0].y; yb = back - .01
    for k in range(1, 8): h = bvh.ray_cast(Vector((s * x0, yf + (yb - yf) * k / 8, 2)), Vector((0, 0, -1))); pts.append((h[0], h[1]))
    h = bvh.ray_cast(Vector((s * x0, .8, sh - .05 * K)), Vector((0, -1, 0))); pts.append((h[0], h[1])); pts = [(p + n * .009 * K, n) for p, n in pts]
    for _ in range(2): pts = [pts[0]] + [((pts[i - 1][0] + pts[i][0] * 2 + pts[i + 1][0]) / 4, pts[i][1]) for i in range(1, len(pts) - 1)] + [pts[-1]]
    prev = None
    for i, (p, n) in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]).normalized(); q = d.cross(n).normalized() * (.024 * K if i > 1 else .013 * K); r = [bb.verts.new(o) for o in (p - q - n * .006, p + q - n * .006, p + q + n * .005, p - q + n * .005)]
        if prev:
            for a in range(4): f = bb.faces.new((prev[a], prev[(a + 1) % 4], r[(a + 1) % 4], r[a])); f.material_index = 0 if i > 2 else 1; f.smooth = a % 2 == 0
        prev = r
bb.normal_update(); bmesh.ops.recalc_face_normals(bb, faces=bb.faces)
for f in bb.faces:
    a = max(range(3), key=lambda i: abs(f.normal[i]))
    for l in f.loops: c = l.vert.co; l[uvl].uv = Vector(((c.y, c.x, c.x)[a], (c.z, c.z, c.y)[a])) * 5
me = bpy.data.meshes.new("Bag"); bb.verts.index_update(); bb.to_mesh(me); bb.free(); bag = bpy.data.objects.new("Bag", me); sc.collection.objects.link(bag); OB["Bag"] = bag
for m_ in BAGM: me.materials.append(m_)
gs = {}
def put(i, n, w): gs.setdefault(n, bag.vertex_groups.new(name=n) if n not in bag.vertex_groups else bag.vertex_groups[n]).add([i], w, "REPLACE")
for v in me.vertices:
    if v.index < nbag: k = max(0, min(1, (v.co.z - (top - Hh)) / Hh)); put(v.index, "spine_03", .55 + .45 * k); put(v.index, "spine_02", .45 - .45 * k)
    else:
        for g in su.vertices[kd.find(v.co)[1]].groups: put(v.index, OB["Suit"].vertex_groups[g.group].name, g.weight)
bag.parent = rig; bag.modifiers.new("arm", "ARMATURE").object = rig; me.calc_loop_triangles(); print("DONE bag", len(me.loop_triangles), "tris")

# ---------- legs
def turnz(v, d): return Quaternion(Z, math.radians(d)) @ v
def step_gait(P, t, m, face, stride, duty, lift, lean, drop, bounce):
    """one cycle moving along m (unit, body plane) with the hips turned `face` degrees that way. A planted foot travels
    exactly 2*stride per duty share of the cycle, so the game can match it to ground speed: metres per cycle = 2*stride*K/duty"""
    P.off = Vector((wave(t) * .014, 0, -drop + bounce * wave(2 * t, .30))) * K; P.q["pelvis"] = euler(lean, wave(t) * 2, face + wave(t, .02) * 5)
    for s, ph in (("l", 0), ("r", .5)):
        u = (t + ph) % 1; run = duty < .5
        if u < duty: k = u / duty; al, z, p = stride * (1 - 2 * k), 0, 10 * (1 - k * 4) if k < .25 else -(34 if run else 26) * ss(.62, 1, k)
        else: v = (u - duty) / (1 - duty); e = v * v * (3 - 2 * v); al, z, p = -stride + 2 * stride * e, math.sin(math.pi * v) * lift * (1.35 - .7 * v), -(46 if run else 32) * math.sin(math.pi * min(1, .28 + v * .9)) * (1 - v) + 10 * v
        a = ANK[s]; h = turnz(Vector((a.x * .85, a.y, 0)), face); pos = h + m * al * K; pos.z = a.z + z * K + max(0, -p) * .0017 * K
        P.leg(s, pos, p, face, turnz(-Y + X * (.10 if s == "l" else -.10), face))
DIRS = dict(F=(-Y, 0), L=(X, 46), R=(-X, -46))              # sideways: hips turn into the move so the feet can pass each other
GAIT = dict(Run=(.44, .42, .20, 9, .07, .024), Walk=(.36, .58, .10, 4, .05, .012), Cr=(.27, .60, .07, 20, .36, .008))
SIDE_STEP = .75                                             # sideways strides are shorter; thirdperson.js knows this number too
def legs(g, d): m, face = DIRS[d]; st, *rest = GAIT[g]; return lambda t: (lambda P: (step_gait(P, t, m, face, st * (1 if d == "F" else SIDE_STEP), *rest), P)[1])(Pose())
def c_stand(t): P = Pose(); stance(P, .045, .10, 1.2, sway=wave(t)); P.q["pelvis"] = euler(1.5); return P
def c_crouch(t):
    P = Pose(); P.off = Vector((wave(t) * .006, .03, -.40)) * K; P.q["pelvis"] = euler(18, 0, -6)
    P.leg("l", ANK["l"] + Vector((.03, -.20, 0)) * K, 0, 8, -Y + X * .28); P.leg("r", ANK["r"] + Vector((-.03, .20, .062)) * K, -40, -14, -Y - X * .34); return P
def c_step(t):                                              # small steps on the spot while the body catches up with the aim
    P = Pose(); stance(P, .05, .06, 1.15); P.off.x = wave(t) * .02 * K
    for s, ph in (("l", 0), ("r", .5)): u = (t + ph) % 1; z = max(0, math.sin(2 * math.pi * u)) * .055; a = ANK[s]; P.leg(s, Vector((a.x * 1.1, a.y + (-.05 if s == "l" else .05) * K, a.z + z * K)), -z * 260, 6 if s == "l" else -10)
    return P
# ---------- torso
S_ = SIDE["r"]; GRIP = Matrix((S_["t"].cross(-S_["d"]), -S_["d"], S_["t"])).transposed().to_4x4(); GRIP.translation = HEAD("hand_r").lerp(HEAD("middle_01_r"), .82) + S_["palm"] * .030 * K      # same socket as the export tail makes
def hold(P, x, f, u, pitch, roll=0, yaw=0, left=True):
    """two-handed pistol grip; f forward and u up from the chest joint, barrel pitched / rolled / yawed in degrees"""
    R = Quaternion(Z, math.radians(yaw)) @ Quaternion(X, math.radians(-pitch)) @ Quaternion(-Y, math.radians(roll)); d, tt = R @ FWD, R @ Z; c = P.fk("spine_03").to_translation(); w = c + Vector((x, -f, u)) * K
    P.curl("r", 62, 30, 38); P.arm("r", w, d, tt, Vector((-.75, .15, -1)))
    if left: P.curl("l", 58, 20); P.arm("l", *grip_l(w, R))
    return w, R
def grip_l(w, R): return w + R @ Vector((.070, .005, -.045)) * K, R @ (FWD + Vector((-.75, 0, .12))), R @ (Z + Vector((-.3, 0, 0))), Vector((.8, .1, -1))
def torso(b=0): P = Pose(); P.q["spine_02"] = euler(3 + b * .6); P.q["neck_01"] = euler(-2 - b * .5); return P
def c_ready(t): b = wave(t); P = torso(b); hold(P, -.035, .335, .075 + .004 * b, -4, 0); return P
def c_aim(t): b = wave(t); P = torso(b * .5); hold(P, -.015, .49, .195 + .002 * b, 0); return P
def c_kick(t): P = torso(); P.q["spine_02"] = euler(-1); hold(P, -.015, .435, .235, 15); return P
# magazine path in the gun's own space, copied from rig_export.py (cm: right, forward, up; time in seconds)
MAG = [(.45, (0, -13.6, -41.8)), (.567, (-7, -11, -27)), (.767, (-.9, -4.1, -12.6)), (.867, (0, -3.15, -9.7)), (.983, (0, -.5, -1.5)), (1.033, (0, 0, 0)), (9, (0, 0, 0))]
def c_reload(empty):
    D = (108 if empty else 92) / 60; back = (1.38, 1.76) if empty else (1.16, 1.48)
    def f(t):
        T = t * D; k = ss(0, .21, T) * (1 - ss(*back, T)); P = torso(); P.q["neck_01"] = euler(-2 + 17 * k, 0, 5 * k); bump = ss(.98, 1.03, T) * (1 - ss(1.03, 1.16, T)); rel = (ss(1.27, 1.32, T) * (1 - ss(1.32, 1.46, T))) if empty else 0
        w, R = hold(P, -.035 - .020 * k, .335 - .015 * k, .075 + .075 * k + .022 * bump - .010 * rel, -4 + 27 * k - 7 * rel + 4 * bump, 24 * k, 8 * k, False)
        G = P.fk("hand_r") @ REST["hand_r"].inverted() @ GRIP; gun = lambda x, y, z: G @ Vector((-x * .01, -y * .01 - .030, z * .01 + .062))
        a = [(q, Vector(v)) for q, v in MAG]; off = next(p + (q - p) * ss(u, v, T) for (u, p), (v, q) in zip(a, a[1:]) if T <= v) if T > .45 else a[0][1]
        gd = (R @ Vector((-.80, -.35, .50))).normalized(); gt = R @ Vector((-.1, -1, .1)); carry = gun(*(Vector((0, -5.2, -11.2)) + off)) - gd * .080 * K - (R @ Z) * .024 * K      # palm under the magazine floor plate
        hip = P.fk("pelvis").to_translation() + Vector((.185, -.085, .045)) * K; g = grip_l(w, R)
        a1, a2 = ss(.03, .32, T), ss(.44, .72, T); a3 = ss(1.10, 1.30, T); mixv = lambda A, B, u: A + (B - A) * u
        pos = mixv(mixv(mixv(g[0], hip, a1), carry, a2), g[0], a3); pos += Vector((.05, -.05, 0)) * K * math.sin(math.pi * a1) * (1 - a2)
        d = mixv(mixv(mixv(g[1], Vector((-.25, .15, -1)), a1), gd, a2), g[1], a3); tt = mixv(mixv(mixv(g[2], Vector((-.2, -1, .1)), a1), gt, a2), g[2], a3)
        P.curl("l", 58 - 14 * a1 * (1 - a3), 20); P.arm("l", pos, d, tt, Vector((.9, .35, -.8))); return P
    return f
CLIPS = {"Ready": (c_ready, 2.6, 1), "Aim": (c_aim, 2.2, 1), "Kick": (c_kick, .1, 0), "ReloadTac": (c_reload(False), 92 / 60, 0), "ReloadEmpty": (c_reload(True), 1.8, 0),
         "Stand": (c_stand, 2.6, 1), "Crouch": (c_crouch, 2.6, 1), "Step": (c_step, .6, 1), "DieBack": (lambda t: fall(t, True), 1.15, 0), "DieFwd": (lambda t: fall(t, False), 1.15, 0)}
for g, T_ in (("Run", .70), ("Walk", .80), ("Cr", .80)):
    for d in "FLR": CLIPS[g + d] = (legs(g, d), T_, 1)
    print("DONE metres per cycle", g, round(2 * GAIT[g][0] * K / GAIT[g][1], 4))

if _user:                                                   # contact sheet: torso clips stand on Stand legs
    _all = CLIPS; pick_ = [("Ready", 0), ("Aim", 0), ("Kick", 0), ("ReloadTac", .2), ("ReloadTac", .42), ("ReloadTac", .60), ("ReloadTac", .70), ("Stand", 0), ("Crouch", 0), ("RunF", .05), ("RunF", .3), ("RunR", .05), ("RunR", .3), ("RunR", .55), ("RunL", .05), ("WalkF", .1), ("CrF", .1), ("CrR", .3), ("Step", .2), ("DieBack", 1), ("DieFwd", 1)]
    low = {"pelvis", *(f"{b}_{s}" for b in ("thigh", "calf", "foot", "ball") for s in "lr")}
    class Both:                                             # quick stand-in for the layering done in the game
        def __init__(s, up, lo): s.u, s.l = up.basis(), lo.basis()
        def basis(s): return {n: s.l[n] if n in low else s.u[n] for n in s.u}
    for i, a in enumerate(((-3, -4, 4), (4, -2, 3), (0, 4, 4))):
        li = bpy.data.lights.new("l", "AREA"); li.energy, li.size = (320, 160, 260)[i], 3; o = bpy.data.objects.new("l", li); o.location = a; o.rotation_euler = (Vector((0, 0, 1)) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    exec(compile(_cut("FPS = 30;", "\nif len(args) > 1:"), _f, "exec"))
    gz = bpy.data.objects.new("gun", bpy.data.meshes.new("gun")); b_ = bmesh.new(); bmesh.ops.create_cube(b_, size=1, matrix=Matrix.Translation((0, -.07, .07)) @ Matrix.Diagonal((.025, .19, .03, 1))); bmesh.ops.create_cube(b_, size=1, matrix=Matrix.Translation((0, 0, 0)) @ Matrix.Diagonal((.025, .04, .12, 1))); b_.to_mesh(gz.data); b_.free(); sc.collection.objects.link(gz); gz.parent = sock
    sc.world = bpy.data.worlds.new("w"); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 300, 400; n = 0
    if "big" in _user:
        sc.render.resolution_x, sc.render.resolution_y = 700, 900; cam.data.lens = 60; pick_ = [("Ready", 0), ("Aim", 0), ("ReloadTac", .62)]
    for nm, t in pick_:
        fn = CLIPS[nm][0]; P = fn(t); apply_pose(P if nm.startswith("Die") else Both(P, c_stand(0)) if nm in ("Ready", "Aim", "Kick", "ReloadTac") else Both(c_ready(0), P))
        for loc in ((2.6, -3.6, 1.5), (-1.6, 4.0, 1.9)):
            cam.location = loc; cam.rotation_euler = (Vector((0, 0, .85)) - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = _user[0].replace(".png", f"_{n:02d}.png"); bpy.ops.render.render(write_still=True); n += 1
    print("DONE preview", n); sys.exit(0)
exec(compile(_cut("FPS = 30;", None), _f, "exec"))
