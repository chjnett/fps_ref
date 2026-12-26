"""Station exit 2: ticket hall with gates, stairs, canopy, a patch of street. Used by every station; the game draws the names. Metres, Z up, ground = 0, mouth faces +Y.
Blender -b --factory-startup -P blender/build_exit.py -- [lightmap_px] [samples] [nobake]
Out: demo/exit.glb (UV0 surface, UV1 lightmap), build/exit_lm.npy, demo/src/exit_data.json (colliders, stairs)"""
import bpy, bmesh, math, os, sys, json, time
import numpy as np
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PX = int(args[0]) if args else 2048; SPP = int(args[1]) if len(args) > 1 else 128; BAKE = "nobake" not in args
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TX = ROOT + "/build/exit_tex/"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
ATLAS = json.load(open(TX + "atlas.json"))
# name: (bake colour, texture set, tile metres, roughness, metallic)
M = dict(granite=((.50, .49, .47), "granite", 1.2, .5, 0), stone=((.46, .45, .44), "stone", 1.2, .45, 0), paver=((.33, .31, .29), "paver", 1.2, .6, 0), asphalt=((.09, .09, .09), "asphalt", 2.0, .6, 0),
         tactile=((.62, .42, .06), "tactile", .3, .6, 0), tactbar=((.62, .42, .06), "tactbar", .3, .6, 0), steel=((.55, .56, .57), "steel", 1.0, .35, 1), tile=((.70, .69, .64), "tile", 1.2, .25, 0), brick=((.32, .14, .10), "brick", 1.2, .85, 0), ftile=((.60, .58, .54), "ftile", 1.2, .25, 0),
         dark=((.05, .055, .06), None, 1, .45, .6), rubber=((.03, .03, .03), None, 1, .8, 0), shutter=((.42, .43, .43), None, 1, .5, .5), white=((.75, .75, .73), None, 1, .5, 0), conc=((.36, .35, .33), None, 1, .9, 0), paint=((.70, .70, .66), None, 1, .7, 0), yellow=((.7, .48, .05), None, 1, .5, 0),
         glass=((.8, .85, .85), None, 1, .05, 0), roof=((.8, .85, .85), None, 1, .15, 0), print=((.6, .6, .58), "signs", 1, .4, 0), sign=((0, 0, 0), "signs", 1, .4, 0), name=((0, 0, 0), None, 1, .4, 0), green=((.34, .39, .35), None, 1, .6, 0), lamp=((1, 1, 1), None, 1, .5, 0), warm=((1, 1, 1), None, 1, .5, 0))
EM = dict(sign=(.80, .82, .85, 3.2), name=(.35, .38, .42, 3.2), lamp=(1, .96, .88, 62), warm=(1, .74, .46, 300))
SETS = {"granite": 3, "stone": 2, "paver": 3, "asphalt": 3, "tactile": 1, "tactbar": 1, "steel": 2, "tile": 3, "brick": 1, "ftile": 2}
MAT = {}
for k, (c, *_r) in M.items():                                # bake look: plain diffuse, so the lightmap holds light only
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial")
    if k in EM: e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*EM[k][:3], 1); e.inputs[1].default_value = EM[k][3]
    elif k in ("glass", "roof"): e = nt.nodes.new("ShaderNodeBsdfTransparent"); e.inputs[0].default_value = (.90, .94, .94, 1) if k == "glass" else (.72, .76, .76, 1)
    else: e = nt.nodes.new("ShaderNodeBsdfDiffuse"); e.inputs[0].default_value = (*c, 1)
    nt.links.new(e.outputs[0], o.inputs[0]); MAT[k] = m
PARTS, SOLID = [], []


def add(bm, mat, bev=0, seg=2, cell=None):
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .6], offset=bev, segments=seg, affect="EDGES", profile=.5, clamp_overlap=True)
    me = bpy.data.meshes.new(mat); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(mat, me); sc.collection.objects.link(ob); me.materials.append(MAT[mat]); ob["cell"] = cell or ""; PARTS.append(ob); return ob


def solid(x0, x1, y0, y1, z0, z1): SOLID.append([round(v, 3) for v in (x0, x1, y0, y1, z0, z1)])


def box(x0, x1, y0, y1, z0, z1, mat, bev=0, seg=2, s=False, rot=None, drop=""):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
    if drop:
        bm.normal_update(); D = {"-z": (0, 0, -1), "+z": (0, 0, 1), "-x": (-1, 0, 0), "+x": (1, 0, 0), "-y": (0, -1, 0), "+y": (0, 1, 0)}
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(f.normal.dot(Vector(D[d])) > .9 for d in drop.split())], context="FACES")
    if rot: bm.transform(rot)
    if s: solid(x0, x1, y0, y1, z0, z1)
    return add(bm, mat, bev, seg)


