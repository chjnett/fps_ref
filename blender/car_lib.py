"""Helpers for modelling a car as one surface with panels, glass and lamps cut out of it by masks.
Taken unchanged from the author's own supercar.py; build_supercar.py uses them."""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(a.split('=', 1) for a in argv if '=' in a)


# ------------------------------------------------------------------------------------------------ helpers

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def srgb(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c] + [1.0]


def pchip(xs, ys):
    """monotone cubic through (xs, ys): no overshoot between keyframes"""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = 0
        while xs[i + 1] < x:
            i += 1
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
                + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
    return f


def catmull(p0, p1, p2, p3, t):
    """centripetal Catmull-Rom between p1 and p2 (2D)"""
    def tj(ti, a, b):
        return ti + max(math.dist(a, b), 1e-6) ** 0.5
    t0 = 0.0; t1 = tj(t0, p0, p1); t2 = tj(t1, p1, p2); t3 = tj(t2, p2, p3)
    t = t1 + (t2 - t1) * t

    def L(a, b, ta, tb):
        return tuple(((tb - t) * a[i] + (t - ta) * b[i]) / (tb - ta) for i in range(2))
    A1, A2, A3 = L(p0, p1, t0, t1), L(p1, p2, t1, t2), L(p2, p3, t2, t3)
    B1, B2 = L(A1, A2, t0, t2), L(A2, A3, t1, t3)
    return L(B1, B2, t1, t2)


# ------------------------------------------------------------------------------------------------ materials

MATS = {}
MAT_DEFS = {
    # name: (hex, roughness, metallic, extra)
    'paint': (0xc40c0c, 0.16, 0.0, {'coat': 1.0}),                # rosso
    'black_gloss': (0x0b0b0c, 0.18, 0.0, {'coat': 0.6}),
    'black_matte': (0x111113, 0.72, 0.0, {}),
    'carbon': (0x1a1b1e, 0.28, 0.25, {'coat': 1.0}),
    'inner': (0x0a0a0b, 0.9, 0.0, {}),
    'glass': (0x141a20, 0.02, 0.0, {'alpha': 0.32}),
    'lens': (0x9aa6b0, 0.04, 0.6, {'emit': (0xd8e6ff, 0.25)}),
    'lamp_housing': (0x1c1e22, 0.25, 0.7, {}),
    'tail': (0x8a0606, 0.08, 0.0, {'emit': (0xff1a10, 0.5)}),
    'chrome': (0xe2e4e8, 0.06, 1.0, {}),
    'rim': (0x9ea3aa, 0.24, 1.0, {}),
    'hub': (0x2a2c30, 0.3, 1.0, {}),
    'tire': (0x141414, 0.86, 0.0, {}),
    'disc': (0x5c5e62, 0.42, 0.85, {}),
    'caliper': (0xf0bd00, 0.3, 0.0, {'coat': 0.8}),
    'leather': (0x1b1a1a, 0.55, 0.0, {}),
    'leather_red': (0x7a1010, 0.55, 0.0, {}),
}


def material(name):
    if name in MATS:
        return MATS[name]
    hexc, rough, metal, extra = MAT_DEFS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = srgb(hexc)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if 'coat' in extra:
        for k, v in (('Coat Weight', extra['coat']), ('Coat Roughness', 0.03)):
            if k in p.inputs:
                p.inputs[k].default_value = v
    if 'emit' in extra:
        c, s = extra['emit']
        if 'Emission Color' in p.inputs:
            p.inputs['Emission Color'].default_value = srgb(c)
            p.inputs['Emission Strength'].default_value = s
    if 'alpha' in extra:
        p.inputs['Alpha'].default_value = extra['alpha']
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    m.diffuse_color = srgb(hexc)[:3] + [extra.get('alpha', 1.0)]
    MATS[name] = m
    return m


# ------------------------------------------------------------------------------------------------ mesh making

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0


