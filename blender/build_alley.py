"""The way home from Hanbit station exit 2: the street beyond plan y = 13, then an alley (Hanbit-ro 12-gil) with a bend and a stair at the end.
Same plan axes as build_exit.py: metres, Z up, street = 0. Continues that map; nothing in it is changed.
./run.sh build_alley --factory-startup [lightmap_px] [samples] [nobake]
Out: demo/alley.glb  (Alley = lightmapped, Props + Decals = light per vertex in _LM, Cables = unlit), build/alley/lm.npy, demo/src/alley_data.json"""
import bpy, bmesh, math, os, sys, json, time, random
import numpy as np
from mathutils import Vector, Matrix
from contextlib import contextmanager
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PX = int(args[0]) if args else 2048; SPP = int(args[1]) if len(args) > 1 else 128; BAKE = "nobake" not in args
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TX = ROOT + "/build/alley/tex/"; random.seed(12); U = random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
AT = json.load(open(TX + "atlas.json"))
# name: (bake colour, own texture set, tile metres, roughness, metallic). paver/asphalt/granite/steel borrow the exit map's textures at run time.
M = dict(paver=((.33, .31, .29), None, 1.2, .6, 0), asphalt=((.09, .09, .09), None, 2.0, .6, 0), granite=((.5, .49, .47), None, 1.2, .5, 0), steel=((.55, .56, .57), None, 1.0, .35, 1),
         alley=((.10, .10, .098), "alley", 4.0, .7, 0), conc=((.42, .41, .39), "conc", 2.4, .85, 0), stucco=((.66, .62, .54), "stucco", 2.4, .9, 0), stuccog=((.40, .44, .42), "stucco", 2.4, .9, 0), brick2=((.36, .16, .11), "brick2", 1.14, .85, 0), brick3=((.42, .30, .22), "brick2", 1.14, .85, 0),
         alu=((.70, .70, .68), None, 1, .4, 0), bronze=((.10, .08, .07), None, 1, .4, .5), dark=((.05, .055, .06), None, 1, .45, .6), dwin=((.02, .025, .03), None, 1, .06, 0), glass=((.8, .85, .85), None, 1, .05, 0), white=((.75, .75, .72), None, 1, .5, 0), ftile=((.5, .49, .46), None, 1, .3, 0), inner=((.50, .40, .28), None, 1, .7, 0),
         yellow=((.72, .48, .04), None, 1, .5, 0), paint=((.70, .70, .66), None, 1, .7, 0), orange=((.80, .22, .03), None, 1, .45, 0), gate=((.06, .20, .16), None, 1, .45, .3), red=((.55, .05, .04), None, 1, .4, 0), blue=((.05, .22, .50), None, 1, .4, 0), rust=((.20, .10, .06), None, 1, .8, .3), onggi=((.13, .06, .035), None, 1, .25, 0), leaf=((.10, .28, .06), None, 1, .6, 0), wood=((.30, .17, .09), None, 1, .7, 0), foam=((.80, .80, .78), None, 1, .9, 0), mirror=((.6, .6, .6), None, 1, .02, 1),
         print=((.55, .52, .46), "signs", 1, .55, 0), sign=((0, 0, 0), "signs", 1, .4, 0), lamp=((1, 1, 1), None, 1, .5, 0), shoplamp=((1, 1, 1), None, 1, .5, 0), warm=((1, 1, 1), None, 1, .5, 0), redlamp=((1, .1, .1), None, 1, .5, 0))
EM = dict(sign=3.4, lamp=(1, .95, .86, 34), shoplamp=(1, .90, .74, 16), warm=(1, .80, .56, 150), redlamp=(1, .05, .03, 12))
MAT = {}
def new_mat(k):
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def image(p, srgb=True): im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; return im
def teximg(nt, p, srgb=True, uv=None):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(p, srgb)
    if uv: u = nt.nodes.new("ShaderNodeUVMap"); u.uv_map = uv; nt.links.new(u.outputs[0], t.inputs[0])
    return t
for k, (c, *_r) in M.items():                                # bake look: plain diffuse + lamps; signs glow with their own picture
    m, nt, o = new_mat(k)
    if k == "sign": e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(teximg(nt, TX + "signs.png", uv="UVMap").outputs[0], e.inputs[0]); e.inputs[1].default_value = EM[k]
    elif k in EM: e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*EM[k][:3], 1); e.inputs[1].default_value = EM[k][3]
    elif k == "glass": e = nt.nodes.new("ShaderNodeBsdfTransparent"); e.inputs[0].default_value = (.90, .94, .94, 1)
    else: e = nt.nodes.new("ShaderNodeBsdfDiffuse"); e.inputs[0].default_value = (*c, 1)
    nt.links.new(e.outputs[0], o.inputs[0]); MAT[k] = m

# ================================================================ helpers. Everything is written in the frame on top of MTX:
# at a facade, x runs along the wall, y points out of the wall towards you, z is up.
MTX = [Matrix()]; PARTS, SOLID, PH, DEC, WIRES = [], [], [], [], []
@contextmanager
def at(x=0, y=0, z=0, rot=0): MTX.append(MTX[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, "Z")); yield; MTX.pop()
def add(bm, mat, bev=0, seg=1, cell=None):
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .6], offset=bev, segments=seg, affect="EDGES", profile=.5, clamp_overlap=True)
    bm.transform(MTX[-1]); me = bpy.data.meshes.new(mat); bm.to_mesh(me); bm.free(); PARTS.append((me, mat, cell))
def solid(x0, x1, y0, y1, z0, z1):
    P = [MTX[-1] @ Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; SOLID.append([round(f(p[i] for p in P), 3) for i in range(3) for f in (min, max)])
def box(x0, x1, y0, y1, z0, z1, mat, bev=0, seg=1, s=False, drop=""):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
    if drop:
        bm.normal_update(); D = {"-z": (0, 0, -1), "+z": (0, 0, 1), "-x": (-1, 0, 0), "+x": (1, 0, 0), "-y": (0, -1, 0), "+y": (0, 1, 0)}
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(f.normal.dot(Vector(D[d])) > .9 for d in drop.split())], context="FACES")
    if s: solid(x0, x1, y0, y1, z0, z1)
    add(bm, mat, bev, seg)
def poly(P, n, mat):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in P]); bm.normal_update()
    if f.normal.dot(Vector(n)) < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    add(bm, mat)
def corners(c, n, w, h, up=(0, 0, 1)):
    n = Vector(n).normalized(); r = (-n).cross(Vector(up)).normalized(); u = r.cross(-n); c = Vector(c); return [c + r * a * w / 2 + u * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
def pic(c, w, h, cell, mat="sign", n=(0, 1, 0), up=(0, 0, 1)): bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in corners(c, n, w, h, up)]); add(bm, mat, cell=cell)
def decal(c, w, h, cell, n=(0, 1, 0), up=(0, 0, 1)): c = Vector(c) + Vector(n) * .006; DEC.append(([MTX[-1] @ p for p in corners(c, n, w, h, up)], cell))
def rings(P, r, n, cap=True):
    bm = bmesh.new(); P = [Vector(p) for p in P]; R = []; up = None; rr = r if isinstance(r, (list, tuple)) else [r] * len(P)
    for i, p in enumerate(P):
        a = P[min(i + 1, len(P) - 1)] - p; b = p - P[max(i - 1, 0)]; t = ((a.normalized() if a.length else b.normalized()) + (b.normalized() if b.length else a.normalized())).normalized()
        if up is None: up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized(); s = t.cross(up); d = (a if a.length else b).normalized(); k = 1 / max(.6, abs(t.dot(d)))
        R.append([bm.verts.new(p + (up * math.cos(q) + s * math.sin(q)) * rr[i] * k) for q in (2 * math.pi * j / n for j in range(n))])
    for a, b in zip(R, R[1:]):
        for j in range(n): bm.faces.new((a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]))
    if cap: bm.faces.new(R[0]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def tube(P, r, mat="steel", n=8): add(rings(P, r, n), mat)
def turn(x, y, prof, mat, n=20):                              # lathe: prof = [(radius, z)...] bottom to top
    bm = bmesh.new(); R = [[bm.verts.new((x + max(r, .001) * math.cos(q), y + max(r, .001) * math.sin(q), z)) for q in (2 * math.pi * j / n for j in range(n))] for r, z in prof]
    for a, b in zip(R, R[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); add(bm, mat)
def fillet(P, r, k=3):
    P = [Vector(p) for p in P]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]): u, v = (a - b).normalized(), (c - b).normalized(); p, q = b + u * r, b + v * r; out += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in (i / k for i in range(k + 1))]
    return out + [P[-1]]
def ph(name, x, y, z=0, rot=0, s=1): PH.append((name, MTX[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, "Z") @ Matrix.Scale(s, 4)))
W3 = lambda *p: MTX[-1] @ Vector(p)                          # local point -> plan
def wire(a, b, sag, r=.008): WIRES.append((Vector(a), Vector(b), sag, r))