def quad(c, n, w, h, mat, cell=None):
    """upright panel facing n"""
    n = Vector(n).normalized(); r = (-n).cross(Vector((0, 0, 1))).normalized(); u = r.cross(-n); c = Vector(c); bm = bmesh.new()
    bm.faces.new([bm.verts.new(c + r * a * w / 2 + u * b * h / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); return add(bm, mat, cell=cell)


def tube(pts, r, mat="steel", n=12):
    bm = bmesh.new(); P = [Vector(p) for p in pts]; rings = []; up = None
    for i, p in enumerate(P):
        a = (P[min(i + 1, len(P) - 1)] - p); b = (p - P[max(i - 1, 0)]); t = ((a.normalized() if a.length else b.normalized()) + (b.normalized() if b.length else a.normalized())).normalized()
        if up is None: up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized(); s = t.cross(up); d = (a if a.length else b).normalized(); k = 1 / max(.6, abs(t.dot(d)))
        rings.append([bm.verts.new(p + (up * math.cos(q) + s * math.sin(q)) * r * k) for q in (2 * math.pi * j / n for j in range(n))])
    for a, b in zip(rings, rings[1:]):
        for j in range(n): bm.faces.new((a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return add(bm, mat)


def fillet(P, r, k=5):
    P = [Vector(p) for p in P]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b).normalized(), (c - b).normalized(); p, q = b + u * r, b + v * r
        out += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in (i / k for i in range(k + 1))]
    return out + [P[-1]]


# ================================================================ stairs
W = 1.5; TOP, YT = .30, 2.60                                 # half width; flood sill height, where the flight starts
RI, TR = .155, .30; N1, N2 = 12, 12; LAND = 1.4
y1 = YT - N1 * TR; z1 = TOP - N1 * RI; y2 = y1 - LAND; y3 = y2 - N2 * TR; z3 = z1 - N2 * RI; YE = y3 - 2.6
STAIRS = dict(w=W, sill=3.62, top=TOP, yt=YT, y1=y1, z1=z1, y2=y2, y3=y3, z3=z3, ye=YE)      # saved now: short names are reused further down
def flight(y, z, n):
    for i in range(n):
        yy, zz = y - i * TR, z - (i + 1) * RI
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((-W, yy, zz), (W, yy, zz), (W, yy, zz + RI), (-W, yy, zz + RI))]); bm.normal_update()
        if bm.faces[:][0].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        add(bm, "stone")
        box(-W, W, yy - TR - .018 if i < n - 1 else yy - TR, yy, zz - .03, zz, "stone", .005, 2, drop="-z +y")
        if i < n - 1: box(-W + .06, W - .06, yy - TR - .004, yy - TR + .040, zz - .002, zz + .004, "rubber"); box(-W + .06, W - .06, yy - TR + .012, yy - TR + .026, zz + .003, zz + .0055, "yellow")
