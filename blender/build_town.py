"""The street around exit 2 as real geometry: buildings on both sides, road, crossing, shelter, cars, trees, wires. Same plan coordinates as build_exit.py.
Blender -b --factory-startup -P blender/build_town.py -- [lightmap_px] [samples] [nobake]          (after build_exit.py and street_textures.py)
Out: demo/town.bin (own compact mesh format, see demo/src/town.js), demo/src/town_data.json, build/town_lm.npy, build/exit_town_lm.npy (the exit patch relit by the new street)"""
import os, random, gzip
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_exit.py")).read()
exec(compile(SRC[:SRC.index("# name: (bake colour")], "build_exit_head", "exec"))
ATLAS = json.load(open(ROOT + "/build/street_tex/atlas.json"))
# name: (bake colour, tile metres)
M = dict(granite=((.50, .49, .47), 1.2), stone=((.46, .45, .44), 1.2), paver=((.33, .31, .29), 1.2), asphalt=((.09, .09, .09), 2), tactile=((.62, .42, .06), .3), tactbar=((.62, .42, .06), .3), steel=((.55, .56, .57), 1), brick=((.32, .14, .10), 1.2),
         dark=((.05, .055, .06), 1), rubber=((.03, .03, .03), 1), shutter=((.42, .43, .43), 1), white=((.75, .75, .73), 1), conc=((.36, .35, .33), 1), yellow=((.7, .48, .05), 1), green=((.34, .39, .35), 1), glass=((.8, .85, .85), 1), lamp=((1, 1, 1), 1), warm=((1, 1, 1), 1),
         tile=((.7, .69, .64), 1.2), ftile=((.6, .58, .54), 1.2), print=((.6, .6, .58), 1), sign=((0, 0, 0), 1), name=((0, 0, 0), 1), roof=((.8, .85, .85), 1), paint=((.7, .7, .66), 1),                                          # only on the exit
         tileW=((.60, .59, .55), 1.2), tileB=((.45, .37, .27), 1.2), tileG=((.26, .33, .31), 1.2), tileR=((.30, .15, .13), 1.2), rendA=((.38, .38, .38), 2.4), rendB=((.56, .51, .42), 2.4), rendC=((.30, .35, .41), 2.4),
         tsign=((0, 0, 0), 1), win=((0, 0, 0), 1), tprint=((.4, .4, .4), 1), pane=((.02, .025, .03), 1), ledR=((1, 1, 1), 1), bark=((.16, .13, .10), 1), bag=((.05, .07, .06), 1), tank=((.62, .42, .05), 1), tent=((.75, .24, .05), 1),
         carW=((.72, .72, .71), 1), carK=((.03, .03, .035), 1), carO=((.72, .26, .03), 1), carS=((.33, .36, .40), 1), carB=((.05, .09, .20), 1), mark=((.66, .66, .63), 1))
EM = dict(sign=(.80, .82, .85, 3.2), name=(.35, .38, .42, 3.2), lamp=(1, .96, .88, 62), warm=(1, .74, .46, 300), tsign=3.2, win=2.4, ledR=(1, .08, .04, 8))
FX = {"tsign", "win", "ledR", "lamp", "warm", "glass", "pane"}                 # no lightmap
exec(compile(SRC[SRC.index("MAT = {}"):SRC.index("# ================================================================ stairs")].replace("(*EM[k][:3], 1)", "(*(EM[k] if isinstance(EM[k], tuple) else (1, 1, 1, EM[k]))[:3], 1)").replace("= EM[k][3]", "= EM[k][3] if isinstance(EM[k], tuple) else EM[k]"), "build_exit_tools", "exec"))
R = random.Random(12); NEAR, FAR = -5.2, 22.0; CA, CB = 4.6, 19.0; Y0, Y1 = -27.0, 32.0; END = 46.0; EX = (-9.5, 13.0); RZ = -.15