# ================================================================ building kit
def wall(w, z0, z1, ops, mat, d=.14, x0=0):
    """flat wall in the plane y = 0 with real holes; ops = (x0, x1, z0, z1[, depth])"""
    xs = sorted({x0, x0 + w, *(o[0] for o in ops), *(o[1] for o in ops)}); zs = sorted({z0, z1, *(o[2] for o in ops), *(o[3] for o in ops)}); xs = [x for x in xs if x0 <= x <= x0 + w]; zs = [z for z in zs if z0 <= z <= z1]
    bm = bmesh.new(); V = {}; v = lambda x, y, z: V.setdefault((round(x, 4), round(y, 4), round(z, 4)), None) or V.__setitem__((round(x, 4), round(y, 4), round(z, 4)), bm.verts.new((x, y, z))) or V[(round(x, 4), round(y, 4), round(z, 4))]
    for a, b in zip(xs, xs[1:]):
        for c, e in zip(zs, zs[1:]):
            if any(o[0] < (a + b) / 2 < o[1] and o[2] < (c + e) / 2 < o[3] for o in ops): continue
            bm.faces.new((v(b, 0, c), v(a, 0, c), v(a, 0, e), v(b, 0, e)))
    add(bm, mat)
    for o in ops:
        a, b, c, e = o[:4]; k = -(o[4] if len(o) > 4 else d)
        poly([(a, 0, c), (a, k, c), (a, k, e), (a, 0, e)], (1, 0, 0), mat); poly([(b, 0, c), (b, k, c), (b, k, e), (b, 0, e)], (-1, 0, 0), mat); poly([(a, 0, e), (b, 0, e), (b, k, e), (a, k, e)], (0, 0, -1), mat)
        if c > z0 + .01: poly([(a, 0, c), (b, 0, c), (b, k, c), (a, k, c)], (0, 0, 1), "conc")
def window(o, lit=None, bars=False, frame="alu", d=.14):
    a, b, c, e = o[:4]; y = -d + .01; f = .05
    for p in ((a, b, c, c + f), (a, b, e - f, e), (a, a + f, c + f, e - f), (b - f, b, c + f, e - f), ((a + b) / 2 - .03, (a + b) / 2 + .03, c + f, e - f)): box(p[0], p[1], y, y + .06, p[2], p[3], frame, drop="-y")
    w, h = b - a - 2 * f, e - c - 2 * f
    if lit: pic(((a + b) / 2, y + .02, (c + e) / 2), w, h, lit)
    else: poly([(a + f, y + .02, c + f), (b - f, y + .02, c + f), (b - f, y + .02, e - f), (a + f, y + .02, e - f)], (0, 1, 0), "dwin")
    box(a - .05, b + .05, -.02, .07, c - .07, c, "conc", drop="-y")
    if random.random() < .6: decal(((a + b) / 2, 0, c - .52), w + .1, .9, f"leak{random.randrange(2)}")
    if bars:                                                  # steel safety cage, as on every ground floor
        for z in (c + .02, (c + e) / 2, e - .02): tube([(a - .02, 0, z), (a - .02, .13, z), (b + .02, .13, z), (b + .02, 0, z)], .009, bars, 4)
        for x in np.arange(a + .03, b, .115): tube([(x, .13, c), (x, .13, e)], .007, bars, 4)
def shell(w, h, depth, mat, left=True, right=True, sol=True):           # sides, roof and parapet behind a facade
    if left: poly([(0, 0, 0), (0, -depth, 0), (0, -depth, h), (0, 0, h)], (-1, 0, 0), mat)
    if right: poly([(w, 0, 0), (w, -depth, 0), (w, -depth, h), (w, 0, h)], (1, 0, 0), mat)
    poly([(0, 0, h - .5), (w, 0, h - .5), (w, -depth, h - .5), (0, -depth, h - .5)], (0, 0, 1), "conc"); box(-.03, w + .03, -.22, .05, h - .02, h + .07, "conc")
    if sol: solid(0, w, -1.2, 0, 0, h)
def band(w, z): box(0, w, 0, .05, z - .09, z + .09, "conc", drop="-y")
def gas(x, tops, w0=None):                                    # yellow gas riser with a meter per floor
    tube([(x, .07, .12), (x, .07, tops[-1])], .021, "yellow", 8)
    for z in tops: tube(fillet([(x, .07, z), (x + .22, .07, z), (x + .22, .07, z - .16)], .05), .014, "yellow", 6); box(x + .10, x + .34, .02, .17, z - .42, z - .16, "white", .012); box(x + .13, x + .31, .17, .176, z - .27, z - .20, "dark", drop="-y")
    for z in np.arange(.8, tops[-1], 1.5): box(x - .03, x + .03, 0, .09, z, z + .025, "steel")
def drainpipe(x, h, m="alu"): tube([(x, .08, .06), (x, .08, h - .3)], .042, m, 10); [box(x - .055, x + .055, 0, .13, z, z + .03, "steel") for z in np.arange(.6, h - .5, 1.9)]
def ac(x, z, rusty=False):                                    # wall bracket + outdoor unit + insulated pipe
    ph("acr" if rusty else "ac", x, .34, z, 180)
    for s in (-.27, .27): box(x + s - .015, x + s + .015, 0, .52, z + .27, z + .30, "steel"); tube([(x + s, .02, z - .02), (x + s, .46, z + .27)], .010, "steel", 5)
    tube(fillet([(x + .40, .30, z + .5), (x + .52, .22, z + .5), (x + .52, .05, z + .45), (x + .52, .05, z - U(.3, .7)), (x + .52, -.02, z - .9)], .08), .024, "foam", 7)
def meters(x, z, n=2):
    for i in range(n): box(x + i * .30, x + i * .30 + .26, 0, .11, z, z + .33, "white", .008, drop="-y"); pic((x + i * .30 + .13, .114, z + .165), .22, .28, "meter", "print")
    tube([(x + .13, .05, z + .33), (x + .13, .05, z + 2.4)], .017, "dark", 6)
def entry(x, name, no, z=0):
    """recessed villa door with a lit stair hall behind; call wall() with (x, x+1.5, z, z+2.4, .75)"""
    y = -.75; a, b = x, x + 1.5; pic(((a + b) / 2, y - .05, z + 1.2), 1.5, 2.4, "hall")
    for p in ((a, a + .07), (b - .07, b), ((a + b) / 2 - .05, (a + b) / 2 + .05)): box(p[0], p[1], y, y + .05, z, z + 2.4, "bronze")
    for q in ((z, z + .12), (z + 2.05, z + 2.12), (z + 2.33, z + 2.4)): box(a, b, y, y + .05, q[0], q[1], "bronze")
    for s in (-.13, .13): tube([((a + b) / 2 + s, y + .10, z + .9), ((a + b) / 2 + s, y + .10, z + 1.35)], .014, "steel", 8)
    poly([(a, 0, z + .005), (b, 0, z + .005), (b, y, z + .005), (a, y, z + .005)], (0, 0, 1), "granite"); poly([(a, y + .03, z + .1), (b, y + .03, z + .1), (b, y + .03, z + 2.35), (a, y + .03, z + 2.35)], (0, 1, 0), "glass")
    box(a - .25, b + .25, 0, .80, z + 2.55, z + 2.68, "conc", .01); box((a + b) / 2 - .16, (a + b) / 2 + .16, .22, .54, z + 2.515, z + 2.55, "lamp")
    box(a - .1, b + .1, .80, .83, z + 2.52, z + 2.86, "dark"); pic(((a + b) / 2, .836, z + 2.69), 1.22, .32, name); box(b + .10, b + .28, 0, .03, z + 1.25, z + 1.53, "dark"); pic((b + .19, .034, z + 1.39), .16, .25, "buttons", "print"); pic((b + .45, .012, z + 1.75), .24, .24, no, "print")
def shopfront(a, b, inside, sign, sw, h=2.45, d=1.35, col="alu"):
    """open shop between x = a and b; wall() needs a hole (a, b, 0, h, .12)"""
    w = b - a; m = (a + b) / 2
    pic((m, -d, h / 2), w, h, inside); poly([(a, 0, .02), (b, 0, .02), (b, -d, .02), (a, -d, .02)], (0, 0, 1), "ftile"); poly([(a, 0, h), (b, 0, h), (b, -d, h), (a, -d, h)], (0, 0, -1), "inner")
    poly([(a, -.1, 0), (a, -d, 0), (a, -d, h), (a, -.1, h)], (1, 0, 0), "inner"); poly([(b, -.1, 0), (b, -d, 0), (b, -d, h), (b, -.1, h)], (-1, 0, 0), "inner")
    for x in np.linspace(a, b, max(2, int(w / 1.5)) + 1)[:-1] + w / max(2, int(w / 1.5)) / 2: box(x - .05, x + .05, -.95, -.55, h - .05, h, "shoplamp")
    n = max(2, round(w / 1.05))
    for x in np.linspace(a, b - .055, n + 1): box(x, x + .055, -.11, -.05, 0, h, col)
    for z0, z1 in ((0, .09), (h - .42, h - .36), (h - .06, h)): box(a, b, -.11, -.05, z0, z1, col)
    poly([(a, -.08, .09), (b, -.08, .09), (b, -.08, h), (a, -.08, h)], (0, 1, 0), "glass")
    sh = sw * 230 / 1500; box(m - sw / 2 - .05, m + sw / 2 + .05, 0, .22, h + .18, h + .28 + sh, "dark", .01); pic((m, .226, h + .23 + sh / 2), sw, sh, sign)