box(-W - .24, W + .24, YT, 3.30, 0, TOP, "stone", .008, 2, drop="-z -y")
box(-W + .06, W - .06, YT + .004, YT + .045, TOP - .002, TOP + .004, "rubber"); box(-W + .06, W - .06, YT + .016, YT + .03, TOP + .003, TOP + .0055, "yellow")
box(-W - .24, W + .24, 3.28, 3.62, 0, .15, "stone", .008, 2, drop="-z -y")
flight(YT, TOP, N1); box(-W, W, y2, y1, z1 - .05, z1, "stone", drop="-z -y +y"); flight(y2, z1, N2); box(-W, W, YE, y3, z3 - .05, z3, "stone", drop="-z -y +y")
for y, z in ((YT + .34, TOP), (y1 - .22, z1), (y2 + .22, z1), (y3 - .24, z3)): box(-1.2, 1.2, y - .15, y + .15, z - .001, z + .004, "tactile", drop="-z")
# stairwell walls: tile with a granite skirting that follows the slope
OPEN_B = -4.40; CEIL = -.32
for s in (-1, 1):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((s * W, y, z)) for y, z in ((YT, 0), (y1, z1 - .3), (y2, z1 - .3), (y3, z3 - .3), (YE, z3 - .3), (YE, CEIL), (OPEN_B, CEIL), (OPEN_B, 0))]); bm.normal_update()
    if f.normal.x * s > 0: bmesh.ops.reverse_faces(bm, faces=[f])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); add(bm, "tile")
    bm = bmesh.new(); L = [(YT, TOP), (y1, z1), (y2, z1), (y3, z3), (YE, z3)]; a = [bm.verts.new((s * (W - .012), y, z - .25)) for y, z in L]; b = [bm.verts.new((s * (W - .012), y, z + .26)) for y, z in L]; c = [bm.verts.new((s * W, y, z + .272)) for y, z in L]
    for i in range(4): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])); bm.faces.new((b[i], b[i + 1], c[i + 1], c[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    if bm.faces[:][0].normal.x * s > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    add(bm, "granite")
    for h in (.85, .62):                                     # double handrail
        x = s * (W - .085); P = [(x, 3.02, TOP + h - .22), (x, 3.02, TOP + h), (x, YT + .05, TOP + h), (x, y1 + .1, z1 + h + .02), (x, y1 - .15, z1 + h), (x, y2 + .1, z1 + h), (x, y3 + .1, z3 + h + .02), (x, y3 - .5, z3 + h)]
        tube(fillet(P, .055), .019)
    for i, (y, z) in enumerate([(2.45, TOP)] + [(y, TOP - (YT - y) / TR * RI) for y in (1.5, .5, -.5)] + [(-1.7, z1)] + [(y, z1 - (y2 - y) / TR * RI) for y in (-2.9, -4, -5.1)] + [(y3 - .35, z3)]):
        x = s * (W - .085); z = z + .08 if 0 < i < 4 or 4 < i < 8 else z
        tube([(x, y, z + .82), (x, y, z + .56)], .008); tube([(x, y, z + .70), (s * W, y, z + .70)], .009); box(*sorted((s * W, s * (W - .008))), y - .035, y + .035, z + .665, z + .735, "steel", .003)
# underground part: ceiling, end wall with the shutter down
box(-W, W, YE, OPEN_B, CEIL, CEIL + .1, "white", drop="+z -x +x -y +y"); box(-W - .3, W + .3, OPEN_B - .02, OPEN_B, CEIL, 0, "granite", drop="-y")
for y in (-5.4, -7.3): box(-.65, .65, y - .07, y + .07, CEIL - .05, CEIL, "dark", .006); box(-.62, .62, y - .05, y + .05, CEIL - .058, CEIL - .045, "lamp")
box(-1.28, 1.28, YE + .10, YE + .16, z3 + 2.13, z3 + 2.22, "dark", .006)   # bottom bar of the rolled-up shutter
for s in (-1, 1): box(*sorted((s * 1.40, s * 1.5)), YE, YE + .16, z3, z3 + 2.25, "steel", .006)
box(-W, W, YE, YE + .30, z3 + 2.2, z3 + 2.52, "steel", .01)
quad((0, YE + .305, z3 + 2.36), (0, 1, 0), 1.7, .232, "sign", "led")

# ================================================================ ticket hall, same level as the platform; the platform wall is at y = YP
F = z3; C = F + 2.75; HX = 5.5; Y0H = YE - 13.0; YP = Y0H - .30; GY = YE - 8.4; OPW = 2.5
box(-HX, HX, Y0H, YE, F - .05, F, "ftile", drop="-z -x +x -y +y"); box(-HX, HX, Y0H, YE, C, C + .05, "white", drop="+z -x +x -y +y")
box(-W, W, YE - .04, YE, C, CEIL, "white", drop="-x +x +z")
def wall(x0, x1, y0, y1, n, z0=F, z1=C):                      # tiled wall panel with skirting; n = side you see
    d = {"+x": "-x", "-x": "+x", "+y": "-y", "-y": "+y"}[n]; rest = "-y +y" if "x" in n else "-x +x"; box(x0, x1, y0, y1, z0, z1, "tile", drop=f"{d} {rest} -z +z")
    if z0 == F:
        e = .014; q = dict(x0=x0, x1=x1, y0=y0, y1=y1); k = n[1] + ("1" if n[0] == "+" else "0"); k2 = n[1] + ("0" if n[0] == "+" else "1"); q[k2] = q[k]; q[k] += e if n[0] == "+" else -e; box(q["x0"], q["x1"], q["y0"], q["y1"], F, F + .24, "granite", drop=f"{d} {rest} -z")
for s in (-1, 1):
    a, b = sorted((s * HX, s * (HX + .3))); wall(a, b, Y0H, YE, "-x" if s > 0 else "+x"); solid(a, b, Y0H - .3, YE + .3, F, C)
    a, b = sorted((s * W, s * HX)); wall(a, b, YE, YE + .2, "-y"); solid(a, b, YE, YE + .4, F, C)
    a, b = sorted((s * OPW, s * HX)); wall(a, b, YP, Y0H, "+y"); solid(a, b, YP, Y0H, F, C)
    a, b = sorted((s * (OPW - .10), s * OPW)); box(a, b, YP - .03, Y0H + .03, F, F + 2.5, "steel", .006); a, b = sorted((s * (W), s * (W + .10))); box(a, b, YE - .03, YE + .01, F, C, "steel", .004)
wall(-OPW, OPW, YP, Y0H, "+y", F + 2.6, C); box(-OPW, OPW, YP - .03, Y0H + .03, F + 2.5, F + 2.6, "steel", .006); box(-OPW, OPW, YP - .02, Y0H, F - .05, F, "granite", drop="-z -x +x -y +y")
# ceiling: light bars between slim service rails
for x in (-1.9, 1.9):
    for y in np.arange(Y0H + 1.2, YE - .8, 2.4): box(x - .11, x + .11, y - .80, y + .80, C - .045, C, "dark", .006); box(x - .085, x + .085, y - .77, y + .77, C - .052, C - .040, "lamp")
for x in (-2.5, 2.5): box(x - .04, x + .04, Y0H, YE, C - .03, C, "steel", drop="+z")
# ticket gates: five lanes, flaps are moving parts and live in the game code
LW, CW = .78, .20; GN = 5; GX = [(-(GN * LW + (GN + 1) * CW) / 2) + i * (LW + CW) for i in range(GN + 1)]
for i, x in enumerate(GX):
    for y0, y1, h in ((GY - .85, GY + .85, .98),): box(x, x + CW, y0, y1, F + .06, F + h, "steel", .03, 4); box(x + .02, x + CW - .02, y0 + .03, y1 - .03, F, F + .06, "dark"); box(x + .015, x + CW - .015, y0 + .10, y1 - .10, F + h, F + h + .012, "dark", .004)
    solid(x, x + CW, GY - .85, GY + .85, F, F + 1.0)
    for s in (-1, 1):
        bm = bmesh.new(); u = x + CW / 2; bm.faces.new([bm.verts.new((u + s * a * .085, GY - s * (.72 - b * .12), F + 1.004 + b * .055)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))]); bm.normal_update()
        if bm.faces[:][0].normal.z < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        add(bm, "sign", cell="pad"); quad((u, GY - s * .853, F + .72), (0, -s, 0), .11, .11, "sign", "go")
for s in (-1, 1):                                             # glass fence from the gates to the walls
    a, b = sorted((s * abs(GX[0]), s * HX)); box(a, b, GY - .03, GY + .03, F, F + .12, "steel", .004); box(a, b, GY - .03, GY + .03, F + 1.22, F + 1.27, "steel", .006); solid(a, b, GY - .05, GY + .05, F, F + 1.3)
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((a, GY, F + .12), (b, GY, F + .12), (b, GY, F + 1.22), (a, GY, F + 1.22))]); add(bm, "glass")
    for x in np.linspace(a + .03, b - .03, 4): box(x - .02, x + .02, GY - .025, GY + .025, F, F + 1.25, "steel", .003)
# hanging signs, two-sided housings on rods
def hang(y, z, w, h, front, back, x=0):
    box(x - w / 2 - .03, x + w / 2 + .03, y - .06, y + .06, z - h / 2 - .03, z + h / 2 + .03, "dark", .01)
    for q in (-w * .36, w * .36): tube([(x + q, y, z + h / 2), (x + q, y, C)], .012, "dark", 8)
    for n, c in ((-1, front), (1, back)):
        if c: quad((x, y + n * .064, z), (0, n, 0), w, h, c[0], c[1])