def cyl(c, r, h, mat, axis="z", n=16, r2=None, bev=0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if axis != "z": bm.transform(Matrix.Rotation(math.pi / 2, 4, "Y" if axis == "x" else "X"))
    bm.transform(Matrix.Translation(c)); return add(bm, mat, bev)


def group(f, T):
    """run f() and move everything it made (and its colliders) by the matrix T; colliders only support quarter/half turns"""
    a, b = len(PARTS), len(SOLID); f()
    for o in PARTS[a:]: o.data.transform(T)
    for s in SOLID[b:]:
        p, q = T @ Vector((s[0], s[2], s[4])), T @ Vector((s[1], s[3], s[5])); s[:] = [round(v, 3) for i in range(3) for v in sorted((p[i], q[i]))]


# ================================================================ ground
G = dict(drop="-z -x +x -y +y")
for a, b in ((-END, EX[0]), (EX[1], END)):
    box(NEAR, CA, a, b, -.1, 0, "paver", **G); box(CA, CA + .2, a, b, -.16, .004, "granite", .012, 2, drop="-z -y +y"); box(CA + .2, 11, a, b, -.3, RZ, "asphalt", **G); box(CA + .5, CA + .62, a, b, RZ - .001, RZ + .002, "yellow", drop="-z")
box(11, CB - .2, -END, END, -.3, RZ, "asphalt", **G); box(CB - .2, CB, -END, END, -.16, .004, "granite", .012, 2, drop="-z -y +y"); box(CB, FAR, -END, END, -.1, 0, "paver", **G); box(CB - .62, CB - .5, -END, END, RZ - .001, RZ + .002, "yellow", drop="-z")
XW = (7.6, 11.6); MID = (CA + CB) / 2                                                                   # crossing
def mark(x0, x1, y0, y1, m="mark"): box(x0, x1, y0, y1, RZ - .001, RZ + .003, m, drop="-z")
x = CA + .75
while x < CB - 1: mark(x, x + .45, *XW); x += .92
for s in (-1, 1): mark(MID + s * .12 - .06, MID + s * .12 + .06, -END, XW[0] - 3.4, "yellow"); mark(MID + s * .12 - .06, MID + s * .12 + .06, XW[1] + 3.4, END, "yellow")
mark(MID + .2, CB - .8, XW[0] - 3.2, XW[0] - 2.85); mark(CA + .8, MID - .2, XW[1] + 2.85, XW[1] + 3.2)
for lx in ((CA + MID) / 2, (CB + MID) / 2):
    y = -END
    while y < END - 3:
        if not XW[0] - 6 < y < XW[1] + 3.4: mark(lx - .06, lx + .06, y, y + 3)
        y += 8
for x0, x1 in ((CA - .72, CA - .1), (CB + .1, CB + .72)): box(x0, x1, XW[0] + .4, XW[1] - .4, -.01, .004, "tactile", drop="-z")
for x, y in ((9.4, -15), (14.2, 3), (15.8, 21), (8.0, 24)): cyl((x, y, RZ + .002), .34, .012, "dark", n=24); cyl((x, y, RZ + .006), .28, .012, "steel", n=24)
for y in (-20, -3, 17, 29): box(CB - .95, CB - .65, y, y + .5, RZ, RZ + .008, "dark"); [box(CB - .93, CB - .67, y + .04 + i * .06, y + .07 + i * .06, RZ + .008, RZ + .014, "steel") for i in range(7)]


# ================================================================ buildings. Local frame: y along the street, d = metres out of the facade
SG = {"n": 0, "p": 0}
class Front:
    def __init__(s, side): s.s = 1 if side == "near" else -1; s.x = NEAR if side == "near" else FAR; s.back = "-x" if s.s > 0 else "+x"
    def box(s, y0, y1, d0, d1, z0, z1, mat, bev=0, drop="", **k): a, b = sorted((s.x + s.s * d0, s.x + s.s * d1)); return box(a, b, y0, y1, z0, z1, mat, bev, 2, drop=drop.replace("back", s.back), **k)
    def quad(s, y, d, z, w, h, mat, cell=None): return quad((s.x + s.s * d, y, z), (s.s, 0, 0), w, h, mat, cell)
    def pt(s, y, d, z): return (s.x + s.s * d, y, z)


def frame(F, a, b, z0, z1, d, mat, t=.05, cols=1, dep=.06):
    for q in (a, b - t): F.box(q, q + t, d, d + dep, z0, z1, mat, drop="back -z +z")
    for q in (z0, z1 - t): F.box(a + t, b - t, d, d + dep, q, q + t, mat, drop="back -y +y")
    for i in range(1, cols): q = a + (b - a) * i / cols; F.box(q - t / 2, q + t / 2, d, d + dep, z0 + t, z1 - t, mat, drop="back -z +z")


def shutter(F, a, b, h, d=-.12):
    n = 20; q = h / n; bm = bmesh.new(); vs = [(i * q + k * q, e) for i in range(n) for k, e in ((0, 0), (.14, .014), (.86, .014))] + [(h, 0)]
    P = [[bm.verts.new(F.pt(y, d + e, z)) for z, e in vs] for y in (a, b)]
    for i in range(len(vs) - 1): bm.faces.new((P[0][i], P[1][i], P[1][i + 1], P[0][i + 1]))
    bm.normal_update()
    if bm.faces[:][0].normal.x * F.s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    add(bm, "shutter"); F.box(a, b, d, d + .05, 0, .07, "dark", drop="back"); F.box(a, b, d - .1, d + .14, h, h + .28, "dark", .01)
    for y in (a, b - .06): F.box(y, y + .06, d, d + .08, 0, h, "steel", drop="back -z +z")


def aircon(F, y, z, d=0):
    F.box(y - .42, y + .42, d + .08, d + .40, z, z + .62, "white", .015); c = F.pt(y - .1, d + .405, z + .31); cyl(c, .25, .02, "dark", "x", 18); cyl(F.pt(y - .1, d + .415, z + .31), .06, .02, "white", "x", 10)
    for k in (-.3, .3): F.box(y + k - .02, y + k + .02, d, d + .42, z - .05, z, "steel")
    tube([F.pt(y + .4, d + .14, z + .1), F.pt(y + .52, d + .1, z - .1), F.pt(y + .52, d + .05, z - .9)], .02, "white", 6)


def projecting(F, y, z, i, lit):
    F.box(y - .08, y + .08, .22, 1.10, z, z + 1.12, "dark", .015)
    for n in (-1, 1): quad(F.pt(y + n * .086, .66, z + .56), (0, n, 0), .82, 1.04, "tsign" if lit else "tprint", f"p{i % 12}")
    for q in (z + .2, z + .92): F.box(y - .02, y + .02, 0, .24, q - .02, q + .02, "steel")


def building(side, y0, w, fl, wall, shops, hi=True, door=0, roof="tank", lit=.4, trim="conc"):
    F = Front(side); y1 = y0 + w; G1 = 3.9; H = G1 + fl * 3.1; far = not hi
    F.box(y0, y1, -9, -.25, G1, H, wall, drop="-z back" if False else "-z"); F.box(y0, y1, -9, -1.9, 0, G1, wall, drop="-z +z")
    # ground floor
    bays = max(1, round((w - (1.5 if door else 0)) / 4.3)); a0, a1 = y0 + (1.5 if door == 1 else 0), y1 - (1.5 if door == 2 else 0); bw = (a1 - a0) / bays
    if door:
        a, b = (y0, y0 + 1.5) if door == 1 else (y1 - 1.5, y1); F.box(a, a + .2, -1.9, 0, 0, G1, wall, drop="-z +z back"); F.box(b - .2, b, -1.9, 0, 0, G1, wall, drop="-z +z back"); F.box(a + .2, b - .2, -.9, 0, 2.5, G1, wall, drop="+z back")
        F.quad((a + b) / 2, -.88, 1.25, 1.1, 2.5, "win", "door"); F.box(a + .1, b - .1, 0, .55, 2.52, 2.60, trim, .01); F.box(a + .2, b - .2, -.9, .12, 0, .12, "stone", .01, drop="-z"); F.box(a + .5, b - .5, -.5, -.35, 2.47, 2.5, "lamp")
    for i in range(bays):
        a, b = a0 + i * bw, a0 + (i + 1) * bw; kind = shops[i % len(shops)] if isinstance(shops, (list, tuple)) else shops; ci, on, room = kind; p = .16
        for u, v in ((a, a + p), (b - p, b)): F.box(u, v, -1.9 if room is not None else -.3, 0, 0, G1, wall, drop="-z +z back")
        F.box(a + p, b - p, -.25, 0, 2.72, G1, wall, drop="+z back"); a, b = a + p, b - p; sw = min(b - a - .1, 4.6); sh = sw / 5.1; m = (a + b) / 2
        F.box(m - sw / 2 - .04, m + sw / 2 + .04, 0, .17, 2.80, 2.88 + sh, "dark", .015 if hi else 0, drop="back"); F.quad(m, .176, 2.84 + sh / 2, sw, sh, "tsign" if on else "tprint", f"s{ci}")
        if room is not None:
            F.quad(m, -1.88, 1.36, b - a, 2.72, "win", f"r{room}"); F.box(a, b, -1.9, -.12, -.02, .05, "stone", drop="-z back"); F.box(a, b, -1.9, -.12, 2.68, 2.74, "white", drop="+z back"); F.box(a + .5, b - .5, -.95, -.80, 2.655, 2.685, "lamp"); [F.box(u, u + .012, -1.88, -.2, .05, 2.69, "white", drop="-z +z back") for u in (a, b - .012)]
            F.quad(m, -.14, 1.36, b - a, 2.72, "glass"); frame(F, a, b, .02, 2.72, -.16, "dark", .06, max(2, round((b - a) / 1.15)), .08); F.box(a, b, -.16, -.06, .02, .32, "steel", .008); F.box(m - .5, m - .46, -.09, -.04, .85, 1.45, "steel", .006)
        else:
            if ci % 5 == 3 and hi: F.quad(m, -.09, 1.25, b - a, 2.5, "tprint", "graf"); F.box(a, b, -.2, 0, 2.46, 2.74, "dark", .01)
            else: shutter(F, a, b, 2.45)
    # upper floors
    n = max(2, round(w / 1.9)); ww = w / n
    for f in range(fl):
        z = G1 + f * 3.1; on = R.random() < lit; F.box(y0, y1, -.25, 0, z, z + .95, wall, drop="-z +z back" if f else "back"); F.box(y0, y1, -.25, 0, z + 2.5, z + 3.1, wall, drop="-z +z back" if f < fl - 1 else "-z back")
        for i in range(n + 1): c = y0 + i * ww; F.box(max(y0, c - ww * .13), min(y1, c + ww * .13), -.25, 0, z + .95, z + 2.5, wall, drop="-z +z back")
        F.box(y0, y1, -.25, .07, z + .90, z + .95, trim, drop="back"); wc = R.choice(("w0", "w1", "w2", "w3", "w4", "w5", "w6"))
        for i in range(n):
            a, b = y0 + (i + .13) * ww, y0 + (i + .87) * ww; F.quad((a + b) / 2, -.19, z + 1.725, b - a, 1.55, "win" if on and R.random() < .8 else "pane", wc)
            if hi: frame(F, a, b, z + .95, z + 2.5, -.19, "white" if wall != "tileW" else "dark", .045, 2)
        if hi and R.random() < .72: sw = min(w * .62, 3.5); u = y0 + .3 + R.random() * (w - sw - .6); F.box(u - .03, u + sw + .03, 0, .10, z + .10, z + .16 + sw / 5.1, "dark"); F.quad(u + sw / 2, .106, z + .13 + sw / 10.2, sw, sw / 5.1, "tsign" if on or R.random() < .3 else "tprint", f"s{(SG['n'] * 7 + 4) % 20}"); SG["n"] += 1
        elif hi and R.random() < .8: aircon(F, y0 + ww * (R.randrange(n) + .5), z + .18)
    F.box(y0, y1, -.25, 0, H, H + .85, wall, drop="-z"); F.box(y0 - .03, y1 + .03, -.30, .06, H + .85, H + .93, trim)
    for u, v in ((y0, y0 + .2), (y1 - .2, y1)): F.box(u, v, -9, -.25, H, H + .85, wall, drop="-z")
    if hi:
        tube([F.pt(y0 + .1, .06, .1), F.pt(y0 + .1, .06, H + .4)], .045, "steel", 8)
        for k in range(fl - 1 if fl > 1 else 1): projecting(F, y1 - .25, 4.15 + k * 1.32, SG["p"], R.random() < .7); SG["p"] += 1
    c = (y0 + y1) / 2
    if roof == "tank": cyl(F.pt(c + 1, -3.4, H + 1.5), .85, 1.6, "tank", n=20); cyl(F.pt(c + 1, -3.4, H + 2.4), .85, .3, "tank", n=20, r2=.3); [F.box(c + 1 + u - .04, c + 1 + u + .04, -3.4 + v - .04, -3.4 + v + .04, H, H + .75, "steel") for u in (-.5, .5) for v in (-.5, .5)]
    if roof == "room": F.box(c - 1.8, c + 1.4, -5.5, -2.4, H, H + 2.5, wall, drop="-z"); F.box(c - 2, c + 1.6, -5.7, -2.2, H + 2.5, H + 2.62, trim); F.quad(c + .4, -2.39, H + 1.5, 1, .8, "win", "w3"); tube([F.pt(c - 1, -4, H + 2.6), F.pt(c - 1, -4, H + 5)], .025, "steel", 6); [tube([F.pt(c - 1.5, -4, H + q), F.pt(c - .5, -4, H + q)], .012, "steel", 4) for q in (4.2, 4.5, 4.8)]
    if roof == "cross": F.box(c - .9, c + .9, -2.6, -.8, H, H + 2.4, wall, drop="-z"); cyl(F.pt(c, -1.7, H + 3.6), 1.15, 2.4, "conc", n=4, r2=.05); F.box(c - .06, c + .06, -1.76, -1.64, H + 4.7, H + 6.7, "ledR"); F.box(c - .55, c + .55, -1.76, -1.64, H + 5.8, H + 5.92, "ledR")
    return y1


O = lambda c, r=None: (c, True, r)                            # lit sign + open shop with interior r
Z = lambda c, on=False: (c, on, None)                         # shutter down
# far side, seen first when coming up the stairs
y = -46.0
for w, fl, wall, sh, hi, dr, rf in ((9.6, 4, "rendA", [Z(9), Z(10)], 0, 0, "tank"), (9.0, 3, "tileB", [Z(2), Z(12, True)], 1, 1, "room"), (10.4, 5, "tileW", [O(5, 0), Z(15), O(1, 1)][:2], 1, 2, "tank"), (8.8, 3, "brick", [O(3, 3), Z(16)], 1, 1, "room"),
                                    (11.0, 6, "tileG", [O(1, 1), O(8, 4)], 1, 2, "cross"), (9.4, 4, "rendB", [O(0, 0), Z(13, True)], 1, 1, "tank"), (10.2, 5, "tileR", [Z(10), O(2, 2)], 1, 2, "room"), (11.0, 4, "rendC", [O(3, 3), Z(11)], 1, 1, "tank"), (9.0, 5, "tileW", [Z(0), Z(6, True)], 0, 0, "room")):
    y = building("far", y, w, fl, wall, sh, bool(hi), dr, rf) + (.0 if hi else .5)
    if rf == "cross": GAP = y; y += 1.3                       # a gap between houses
# near side, either end of the brick building over the exit
y = 13.0 + 1.6
for w, fl, wall, sh, hi, dr, rf in ((9.0, 3, "tileB", [O(12, 0), Z(9)], 1, 2, "tank"), (10.0, 4, "rendA", [Z(15), O(13, 4)], 1, 1, "room"), (11.0, 5, "tileW", [Z(18), Z(7, True)], 0, 0, "tank")): y = building("near", y, w, fl, wall, sh, bool(hi), dr, rf)
y = -9.5
for w, fl, wall, sh, hi, dr, rf in ((9.2, 4, "tileG", [O(16, 2), Z(19)], 1, 1, "room"), (9.0, 3, "rendB", [Z(14), O(5, 0)], 1, 2, "tank"), (10.0, 5, "brick", [Z(17), Z(4, True)], 0, 0, "room"), (9.0, 3, "tileW", [Z(8), Z(9)], 0, 0, "tank")): y -= w; building("near", y, w, fl, wall, sh, bool(hi), dr, rf)
# two more floors on the brick house, and the gap next to it
F = Front("near"); F.box(-9.5, 13, -9, -.3, 0, 13.6, "brick", drop="-z +y" if False else "-z"); F.box(-9.5, 13, -.3, 0, 7.5, 7.75, "conc")
for f in range(2):
    z = 7.75 + f * 2.95; n = 12; ww = 22.5 / n; on = R.random() < .9; F.box(-9.5, 13, -.3, 0, z, z + .85, "brick", drop="-z +z back"); F.box(-9.5, 13, -.3, 0, z + 2.35, z + 2.95, "brick", drop="-z +z back" if not f else "-z back")
    for i in range(n + 1): c = -9.5 + i * ww; F.box(max(-9.5, c - .3), min(13, c + .3), -.3, 0, z + .85, z + 2.35, "brick", drop="-z +z back")
    for i in range(n): a = -9.5 + i * ww + .3; b = a + ww - .6; F.quad((a + b) / 2, -.2, z + 1.6, b - a, 1.5, "win" if R.random() < .36 else "pane", R.choice(("w1", "w3", "w6", "w2"))); frame(F, a, b, z + .85, z + 2.35, -.2, "white", .045, 2); F.box(a - .05, b + .05, 0, .07, z + .78, z + .85, "conc")
F.box(-9.5, 13, -.3, .05, 13.6, 14.4, "brick"); F.box(-9.55, 13.05, -.36, .1, 14.4, 14.5, "conc")
for y, z in ((-6, 8.0), (3, 8.0), (9, 10.95)): aircon(F, y, z - .1)
for side, a, b in (("near", 13, 14.6), ("far", GAP, GAP + 1.3)): F = Front(side); F.box(a, b, -9, -5, 0, 5, "rendA", drop="-z"); F.box(a, b, -5, 0, -.1, 0, "paver", drop="-z"); F.box(a + .05, b - .05, -1.3, -1.24, 0, 1.9, "green", .01); [F.box(a + .1 + i * .28, a + .13 + i * .28, -1.24, -1.2, .1, 1.8, "steel") for i in range(6) if a + .13 + i * .28 < b]
solid(NEAR - 9, NEAR, -END, EX[0], 0, 12); solid(NEAR - 9, NEAR, EX[1], END, 0, 12); solid(NEAR - 9, NEAR - .3, *EX, 0, 14); solid(FAR, FAR + 9, -END, END, 0, 14)


# ================================================================ street furniture
def streetlight(x, y, s):
    tube([(x, y, 0), (x, y, .9)], .09, "dark", 12); tube(fillet([(x, y, .9), (x, y, 6.3), (x + s * 1.5, y, 6.55)], .6, 6), .05, "dark", 10); a, b = sorted((x + s * 1.35, x + s * 2.05)); box(a, b, y - .13, y + .13, 6.50, 6.60, "dark", .02, 2); box(a + .05, b - .1, y - .10, y + .10, 6.488, 6.503, "warm"); solid(x - .1, x + .1, y - .1, y + .1, 0, 6); LIGHTS.append((x + s * 1.7, y, 6.45))
LIGHTS = []
for x, y, s in ((4.2, -21, 1), (4.2, 17.5, 1), (4.2, 38, 1), (4.2, -39, 1), (19.4, -30, -1), (19.4, -11.5, -1), (19.4, 5.6, -1), (19.4, 24, -1), (19.4, 41, -1)): streetlight(x, y, s)

def pole(x, y):
    cyl((x, y, 4.6), .15, 9.2, "conc", n=14, r2=.10); solid(x - .15, x + .15, y - .15, y + .15, 0, 9)
    for z in (8.2, 8.8): box(x - .8, x + .8, y - .04, y + .04, z, z + .08, "steel"); [cyl((x + k, y, z + .16), .04, .14, "white", n=8) for k in (-.7, 0, .7)]
    cyl((x + .34, y, 7.2), .22, .75, "shutter", n=16); box(x - .04, x + .3, y - .05, y + .05, 7.0, 7.08, "steel"); box(x - .17, x + .17, y - .20, y - .14, 1.1, 1.75, "yellow", .01)
POLES = [(19.55, v) for v in (-42, -19, 1.2, 19.5, 40)]
for p in POLES: pole(*p)
def wire(a, b, sag, r=.012): a, b = Vector(a), Vector(b); tube([a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in (i / 9 for i in range(10))], r, "rubber", 4)
for (x0, a), (x1, b) in zip(POLES, POLES[1:]):
    for k in (-.7, 0, .7): wire((x0 + k, a, 8.42), (x1 + k, b, 8.42), .55); wire((x0 + k, a, 9.02), (x1 + k, b, 9.02), .45)
    for k in range(3): wire((x0 - .1 + k * .1, a, 6.3 + k * .13), (x1 - .1 + k * .1, b, 6.3 + k * .13), .5 + k * .12, .018)
for y, q, z in ((-19, -17, 6.5), (1.2, 4, 7.2), (19.5, 21, 6.8), (1.2, -2, 6.2)): wire((19.6, y, 6.9), (FAR - .05, q, z), .3, .014)
for y, q, z in ((1.2, -4, 7.3), (19.5, 16, 6.6)): wire((19.5, y, 8.3), (NEAR + .1, q, z + 1.2), .9, .014)

def signal(x, y, s, sy):
    """mast with a horizontal signal over the road; pedestrians have green, so walking over is fine"""
    tube([(x, y, 0), (x, y, 5.6)], .085, "steel", 12); solid(x - .1, x + .1, y - .1, y + .1, 0, 5); tube([(x, y, 5.35), (x + s * 5.2, y, 5.6)], .05, "steel", 10); c = x + s * 4.5; box(c - .75, c + .75, y - .13, y + .13, 5.36, 5.76, "dark", .03)
    for i in range(4): cyl((c + (-.54 + i * .36) * -sy, y + sy * .14, 5.56), .135, .02, "ledR" if i == 0 else "pane", "y", 18); cyl((c + (-.54 + i * .36) * -sy, y + sy * .20, 5.70), .15, .012, "dark", "y", 12)
    box(x - .17, x + .17, y - .17 - .1, y + .17 - .1, 2.35, 3.12, "dark", .02)
    quad((x + s * .176, y - .1, 2.92), (s, 0, 0), .28, .28, "tprint", "man_r"); quad((x + s * .176, y - .1, 2.56), (s, 0, 0), .28, .28, "tsign", "man_g"); box(x - .08, x + .08, y - .12, y - .06, .95, 1.25, "yellow", .01)
signal(4.15, 12.1, 1, 1); signal(19.45, 7.1, -1, -1)
for x in (19.35,):                                           # the exit patch has its own on this side
    for y in (8.6, 9.6, 10.6): cyl((x, y, .38), .10, .76, "stone", n=14, bev=.012); cyl((x, y, .62), .103, .06, "yellow", n=14); solid(x - .1, x + .1, y - .1, y + .1, 0, .76)

def tree(x, y, seed):
    q = random.Random(seed); box(x - .5, x + .5, y - .5, y + .5, -.01, .012, "dark"); [box(x - .48, x + .48, y - .48 + i * .12, y - .43 + i * .12, .012, .02, "steel") for i in range(9) if abs(i - 4) > 1]
    def limb(p, d, L, r, n):
        pts = [p]
        for _ in range(3): d = (d + Vector((q.uniform(-.16, .16), q.uniform(-.16, .16), q.uniform(0, .14)))).normalized(); pts.append(pts[-1] + d * L / 3)
        k = 12 if r > .09 else 7 if r > .04 else 4; bm = bmesh.new(); up = d.orthogonal().normalized(); sd = d.cross(up); rings = [[bm.verts.new(v + (up * math.cos(t) + sd * math.sin(t)) * r * (1 - .40 * i / 3) * (1.45 if n == 4 and i == 0 else 1)) for t in (2 * math.pi * j / k for j in range(k))] for i, v in enumerate(pts)]
        for a, b in zip(rings, rings[1:]):
            for j in range(k): bm.faces.new((a[j], a[(j + 1) % k], b[(j + 1) % k], b[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(bm, "bark")
        if n:
            for _ in range(3 if n > 1 else 2): t = q.choice(pts[2:]) if n < 4 else pts[3 - (_ == 0)]; e = (d + Vector((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(.0, .5)))).normalized(); limb(t, e, L * q.uniform(.55, .75), r * .58, n - 1)
    limb(Vector((x, y, 0)), Vector((0, 0, 1)), 2.9, .10, 4); solid(x - .12, x + .12, y - .12, y + .12, 0, 4)
for i, (x, y) in enumerate(((19.6, -25), (19.6, -6.5), (19.6, 14.2), (19.6, 29.4), (3.95, -15), (3.95, -26), (3.95, 29.8))): tree(x, y, 40 + i)

def car(mat, taxi=False):
    """nose towards -y, on the road"""
    L = 2.33; arch = lambda c: [(c - .37 * math.cos(t), .31 + .37 * math.sin(t)) for t in (math.pi * i / 10 for i in range(11))]
    P = [(-L + .06, .24)] + [p for p in arch(-1.42)] + [p for p in arch(1.36)] + [(L - .08, .26), (L, .45), (L - .02, .86), (L - .16, .98), (1.62, 1.0), (-.98, .95), (-1.75, .84), (-L + .12, .70), (-L, .52)]
    bm = bmesh.new(); A, B = [[bm.verts.new((s * (.90 if z < .8 else .86) - s * max(0, abs(y) - 1.9) * .22, y, z)) for y, z in P] for s in (-1, 1)]; k = len(P)
    for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(A); bm.faces.new(B); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); add(bm, mat, .035, 2)
    lo = [(-.80, -1.02), (.80, -1.02), (.80, 1.72), (-.80, 1.72)]; hi_ = [(-.60, -.28), (.60, -.28), (.60, .98), (-.60, .98)]; bm = bmesh.new(); a = [bm.verts.new((*p, .95)) for p in lo]; b = [bm.verts.new((*p, 1.43)) for p in hi_]
    for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    if bm.faces[:][0].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    add(bm, "pane"); box(-.62, .62, -.32, 1.02, 1.415, 1.465, mat, .02)
    for i in range(4): tube([(*lo[i], .94), (*hi_[i], 1.43)], .035, mat, 6)
    for s in (-1, 1):
        tube([(s * .80, .40, .94), (s * .605, .36, 1.43)], .03, "dark", 6); tube([(s * .80, -1.0, .96), (s * .80, 1.7, .985)], .016, "steel", 5); box(*sorted((s * .84, s * 1.02)), -.86, -.70, .93, 1.06, mat, .02)
        for y in (-1.42, 1.36): cyl((s * .80, y, .31), .315, .20, "rubber", "x", 20, bev=.02); cyl((s * .895, y, .31), .20, .02, "steel", "x", 14); cyl((s * .60, y, .31), .36, .3, "rubber", "x", 14)
        box(*sorted((s * .52, s * .84)), -L - .005 + .05, -L + .14, .56, .68, "white", .015); box(*sorted((s * .50, s * .84)), L - .1, L + .004, .68, .82, "tileR", .012)
        for y in (-.05, .95): box(*sorted((s * .895, s * .912)), y, y + .16, .80, .825, "steel")
        box(*sorted((s * .892, s * .899)), .395, .405, .32, .92, "rubber")
    box(-.5, .5, -L - .008, -L + .05, .40, .54, "dark", .01); quad((0, L + .012, .52), (0, 1, 0), .50, .115, "tprint", "plate"); quad((0, -L - .012, .40), (0, -1, 0), .50, .115, "tprint", "plate"); box(-.92, .92, -L + .3, L - .3, .18, .25, "rubber")
    if taxi:
        box(-.34, .34, .18, .40, 1.465, 1.62, "dark", .02)
        for s in (-1, 1): quad((0, .29 + s * .116, 1.545), (0, s, 0), .36, .144, "tsign", "taxi")
        quad((.32, -.66, 1.12), (0, -.62, .78), .22, .10, "tsign", "free")
    solid(-.92, .92, -L, L, 0, 1.35)
def park(x, y, turn, mat, taxi=False): group(lambda: car(mat, taxi), Matrix.Translation((x, y, RZ)) @ Matrix.Rotation(math.pi if turn else 0, 4, "Z"))
for x, y, t, m, k in ((17.75, -22, 0, "carK", 0), (17.75, -14.6, 0, "carW", 0), (17.75, -1.8, 0, "carS", 0), (17.75, 18.3, 0, "carO", 1), (17.75, 24.6, 0, "carW", 0), (5.85, -13.5, 1, "carB", 0), (5.85, -22.5, 1, "carW", 0), (5.85, 21.5, 1, "carO", 1), (5.85, 27.4, 1, "carK", 0)): park(x, y, t, m, bool(k))

# bus shelter
bx, by = 3.35, 19.5
for y in (by, by + 3.6): box(bx - .04, bx + .04, y - .04, y + .04, 0, 2.5, "steel", .008); solid(bx - .06, bx + .06, y - .06, y + .06, 0, 2.5)
box(bx - .15, bx + 1.3, by - .2, by + 3.8, 2.5, 2.6, "dark", .02); box(bx + .3, bx + .5, by + .3, by + 3.3, 2.485, 2.503, "lamp"); quad((bx, by + 1.25, 1.35), (1, 0, 0), 2.3, 1.9, "glass"); box(bx - .02, bx + .02, by + .05, by + 2.4, .32, .38, "steel"); box(bx - .02, bx + .02, by + .05, by + 2.4, 2.3, 2.36, "steel")
box(bx - .10, bx + .10, by + 2.42, by + 3.52, .35, 2.15, "dark", .015); [quad((bx + s * .104, by + 2.97, 1.25), (s, 0, 0), 1.02, 1.66 * 1.02 / 1.14, "tsign", "bus") for s in (-1, 1)]; solid(bx - .1, bx + .1, by, by + 3.6, 0, 2.4)
box(bx + .12, bx + .5, by + .25, by + 2.2, .42, .47, "yellow", .012); [box(bx + .2, bx + .42, q, q + .05, 0, .42, "steel") for q in (by + .4, by + 2.0)]; solid(bx + .1, bx + .5, by + .25, by + 2.2, 0, .47)
tube([(4.3, by - .9, 0), (4.3, by - .9, 2.9)], .035, "steel", 10); solid(4.24, 4.36, by - .96, by - .84, 0, 2.8); box(4.27, 4.33, by - 1.25, by - .55, 2.2, 2.6, "dark", .008); [quad((4.3 + s * .034, by - .9, 2.4), (s, 0, 0), .66, .32, "tsign", "busno") for s in (-1, 1)]

# orange street-food tent: frame, cloth, a counter and stools
tx0, tx1, ty0, ty1 = -3.6, -.4, 25.4, 29.4
for x in (tx0, tx1):
    for y in (ty0, ty1): tube([(x, y, 0), (x, y, 2.15)], .025, "steel", 8); solid(x - .04, x + .04, y - .04, y + .04, 0, 2.2)
def cloth(P):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in P]); g = bmesh.ops.extrude_face_region(bm, geom=[f]); bm.normal_update(); n = f.normal * .015; [setattr(v, "co", v.co + n) for v in g["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(bm, "tent")
mx = (tx0 + tx1) / 2; cloth([(tx0 - .15, ty0 - .1, 2.1), (tx0 - .15, ty1 + .1, 2.1), (mx, ty1 + .1, 2.75), (mx, ty0 - .1, 2.75)]); cloth([(mx, ty0 - .1, 2.75), (mx, ty1 + .1, 2.75), (tx1 + .15, ty1 + .1, 2.1), (tx1 + .15, ty0 - .1, 2.1)])
cloth([(tx0, ty0, .05), (tx0, ty1, .05), (tx0, ty1, 2.1), (tx0, ty0, 2.1)]); cloth([(tx0, ty1, .05), (tx1, ty1, .05), (tx1, ty1, 2.1), (tx0, ty1, 2.1)]); cloth([(tx0, ty0, 1.75), (tx1, ty0, 1.75), (tx1, ty0, 2.1), (tx0, ty0, 2.1)])
quad((mx, ty0 - .03, 1.93), (0, -1, 0), 2.6, .32, "tsign", "s17"); solid(tx0 - .05, tx0 + .05, ty0, ty1, 0, 2.2); solid(tx0, tx1, ty1 - .05, ty1 + .05, 0, 2.2)
box(-2.9, -1.1, 27.3, 28.1, .78, .84, "steel", .01); box(-2.85, -1.15, 27.35, 28.05, .1, .78, "white", .01); solid(-2.9, -1.1, 27.3, 28.1, 0, .85)
for i in range(4): cyl((-2.6 + i * .4, 27.72, .92), .13, .16, "steel", n=14); 
for x, y in ((-2.5, 26.7), (-1.9, 26.6), (-1.35, 26.75)): cyl((x, y, .22), .17, .44, "carB", n=14, r2=.13); solid(x - .15, x + .15, y - .15, y + .15, 0, .44)
for x in (-2.7, -1.3): tube([(x, 27.7, 2.55), (x, 27.7, 2.15)], .006, "rubber", 4); cyl((x, 27.7, 2.09), .055, .11, "warm", n=10)

# banner over the far pavement, bags, boxes, planters
for y in (12.9, 18.0): tube([(20.9, y, 0), (20.9, y, 3.5)], .03, "steel", 8); solid(20.86, 20.94, y - .04, y + .04, 0, 3.4)
[quad((20.9 + s * .008, 15.45, 3.0), (s, 0, 0), 5.0, .70, "tprint", "banner") for s in (-1, 1)]
def bag(x, y, r, seed):
    q = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts: v.co *= 1 + q.uniform(-.10, .10); v.co.z = max(-r * .7, v.co.z * .85); v.co += Vector((0, 0, r * .45 if v.co.z > r * .78 else 0))
    bm.transform(Matrix.Translation((x, y, r * .7))); add(bm, "bag")
for i, (x, y, r) in enumerate(((21.5, 3.1, .32), (21.1, 3.5, .27), (21.55, 3.75, .30), (-4.7, 15.2, .3), (-4.3, 14.9, .26), (21.5, -16.3, .3), (21.2, -15.8, .26))): bag(x, y, r, i)
for x, y, a, b, h in ((21.45, 4.4, .5, .4, .35), (21.45, 4.4, .42, .36, .62), (-4.75, 14.3, .5, .45, .4), (21.5, -15.1, .45, .5, .4)): box(x - a / 2, x + a / 2, y - b / 2, y + b / 2, 0 if h < .5 else .35, h, "tileB", .006)
solid(20.9, 21.9, 2.8, 4.6, 0, .6); solid(-5.1, -4.1, 14.1, 15.5, 0, .5); solid(21, 21.9, -16.6, -14.8, 0, .5)
# roadworks close both ends
for y, n in ((Y0 - .35, 1), (Y1 + .35, -1)):
    w = 3.4; k = 8; x0 = NEAR + .02; w = (FAR - NEAR - .04) / k
    for i in range(k): base = 0 if x0 + (i + .5) * w < CA or x0 + (i + .5) * w > CB else RZ; c = x0 + (i + .5) * w; quad((c, y + n * .03, base + .08 + w * .29), (0, n, 0), w - .06, w * .5833, "tprint", "fence"); box(c - w / 2 + .01, c + w / 2 - .01, y - .02, y + .02, base, base + .1 + w * .5833, "shutter", .01); tube([(c - w / 2, y - n * .06, base), (c - w / 2, y - n * .06, base + 2.3)], .03, "yellow", 8)
    for i in range(6): x = 1 + i * 3.4; z = 0 if x < CA or x > CB else RZ; cyl((x, y + n * .7, z + .36), .15, .68, "carO", n=14, r2=.035); cyl((x, y + n * .7, z + .42), .115, .1, "white", n=14, r2=.092); box(x - .2, x + .2, y + n * .7 - .2, y + n * .7 + .2, z, z + .04, "rubber", .01); cyl((x, y, z + 2.25), .06, .1, "ledR", n=10)
    solid(NEAR, FAR, y - .1, y + .1, -.2, 2.2)

# ================================================================ way-finding points for the villains
free = lambda x, y, r=.36: not any(s[0] - r < x < s[1] + r and s[2] - r < y < s[3] + r and s[4] < 1.5 and s[5] > .3 for s in SOLID + EXIT["solids"] if s[5] > 0)
EXIT = json.load(open(ROOT + "/demo/src/exit_data.json")); NODES = []
for x in (-3.6, 1.0, 3.2, 7.6, 12, 16.4, 18.7, 20.6, 21.5):
    for y in np.arange(Y0 + 1.5, Y1 - 1, 4.4 if x in (12, 7.6) else 3.3):
        for dy in (0, .7, -.7):
            if EX[0] - .5 < y + dy < 4.2 and x < CA: break                                               # the exit patch has its own points
            if free(x, y + dy): NODES.append([x, round(float(y + dy), 2), 0 if x < CA + .2 or x > CB - .2 else RZ]); break
json.dump(dict(solids=SOLID, atlas=ATLAS, nodes=NODES, lights=LIGHTS, street=[NEAR, CA, FAR, Y0, Y1, CB]), open(ROOT + "/demo/src/town_data.json", "w"))

# ================================================================ join. Two objects: Town takes a lightmap, Fx does not
def join(name, parts):
    names = sorted({o.data.materials[0].name for o in parts}); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    for o in parts:
        k = o.data.materials[0].name; i = len(bm.faces); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); t = M[k][1]; cell = o["cell"]; at = ATLAS.get(cell)
        for f in bm.faces[i:]:
            f.material_index = names.index(k); f.smooth = True; n = f.normal
            if at:
                for l, (u, v) in zip(f.loops, ((at[0], at[1]), (at[2], at[1]), (at[2], at[3]), (at[0], at[3]))): l[uv].uv = (u, v)
                continue
            ax = max(range(3), key=lambda q: abs(n[q]))
            for l in f.loops: c = l.vert.co; l[uv].uv = [v / t for v in ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for n in names: me.materials.append(MAT[n])
    me.set_sharp_from_angle(angle=math.radians(38)); return ob
T0 = time.time(); kind = lambda o: o.data.materials[0].name in FX; town, fx = join("Town", [o for o in PARTS if not kind(o)]), join("Fx", [o for o in PARTS if kind(o)])
bpy.data.batch_remove([o for o in PARTS]); print("DONE parts", len(PARTS), "join", round(time.time() - T0), "s", flush=True)
for o in (town, fx): o.data.calc_loop_triangles(); print("DONE", o.name, "tris", len(o.data.loop_triangles), flush=True)
if "geo" in args: bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/build/town.blend"); sys.exit()
bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = town; town.select_set(True)
me = town.data; me.uv_layers.new(name="Lightmap"); me.uv_layers.active = me.uv_layers["Lightmap"]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0); bpy.ops.object.mode_set(mode="OBJECT")
# places nobody can get close to, and thin things, take less room in the lightmap
n = len(me.loops); uvs = np.empty(n * 2, np.float32); me.uv_layers["Lightmap"].uv.foreach_get("vector", uvs); uvs = uvs.reshape(-1, 2); ct = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("center", ct); ct = ct.reshape(-1, 3); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
nm = [m.name for m in me.materials]; k = np.ones(len(ct), np.float32); k[(ct[:, 1] < Y0 - 1) | (ct[:, 1] > Y1 + 1)] = .3; k[(ct[:, 0] < NEAR - .4) | (ct[:, 0] > FAR + .4)] = .25; k[(ct[:, 2] > 8) & (k == 1)] = .5; k[np.isin(mi, [nm.index(q) for q in ("bark", "rubber") if q in nm])] = .4
uvs *= np.repeat(k, lt)[:, None]; me.uv_layers["Lightmap"].uv.foreach_set("vector", uvs.ravel())
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, shape_method="AABB", margin_method="FRACTION", margin=1.5 / PX); bpy.ops.object.mode_set(mode="OBJECT"); print("DONE unwrap", round(time.time() - T0), "s", flush=True)

# ================================================================ compact mesh file: header (json) + arrays, gzipped
def pack(obs):
    head, blob = [], b""; lo, hi = np.array([-60., -60, -2]), np.array([60., 60, 40])
    for ob in obs:
        me = ob.data; me.calc_loop_triangles(); nl = len(me.loops); g = lambda src, key, w, t=np.float32: (lambda a: (src.foreach_get(key, a), a.reshape(-1, w))[1])(np.empty(len(src) * w, t))
        co = g(me.vertices, "co", 3); vi = g(me.loops, "vertex_index", 1, np.int32)[:, 0]; no = g(me.corner_normals, "vector", 3); u0 = g(me.uv_layers["UVMap"].uv, "vector", 2); u1 = g(me.uv_layers["Lightmap"].uv, "vector", 2) if "Lightmap" in me.uv_layers else np.zeros_like(u0)
        tl = g(me.loop_triangles, "loops", 3, np.int32); tm = g(me.loop_triangles, "material_index", 1, np.int32)[:, 0]
        for i, m in enumerate(me.materials):
            L = tl[tm == i].ravel(); name = m.name
            if not len(L): continue
            P = np.round((co[vi[L]] - lo) / (hi - lo) * 65535).astype(np.uint16); N = np.round(no[L] * 127).astype(np.int8); U = u0[L].astype(np.float32); W = np.round(np.clip(u1[L], 0, 1) * 65535).astype(np.uint16)
            rec = np.zeros(len(L), dtype=[("p", "<u2", 3), ("n", "i1", 3), ("u", "<f4", 2), ("w", "<u2", 2)]); rec["p"], rec["n"], rec["u"], rec["w"] = P, N, U, W
            uq, inv = np.unique(rec, return_inverse=True); parts = [uq["p"].tobytes(), np.pad(uq["n"], ((0, 0), (0, 1))).tobytes(), uq["u"].tobytes(), uq["w"].tobytes(), inv.astype("<u4").tobytes()]
            head.append(dict(name=name, nv=len(uq), ni=len(L), at=len(blob))); b = b""
            for q in parts: b += q + b"\0" * (-len(q) % 4)
            blob += b
    j = json.dumps(dict(lo=lo.tolist(), hi=hi.tolist(), parts=head)).encode(); j += b" " * (-len(j) % 4); return len(j).to_bytes(4, "little") + j + blob
raw = pack((town, fx)); z = gzip.compress(raw, 9); open(ROOT + "/demo/town.bin", "wb").write(z); print("DONE mesh", len(raw) // 1000, "->", len(z) // 1000, "KB", flush=True)

# ================================================================ light: the new street, then the old exit patch standing in it
if BAKE:
    with bpy.data.libraries.load(ROOT + "/build/exit.blend") as (a, b): b.objects = ["Exit"]
    ex = b.objects[0]; sc.collection.objects.link(ex)
    for i, m in enumerate(ex.data.materials): ex.data.materials[i] = MAT[m.name.split(".")[0]]
    im = bpy.data.images.load(ROOT + "/build/street_tex/atlas.png")
    for k in ("tsign", "win", "tprint"):
        nt = MAT[k].node_tree; e = next(q for q in nt.nodes if q.type in ("EMISSION", "BSDF_DIFFUSE")); t, u = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeUVMap"); t.image = im; u.uv_map = "UVMap"; nt.links.new(u.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], e.inputs[0])
    sc.render.engine = "CYCLES"; P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "METAL"; P.get_devices()
    for d in P.devices: d.use = d.type == "METAL"
    sc.cycles.device = "GPU"; sc.cycles.samples = SPP; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 12
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.35, .5, 1, 1); bg.inputs[1].default_value = .24
    for x, y, z in LIGHTS + [(2.47, -2.2, 6.45)]:                                                           # the lamp heads alone are tiny: help them
        l = bpy.data.lights.new("s", "SPOT"); l.energy = 1500; l.color = (1, .76, .50); l.spot_size = 2.7; l.spot_blend = .9; l.shadow_soft_size = .16; q = bpy.data.objects.new("s", l); q.location = (x, y, z); sc.collection.objects.link(q)
    b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False
    TN = {k: m.node_tree.nodes.new("ShaderNodeTexImage") for k, m in MAT.items()}
    for ob, out, px in ((town, "town_lm", PX), (ex, "exit_town_lm", 2048)):
        img = bpy.data.images.new(out, px, px, float_buffer=True); img.colorspace_settings.name = "Non-Color"
        for k, m in MAT.items(): TN[k].image = img; m.node_tree.nodes.active = TN[k]
        ob.data.uv_layers.active = ob.data.uv_layers["Lightmap"]; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob; t0 = time.time(); bpy.ops.object.bake(type="DIFFUSE", margin=2, target="IMAGE_TEXTURES"); print("DONE bake", out, round(time.time() - t0), "s", flush=True)
        a = np.empty(px * px * 4, np.float32); img.pixels.foreach_get(a); np.save(ROOT + f"/build/{out}.npy", a.reshape(px, px, 4)[::-1, :, :3].astype(np.float16))
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/build/town.blend"); print("DONE")