STORE = {}
def store(w, h):
    """convenience store you can walk into. u = x along the facade, v = depth behind it. Goods, door leaf and clerk are added by demo/src/store.js from STORE"""
    U0, U1, V0, V1, H, top = 1.0, 7.72, .14, 6.2, 2.6, 2.45; a, b, d0, d1 = 3.3, 7.6, 4.43, 5.45; B = lambda u0, u1, v0, v1, z0, z1, m, bev=0, **k: box(u0, u1, -v1, -v0, z0, z1, m, bev, **k)
    Q = lambda P, n, m: poly([(u, -v, z) for u, v, z in P], (n[0], -n[1], n[2]), m)
    Q([(U0, V0, .012), (U1, V0, .012), (U1, V1, .012), (U0, V1, .012)], (0, 0, 1), "ftile"); Q([(a, 0, .012), (b, 0, .012), (b, V0, .012), (a, V0, .012)], (0, 0, 1), "ftile"); Q([(U0, V0, H), (U1, V0, H), (U1, V1, H), (U0, V1, H)], (0, 0, -1), "paint")
    Q([(U0, V1, 0), (U1, V1, 0), (U1, V1, H), (U0, V1, H)], (0, -1, 0), "paint"); Q([(U0, V0, 0), (U0, V1, 0), (U0, V1, H), (U0, V0, H)], (1, 0, 0), "paint"); Q([(U1, V0, 0), (U1, V1, 0), (U1, V1, H), (U1, V0, H)], (-1, 0, 0), "paint")
    for u0, u1, z0 in ((U0, a, 0), (b, U1, 0), (a, b, top)): Q([(u0, V0, z0), (u1, V0, z0), (u1, V0, H), (u0, V0, H)], (0, 1, 0), "paint")
    for v in (1.1, 2.9, 4.6):
        for u in (2.1, 4.4, 6.6): B(u - .62, u + .62, v - .055, v + .055, H - .05, H - .002, "lamp", drop="+z"); [B(u - .66, u + .66, v + s * .075 - .012, v + s * .075 + .012, H - .075, H, "white") for s in (-1, 1)]
    # glass front with a sliding door in the second bay
    for x in (3.3, d0 - .055, d1, 6.52, b - .055): box(x, x + .055, -.11, -.05, 0, top, "steel")
    for x0, x1 in ((a, d0), (d1, b)):
        for z0, z1 in ((0, .09), (top - .42, top - .36), (top - .06, top)): box(x0, x1, -.11, -.05, z0, z1, "steel")
        poly([(x0, -.08, .09), (x1, -.08, .09), (x1, -.08, top), (x0, -.08, top)], (0, 1, 0), "glass")
    box(d0, d1, -.16, -.04, 2.06, 2.20, "steel", .01); box(d0, d1, -.11, -.05, top - .06, top, "steel"); poly([(d0, -.08, 2.2), (d1, -.08, 2.2), (d1, -.08, top), (d0, -.08, top)], (0, 1, 0), "glass"); B(4.3, 5.6, .35, 1.15, .012, .02, "dark")
    sh = 4.6 * 230 / 1500; m = (a + b) / 2; box(m - 2.35, m + 2.35, 0, .22, h_ + .18, h_ + .28 + sh, "dark", .01); pic((m, .226, h_ + .23 + sh / 2), 4.6, sh, "super")
    L = []; shelf = lambda kind, u0, u1, v0, v1, z, gap, face: L.append([kind, u0, u1, v0, v1, round(z, 3), gap, face])
    # open cooler along the back wall
    c0, c1 = 1.15, 7.55; B(c0, c1, 5.42, 6.18, 0, .34, "white", .015, drop="-z"); B(c0, c1, 6.12, 6.18, .34, 2.05, "white"); B(c0, c1, 5.55, 6.18, 2.0, 2.28, "white", .015); B(c0, c1, 5.40, 5.43, .22, .42, "dark"); B(c0 + .05, c1 - .05, 5.62, 5.66, 1.975, 2.0, "lamp", drop="+z")
    for u in np.linspace(c0, c1 - .04, 5): B(u, u + .04, 5.46, 6.18, .34, 2.0, "white")
    for i in range(4):
        z = .36 + i * .40; n = np.linspace(c0, c1 - .04, 5); B(c0, c1, 5.52 + (.05 if i else -.02), 6.12, z - .02, z, "white"); [shelf("cool" + str(i), round(x + .06, 3), round(y - .02, 3), 5.58 if i else 5.52, 6.10, z, .36, "v-") for x, y in zip(n, n[1:])]
    solid(c0 - .15, c1 + .17, -V1, -5.42, 0, 2.3)
    # double-sided shelf in the middle
    B(5.63, 5.67, 2.0, 4.4, .02, 1.42, "white"); B(5.25, 6.05, 2.0, 4.4, .02, .13, "white", .01)
    for v in (1.97, 4.40): B(5.25, 6.05, v, v + .03, .02, 1.42, "white", .008)
    for i, z in enumerate((.14, .56, .98)):
        if i: B(5.27, 6.03, 2.0, 4.4, z - .02, z, "white")
        shelf("midl" + str(i), 5.28, 5.62, 2.02, 4.38, z, .38, "u-"); shelf("midr" + str(i), 5.68, 6.02, 2.02, 4.38, z, .38, "u+")
    solid(5.25, 6.05, -4.43, -1.97, 0, 1.42)
    # wall shelf
    B(7.68, 7.71, 1.1, 5.2, .02, 2.0, "white"); B(7.30, 7.70, 1.1, 5.2, .02, .13, "white", .01)
    for v in (1.07, 3.13, 5.2): B(7.32, 7.70, v, v + .03, .02, 2.0, "white", .008)
    for i, z in enumerate((.14, .52, .90, 1.28, 1.66)):
        if i: B(7.33, 7.70, 1.1, 5.2, z - .02, z, "white")
        [shelf("wall" + str(i), 7.35, 7.67, v0, v1, z, .34, "u-") for v0, v1 in ((1.12, 3.11), (3.18, 5.18))]
    solid(7.30, U1, -5.23, -1.07, 0, 2.0)
    # counter, clerk's back shelf, register, microwave
    B(2.55, 3.15, .75, 3.1, .02, .90, "white", .015); B(2.50, 3.20, .70, 3.15, .90, .94, "bronze", .01); B(3.15, 3.16, .78, 3.07, .30, .62, "gate"); B(U0, 2.55, 3.04, 3.1, .02, .90, "white")
    B(2.62, 2.90, 1.98, 2.26, .94, .99, "dark", .01); B(2.74, 2.78, 2.10, 2.14, .99, 1.18, "dark"); B(2.86, 3.02, 2.42, 2.52, .94, 1.02, "dark", .01); B(U0 + .02, 1.42, .30, .80, .02, .95, "white", .01); B(U0 + .04, 1.40, .32, .78, .95, 1.24, "dark", .02)
    B(U0, U0 + .03, .95, 2.95, .9, 2.1, "white")
    for i, z in enumerate((.95, 1.33, 1.71)): B(U0, 1.30, .95, 2.95, z - .02, z, "white"); shelf("back" + str(i), 1.03, 1.29, .98, 2.92, z, .34, "u+")
    solid(U0, 3.20, -3.15, -V0, 0, .94); solid(U0, 2.6, -3.15, -V0, 0, 2.0)
    # ice cream chest
    B(1.1, 2.9, 3.75, 4.5, .02, .50, "white", .01)
    for q in ((1.1, 2.9, 3.75, 3.81), (1.1, 2.9, 4.44, 4.5), (1.1, 1.16, 3.81, 4.44), (2.84, 2.9, 3.81, 4.44)): B(*q, .50, .86, "white", .01)
    B(1.98, 2.02, 3.81, 4.44, .5, .84, "alu"); shelf("ice", 1.18, 1.96, 3.83, 4.42, .505, .3, "z+"); shelf("ice", 2.04, 2.82, 3.83, 4.42, .505, .3, "z+"); solid(1.0, 2.9, -4.5, -3.75, 0, .9)
    # window table with stools
    B(5.95, 7.55, .19, .56, .93, .97, "wood", .008); [tube([(u, -.37, .02), (u, -.37, .93)], .02, "steel") for u in (6.1, 7.4)]; solid(5.95, U1, -.56, -V0, 0, .97)
    for u in (6.4, 7.05): turn(u, -.84, [(.16, .02), (.16, .035), (.022, .05), (.022, .60), (.15, .62), (.16, .65), (.15, .67)], "dark"); solid(u - .15, u + .15, -.99, -.69, 0, .67)
    # what you bump into
    solid(0, d0, -V0, 0, 0, h); solid(d1, w, -V0, 0, 0, h); solid(d0, d1, -V0, 0, 2.06, h); solid(0, U0, -V1 - .2, 0, 0, h); solid(U1, w, -V1 - .2, 0, 0, h); solid(0, w, -V1 - .3, -V1, 0, h); solid(U0, U1, -V1, -V0, H, h)
    STORE.update(x=XW, y=22.6, u0=U0, u1=U1, v0=V0, v1=V1, h=H, door=[d0, d1, 2.06], counter=[2.50, 3.20, .70, 3.15, .94], shelves=L)