hang(GY + .1, F + 2.28, 2.30, .361, ("sign", "out"), ("sign", "ride")); hang(YE - 2.6, F + 2.32, 2.0, .325, ("name", "hall"), ("name", "hall"))
box(-1.2, 1.2, YP - .09, YP - .01, F + 2.60, F + 2.98, "dark", .01); quad((0, YP - .094, F + 2.79), (0, -1, 0), 2.24, .352, "sign", "out")
# columns with lit posters
for x in (-3.3, 3.3):
    y = YE - 4.0; box(x - .32, x + .32, y - .32, y + .32, F, C, "granite", .02, 3, s=True, drop="-z +z"); box(x - .335, x + .335, y - .335, y + .335, F, F + .16, "steel", .005)
def poster(c, n, cell, w=.90, h=1.29):
    c, n = Vector(c), Vector(n); r = Vector((abs(n.y), abs(n.x), 0)) * (w / 2 + .045); q = n * .05; lo = [min(a, b) for a, b in zip(c - r, c + r + q)]; hi = [max(a, b) for a, b in zip(c - r, c + r + q)]
    box(lo[0], hi[0], lo[1], hi[1], c.z - h / 2 - .045, c.z + h / 2 + .045, "dark", .008); quad(c + n * .054, n, w, h, "sign", cell)
for y, k in ((Y0H + 2.0, "ad1"), (YE - 6.4, "ad3")): poster((HX, y, F + 1.45), (-1, 0, 0), k)
for y, k in ((Y0H + 2.0, "ad2"), (YE - 1.2, "ad1")): poster((-HX, y, F + 1.45), (1, 0, 0), k)
poster((3.6, YE, F + 1.45), (0, -1, 0), "ad2"); poster((-3.8, Y0H, F + 1.45), (0, 1, 0), "ad3"); poster((3.8, Y0H, F + 1.45), (0, 1, 0), "ad1")
quad((-2.75, YE - .008, F + 1.55), (0, -1, 0), 1.05, .49, "print", "closed"); quad((-HX + .062, YE - 3.1, F + 1.5), (1, 0, 0), 1.3, .91, "sign", "map"); quad((-HX + .066, YE - 3.1, F + 1.5 + .395), (1, 0, 0), 1.3, .12, "name", "maptop"); box(-HX, -HX + .056, YE - 3.8, YE - 2.4, F + 1.0, F + 2.0, "steel", .01)
# ticket machines, drinks machine, hydrant
for y in (YE - 6.9, YE - 5.9): box(-HX, -HX + .55, y - .42, y + .42, F, F + 1.85, "steel", .02, 3, s=True); quad((-HX + .553, y, F + 1.35), (1, 0, 0), .57, .76, "sign", "ticket"); box(-HX + .55, -HX + .57, y - .30, y + .30, F + .62, F + .86, "dark", .004); box(-HX + .2, -HX + .56, y - .36, y + .36, F, F + .10, "dark")
y = YE - 4.55; box(-HX, -HX + .72, y - .48, y + .48, F, F + 1.88, "dark", .02, 3, s=True); quad((-HX + .724, y, F + .96), (1, 0, 0), .93, 1.80, "sign", "vend")
y = Y0H + 3.6; box(HX - .06, HX, y - .36, y + .36, F + .35, F + 1.31, "steel", .008); quad((HX - .064, y, F + .83), (-1, 0, 0), .66, .88, "print", "hydrant")
# customer service booth by the gates
bx0, bx1, by0, by1 = 3.35, HX, GY + .55, GY + 3.1; solid(bx0, bx1, by0, by1, F, C); box(bx0, bx1, by0, by1, F, F + .95, "white", .01, 2, drop="-z +x"); box(bx0 - .06, bx1, by0 - .06, by1 + .06, F + .95, F + 1.0, "stone", .008, 2, drop="+x"); box(bx0, bx1, by0, by1, F + 2.15, C, "dark", .01, 2, drop="+z +x")
for x, y in ((bx0 + .03, by0 + .03), (bx0 + .03, by1 - .03), (bx0 + .03, (by0 + by1) / 2)): box(x - .03, x + .03, y - .03, y + .03, F + 1.0, F + 2.15, "steel", .003)
for P in (((bx0 + .02, by0, 0), (bx0 + .02, by1, 0)), ((bx0, by0 + .02, 0), (bx1, by0 + .02, 0)), ((bx0, by1 - .02, 0), (bx1, by1 - .02, 0))): bm = bmesh.new(); (x0, y0, _), (x1, y1_, _) = P; bm.faces.new([bm.verts.new(q) for q in ((x0, y0, F + 1.0), (x1, y1_, F + 1.0), (x1, y1_, F + 2.15), (x0, y0, F + 2.15))]); add(bm, "glass")
quad((bx0 - .006, (by0 + by1) / 2, F + 2.45), (-1, 0, 0), 2.2, .385, "sign", "booth"); box(bx0 + .5, bx1 - .3, by0 + .4, by1 - .4, F + 2.13, F + 2.15, "lamp"); box(bx1 - .5, bx1, by0 + .3, by1 - .3, F, F + 1.9, "shutter", .01); quad((bx1 - .505, (by0 + by1) / 2, F + 1.45), (-1, 0, 0), .8, .37, "sign", "led")
# guiding strip: platform, gate, stairs
box(-.15, .15, YP, YE - .3, F - .001, F + .005, "tactbar", drop="-z")
for y in (Y0H + .6, GY - 1.15, GY + 1.15, YE - .45): box(-.45, .45, y - .15, y + .15, F - .001, F + .006, "tactile", drop="-z")
CELLX = [[round(GX[i] + CW, 3), round(GX[i + 1], 3)] for i in range(GN)]

