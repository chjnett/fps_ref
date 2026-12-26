"""An angular mid-engine supercar for the street in front of the alley. Own design: the proportions and the kind of details of modern Italian wedge cars, no badges, names or copied parts.
Blender -b --factory-startup -P blender/build_supercar.py            -> build/supercar.blend   (light_supercar.py puts it in the street, lights it and exports demo/supercar.glb)
Front faces -Y, up +Z, metres. The body is one lofted surface like in the author's earlier cars (car_lib.py), but its sections are straight-edged, so every section corner becomes a crisp crease.
A point on the body is addressed by (y, s): y along the car before the nose is swept back, s = 0 floor centre, 1 floor edge, 2 sill, 3 widest, 4 shoulder, 5 fender crown, 6 bonnet crease, 7 centre line."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
exec(compile(open(ROOT + "/blender/car_lib.py").read(), "car_lib", "exec"))
MAT_DEFS.clear(); MAT_DEFS.update({
    "paint": (0xe8b400, .2, 0, {"coat": 1.0}), "gloss": (0x0a0a0c, .14, 0, {"coat": .6}), "matte": (0x111214, .6, 0, {}), "carbon": (0x17181b, .3, .2, {"coat": 1.0}), "inner": (0x08080a, .9, 0, {}), "glass": (0x10151a, .03, 0, {"alpha": .45}),
    "lens": (0x20262c, .06, .4, {}), "drl": (0xffffff, .3, 0, {"emit": (0xe6f0ff, 3)}), "tail": (0xff1808, .3, 0, {"emit": (0xff1808, 3)}), "rim": (0x2a2c30, .3, 1, {}), "lip": (0xb8bcc2, .2, 1, {}), "tire": (0x111111, .9, 0, {}), "disc": (0x606266, .4, .8, {}),
    "caliper": (0xe8b400, .3, 0, {}), "chrome": (0xd0d2d6, .12, 1, {}), "seat": (0x1d1c1c, .7, 0, {}), "plate": (0xf2f2ee, .5, 0, {})})

L2, WX, WF, WB = 2.30, .845, -1.36, 1.36                                  # half length, wheel centre x, front and rear axle
RF, RR = .345, .362                                                       # tyre radii
#        y     W     B    Xr    Zr   Zw   Xs    Zs    Xf    Zf    Xv    Zv    Hz
KF = [(-2.302, .80, .43, .795, .43, .43, .785, .43, .70, .43, .40, .43, .43), (-2.30, .81, .385, .805, .39, .425, .79, .437, .705, .448, .40, .458, .465), (-2.25, .86, .19, .865, .235, .37, .83, .455, .74, .475, .42, .475, .482),
      (-2.15, .905, .125, .915, .17, .35, .87, .50, .77, .52, .43, .502, .508), (-1.90, .955, .11, .96, .17, .37, .915, .61, .80, .64, .45, .57, .572), (-1.65, .985, .11, .975, .17, .42, .945, .690, .825, .745, .47, .625, .632), (-1.36, .995, .11, .97, .17, .46, .955, .748, .845, .808, .50, .692, .694),
      (-1.00, .98, .11, .945, .17, .48, .94, .772, .865, .82, .56, .778, .762), (-.60, .955, .11, .905, .17, .50, .912, .775, .86, .822, .62, .812, .80), (0, .945, .11, .885, .17, .52, .90, .795, .855, .838, .64, .832, .83), (.50, .965, .11, .895, .17, .54, .918, .835, .865, .88, .64, .862, .86),
      (.95, 1.0, .11, .95, .17, .56, .952, .89, .885, .938, .64, .902, .90), (1.36, 1.015, .12, .985, .18, .58, .968, .925, .895, .972, .64, .928, .925), (1.80, 1.005, .15, .985, .22, .60, .955, .93, .885, .978, .62, .938, .936), (2.10, .98, .22, .965, .28, .62, .93, .918, .865, .965, .60, .94, .942),
      (2.25, .955, .33, .945, .37, .63, .91, .90, .85, .945, .58, .936, .942), (2.298, .93, .52, .925, .55, .66, .895, .86, .835, .90, .57, .908, .915), (2.30, .92, .72, .915, .72, .72, .885, .72, .83, .72, .57, .72, .72)]
_f = [pchip([r[0] for r in KF], [r[i] for r in KF]) for i in range(1, 13)]
def ctrl(y):
    W, B, Xr, Zr, Zw, Xs, Zs, Xf, Zf, Xv, Zv, Hz = (f(y) for f in _f)
    return [(0, B), (Xr - .12, B), (Xr, Zr), (W, Zw), (Xs, Zs), (Xf, Zf), (Xv, Zv), (0, Hz)]
FADE = lambda y: 1 - smooth(-2.3, -1.5, y)
def sweep(x, y): return y + .36 * (abs(x) / .95) ** 1.8 * FADE(y) - .10 * (abs(x) / .95) ** 2 * smooth(1.85, 2.3, y)
def section(y, s):
    c = ctrl(y); i = min(int(s), 6); t = s - i; a, b = c[i], c[i + 1]; x = a[0] + (b[0] - a[0]) * t; z = a[1] + (b[1] - a[1]) * t
    n = (b[1] - a[1], a[0] - b[0]); l = math.hypot(*n) or 1; k = {2: .012, 3: .014, 4: .010, 5: .012, 6: .014}.get(i, 0) * math.sin(math.pi * t) * min(1, l / .2)      # panels are not dead flat
    return x + n[0] / l * k, z - n[1] / l * k * -1 if n[1] < 0 else z + n[1] / l * k
def body(y, s, side=1):
    x, z = section(y, s); return (side * x, sweep(x, y), z)
def ys(n):
    out = [-2.302, -2.301, -2.30, -2.29, -2.28, -2.265, -2.25, -2.23, -2.21, -2.19, -2.17, -2.15]; m = n; out += [-2.12 + (2.12 + 2.12) * i / m for i in range(m + 1)]; return out + [2.15, 2.18, 2.21, 2.24, 2.25, 2.265, 2.28, 2.29, 2.298, 2.2985, 2.299, 2.2993, 2.2996, 2.2998, 2.30]
def grid(n, segs):
    S = [i + k / c for i, c in enumerate(segs) for k in range(c)] + [7.0]; P, Q = [], []
    for y in ys(n): P.append([body(y, s) for s in S] + [body(y, s, -1) for s in reversed(S[1:-1])]); Q.append([(y, s) for s in S] + [(y, s) for s in reversed(S[1:-1])])
    return Grid(P, Q, True, lambda p: (p[0], 0, p[2] - .5) if abs(p[1]) < 2.1 else (0, p[1], 0))

# ---------------------------------------------------------------- regions, > 0 inside
ax = lambda p: abs(p[0])
def arch(p):
    c, r, z = (WF, RF, RF) if p[1] < 0 else (WB, RR, RR); d = math.hypot(p[1] - c, (p[2] - z) * (1.0 if p[2] < z else .985)); return min(r + .038 - d, max(min(ax(p) - .52, z - p[2]), ax(p) - .78))
def cabin(q): return min(q[0] + .92, 1.0 - q[0], q[1] - 6.05) if q[1] > 5 else -1
def lamp(q): y, s = q; return min(s - 5.10, 5.93 - s, (.135 - abs(y + 1.79 + .20 * (s - 5.5))) * 2.2)
def bonnet(q): y, s = q; return min(y + 2.13 - .02 * (7 - s), -.97 - y, s - 5.98)
def door(q): y, s = q; return min(y + .84 + .05 * (s - 3), .36 + .10 * (3.94 - s) - y, (s - 2.25) * .3, (3.97 - s) * .3)
def scoop(q): y, s = q; return min(y - (.47 + .13 * (3.9 - s)), .925 - y, (s - 2.12) * .3, (3.93 - s) * .3)              # the big air intake behind the door
def vent(q): y, s = q; return min(y - (-1.20 + .10 * (s - 6)), -1.10 + .10 * (s - 6) - y, (s - 6.22) * .4, (6.80 - s) * .4)
def mouth(p, q): a = ax(p); return min(a - .27 - .35 * (.40 - p[2]), .80 - a, p[2] - .165, .395 - .05 * (a - .3) - p[2], -2.10 - q[0]) if q[1] < 4 else -1      # two trapezoid intakes in the nose
def under(p, q): return max(.155 - p[2], min(p[1] - 1.76, .535 - .155 * smooth(.40, .50, ax(p)) - p[2] if p[1] > 2.1 else .38 - p[2]))
def tailpanel(p, q): return min(q[0] - 2.262, p[2] - .60, .865 - p[2] + .02 * ax(p), .87 - ax(p))
def tailvent(p, q): return min(q[0] - 2.20, p[2] - .43 - .10 * (ax(p) - .55), .565 - p[2], ax(p) - .55, .84 - ax(p))
GAP = .0022

def shape(q): y, s = q; return -.05 * smooth(-.70, .44, y) * (1 - smooth(.93, 1.0, y)) * smooth(2.72, 3.12, s) * (1 - smooth(3.62, 3.97, s))      # the flank is scooped out towards the intake

def build_body():
    G = grid(132, [10, 2, 6, 9, 2, 7, 5]); out = []; SH = 9
    solid = lambda p, q: arch(p) <= 0 and cabin(q) <= 0 and lamp(q) <= 0
    dark = lambda p, q: max(scoop(q), vent(q), mouth(p, q), under(p, q), tailpanel(p, q), tailvent(p, q))
    def deep(p, q): return shape(q) - .13 * smooth(0, .10, scoop(q)) - .02 * smooth(0, .02, vent(q)) - .07 * smooth(0, .05, mouth(p, q)) - .025 * smooth(0, .02, tailpanel(p, q)) - .035 * smooth(0, .03, tailvent(p, q))
    def part(name, keep):
        out.append(G.build(name, lambda p, q: keep(p, q) and solid(p, q) and dark(p, q) <= 0, ["paint"], offset=lambda p, q: shape(q), sharp=SH)); out.append(G.build(name + "_dk", lambda p, q: keep(p, q) and solid(p, q) and dark(p, q) > 0, ["matte"], offset=deep, sharp=30))
    part("shell", lambda p, q: bonnet(q) < -GAP and door(q) < -GAP); part("bonnet", lambda p, q: bonnet(q) > GAP); part("door", lambda p, q: door(q) > GAP)
    out.append(G.build("lens", lambda p, q: lamp(q) > .004, ["lens"], offset=lambda p, q: -.004, sharp=30))
    Gi = grid(66, [1, 1, 3, 2, 1, 3, 2]); out.append(Gi.build("lining", lambda p, q: arch(p) <= -.004 and cabin(q) <= -.004 and scoop(q) < -.03 and mouth(p, q) < -.02 and tailpanel(p, q) < 0 and tailvent(p, q) < 0 and -2.2 < q[0] < 2.2, ["inner"], offset=lambda p, q: shape(q) * 1.15 - .020))
    return [o for o in out if o]

# ---------------------------------------------------------------- the cabin: u = 0 roof centre, 1 roof rail, 2 waist
CK = [(-1.04, .64, .765, .60, .768, .77), (-.72, .74, .80, .635, .882, .905), (-.36, .785, .82, .60, 1.0, 1.035), (0, .80, .83, .57, 1.07, 1.108), (.25, .80, .845, .555, 1.09, 1.132), (.60, .79, .865, .55, 1.072, 1.118), (1.0, .77, .895, .545, 1.02, 1.064), (1.4, .745, .92, .53, .972, 1.004), (1.84, .70, .935, .50, .936, .94)]
_c = [pchip([r[0] for r in CK], [r[i] for r in CK]) for i in range(1, 6)]
def canopy(y, u):
    ab, zb, ar, zr, zt = (f(y) for f in _c); v = abs(u); s = 1 if u >= 0 else -1; zb -= .03
    if v <= 1: return (s * ar * v, y, zt - (zt - zr) * v ** 2.2)
    t = v - 1; b = .018 * math.sin(math.pi * t); return (s * (ar + (ab - ar) * t + b), y, zr + (zb - zr) * t + b * .4)
def canopy_grid():
    U = [-2 + i / 6 for i in range(25)]; Y = [CK[0][0] + (CK[-1][0] - CK[0][0]) * i / 80 for i in range(81)]
    return Grid([[canopy(y, u) for u in U] for y in Y], [[(y, u) for u in U] for y in Y], False, lambda p: (p[0], 0, p[2] - .7))
def screen(q): return min(.94 - abs(q[1]), q[0] + .985, -.04 - .05 * q[1] ** 2 - q[0])
def side(q): v = abs(q[1]); return min((v - 1.09) * .4, (1.87 - v) * .4, q[0] + .80 - .62 * (1.87 - v), .47 + .12 * (v - 1.1) - q[0])
def quarter(q): v = abs(q[1]); return min((v - 1.14) * .4, (1.72 - v) * .4, q[0] - (.545 + .12 * (v - 1.1)), 1.02 - .55 * (v - 1.14) - q[0])
def engine(q): return min((.90 - abs(q[1])) * .6, q[0] - .52, 1.66 - q[0])
def build_canopy():
    G = canopy_grid(); g = [screen, side, quarter, engine]
    return [G.build("roof", lambda p, q: all(f(q) <= 0 for f in g), ["paint"], sharp=20), G.build("glass", lambda p, q: max(screen(q), side(q)) > .004, ["glass"], sharp=25), G.build("quarter", lambda p, q: quarter(q) > 0, ["gloss"], offset=lambda p, q: -.012 * smooth(0, .02, quarter(q)), sharp=30),
            G.build("bay", lambda p, q: engine(q) > 0, ["matte"], offset=lambda p, q: -.05 * smooth(0, .02, engine(q)), sharp=30), G.build("headliner", lambda p, q: all(f(q) <= -.01 for f in g) and q[0] < 1.0, ["inner"], offset=lambda p, q: -.014, reverse=True)]

# ---------------------------------------------------------------- pieces laid on the surface
def strip(name, pts, w, mat, lift=.004, h=.006, nose=True):
    """a raised band along 3D points; w across, lying on the surface whose normal is given with each point"""
    V, F = [], []; n = len(pts)
    for i, (p, nn) in enumerate(pts):
        p, nn = Vector(p), Vector(nn).normalized(); t = (Vector(pts[min(i + 1, n - 1)][0]) - Vector(pts[max(i - 1, 0)][0])).normalized(); b = t.cross(nn).normalized() * w / 2; V += [p + nn * lift - b, p + nn * (lift + h) - b * .8, p + nn * (lift + h) + b * .8, p + nn * lift + b]
    for i in range(n - 1): a, c = i * 4, i * 4 + 4; F += [(a + k, a + k + 1, c + k + 1, c + k) for k in range(3)]
    F += [(0, 3, 2, 1), (4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1)]; return recalc(make(name, V, F, [mat], flat=True))
def on_body(y, s, sd): e = .01; p = Vector(body(y, s, sd)); n = (Vector(body(y + e, s, sd)) - p).cross(Vector(body(y, min(s + e, 6.999), sd)) - p); n = n if n.z > 0 else -n; return (p, n)
def line(f, a, b, n=8): return [f(*(a[k] + (b[k] - a[k]) * i / n for k in range(2))) for i in range(n + 1)]
def prism(name, pts, d, mat):
    """a flat outline (list of 3D points) given thickness d (vector)"""
    n = len(pts); V = [Vector(p) for p in pts] + [Vector(p) + Vector(d) for p in pts]; return recalc(make(name, V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [mat], flat=True))

def lights():
    out = []
    for sd in (1, -1):
        B = lambda y, s: on_body(y, s, sd); c = (-1.80, 5.47)                                  # daytime light: a Y lying in the lamp
        for e in ((-1.915, 5.86), (-1.665, 5.80), (-1.775, 5.17)): out.append(strip("drl", line(B, c, e), .017, "drl"))
        T = lambda x, z: ((sd * x, 2.281 - .10 * (x / .95) ** 2, z), (0, 1, 0)); k = (.655, .735)
        for a, b in ((k, (.83, .80)), (k, (.83, .665)), (k, (.47, .735))): out.append(strip("tail", line(T, a, b, 3), .024, "tail", h=.012))
        for i in range(3): out.append(strip("fin", line(lambda x, z: ((sd * x, 2.262 - .10 * (x / .95) ** 2, z), (0, 1, 0)), (.56, .455 + i * .035), (.83, .47 + i * .035), 2), .010, "gloss"))
    return out

def trim():
    out = []; ang = math.radians
    for i in range(6):                                                                      # slats over the engine
        y = .64 + i * .175; a = canopy(y, .84); m = canopy(y, 0); b = canopy(y + .12, .84); n = canopy(y + .12, 0); up = .010
        for sd in (1, -1): out.append(prism("slat", [(0, y, m[2] + up), (sd * a[0], y + .03, a[2] + up), (sd * b[0], y + .11, b[2] - .002), (0, y + .10, n[2] - .002)], (0, 0, -.012), "gloss"))
    for sd in (1, -1):
        out.append(prism("mirror", [(sd * .955, -.70, .885), (sd * 1.10, -.66, .905), (sd * 1.115, -.655, .955), (sd * 1.07, -.68, .985), (sd * .945, -.715, .965)], (0, .10, .012), "paint")); out.append(prism("mirror_glass", [(sd * .97, -.598, .905), (sd * 1.09, -.558, .925), (sd * 1.06, -.575, .985), (sd * .96, -.61, .968)], (0, .004, 0), "chrome"))
        out.append(prism("mirror_arm", [(sd * .84, -.70, .815), (sd * .84, -.62, .82), (sd * 1.01, -.62, .905), (sd * 1.01, -.68, .90)], (0, 0, .016), "gloss"))
        out.append(prism("skirt", [(sd * .86, -.92, .115), (sd * .955, -.90, .115), (sd * .985, .90, .115), (sd * .86, .92, .115)], (0, 0, .018), "carbon"))
        out.append(prism("canard", [(sd * .80, -2.02, .17), (sd * .955, -1.86, .17), (sd * .94, -1.76, .19), (sd * .80, -1.86, .19)], (0, 0, .010), "carbon"))
        for y0, z0 in ((.50, .33), (.55, .52), (.60, .69)): out.append(prism("blade", [(sd * .84, y0 + .02, z0), (sd * .965, y0 + .05, z0), (sd * .975, .92, z0 + .02), (sd * .84, .92, z0 + .02)], (0, 0, .012), "gloss"))      # vanes in the side intake
        out.append(prism("strake", [(sd * .27, -2.26, .175), (sd * .30, -2.255, .175), (sd * .43, -2.21, .385), (sd * .40, -2.22, .385)], (0, .05, 0), "paint")); out.append(prism("wingpost", [(sd * .46, 2.05, .94), (sd * .46, 2.16, .94), (sd * .46, 2.22, .995), (sd * .46, 2.12, .995)], (sd * .012, 0, 0), "gloss"))
        for x in (.16, .34, .52): out.append(prism("fin", [(sd * x, 1.92, .15), (sd * x, 2.27, .20), (sd * x, 2.27, .32), (sd * x, 1.92, .24)], (sd * .008, 0, 0), "carbon"))
    lip = [(x, sweep(x, -2.27) - .055 + (.02 if abs(x) > .7 else 0)) for x in (-.80, -.66, -.44, -.22, 0, .22, .44, .66, .80)]; out.append(prism("splitter", [(x, y, .108) for x, y in lip] + [(.82, -1.85, .108), (-.82, -1.85, .108)], (0, 0, .014), "carbon"))
    out.append(prism("wing", [(-.80, 2.17, .985), (-.5, 2.105, .995), (0, 2.09, 1.0), (.5, 2.105, .995), (.80, 2.17, .985), (.80, 2.29, 1.0), (.5, 2.295, 1.012), (0, 2.30, 1.018), (-.5, 2.295, 1.012), (-.80, 2.29, 1.0)], (0, 0, .012), "carbon"))
    hexa = lambda r, y, sx=1.7: [(sx * r * math.cos(ang(60 * k)), y, .455 + r * math.sin(ang(60 * k))) for k in range(6)]; o, i = hexa(.062, 2.31), hexa(.050, 2.31); o2, i2 = hexa(.062, 2.12), hexa(.046, 2.16); V = o + i + o2 + i2; F = []
    for k in range(6): j = (k + 1) % 6; F += [(k, j, 6 + j, 6 + k), (k, 12 + k, 12 + j, j), (6 + k, 6 + j, 18 + j, 18 + k)]
    out.append(recalc(make("exhaust", V, F, ["chrome"], flat=True))); out.append(make("exhaust_in", i2, [tuple(range(6))], ["inner"], flat=True))
    pl = lambda n, y, z, d: make(n, [(-.26 * d, y, z), (.26 * d, y, z), (.26 * d, y, z + .11), (-.26 * d, y, z + .11)], [(0, 1, 2, 3)], ["plate"], flat=True)
    out += [pl("plate_r", 2.302, .675, -1), pl("plate_f", -2.300, .25, 1)]
    for o in out[-2:]:
        uv = o.data.uv_layers.new(name="UVMap")
        for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[k].uv = c
    out.append(box("plate_back", (0, -2.282, .305), (.28, .016, .065), "matte")); return out

def cabin_parts():
    out = [box("floor", (0, 0, .22), (.72, .95, .01), "inner"), box("bulk", (0, .62, .60), (.70, .012, .36), "inner"), box("dash", (0, -.62, .74), (.70, .17, .05), "seat"), box("tunnel", (0, -.05, .36), (.11, .62, .12), "seat")]
    for x in (.36, -.36): out += [box("base", (x, .12, .34), (.22, .24, .07), "seat"), box("backrest", (x, .42, .64), (.21, .05, .30), "seat", rot=math.radians(-22)), box("headrest", (x, .53, .93), (.12, .04, .07), "seat", rot=math.radians(-20))]
    sw = [tuple(Vector((.36, -.33, .76)) + Matrix.Rotation(math.radians(-24), 3, "X") @ Vector((.165 * math.cos(2 * math.pi * i / 20), 0, .15 * math.sin(2 * math.pi * i / 20)))) for i in range(21)]
    out.append(tube("steer", sw, .015, "seat", n=6))
    for cy, r in ((WF, RF), (WB, RR)):
        for sd in (1, -1):
            V, F, n = [], [], 18
            for i in range(n + 1): a = math.radians(-14 + 208 * i / n); V += [(sd * x, cy + (r + .042) * math.cos(a), min(r + (r + .042) * math.sin(a), .675 if cy < 0 else 9)) for x in (.56, .93)]
            for i in range(n): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
            w = make("well", V, F, ["inner"]); V2 = [(sd * .56, cy + (r + .042) * math.cos(math.radians(-14 + 208 * i / n)), r + (r + .042) * math.sin(math.radians(-14 + 208 * i / n))) for i in range(n + 1)]; out += [w, make("well_in", V2, [tuple(range(n + 1))], ["inner"], flat=True)]
    return out

def wheel(name, r, w, sd):
    m = sd < 0; k = r / .345; h = w / 2; P = lambda *a: [(x * k, y) for x, y in a]
    out = [lathe("tire", P((.262, h - .012), (.30, h), (.328, h - .006), (.340, h - .022), (.345, h - .05), (.345, -h + .05), (.338, -h + .02), (.30, -h), (.262, -h + .01)), "tire", seg=44, mirror=m, sharp=50), lathe("rim", P((.262, h - .010), (.250, h - .016), (.244, -h + .02), (.262, -h + .01)), "rim", seg=44, mirror=m),
           lathe("lip", P((.264, h - .010), (.264, h - .004), (.252, h - .008), (.250, h - .016)), "lip", seg=44, mirror=m), lathe("disc", [(.08, h - .15), (.20, h - .15), (.20, h - .125), (.08, h - .125)], "disc", seg=32, mirror=m), lathe("hub", [(0, h - .040), (.030, h - .040), (.050, h - .050), (.052, h - .10), (0, h - .10)], "rim", seg=6, mirror=m)]
    def bar(a, b, wa, wb, xa, xb):
        a, b = Vector((0, *a)), Vector((0, *b)); t = (b - a).normalized(); n = Vector((0, -t.z, t.y)); V = []
        for p, ww, x in ((a, wa, xa), (b, wb, xb)): V += [Vector((sd * x, 0, 0)) + p - n * ww, Vector((sd * (x + .012), 0, 0)) + p - n * ww * .35, Vector((sd * (x + .012), 0, 0)) + p + n * ww * .35, Vector((sd * x, 0, 0)) + p + n * ww, Vector((sd * (x - .03), 0, 0)) + p]
        return recalc(make("spoke", V, [(0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9), (0, 4, 3, 2, 1), (5, 6, 7, 8, 9)], ["rim"], flat=True))
    pol = lambda rr, a: (rr * k * math.cos(a), rr * k * math.sin(a))
    for i in range(5):                                                                      # five Y spokes
        a = 2 * math.pi * i / 5 + math.pi / 2; e = .30; out += [bar(pol(.035, a), pol(.140, a), .020, .017, h - .060, h - .040), bar(pol(.132, a), pol(.254, a + e), .015, .010, h - .041, h - .016), bar(pol(.132, a), pol(.254, a - e), .015, .010, h - .041, h - .016)]
    vs, fs, n = [], [], 6
    for i in range(n + 1): a = math.radians(20 + 60 * i / n); vs += [(sd * x, rr * math.cos(a), rr * math.sin(a)) for rr in (.14, .225) for x in (h - .165, h - .105)]
    for i in range(n): b = 4 * i; fs += [(b, b + 4, b + 5, b + 1), (b + 2, b + 3, b + 7, b + 6), (b, b + 2, b + 6, b + 4), (b + 1, b + 5, b + 7, b + 3)]
    out.append(recalc(make("caliper", vs, fs + [(0, 1, 3, 2), (4 * n, 4 * n + 2, 4 * n + 3, 4 * n + 1)], ["caliper"], flat=True))); return join(out, name)

parts = build_body() + build_canopy() + lights() + trim() + cabin_parts(); car = join(parts, "Supercar")
W = [(wheel(f"w{sd}{r}", r, w, sd), sd, cy, r) for cy, r, w in ((WF, RF, .255), (WB, RR, .315)) for sd in (1, -1)]
for o, sd, cy, r in W: o.location = (sd * (WX - (0 if cy < 0 else .02)), cy, r)
bpy.ops.object.select_all(action="DESELECT")
for o, *_ in W: o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False); car = join([car] + [o for o, *_ in W], "Supercar")
bpy.ops.object.mode_set(mode="OBJECT"); car.data.calc_loop_triangles(); co = [v.co for v in car.data.vertices]
print("DONE", len(car.data.loop_triangles), "tris", [round(max(c[i] for c in co) - min(c[i] for c in co), 3) for i in range(3)], [s.material.name for s in car.material_slots])
os.makedirs(ROOT + "/build", exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/build/supercar.blend", compress=True)