def blade(x, z, cell, w=.50, h=1.875):                        # sign that sticks out over the alley, lit on both sides
    box(x - .09, x + .09, .16, .22 + w, z - .03, z + h + .03, "dark"); [pic((x + s * .094, .19 + w / 2, z + h / 2), w - .02, h, cell, n=(s, 0, 0)) for s in (-1, 1)]; [tube([(x, 0, z + q), (x, .18, z + q)], .02, "dark", 6) for q in (.25, h - .25)]
def crates(x, y, n, rot=0):
    with at(x, y, 0, rot):
        for i in range(n): z = i * .29; box(-.22, .22, -.16, .16, z, z + .275, "gate", drop="-z"); [pic((0, s * .162, z + .138), .43, .26, "crate", "print", (0, s, 0)) for s in (-1, 1)]; [pic((s * .222, 0, z + .138), .31, .26, "crate", "print", (s, 0, 0)) for s in (-1, 1)]
        solid(-.22, .22, -.16, .16, 0, n * .29)
def carton(x, y, z=0, rot=0, s=1):
    with at(x, y, z, rot): a, b, c = .22 * s, .16 * s, .30 * s; box(-a, a, -b, b, 0, c, "wood", drop="-z"); [pic((0, q * (b + .002), c / 2), 2 * a, c, "carton", "print", (0, q, 0)) for q in (-1, 1)]; [pic((q * (a + .002), 0, c / 2), 2 * b, c, "carton", "print", (q, 0, 0)) for q in (-1, 1)]; pic((0, 0, c + .002), 2 * a, 2 * b, "carton", "print", (0, 0, 1), (0, 1, 0))
def planter(x, y, w=.62, rot=0):                              # styrofoam box with spring onions
    with at(x, y, 0, rot):
        box(-w / 2, w / 2, -.17, .17, 0, .24, "foam", .012, drop="-z"); box(-w / 2 + .03, w / 2 - .03, -.14, .14, .235, .245, "rust", drop="-z")
        for _ in range(int(w * 34)): a, b = U(-w / 2 + .05, w / 2 - .05), U(-.11, .11); h = U(.16, .36); tube([(a, b, .24), (a + U(-.03, .03), b + U(-.03, .03), .24 + h * .6), (a + U(-.10, .10), b + U(-.10, .10), .24 + h)], [.007, .006, .001], "leaf", 4)
def jar(x, y, s=1, z=0): turn(x, y, [(r * s, z + h * s) for r, h in ((.13, 0), (.20, .12), (.235, .28), (.22, .42), (.16, .52), (.17, .545), (.19, .55), (.18, .585), (.05, .61), (.035, .65))], "onggi", 18)
def table(x, y):
    turn(x, y, [(.20, 0), (.19, .03), (.04, .06), (.035, .66), (.10, .69), (.42, .70), (.42, .725)], "red", 24); solid(x - .3, x + .3, y - .3, y + .3, 0, .72)
def pole(x, y, a, lamp=True, tr=False, flyers=True):
    """12 m concrete utility pole; a = plan angle the lamp arm points to"""
    box(x - .24, x + .24, y - .24, y + .24, -.02, .02, "conc"); add(rings([(x, y, 0), (x, y, 9.6)], [.19, .125], 18), "conc"); solid(x - .17, x + .17, y - .17, y + .17, 0, 9)
    for i in range(6): add(rings([(x, y, .35 + i * .2), (x, y, .55 + i * .2)], [.1925 - i * .0014, .1912 - i * .0014], 18, False), "yellow" if i % 2 == 0 else "dark")
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    for z in (8.3, 9.1): box(x - .9 * abs(s) - .05, x + .9 * abs(s) + .05, y - .9 * abs(c) - .05, y + .9 * abs(c) + .05, z, z + .09, "steel"); [tube([(x + q * s, y + q * c, z + .09), (x + q * s, y + q * c, z + .24)], .035, "white", 8) for q in (-.8, -.4, .4, .8)]
    if tr: [turn(x + q * s + .30 * c, y + q * c + .30 * s, [(.22, 6.6), (.23, 6.65), (.23, 7.35), (.15, 7.45), (.05, 7.47)], "conc", 16) for q in (-.3, .3)]; box(x - .5 * abs(s) - .1, x + .5 * abs(s) + .1, y - .5 * abs(c) - .1, y + .5 * abs(c) + .1, 6.5, 6.6, "steel")
    for z, w in ((5.6, .30), (4.9, .22)): box(x - s * .1 - c * .2 - .12, x - s * .1 - c * .2 + .12, y - c * .1 - s * .2 - .12, y - c * .1 - s * .2 + .12, z, z + w + .15, "dark", .01)      # cable boxes
    if lamp: tube(fillet([(x, y, 5.55), (x + c * .5, y + s * .5, 5.85), (x + c * 1.15, y + s * 1.15, 5.9)], .2), .03, "steel", 8); e, f = x + c * 1.35, y + s * 1.35; p, q = (.30, .11) if abs(c) > .5 else (.11, .30); box(e - p, e + p, f - q, f + q, 5.87, 5.96, "dark", .015); box(e - p + .03, e + p - .03, f - q + .025, f + q - .025, 5.858, 5.872, "warm")
    if flyers:
        for i in range(4): t = math.radians(a + (-62, -20, 24, 70)[i] + U(-6, 6)); n = (math.cos(t), math.sin(t), 0); pic((x + n[0] * .187, y + n[1] * .187, U(1.75, 2.0)), .20, .27, f"fl{(i + int(abs(x))) % 6}", "print", n)
def trashbags(L): [ph("bag", x, y, 0, U(0, 360), U(.85, 1.15)) for x, y in L]

# ================================================================ ground
XW, XE, YS, YN, XR, YT = -28.6, -5.2, 14.6, 19.2, -24.2, 30.0; END, RISE, NST = 36.5, .16, 12; ZT = RISE * NST; TR = .30   # alley outline; stair at the end
box(-5.2, 4.6, 13, 23, -.1, 0, "paver", drop="-z -x +x -y +y"); box(4.6, 4.8, 13, 23, -.16, .004, "granite", drop="-z"); box(4.8, 11, 13, 23, -.3, -.15, "asphalt", drop="-z -x"); box(5.1, 5.22, 13, 23, -.151, -.148, "yellow", drop="-z"); box(8.0, 8.12, 16, 19, -.151, -.147, "paint", drop="-z")
box(-5.2, 4.6, 12.9, 13.1, -.02, .006, "granite", drop="-z")
poly([(XW, YS, 0), (XE, YS, 0), (XE, YN, 0), (XW, YN, 0)], (0, 0, 1), "alley"); poly([(XW, YN, 0), (XR, YN, 0), (XR, YT, 0), (XW, YT, 0)], (0, 0, 1), "alley")
for a, b, c, d in ((XW, XE, YS, YS + .34), (XR, XE, YN - .34, YN), (XW, XW + .34, YS + .34, YT), (XR - .34, XR, YN, YT)): box(a, b, c, d, -.02, .012, "conc", drop="-z")
box(XE - .12, XE + .08, YS, YN, -.02, .010, "granite", drop="-z")
for x, y in ((-10.5, YS + .17), (-19.6, YN - .17), (-26, YS + .17)):
    box(x - .30, x + .30, y - .15, y + .15, .010, .016, "dark"); [box(x + i * .075 - .012, x + i * .075 + .012, y - .13, y + .13, .012, .024, "steel") for i in range(-3, 4)]