# ================================================================ canopy
YB, YF = -4.40, 3.30; X0, X1 = W, W + .24
for s in (-1, 1):
    a, b = sorted((s * X0, s * X1)); box(a, b, YB, YF, 0, 1.0, "granite", .008, 2, s=True); box(a - .02, b + .02, YB - .02, YF + .02, 1.0, 1.045, "stone", .010, 3)
box(-X1, X1, YB - .24, YB, 0, 1.0, "granite", .008, 2, s=True); box(-X1 - .02, X1 + .02, YB - .26, YB + .02, 1.0, 1.045, "stone", .010, 3)
solid(-X1, -X0, YB, YF, 0, 3.2); solid(X0, X1, YB, YF, 0, 3.2); solid(-X1, X1, YB - .24, YB, 0, 3)
PY = [YB - .10, -2.52, -.62, 1.28, 3.18]
eave = lambda y: 2.72 + (y - YB) * .085                      # roof climbs toward the mouth
arch = lambda x, y: eave(y) + .40 * (1 - (x / 1.95) ** 2)
for y in PY:
    e = eave(y)
    for s in (-1, 1):
        x = s * (W + .12)
        for q in (-1, 1): box(x - .05, x + .05, y + q * .038 - .006, y + q * .038 + .006, 1.045, e - .02, "steel", .003)   # I-section post
        box(x - .006, x + .006, y - .032, y + .032, 1.045, e - .02, "steel"); box(x - .075, x + .075, y - .075, y + .075, 1.045, 1.06, "steel", .004)
        for p in (-.055, .055):
            for q in (-.055, .055): tube([(x + p, y + q, 1.058), (x + p, y + q, 1.074)], .009, "dark", 6)
    X = np.linspace(-1.95, 1.95, 25)                          # arched rib, rectangular section
    bm = bmesh.new(); R = [[bm.verts.new((x, y + dy, arch(x, y) + dz - .02)) for dy, dz in ((-.03, -.10), (.03, -.10), (.03, 0), (-.03, 0))] for x in X]
    for p, q in zip(R, R[1:]):
        for j in range(4): bm.faces.new((p[j], q[j], q[(j + 1) % 4], p[(j + 1) % 4]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(bm, "steel", .004, 1)
RB, RF = YB - .35, 4.15                                       # roof overhang
for x in (-1.3, -.65, 0, .65, 1.3): tube([(x, RB + .05, arch(x, RB + .05) - .03), (x, RF - .05, arch(x, RF - .05) - .03)], .022)
Y = np.linspace(RB, RF, 6); X = np.linspace(-1.98, 1.98, 19)
bm = bmesh.new(); G = [[bm.verts.new((x, y, arch(x, y) + .012)) for x in X] for y in Y]
for p, q in zip(G, G[1:]):
    for j in range(len(X) - 1): bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
add(bm, "roof")
for y in Y[1:-1]:                                             # glazing bars
    bm = bmesh.new(); R = [[bm.verts.new((x, y + dy, arch(x, y) + dz)) for dy, dz in ((-.022, .012), (.022, .012), (.022, .026), (-.022, .026))] for x in X]
    for p, q in zip(R, R[1:]):
        for j in range(4): bm.faces.new((p[j], q[j], q[(j + 1) % 4], p[(j + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(bm, "steel")
sl = Matrix.Translation((0, YB, 0)) @ Matrix.Rotation(math.atan(.085), 4, "X") @ Matrix.Translation((0, -YB, 0))
for s in (-1, 1):                                             # box gutters, downpipes, LED strips under the eaves
    a, b = sorted((s * 1.90, s * 2.06)); box(a, b, RB, RF, 2.62, 2.80, "steel", .012, 3, rot=sl); a, b = sorted((s * 1.66, s * 1.90)); box(a, b, RB + .3, RF - .5, 2.66, 2.70, "steel", rot=sl)
    a, b = sorted((s * 1.36, s * 1.42)); box(a, b, YB + .2, YF - .2, 2.70, 2.735, "dark", .004, rot=sl); a, b = sorted((s * 1.368, s * 1.412)); box(a, b, YB + .24, YF - .24, 2.692, 2.702, "lamp", rot=sl)
    tube(fillet([(s * 1.98, YB - .1, 2.64), (s * 1.98, YB - .1, 2.4), (s * (X1 + .06), YB - .1, 2.2), (s * (X1 + .06), YB - .1, .10), (s * (X1 + .16), YB - .1, .04)], .05), .038)
    for z in (.5, 1.6): box(*sorted((s * X1, s * (X1 + .11))), YB - .115, YB - .085, z, z + .03, "steel")
# glass walls: one pane per bay, held by a bottom shoe, a head rail and round patch fittings
for s in (-1, 1):
    x = s * (W + .12); tube([(x, PY[0], 1.09), (x, PY[-1], 1.09)], .02, n=10)
    for p, q in zip(PY, PY[1:]):
        bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, z)) for y, z in ((p + .055, 1.10), (q - .055, 1.10), (q - .055, eave(q) - .10), (p + .055, eave(p) - .10))]); add(bm, "glass")
        for y, z in ((p + .13, 1.22), (q - .13, 1.22), (p + .13, eave(p) - .22), (q - .13, eave(q) - .22)): tube([(x - .018, y, z), (x + .018, y, z)], .028, n=14)
        for z0 in (1.10,): box(x - .012, x + .012, p + .05, q - .05, z0 - .03, z0 + .025, "steel", .003)
    quad((s * (W + .142), 2.23, 2.72), (s, 0, 0), 1.72, .28, "name", "side"); box(*sorted((s * (W + .06), s * (W + .138))), 1.36, 3.10, 2.57, 2.87, "dark", .008)
bm = bmesh.new(); y = PY[0]; bm.faces.new([bm.verts.new(p) for p in ((-W - .07, y, 1.10), (W + .07, y, 1.10), (W + .07, y, eave(y) - .10), (-W - .07, y, eave(y) - .10))]); add(bm, "glass"); tube([(-W - .12, y, 1.09), (W + .12, y, 1.09)], .02)
box(-W - .12, W + .12, y - .03, y + .03, eave(y) - .10, eave(y) - .02, "steel", .004); tube([(0, y, 1.09), (0, y, eave(y) - .05)], .018)
# front fascia: roller-shutter housing with the lit station sign on it
f = eave(3.5); box(-1.86, 1.86, 3.36, 3.70, f - .40, f + .22, "dark", .014, 3); quad((0, 3.706, f - .09), (0, 1, 0), 3.60, .54, "name", "fascia")
for z in (f - .39, f + .20): box(-1.88, 1.88, 3.35, 3.72, z - .012, z + .016, "steel", .004)
box(-W, W, 3.42, 3.60, f - .415, f - .395, "lamp")
for s in (-1, 1): box(*sorted((s * (W + .02), s * (W + .12)))[:2], 3.40, 3.52, .15, f - .38, "steel", .006)
# glazing stickers: Korean building code asks for a visible band on glass
for s in (-1, 1):
    for p, q in zip(PY[1:], PY[2:]):
        for k in np.arange(p + .16, q - .12, .11): box(*sorted((s * (W + .1235), s * (W + .1245))), k, k + .055, 1.55, 1.60, "white")

# ================================================================ things fixed to it / next to it
quad((X1 + .062, -.9, .60), (1, 0, 0), .86, .60, "sign", "map"); quad((X1 + .066, -.9, .861), (1, 0, 0), .86, .079, "name", "maptop"); box(X1, X1 + .055, -1.38, -.42, .25, .95, "steel", .01)
quad((-(X1 + .006), 2.6, .62), (-1, 0, 0), .42, .42, "print", "nosmoke"); quad((X1 + .006, 2.6, .62), (1, 0, 0), .42, .42, "print", "nosmoke"); quad((0, OPEN_B + .006, .52), (0, 1, 0), .84, .42, "print", "slip")
px, py = 2.75, 4.35                                           # pole sign
tube([(px, py, .02), (px, py, 4.15)], .055, n=20); tube([(px, py, 0), (px, py, .03)], .15, n=24); tube([(px, py, 4.15), (px, py, 4.19)], .062, "dark", 20); solid(px - .1, px + .1, py - .1, py + .1, 0, 4)
box(px - .37, px + .37, py - .09, py + .09, 2.22, 4.05, "dark", .02, 3)
for s in (-1, 1): quad((px, py + s * .093, 3.135), (0, s, 0), .70, 1.75, "name", "pole")
# ground
GX0, GX1 = -5.2, 4.6; HB = YB - .24
for a, b, c, d in ((GX0, -X1, -9.5, 13), (X1, GX1, -9.5, 13), (-X1, X1, -9.5, HB), (-X1, X1, 3.62, 13)): box(a, b, c, d, -.1, 0, "paver", drop="-z -x +x -y +y")
box(GX1, GX1 + .2, -9.5, 13, -.16, .004, "granite", .012, 3, drop="-z"); box(GX1 + .2, 11, -9.5, 13, -.3, -.15, "asphalt", drop="-z -x")
box(GX1 + .5, GX1 + .62, -9.5, 13, -.151, -.148, "yellow", drop="-z"); 
for y in np.arange(-9, 13, 5): box(8.0, 8.12, y, y + 3, -.151, -.147, "paint", drop="-z")
box(-1.35, 1.35, 3.80, 4.10, -.001, .005, "tactile", drop="-z"); box(-.15, .15, 4.10, 7.4, -.001, .005, "tactbar", drop="-z"); box(-.3, .3, 7.4, 8.0, -.001, .005, "tactile", drop="-z")
for a, b, c, d in ((-.15, .15, 8.0, 13),): box(a, b, c, d, -.001, .005, "tactbar", drop="-z")
for y in (5.6, 7.4, 9.2, 11): tube([(4.25, y, 0), (4.25, y, .86)], .055, n=18); tube([(4.25, y, .86), (4.25, y, .90)], .058, "dark", 18); tube([(4.25, y, .66), (4.25, y, .76)], .0562, "yellow", 18); solid(4.17, 4.33, y - .08, y + .08, 0, .9)
# back wall of the pavement: brick building with a closed shop
bx = GX0
box(bx - .3, bx, -9.5, -4.2, 0, 7.5, "brick", drop="-z -x"); box(bx - .3, bx, 1.0, 5.5, 0, 7.5, "brick", drop="-z -x"); box(bx - .3, bx, 10.7, 13, 0, 7.5, "brick", drop="-z -x"); solid(bx - .3, bx, -9.5, 13, 0, 7)
sa, sb, sd = -4.2, 1.0, bx - 2.6                              # shop interior behind glass: never entered, only looked at
box(sd, bx, sa, sb, 0, .03, "ftile", drop="-z -x +x -y +y"); box(sd, bx, sa, sb, 2.5, 2.55, "white", drop="+z -x +x -y +y"); quad((sd + .02, (sa + sb) / 2, 1.27), (1, 0, 0), 5.2, 2.08, "sign", "shelf")
quad((bx - 1.35, sa + .02, 1.25), (0, 1, 0), 2.5, 1.67, "sign", "fridge"); quad((bx - 1.35, sb - .02, 1.25), (0, -1, 0), 2.5, 1.17, "sign", "shelfb"); box(sd, bx, sa, sa + .015, 0, 2.5, "white", drop="-y -z +z"); box(sd, bx, sb - .015, sb, 0, 2.5, "white", drop="+y -z +z")
box(bx - 1.35, bx - .75, -3.2, -1.6, .03, .95, "white", .01); box(bx - 1.40, bx - .70, -3.25, -1.55, .95, .99, "stone", .006); box(bx - 1.15, bx - .95, -2.6, -2.2, .99, 1.28, "dark", .01)
box(bx - 1.3, bx - .9, -.6, .6, .03, 1.25, "steel", .01); quad((bx - .895, 0, .66), (1, 0, 0), 1.16, .54, "sign", "shelfb"); quad((bx - .895, 0, 1.0), (1, 0, 0), 1.16, .54, "sign", "shelfb")
for y in (-3.0, -1.3, .3): box(bx - 2.2, bx - .5, y - .07, y + .07, 2.46, 2.5, "lamp")
for y in (sa, -2.55, -1.65, -.75, sb - .07): box(bx - .10, bx - .02, y, y + .07, 0, 2.5, "dark", .004)
for z0, z1 in ((0, .10), (2.12, 2.18), (2.44, 2.52)): box(bx - .10, bx - .02, sa, sb, z0, z1, "dark", .004)
bm = bmesh.new(); bm.faces.new([bm.verts.new((bx - .06, y, z)) for y, z in ((sa, .1), (sb, .1), (sb, 2.44), (sa, 2.44))]); add(bm, "glass")
for y in (-1.72, -1.50): tube([(bx - .01, y, .9), (bx - .01, y, 1.35)], .014)
box(bx - .3, bx + .10, sa, sb, 2.52, 3.24, "dark", .012); quad((bx + .105, (sa + sb) / 2, 2.88), (1, 0, 0), 5.1, .646, "sign", "mart"); box(bx - .3, bx, sa, sb, 3.24, 7.5, "brick", drop="-x")
for k in range(3):
    y0 = sa + .35 + k * 1.6; box(bx - .02, bx + .05, y0 - .06, y0 + 1.36, 4.42, 4.50, "conc", .01)
    for u0, u1, v0, v1 in ((y0, y0 + 1.3, 4.5, 4.56), (y0, y0 + 1.3, 5.84, 5.9), (y0, y0 + .06, 4.5, 5.9), (y0 + 1.24, y0 + 1.3, 4.5, 5.9), (y0 + .62, y0 + .68, 4.5, 5.9)): box(bx - .01, bx + .035, u0, u1, v0, v1, "white", .004)
    box(bx - .01, bx + .008, y0, y0 + 1.3, 4.5, 5.9, "dark")
for y, z in ((1.75, 2.9), (2.85, 2.9), (4.55, 4.5)):         # outdoor aircon units with their pipes
    box(bx, bx + .30, y - .42, y + .42, z, z + .66, "white", .02, 3); quad((bx + .303, y, z + .33), (1, 0, 0), .80, .633, "print", "ac")
    for q in (-.3, .3): box(bx, bx + .34, y + q - .02, y + q + .02, z - .05, z, "steel"); tube([(bx + .02, y + q, z - .30), (bx + .32, y + q, z - .03)], .010, "steel", 6)
    tube(fillet([(bx + .12, y + .42, z + .2), (bx + .12, y + .52, z + .2), (bx + .05, y + .52, z - .3), (bx + .05, y + .52, z - .9)], .06), .022, "white", 8)
y = 3.75; box(bx + .12, bx + 1.42, y - .09, y + .09, 3.0, 3.62, "dark", .012, 3)
for n_ in (-1, 1): quad((bx + .77, y + n_ * .093, 3.31), (0, n_, 0), 1.24, .585, "sign", "karaoke")
for z in (3.1, 3.5): tube([(bx, y, z), (bx + .14, y, z)], .018, "dark", 8)
box(3.45, 4.15, -6.3, -4.9, 0, .12, "conc", .01); box(3.50, 4.10, -6.25, -4.95, .12, 1.42, "green", .012, 2, s=True); box(3.46, 4.14, -6.29, -4.91, 1.42, 1.47, "green", .01)      # street power cabinet, covered in stickers
quad((3.494, -5.6, .76), (-1, 0, 0), 1.28, 1.05, "print", "util"); quad((3.8, -4.944, .66), (0, 1, 0), .58, .476, "print", "util")
for a, b, cell in ((5.5, 10.7, "dabang"),):
    box(bx - .3, bx, a, b, 2.75, 7.5, "brick", drop="-x"); n = 40; h = 2.45 / n; bm = bmesh.new(); vs = []
    for i in range(n):
        for dz, dy in ((0, 0), (.12, .010), (.5, .016), (.88, .010)): vs.append((i * h + dz * h, dy))
    vs.append((2.45, 0)); p = [bm.verts.new((bx - .16 + d, a + .06, z)) for z, d in vs]; q = [bm.verts.new((bx - .16 + d, b - .06, z)) for z, d in vs]
    for i in range(len(vs) - 1): bm.faces.new((p[i], q[i], q[i + 1], p[i + 1]))
    add(bm, "shutter"); box(bx - .2, bx + .06, a, b, 2.45, 2.78, "dark", .01)
    for y in (a, b - .07): box(bx - .2, bx + .01, y, y + .07, 0, 2.45, "steel", .004)
    for k in range(3):                                       # upstairs windows
        y0 = a + .35 + k * 1.6; box(bx - .02, bx + .05, y0 - .06, y0 + 1.36, 4.02, 4.10, "conc", .01)
        for u0, u1, v0, v1 in ((y0, y0 + 1.3, 4.1, 4.16), (y0, y0 + 1.3, 5.44, 5.5), (y0, y0 + .06, 4.1, 5.5), (y0 + 1.24, y0 + 1.3, 4.1, 5.5), (y0 + .62, y0 + .68, 4.1, 5.5)): box(bx - .01, bx + .035, u0, u1, v0, v1, "white", .004)
        box(bx - .01, bx + .008, y0, y0 + 1.3, 4.1, 5.5, "warm" if False else "dark")
    if cell: box(bx, bx + .14, 6.4, 9.8, 2.86, 3.80, "dark", .012); quad((bx + .146, 8.1, 3.33), (1, 0, 0), 1.9, .895, "sign", cell)
# street light just out of the way of the mouth
lx, ly = 4.2, -2.2; tube([(lx, ly, 0), (lx, ly, .9)], .09, "dark", 18); tube(fillet([(lx, ly, .9), (lx, ly, 6.3), (lx - 1.5, ly, 6.55)], .6, 8), .05, "dark", 16); box(lx - 2.05, lx - 1.35, ly - .13, ly + .13, 6.50, 6.60, "dark", .02, 3); box(lx - 2.0, lx - 1.45, ly - .10, ly + .10, 6.488, 6.503, "warm"); solid(lx - .1, lx + .1, ly - .1, ly + .1, 0, 6)

# ================================================================ join, UVs
names = list(M); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
for o in PARTS:
    k = o.data.materials[0].name; i = len(bm.faces); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); t = M[k][2]; cell = o["cell"]
    for f in bm.faces[i:]:
        f.material_index = names.index(k); f.smooth = True; n = f.normal
        if cell:
            u0, v0, u1, v1 = ATLAS[cell]
            for l, (u, v) in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l[uv].uv = (u, v)
            continue
        ax = max(range(3), key=lambda q: abs(n[q]))
        for l in f.loops: c = l.vert.co; l[uv].uv = [v / t for v in ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]]