def make(name, verts, faces, mats, fmat=None, sharp=40, flat=False):
    """mats: material names; fmat: per-face material index"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) for v in verts], [], faces)
    me.validate()
    for m in mats:
        me.materials.append(material(m))
    if fmat:
        for poly, i in zip(me.polygons, fmat):
            poly.material_index = i
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = not flat
    if not flat:
        try:
            me.set_sharp_from_angle(angle=math.radians(sharp))
        except AttributeError:
            pass
    return ob


def recalc(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    return ob


def join(objs, name):
    objs = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name; ob.data.name = name
    return ob


def set_origin(ob, pt):
    pt = Vector(pt)
    ob.data.transform(Matrix.Translation(-pt))
    ob.location = pt


def box(name, c, s, mat_name, rot=None):
    """an axis-aligned (or rotated about X by rot radians) box, centre c, half sizes s"""
    vs = []
    for z in (-1, 1):
        for y in (-1, 1):
            for x in (-1, 1):
                v = Vector((x * s[0], y * s[1], z * s[2]))
                if rot:
                    v = Matrix.Rotation(rot, 3, 'X') @ v
                vs.append(tuple(Vector(c) + v))
    fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return recalc(make(name, vs, fs, [mat_name], flat=True))


def lathe(name, prof, mat_name, seg=64, axis='X', center=(0, 0, 0), closed=True, sharp=40, mirror=False):
    """revolve a profile [(r, a)] (r: radius, a: position along the axis) round the X or Y axis"""
    n = len(prof)
    vs, fs = [], []
    for i in range(seg):
        ph = 2 * math.pi * i / seg
        c, s = math.cos(ph), math.sin(ph)
        for r, a in prof:
            if axis == 'X':
                v = ((-a if mirror else a), r * c, r * s)
            else:
                v = (r * c, a, r * s)
            vs.append(tuple(center[k] + v[k] for k in range(3)))
    span = n if closed else n - 1
    for i in range(seg):
        i2 = (i + 1) % seg
        for k in range(span):
            k2 = (k + 1) % n
            fs.append((i * n + k, i * n + k2, i2 * n + k2, i2 * n + k))
    return recalc(make(name, vs, fs, [mat_name], sharp=sharp))


def tube(name, pts, rad, mat_name, n=12):
    """a closed tube along pts with a round section"""
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        a = Vector(pts[max(i - 1, 0)]); b = Vector(pts[min(i + 1, len(pts) - 1)])
        t = (b - a).normalized()
        u = t.orthogonal().normalized(); w = t.cross(u)
        rings.append([tuple(p + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * rad)
                      for k in range(n)])
    vs = [v for r in rings for v in r]
    fs = []
    for a in range(len(rings) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            fs.append((a * n + k, a * n + k2, (a + 1) * n + k2, (a + 1) * n + k))
    for idx, ring in ((0, rings[0]), (len(rings) - 1, rings[-1])):
        c = len(vs); vs.append(tuple(sum(p[i] for p in ring) / n for i in range(3)))
        for k in range(n):
            fs.append((c, idx * n + k, idx * n + (k + 1) % n))
    return recalc(make(name, vs, fs, [mat_name]))


def ellipsoid(name, c, r, mat_name, n=20):
    vs, fs = [], []
    rows = n // 2
    for j in range(1, rows):
        th = math.pi * j / rows
        for k in range(n):
            ph = 2 * math.pi * k / n
            vs.append((c[0] + r[0] * math.sin(th) * math.cos(ph), c[1] + r[1] * math.sin(th) * math.sin(ph),
                       c[2] + r[2] * math.cos(th)))
    for j in range(rows - 2):
        for k in range(n):
            k2 = (k + 1) % n
            fs.append((j * n + k, j * n + k2, (j + 1) * n + k2, (j + 1) * n + k))
    top = len(vs); vs.append((c[0], c[1], c[2] + r[2]))
    bot = len(vs); vs.append((c[0], c[1], c[2] - r[2]))
    for k in range(n):
        fs.append((top, k, (k + 1) % n))
        last = (rows - 2) * n
        fs.append((bot, last + (k + 1) % n, last + k))
    return recalc(make(name, vs, fs, [mat_name]))


class Grid:
    """a surface sampled on a (rows x cols) grid; cols may wrap. Objects are cut from it by masks."""

    def __init__(self, P, Q, wrap, outward):
        self.P, self.Q, self.wrap = P, Q, wrap
        self.R, self.C = len(P), len(P[0])
        self.N = [[self._normal(j, k, outward) for k in range(self.C)] for j in range(self.R)]
        # the grid's winding gives every normal the same handedness; orient it all by one well-behaved point
        j, k = self.R // 2, self.C // 4
        sg = -1 if Vector(self.N[j][k]).dot(Vector(outward(self.P[j][k]))) < 0 else 1
        self.N = [[tuple(c * sg for c in n) if n else tuple(Vector(outward(self.P[jj][kk])).normalized())
                   for kk, n in enumerate(row)] for jj, row in enumerate(self.N)]
        # winding: make the quad (j,k),(j+1,k),(j+1,k+1),(j,k+1) face outward
        j, k = self.R // 2, self.C // 4
        a, b, c = (Vector(self.P[j][k]), Vector(self.P[j + 1][k]), Vector(self.P[j][k + 1]))
        n = (b - a).cross(c - a)
        self.flip = n.dot(Vector(self.N[j][k])) < 0

    def _nb(self, j, k):
        if self.wrap:
            return j, k % self.C
        return j, clamp(k, 0, self.C - 1)

    def _normal(self, j, k, outward):
        P = self.P
        ja, jb = max(j - 1, 0), min(j + 1, self.R - 1)
        ka, kb = (k - 1) % self.C if self.wrap else max(k - 1, 0), (k + 1) % self.C if self.wrap else min(k + 1, self.C - 1)
        du = Vector(P[jb][k]) - Vector(P[ja][k])
        dv = Vector(P[j][kb]) - Vector(P[j][ka])
        n = du.cross(dv)
        o = Vector(outward(P[j][k]))
        if n.length < 1e-7:
            return None
        n.normalize()
        return tuple(n)

    def build(self, name, keep, mats, fmat=None, offset=None, reverse=False, sharp=40):
        R, C = self.R, self.C
        P, Q = self.P, self.Q
        inside = [[keep(P[j][k], Q[j][k]) for k in range(C)] for j in range(R)]

        def lerp(a, b, f):
            return tuple(a[i] + (b[i] - a[i]) * f for i in range(len(a)))

        def snapped(j, k):
            hits = []
            for dj, dk in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                j2, k2 = j + dj, k + dk
                if not (0 <= j2 < R):
                    continue
                if self.wrap:
                    k2 %= C
                elif not (0 <= k2 < C):
                    continue
                if not inside[j2][k2]:
                    continue
                lo, hi = 0.0, 1.0
                for _ in range(16):
                    mid = (lo + hi) / 2
                    if keep(lerp(P[j][k], P[j2][k2], mid), lerp(Q[j][k], Q[j2][k2], mid)):
                        hi = mid
                    else:
                        lo = mid
                w = 1.0 if dj == 0 or dk == 0 else 0.5
                hits.append((lerp(P[j][k], P[j2][k2], hi), lerp(Q[j][k], Q[j2][k2], hi), w))
            if not hits:
                return P[j][k], Q[j][k]
            o = P[j][k]
            best = min(hits, key=lambda h: math.dist(h[0], o))
            near = [h for h in hits if math.dist(h[0], o) < math.dist(best[0], o) * 1.35 + 1e-6]
            ws = sum(h[2] for h in near)
            p = tuple(sum(h[0][i] * h[2] for h in near) / ws for i in range(3))
            q = tuple(sum(h[1][i] * h[2] for h in near) / ws for i in range(len(Q[j][k])))
            return p, q

        verts, faces, fm, index = [], [], [], {}

        def vi(j, k):
            if self.wrap:
                k %= C
            key = (j, k)
            if key not in index:
                index[key] = len(verts)
                p, q = (P[j][k], Q[j][k]) if inside[j][k] else snapped(j, k)
                if offset:
                    o = offset(p, q)
                    n = self.N[j][k]
                    p = tuple(p[i] + n[i] * o for i in range(3))
                verts.append(p)
            return index[key]

        span = C if self.wrap else C - 1
        for j in range(R - 1):
            for k in range(span):
                k2 = (k + 1) % C if self.wrap else k + 1
                c = [inside[j][k], inside[j + 1][k], inside[j + 1][k2], inside[j][k2]]
                if not any(c):
                    continue
                f = [vi(j, k), vi(j + 1, k), vi(j + 1, k2), vi(j, k2)]
                if self.flip != reverse:
                    f.reverse()
                faces.append(tuple(f))
                if fmat:
                    pc = tuple(sum(P[a][b][i] for a, b in ((j, k), (j + 1, k), (j + 1, k2), (j, k2))) / 4
                               for i in range(3))
                    fm.append(fmat(pc))
        if not faces:
            return None
        return make(name, verts, faces, mats, fmat=fm if fmat else None, sharp=sharp)