for x, y in ((-7.4, 17.6), (-15.6, 16.6), (-26.3, 24.2)): ph("mhc", x, y, -.012, U(0, 360)); ph("mhf", x, y, -.028)
for i in range(9): box(-12.55 + (i % 2) * .0, -11.75, YS + .36 + i * .435, YS + .36 + (i + .5) * .435, .001, .006, "yellow" if i % 2 else "paint", drop="-z")     # speed-hump paint
decal((-9.0, 16.0, 0), 1.5, 1.5, "slow", (0, 0, 1), (-1, 0, 0)); decal((-20.4, 16.9, 0), .8, 1.75, "arrow", (0, 0, 1), (-1, 0, 0))
for x, y, s in ((-7.8, 15.6, 1.6), (-14.2, 17.9, 1.3), (-18.6, 15.7, 1.7), (-22.9, 17.9, 1.5), (-26.8, 21.5, 1.6), (-25.4, 27.2, 1.4)): decal((x, y, .008), s, s * .8, "oil", (0, 0, 1), (1, 0, 0))
for y in (15.35, 16.45, 18.35):                               # bollards keep cars out of the alley
    tube([(-4.75, y, 0), (-4.75, y, .82)], .055, "steel", 16); add(rings([(-4.75, y, .52), (-4.75, y, .66)], .057, 16, False), "yellow"); turn(-4.75, y, [(.056, .82), (.05, .85), (.02, .87)], "dark", 16); solid(-4.83, -4.67, y - .08, y + .08, 0, .85)

# ================================================================ south side, from the street inwards
F1 = 2.95
with at(-12.2, YS):                                           # S1 corner building: snack bar
    w, h = 7.0, 9.6; ops = [(.35, 4.75, 0, 2.45, .12), (5.35, 6.45, 0, 2.3, .12)] + [(x, x + 1.5, F1 + .95 + f * 2.9, F1 + 2.3 + f * 2.9) for f in (0, 1) for x in (.5, 2.7, 4.9)]
    wall(w, 0, h, ops, "stucco"); shell(w, h, 1.6, "stucco", right=False); shopfront(.35, 4.75, "in_bunsik", "bunsik", 4.5)
    for i, o in enumerate(ops[2:]): window(o, [None, "w3", None, "w1", None, None][i], frame="bronze")
    box(5.35, 6.45, -.12, -.06, 0, 2.3, "gate", drop="-y"); box(5.42, 6.38, -.06, -.045, .1, 2.2, "gate", .01); tube([(6.25, -.02, 1.0), (6.25, -.02, 1.2)], .012, "steel"); pic((5.9, -.04, 1.7), .5, .6, "fl4", "print")
    for x0, x1 in ((.25, 4.85),):                             # awning
        P = corners((2.55, .55, 2.44), (0, .35, 1), 4.7, 1.0, (0, -1, .35)); bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in P]); add(bm, "print", cell="awn_r"); [tube([(x, .02, 2.1), (x, .98, 2.28)], .012, "steel", 5) for x in (.3, 4.8)]
    band(w, F1 + .25); ac(6.35, 3.25); ac(1.35, 6.15, True); drainpipe(5.05, h); blade(6.75, 4.3, "b_hair"); decal((3.5, 0, .35), 7, .9, "grime"); pic((5.05, .02, 1.45), .56, .76, "menu", "print")
    crates(.02, .30, 4); crates(-.02, .72, 2, 8); ph("ext", 4.98, .22, 0, 180); ph("chair", 3.9, 1.05, 0, 200); ph("chair", 2.9, .75, 0, 160)
with at(XE, YS, 0, -90):                                      # its narrow street side
    wall(1.6, 0, 9.6, [], "stucco"); drainpipe(1.45, 9.4); pic((.8, .012, 2.6), 1.2, .375, "road1", "print"); pic((.8, .012, 2.0), .24, .24, "no3", "print"); box(-.03, 1.63, -.2, .05, 9.58, 9.67, "conc")
with at(-20.2, YS):                                           # S2 brick villa
    w, h = 8.0, 9.7; g = [(.6, 2.1, 1.0, 2.2), (5.6, 7.1, 1.0, 2.2)]; up = [(x, x + 1.5, F1 + .9 + f * 2.9, F1 + 2.25 + f * 2.9) for f in (0, 1) for x in (.6, 3.25, 5.6)]
    wall(w, 0, h, [(3.25, 4.75, 0, 2.4, .75)] + g + up, "brick2"); shell(w, h, 1.6, "brick2"); entry(3.25, "v1", "no7")
    window(g[0], "w1", "steel"); window(g[1], None, "steel"); [window(o, L_) for o, L_ in zip(up, (None, "w5", "w2", "w4", None, None))]; band(w, F1 + .1); band(w, F1 + 3.0)
    gas(2.45, (2.75, 5.6, 8.4)); drainpipe(7.8, h); ac(6.35, F1 + 3.2 - 2.9, False); ac(1.35, 6.15, True); meters(5.02, 1.2); pic((2.75, .012, 1.3), .0001, .0001, "meter", "print")
    box(2.45, 3.10, 0, .10, 1.02, 1.50, "alu", .006) if False else None; box(5.0, 5.52, 0, .02, 1.75, 1.76, "steel")
    decal((4, 0, .35), 8, .9, "grime"); decal((1.4, 0, .62), 1.5, .5, "tag1"); planter(1.0, .24, .8); planter(1.85, .24, .6); planter(6.4, .25, .9)
with at(XW, YS):                                              # S3 old house behind a block wall
    w = 8.4; wall(w, 0, 2.35, [(5.2, 6.9, 0, 2.2, .2)], "conc", d=.2); box(0, 5.1, -.24, .05, 2.35, 2.45, "granite"); box(7.0, w, -.24, .05, 2.35, 2.45, "granite"); solid(0, w, -.4, 0, 0, 3)
    for i in range(18): tube([(.15 + i * .27, -.1, 2.44), (.15 + i * .27, -.1, 2.62)], [.012, .002], "steel", 4)
    box(5.2, 6.9, -.16, -.10, .05, 2.15, "gate", drop="-y"); [box(5.27 + i * .84, 5.98 + i * .84, -.10, -.075, .15, 1.3, "gate", .01) for i in (0, 1)]; [tube([(5.27 + i * .118, -.08, 1.42), (5.27 + i * .118, -.08, 2.08)], .008, "gate", 4) for i in range(14)]; tube([(5.98, -.05, 1.0), (5.98, -.05, 1.2)], .014, "steel"); box(5.0, 7.1, -.5, .25, 2.3, 2.42, "conc", .01); pic((7.25, .012, 1.7), .24, .24, "no11", "print")
    box(6.95, 7.15, 0, .16, 1.95, 2.13, "dark"); box(6.98, 7.12, .02, .14, 1.94, 1.95, "lamp")
    with at(0, -1.7): o = [(1.0, 2.6, 2.7, 3.5), (5.0, 6.6, 2.7, 3.5)]; wall(w, 0, 4.1, o, "stuccog"); window(o[0], "w3"); window(o[1]); box(-.1, w, -4, .45, 4.1, 4.28, "conc", .02); box(0, w, .3, .34, 4.28, 4.9, "steel") if False else [tube([(x, .32, 4.28), (x, .32, 5.0)], .014, "steel", 5) for x in np.arange(.1, w, .7)]; tube([(0, .32, 5.0), (w, .32, 5.0)], .02, "steel", 6); tube([(0, .32, 4.65), (w, .32, 4.65)], .014, "steel", 6)
    turn(6.3, -2.9, [(.75, 4.3), (.82, 4.5), (.82, 5.7), (.6, 5.95), (.25, 6.02), (.22, 6.1)], "blue", 26); [jar(x, -2.1, s, 4.28) for x, s in ((1.2, 1.1), (1.75, .9), (2.3, 1.2))]
    decal((2.4, 0, 1.25), 2.3, 1.0, "tag2"); decal((2.6, 0, .40), 5.1, .9, "grime"); decal((3.9, 0, 1.95), 2.0, .8, "leak0"); planter(4.6, .24, .7); jar(4.0, .32, .8); jar(7.8, .33, 1.0)

# ================================================================ north side, seen from the alley (x runs from the street side inwards after the 180 turn)
with at(XE, YN, 0, 180):                                      # N1 corner: chicken place, shut for the night
    w, h = 6.0, 6.9; o = [(.54, 1.58, 0, 2.36, .16), (2.5, 4.0, 1.0, 2.1)] + [(x, x + 1.5, 3.9, 5.25) for x in (.5, 2.4, 4.3)]
    wall(w, 0, h, o, "stuccog"); shell(w, h, 3.8, "stuccog", left=False); ph("shutg", 1.06, -.12, 0, 180); box(.4, 1.72, -.30, -.27, 0, 2.5, "dark"); box(.4, 1.72, -.30, 0, -.02, .012, "conc", drop="-z"); window(o[1], None, "dark"); window(o[2]); window(o[3], "w6"); window(o[4]); band(w, 3.2)
    ac(4.75, 1.9, True); ac(1.3, 2.85); drainpipe(5.8, h); blade(.35, 3.45, "b_song"); decal((4.6, 0, .4), 2.8, .9, "grime"); box(2.4, 4.1, 0, .09, 2.45, 2.98, "dark"); pic((3.25, .094, 2.715), 1.5, .48, "motel")
    pic((2.05, .012, 1.55), .42, .56, "trash", "print"); trashbags([(4.6, .45), (5.1, .38), (4.9, .85), (5.45, .55)]); carton(4.15, .35, 0, 12); carton(4.18, .36, .30, -8, .85); carton(3.7, .30, 0, -20, .9); solid(3.9, 5.7, 0, .8, 0, .5)