me = bpy.data.meshes.new("Exit"); bm.to_mesh(me); bm.free()
for o in PARTS: bpy.data.objects.remove(o, do_unlink=True)
ex = bpy.data.objects.new("Exit", me); sc.collection.objects.link(ex)
for n in names: me.materials.append(MAT[n])
me.set_sharp_from_angle(angle=math.radians(38)); bpy.context.view_layer.objects.active = ex; ex.select_set(True)
w = ex.modifiers.new("wn", "WEIGHTED_NORMAL"); w.keep_sharp = True; bpy.ops.object.modifier_apply(modifier="wn"); me = ex.data
me.uv_layers.new(name="Lightmap"); me.uv_layers.active = me.uv_layers["Lightmap"]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0005, area_weight=0)
bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, shape_method="AABB", margin_method="FRACTION", margin=2.0 / PX); bpy.ops.object.mode_set(mode="OBJECT")
me.calc_loop_triangles(); print("DONE tris", len(me.loop_triangles), flush=True)
json.dump(dict(solids=SOLID, stairs=STAIRS, atlas=ATLAS, street=[GX0, GX1, 11, -9.5, 13], hall=dict(hx=HX, y0=Y0H, yp=YP, gy=GY, c=C, op=OPW - .10, lanes=CELLX)), open(ROOT + "/demo/src/exit_data.json", "w"))