with at(XE, 23, 0, -90):                                      # N1 street front, two roller shutters and the unlit sign
    w = 3.8; wall(w, 0, 6.9, [(.45, 3.35, 0, 2.36, .16), (.5, 1.7, 3.9, 5.25), (2.1, 3.3, 3.9, 5.25)], "stuccog"); [ph("shut", .98 + i * 1.08, -.12, 0, 180, 1) for i in range(2)]; box(2.58, 3.35, -.16, -.05, 0, 2.4, "conc"); box(.3, 3.5, -.30, -.27, 0, 2.5, "dark"); box(.3, 3.5, -.30, 0, -.02, .012, "conc", drop="-z"); window((.5, 1.7, 3.9, 5.25)); window((2.1, 3.3, 3.9, 5.25), "w1"); box(.25, 3.55, 0, .2, 2.6, 3.25, "dark", .01); pic((1.9, .206, 2.925), 3.1, .594, "hof", "print"); box(-.03, w + .03, -.2, .05, 6.88, 6.97, "conc"); solid(0, w, -1, 0, 0, 6)
with at(-11.2, YN, 0, 180):                                   # N2 laundry, still open
    w, h = 6.0, 9.4; o = [(.4, 4.4, 0, 2.45, .12), (4.85, 5.65, 0, 2.1, .12)] + [(x, x + 1.4, F1 + 1.0 + f * 2.9, F1 + 2.3 + f * 2.9) for f in (0, 1) for x in (.5, 2.4, 4.2)]
    wall(w, 0, h, o, "brick3"); shell(w, h, 1.6, "brick3"); shopfront(.4, 4.4, "in_laundry", "laundry", 4.1); [window(q, L_, frame="bronze") for q, L_ in zip(o[2:], (None, "w2", None, None, None, "w3"))]; band(w, F1 + .3)
    box(4.85, 5.65, -.12, -.06, 0, 2.1, "bronze", drop="-y"); pic((5.25, -.05, 1.5), .3, .4, "fl1", "print"); gas(4.62, (2.8, 5.7, 8.3)); ac(5.35, 3.15); ac(3.1, 6.2); drainpipe(.12, h); blade(5.75, 5.6, "b_tarot", .42, 1.575); meters(4.9, 2.25, 2); decal((3, 0, .32), 6, .8, "grime")
    ph("chair", 4.75, .55, 0, 165)
with at(-17.2, YN, 0, 180):                                   # N3 brick villa with an outside stair
    w, h = 7.0, 9.6; o = [(.5, 2.0, 1.0, 2.2), (5.5, 6.4, F1, F1 + 2.1, .10)] + [(x, x + 1.4, F1 + .95, F1 + 2.25) for x in (.5, 2.6)] + [(x, x + 1.4, F1 + 3.85, F1 + 5.15) for x in (.5, 2.6, 4.9)]
    wall(w, 0, h, o, "brick2"); shell(w, h, 1.6, "brick2"); window(o[0], "w4", "steel"); [window(q, L_) for q, L_ in zip(o[2:], ("w1", None, None, "w5", None))]; band(w, F1 - .06); box(5.5, 6.4, -.10, -.05, F1, F1 + 2.1, "bronze", drop="-y")
    n = 16; r = F1 / n; t = .245; xa = 5.35 - n * t
    for i in range(n): box(xa + i * t, 5.35, 0, .92, i * r, (i + 1) * r, "conc", drop="-y -z +x") if i else box(xa, 5.35, 0, .92, 0, r, "conc", drop="-y -z +x")
    box(5.35, w, 0, .92, F1 - .16, F1, "conc", drop="-y"); poly([(5.35, .92, 0), (5.35, 0, 0), (5.35, 0, F1 - .16), (5.35, .92, F1 - .16)], (1, 0, 0), "conc"); solid(xa + .5, 5.35, 0, .92, 0, 2.9); solid(xa, xa + .5, 0, .92, 0, .6)
    A, B = (xa + .1, .86, r), (5.35, .86, F1); [tube([(A[0], .86, z0 + .9 if z0 else r), (A[0], .86, r + .9)], .018, "steel", 6) for z0 in (0,)]
    for dz in (.9, .5): tube([(A[0], .86, r + dz), (5.35, .86, F1 + dz), (w - .05, .86, F1 + dz), (w - .05, .06, F1 + dz)], .02 if dz == .9 else .012, "steel", 6)
    for i in range(1, 15): x = A[0] + (5.35 - A[0]) * i / 14; z = r + (F1 - r) * i / 14; tube([(x, .86, z - .02), (x, .86, z + .9)], .008, "steel", 5)
    for x in np.arange(5.5, w, .2): tube([(x, .86, F1), (x, .86, F1 + .9)], .008, "steel", 5)
    box(5.85, 6.05, 0, .14, F1 + 2.25, F1 + 2.4, "dark"); box(5.88, 6.02, .02, .12, F1 + 2.24, F1 + 2.25, "lamp"); gas(2.25, (2.7, 5.4, 8.3)) if False else gas(.22, (2.75, 5.6, 8.4)); drainpipe(4.6, h); decal((1.2, 0, .35), 2.4, .9, "grime"); ph("bag", 5.75, .30, 0, 20, .9); crates(6.35, .32, 3, 4); solid(5.5, 6.7, 0, .6, 0, .8); pic((1.25, .012, 2.6), .24, .24, "no18", "print")

# ================================================================ after the bend
with at(XW, 22.6, 0, -90):                                    # W1 corner store: the light at the end of the first stretch
    w, h = 8.0, 6.6; o = [(3.3, 7.6, 0, 2.45, .12), (.5, 2.0, 1.0, 2.2)] + [(x, x + 1.5, 3.95, 5.25) for x in (.6, 3.2, 5.8)]
    wall(w, 0, h, o, "stucco"); shell(w, h, 1.6, "stucco", sol=False); h_ = 2.45; store(w, h); window(o[1], "w2", "steel"); [window(q, L_) for q, L_ in zip(o[2:], (None, "w1", None))]; band(w, 3.35)
    P = corners((5.45, .60, 2.46), (0, .35, 1), 4.6, 1.1, (0, -1, .35)); bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in P]); add(bm, "print", cell="awn_g"); ac(2.55, 3.2, True); drainpipe(.15, h); decal((1.5, 0, .35), 3, .9, "grime"); decal((1.6, 0, .75), 2.2, .5, "nosm")
    table(6.75, 1.30); ph("chair", 6.12, 1.15, 0, 80); ph("chair", 7.3, 1.45, 0, 265); ph("chair", 6.85, .62, 0, 178); box(3.45, 4.45, .10, .72, .06, .86, "white", .03, 2, s=True); box(3.42, 4.48, .08, .74, .86, .92, "alu", .01); pic((3.95, .725, .48), .9, .60, "crate", "print"); crates(2.95, .32, 5, -4); jar(.4, .32, .9); planter(1.2, .24, .7)
with at(XW, END, 0, -90):                                     # W2 long villa beside the stair
    w, h = 13.9, 10.6; o = [(9.0, 10.5, 0, 2.4, .75), (11.3, 12.8, 1.0, 2.2), (7.0, 8.3, 1.0, 2.2)] + [(x, x + 1.4, F1 + .95 + f * 2.9, F1 + 2.3 + f * 2.9) for f in (0, 1) for x in (1.0, 3.4, 6.2, 9.05, 11.4)]
    wall(w, 0, h, o, "brick2"); shell(w, h, 1.6, "brick2"); entry(9.0, "v2", "no11"); window(o[1], None, "steel"); window(o[2], "w5", "steel"); [window(q, L_) for q, L_ in zip(o[3:], ("w1", None, None, "w4", None, None, "w2", None, None, "w6"))]; band(w, F1 + .1); band(w, F1 + 3.0); gas(8.55, (2.75, 5.6, 8.4)); ac(12.1, 3.3); ac(7.0, 3.3, True); ac(4.1, 6.2); drainpipe(13.7, h); decal((10.5, 0, .35), 6.5, .9, "grime"); ph("util", 11.0, .26, 0, 180); solid(10.5, 11.5, 0, .5, 0, 1.1); pic((13.2, .012, 1.6), .42, .30, "nopark", "print")
with at(XR, YN, 0, 90):                                       # E1 side of the corner villa
    w, h = 7.0, 9.6; o = [(1.2, 2.4, 1.1, 2.1), (4.4, 5.6, 1.1, 2.1)] + [(x, x + 1.3, F1 + .95 + f * 2.9, F1 + 2.25 + f * 2.9) for f in (0, 1) for x in (1.2, 4.4)]
    wall(w, 0, h, o, "brick2"); shell(w, h, 1.6, "brick2"); window(o[0], None, "steel"); window(o[1], "w3", "steel"); [window(q, L_) for q, L_ in zip(o[2:], (None, "w2", "w6", None))]; band(w, F1 + .1); ac(3.1, 2.6); ac(6.2, 5.6, True); drainpipe(.12, h); meters(3.0, 1.2, 3); decal((3.5, 0, .35), 7, .9, "grime"); trashbags([(2.9, .42), (3.4, .36), (3.15, .80)]); carton(3.95, .30, 0, 10); solid(2.6, 4.2, 0, .7, 0, .5); pic((2.75, .012, 1.75), .42, .56, "trash", "print")
with at(XR, 26.2, 0, 90):                                     # E2 plain house, then the retaining wall of the stair
    w, h = 10.3, 7.4; o = [(.7, 2.0, 1.1, 2.1), (.7, 2.0, 3.9, 5.2), (3.6, 4.9, 3.9, 5.2), (6.6, 7.9, 4.3, 5.6)]; wall(w, 0, h, o, "stuccog"); shell(w, h, 1.6, "stuccog"); window(o[0], None, "dark"); window(o[1], "w1"); window(o[2]); window(o[3], "w5"); band(w, 3.2); ac(3.0, 3.0); drainpipe(3.35, h); decal((1.9, 0, .35), 3.7, .9, "grime"); decal((5.2, 0, 2.6), 2.4, 1.0, "leak1")
# stair up to the last house
with at(0, YT):
    for i in range(NST): box(XW, XR, i * TR, i * TR + TR + .02, (i + 1) * RISE - .5 if i else -.02, (i + 1) * RISE, "conc", .008, 1, drop="-z +y -x +x"); box(XW + .3, XR - .3, i * TR - .003, i * TR + .045, (i + 1) * RISE - .001, (i + 1) * RISE + .004, "yellow", drop="-z")
    box(XW, XR, NST * TR, END - YT, ZT - .05, ZT, "conc", drop="-z +y -x +x"); xm = (XW + XR) / 2
    for x in (XW + .10, xm): tube(fillet([(x, .1, 0), (x, .1, RISE + .85), (x, NST * TR, ZT + .85), (x, NST * TR + .5, ZT + .85), (x, NST * TR + .5, ZT)], .08), .024, "steel", 8); [tube([(x, i * TR + .15, (i + 1) * RISE), (x, i * TR + .15, (i + 1) * RISE + .85)], .014, "steel", 6) for i in range(2, NST, 3)]
    solid(xm - .04, xm + .04, .1, NST * TR + .5, 0, ZT + .9)
with at(XR, END, ZT, 180):                                    # the last house: home
    w, h = 4.4, 6.2; o = [(1.45, 2.95, 0, 2.4, .75), (.45, 1.15, 1.1, 2.0), (.6, 1.9, 3.7, 4.9), (2.6, 3.9, 3.7, 4.9)]; wall(w, 0, h, o, "stucco"); shell(w, h, 1.6, "stucco"); entry(1.45, "v3", "no18"); window(o[1], "w3", "steel"); window(o[2], "w1"); window(o[3], "w6"); band(w, 3.1); planter(.65, .24, .8); planter(3.75, .24, .7); jar(4.05, .7, .9); ac(3.75, 2.55); gas(3.35, (2.7, 5.2)); decal((2.2, 0, .35), 4.4, .7, "grime")

# ================================================================ street furniture and wires
pole(-1.2 - 3.2, 21.2, 180 - 110, lamp=False, tr=True); pole(-9.9, YS + .55, 90, tr=True); pole(-17.75, YN - .50, -90); pole(XW + .55, 23.1, 0); pole(XR - .5, 29.2, 180, tr=True)
tube([(-23.7, YN - .45, 0), (-23.7, YN - .45, 3.6)], .045, "steel", 12); solid(-23.8, -23.6, YN - .55, YN - .35, 0, 3)                              # CCTV post with alarm bell at the bend
with at(-23.7, YN - .45, 0, 200): box(-.24, .24, .05, .13, 1.95, 2.6, "dark"); pic((0, .134, 2.275), .45, .60, "cctv"); box(-.10, .10, .04, .14, 1.15, 1.42, "yellow", .01); turn(0, .15, [(.035, 1.26), (.035, 1.30)], "red", 12)
for a in (185, 265): tube([(-23.7, YN - .45, 3.45), (-23.7 + .4 * math.cos(math.radians(a)), YN - .45 + .4 * math.sin(math.radians(a)), 3.5)], .02, "steel", 6); x, y = -23.7 + .5 * math.cos(math.radians(a)), YN - .45 + .5 * math.sin(math.radians(a)); box(x - .10, x + .10, y - .07, y + .07, 3.36, 3.50, "white", .02); box(x - .02, x + .02, y - .02, y + .02, 3.34, 3.36, "redlamp")
mx, my = XW + .32, YS + .55; tube([(mx, my, 0), (mx, my, 2.75)], .04, "orange", 12); solid(mx - .08, mx + .08, my - .08, my + .08, 0, 2)          # convex mirror looking at both stretches
n = Vector((1, 1, -.22)).normalized(); q = n.to_track_quat("Z", "Y").to_matrix().to_4x4(); MTX.append(Matrix.Translation((mx + .10, my + .10, 2.55)) @ q); turn(0, 0, [(.40, -.03), (.43, 0), (.40, .03)], "orange", 28); turn(0, 0, [(.395, .031), (.34, .062), (.26, .088), (.15, .108), (.05, .115), (.001, .116)], "mirror", 28); MTX.pop()
with at(-2.9, 21.7, 0, 0):                                    # phone booth on the pavement
    for x in (-.45, .45):
        for y in (-.45, .45): box(x - .03, x + .03, y - .03, y + .03, 0, 2.25, "alu")
    box(-.5, .5, -.5, .5, 2.25, 2.42, "blue", .02); box(-.42, .42, -.42, .42, 2.235, 2.25, "lamp"); box(-.5, .5, -.5, .5, -.02, .05, "conc"); box(-.42, .42, .40, .44, .05, 2.2, "alu"); ph("phone", 0, .24, 1.0, 0); box(-.3, .3, .02, .40, .92, .98, "steel"); solid(-.5, .5, -.5, .5, 0, 2.4)
    for s in (-1, 1): poly([(s * .45, -.42, .15), (s * .45, .42, .15), (s * .45, .42, 2.2), (s * .45, -.42, 2.2)], (s, 0, 0), "glass")
    pic((0, -.505, 2.335), .9, .14, "fl0", "print") if False else None
P = [(-4.4, 21.2), (-9.9, YS + .55), (-17.75, YN - .50), (XW + .55, 23.1), (XR - .5, 29.2)]
for (a, b), (c, d) in zip(P, P[1:]):
    for z, k in ((9.32, 4), (8.52, 4)):
        for i in range(k): o_ = (i - 1.5) * .42; wire((a + o_ * .6, b + o_ * .6, z), (c + o_ * .6, d + o_ * .6, z), U(.35, .6))
    for i in range(7): wire((a, b, U(5.3, 6.5)), (c, d, U(5.3, 6.5)), U(.35, 1.1), U(.007, .017))
for i, t in ((1, (-14, YS + .02, 6.3)), (1, (-7.2, YS + .02, 6.2)), (1, (-12.0, YN - .02, 5.8)), (1, (-8.2, YN - .02, 5.6)), (2, (-15.0, YS + .02, 6.6)), (2, (-19.3, YS + .02, 5.4)), (2, (-21.5, YN - .02, 6.1)), (2, (-14.2, YN - .02, 6.4)), (2, (-24.0, YS - 1.68, 4.0)), (3, (XW + .02, 18.2, 6.1)), (3, (XR - .02, 21.6, 6.4)), (3, (XW + .02, 27.0, 6.3)), (3, (XR - .02, 24.8, 5.8)), (4, (XW + .02, 32.4, 6.2)), (4, (XR - .02, 31.2, 6.4)), (4, (-26.0, END - .02, 7.0)), (0, (-5.18, 20.4, 6.2)), (0, (-5.18, 14.0, 7.6))):
    for _ in range(2): wire((*P[i], U(5.4, 6.6)), Vector(t) + Vector((U(-.1, .1), 0, U(-.2, .2))), U(.15, .6), U(.007, .012))
for x, y in P: add(rings([(x + .24 * math.cos(t), y + .05, 5.25 + .24 * math.sin(t)) for t in np.linspace(0, 6.1, 16)], .028, 6), "dark")              # coil of spare cable
# world limits that are not walls
solid(-5.5, 11, 22.7, 23.4, -1, 9)

# ================================================================ join
def tag_uv(me, names, items, flat=None):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    for src, k, cell in items:
        i = len(bm.faces); bm.from_mesh(src); bm.faces.ensure_lookup_table(); t = M[k][2]
        for f in bm.faces[i:]:
            f.material_index = names.index(k); f.smooth = True; nn = f.normal
            if cell:
                u0, v0, u1, v1 = AT["signs"][cell]
                for l, (u, v) in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l[uv].uv = (u, v)
                continue
            ax = max(range(3), key=lambda q: abs(nn[q]))
            for l in f.loops: c = l.vert.co; l[uv].uv = [v / t for v in ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]]
    bm.to_mesh(me); bm.free()