# ================================================================ light bake
if BAKE:
    sc.render.engine = "CYCLES"; P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "METAL"; P.get_devices()
    for d in P.devices: d.use = d.type == "METAL"
    sc.cycles.device = "GPU"; sc.cycles.samples = SPP; sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 4; sc.cycles.transparent_max_bounces = 12
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.35, .5, 1, 1); bg.inputs[1].default_value = .10
    for x, y, z, e, c in ((7.5, 12, 7, 2600, (1, .74, .46)), (7.5, -13, 7, 2000, (1, .74, .46))):      # neighbouring street lights outside the patch
        l = bpy.data.lights.new("s", "SPOT"); l.energy = e; l.color = c; l.spot_size = 2.4; l.spot_blend = .8; l.shadow_soft_size = .2; q = bpy.data.objects.new("s", l); q.location = (x, y, z); sc.collection.objects.link(q)
    img = bpy.data.images.new("lightmap", PX, PX, float_buffer=True); img.colorspace_settings.name = "Non-Color"
    for m in MAT.values(): t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t
    b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False
    t0 = time.time(); bpy.ops.object.bake(type="DIFFUSE", margin=2, target="IMAGE_TEXTURES"); print("DONE bake", round(time.time() - t0), "s", flush=True)
    a = np.empty(PX * PX * 4, np.float32); img.pixels.foreach_get(a); np.save(ROOT + "/build/exit_lm.npy", a.reshape(PX, PX, 4)[::-1, :, :3])
# ================================================================ export with real surfaces
IM = {}
def tex(nt, f, srgb):
    p = TX + f; IM[p] = IM.get(p) or bpy.data.images.load(p); IM[p].colorspace_settings.name = "sRGB" if srgb else "Non-Color"; t = nt.nodes.new("ShaderNodeTexImage"); t.image = IM[p]; return t
for k, m in MAT.items():
    c, t, _, ro, met = M[k]; nt = m.node_tree; nt.nodes.clear(); p = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(p.outputs[0], o.inputs[0])
    p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = ro; p.inputs["Metallic"].default_value = met
    if t: nt.links.new(tex(nt, t + (".png" if t == "signs" else ".jpg"), True).outputs[0], p.inputs["Base Color"])
    if t in SETS and SETS[t] >= 2:
        s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tex(nt, t + "_orm.jpg", False).outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], p.inputs["Roughness"]); nt.links.new(s.outputs[2], p.inputs["Metallic"])
    if t in SETS and SETS[t] != 2: n = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex(nt, t + "_n.jpg", False).outputs[0], n.inputs["Color"]); nt.links.new(n.outputs[0], p.inputs["Normal"])
me.uv_layers.active = me.uv_layers["UVMap"]; me.uv_layers["UVMap"].active_render = True
bpy.ops.export_scene.gltf(filepath=ROOT + "/demo/exit.glb", export_format="GLB", export_yup=True, export_animations=False, export_cameras=False, export_lights=False, export_image_format="AUTO", use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/build/exit.blend"); print("DONE", os.path.getsize(ROOT + "/demo/exit.glb") // 1000, "KB")