names = [k for k in M if any(p[1] == k for p in PARTS)]; me = bpy.data.meshes.new("Alley"); tag_uv(me, names, PARTS); ob = bpy.data.objects.new("Alley", me); sc.collection.objects.link(ob); [me.materials.append(MAT[k]) for k in names]
me.set_sharp_from_angle(angle=math.radians(38))
def only(o): [x.select_set(False) for x in bpy.data.objects]; bpy.context.view_layer.objects.active = o; o.select_set(True)
only(ob); w_ = ob.modifiers.new("wn", "WEIGHTED_NORMAL"); w_.keep_sharp = True; bpy.ops.object.modifier_apply(modifier="wn"); me = ob.data
me.uv_layers.new(name="Lightmap"); me.uv_layers.active = me.uv_layers["Lightmap"]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0004, area_weight=0); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, shape_method="AABB", margin_method="FRACTION", margin=1.6 / PX); bpy.ops.object.mode_set(mode="OBJECT")
# props: copies of the light Poly Haven meshes, one joined object
with bpy.data.libraries.load(ROOT + "/build/alley/props.blend") as (src, dst): dst.objects = [n for n in src.objects if n.startswith("ph_")]
LIB = {o.name[3:]: o for o in dst.objects if o}; L_ = []
for n, m in PH: o = bpy.data.objects.new("p", LIB[n].data.copy()); o.matrix_world = m; sc.collection.objects.link(o); L_.append(o)
bpy.context.view_layer.update(); only(L_[0]); [o.select_set(True) for o in L_]; bpy.ops.object.join(); props = bpy.context.view_layer.objects.active; props.name = "Props"; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for x in list(props.data.uv_layers)[1:]: props.data.uv_layers.remove(x)
# decals: 6 x 6 grids so the light can vary across them
bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); K = 6
for c, cell in DEC:
    u0, v0, u1, v1 = AT["decals"][cell]; g = [[bm.verts.new(c[0].lerp(c[1], i / K).lerp(c[3].lerp(c[2], i / K), j / K)) for i in range(K + 1)] for j in range(K + 1)]
    for j in range(K):
        for i in range(K):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (u0 + (u1 - u0) * a / K, v0 + (v1 - v0) * b / K)
md, nt, o_ = new_mat("decal"); e = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(e.outputs[0], o_.inputs[0]); me2 = bpy.data.meshes.new("Decals"); bm.to_mesh(me2); bm.free(); decs = bpy.data.objects.new("Decals", me2); me2.materials.append(md); sc.collection.objects.link(decs)
for a in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission"): setattr(decs, a, False)
# wires
bm = bmesh.new()
for a, b, s, r in WIRES:
    c = rings([a.lerp(b, t) - Vector((0, 0, 4 * s * t * (1 - t))) for t in np.linspace(0, 1, 13)], r, 4, False); t_ = bpy.data.meshes.new("t"); c.to_mesh(t_); c.free(); bm.from_mesh(t_); bpy.data.meshes.remove(t_)
mc, nt, o_ = new_mat("cable"); e = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(e.outputs[0], o_.inputs[0]); me3 = bpy.data.meshes.new("Cables"); bm.to_mesh(me3); bm.free(); cab = bpy.data.objects.new("Cables", me3); me3.materials.append(mc); sc.collection.objects.link(cab); cab.hide_render = True
for o in (ob, props, decs, cab): o.data.calc_loop_triangles(); print("DONE", o.name, "tris", len(o.data.loop_triangles), flush=True)
json.dump(dict(store=STORE, solids=SOLID, atlas=AT["signs"], xw=XW, xe=XE, ys=YS, yn=YN, xr=XR, yt=YT, end=END, zt=ZT, tr=TR, nst=NST, props=len(PH), street=[-5.2, 4.6, 11, 13, 22.7]), open(ROOT + "/demo/src/alley_data.json", "w"))

# ================================================================ light bake
if BAKE:
    sc.render.engine = "CYCLES"; P_ = bpy.context.preferences.addons["cycles"].preferences; P_.compute_device_type = "METAL"; P_.get_devices()
    for d in P_.devices: d.use = d.type == "METAL"
    sc.cycles.device = "GPU"; sc.cycles.samples = SPP; sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.use_denoising = False
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.35, .5, 1, 1); bg.inputs[1].default_value = .13
    for x, y, z, e, c in ((7.5, 12, 7, 2600, (1, .74, .46)), (7.5, 30, 7, 2000, (1, .74, .46))):      # the first one is the same lamp build_exit.py uses, so both maps agree at the seam
        l = bpy.data.lights.new("s", "SPOT"); l.energy = e; l.color = c; l.spot_size = 2.4; l.spot_blend = .8; l.shadow_soft_size = .2; q = bpy.data.objects.new("s", l); q.location = (x, y, z); sc.collection.objects.link(q)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-5.35, 1.75, 3.7), scale=(.3, 22.5, 7.5)); bpy.context.object.data.materials.append(MAT["brick2"])                                  # stand-in for the exit map's wall
    img = bpy.data.images.new("lightmap", PX, PX, float_buffer=True); img.colorspace_settings.name = "Non-Color"
    for m in MAT.values(): t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t
    b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False
    real = {}                                                 # props are baked with a plain diffuse stand-in for each material
    for i, m in enumerate(props.data.materials): p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); d = m.node_tree.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.35, .35, .34, 1); m.node_tree.links.new(d.outputs[0], out.inputs[0]); real[m.name] = (m, p, out, d)
    t0 = time.time(); only(ob); bpy.ops.object.bake(type="DIFFUSE", margin=2, target="IMAGE_TEXTURES"); print("DONE bake", round(time.time() - t0), "s", flush=True)
    a = np.empty(PX * PX * 4, np.float32); img.pixels.foreach_get(a); np.save(ROOT + "/build/alley/lm.npy", a.reshape(PX, PX, 4)[::-1, :, :3])
    for o in (props, decs):
        c = o.data.color_attributes.new("bk", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = c; only(o); bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
        n = len(o.data.vertices); a = np.empty(n * 4, np.float32); o.data.color_attributes["bk"].data.foreach_get("color", a); a = a.reshape(n, 4)[:, :3]; print("DONE vertex light", o.name, a.mean(0).round(3), "black", round(float((a.sum(1) <= 0).mean()), 3), flush=True)
        v = o.data.attributes.new("_LM", "FLOAT_VECTOR", "POINT"); v.data.foreach_set("vector", a.astype(np.float32).ravel()); o.data.color_attributes.remove(o.data.color_attributes["bk"])
    for m, p, out, d in real.values(): m.node_tree.links.new(p.outputs[0], out.inputs[0]); m.node_tree.nodes.remove(d)

# ================================================================ export with real surfaces
SETS = dict(alley=(1, 1), conc=(0, 1), stucco=(0, 1), brick2=(0, 1))                        # (roughness map, normal map)
for k in names:
    c, t, _, ro, met = M[k]; m = MAT[k]; nt = m.node_tree; nt.nodes.clear(); p = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(p.outputs[0], o.inputs[0])
    p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = ro; p.inputs["Metallic"].default_value = met
    if t: nt.links.new(teximg(nt, TX + t + (".png" if t == "signs" else ".jpg")).outputs[0], p.inputs["Base Color"])
    r, n = SETS.get(t, (0, 0))
    if r: s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(teximg(nt, TX + t + "_orm.jpg", False).outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], p.inputs["Roughness"])
    if n: q = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(teximg(nt, TX + t + "_n.jpg", False).outputs[0], q.inputs["Color"]); nt.links.new(q.outputs[0], p.inputs["Normal"])
nt = md.node_tree; nt.nodes.clear(); p = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial"); t = teximg(nt, TX + "decals.png"); nt.links.new(p.outputs[0], o.inputs[0]); nt.links.new(t.outputs[0], p.inputs["Base Color"]); nt.links.new(t.outputs[1], p.inputs["Alpha"]); p.inputs["Roughness"].default_value = .9
me.uv_layers.active = me.uv_layers["UVMap"]; me.uv_layers["UVMap"].active_render = True; [x.select_set(x in (ob, props, decs, cab)) for x in bpy.data.objects]; cab.hide_render = False
bpy.ops.export_scene.gltf(filepath=ROOT + "/demo/alley.glb", export_format="GLB", export_yup=True, export_animations=False, export_cameras=False, export_lights=False, export_attributes=True, export_vertex_color="NONE", export_image_format="WEBP", export_image_quality=84, use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/build/alley/alley.blend"); print("DONE", os.path.getsize(ROOT + "/demo/alley.glb") // 1000, "KB")
