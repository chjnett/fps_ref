"""Fictional Seoul-style metro car interior. Units: metres, length along Y, up Z. One module = CAR_L + gangway.
Blender -b --factory-startup -P blender/build_car.py -- [lightmap_px] [samples]
Out: demo/car.glb (UV0 = metres box-projected, UV1 = lightmap), build/lightmap.png + demo/lightmap.webp"""
import bpy, bmesh, math, os, sys, subprocess, json, time
import numpy as np
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PX = int(args[0]) if args else 1024
SPP = int(args[1]) if len(args) > 1 else 48
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

L, GANG = 19.6, 0.9                      # car length, gangway length
W, H = 1.37, 2.16                        # half width, ceiling height
DOORS = [-7.35, -2.45, 2.45, 7.35]; DW = 0.65
COL = dict(floor=(.27, .275, .28), wall=(.70, .70, .67), steel=(.52, .53, .54), ceiling=(.80, .80, .78), seat=(.035, .11, .20), seatpink=(.55, .13, .22),
           rubber=(.02, .02, .02), dark=(.045, .048, .052), glass=(.02, .025, .03), light=(1, 1, 1), screen=(.02, .05, .09), ad=(.35, .33, .30), tactile=(.55, .38, .04),
           red=(.45, .03, .025), bellows=(.035, .037, .04), frost=(.35, .40, .42))
MAT = {}
for k, c in COL.items():
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    if k == "light":
        e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, .97, .92, 1); e.inputs[1].default_value = 7.5
    elif k == "screen":
        e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (.25, .5, .8, 1); e.inputs[1].default_value = .8
    else:                                  # diffuse only: light bake stays noise-free, reflections are added in-engine
        e = nt.nodes.new("ShaderNodeBsdfDiffuse"); e.inputs[0].default_value = (*c, 1)
    nt.links.new(e.outputs[0], o.inputs[0]); MAT[k] = m
PARTS = []


def add(bm, mat, bev=0, seg=2, smooth=True):
    if bev:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .6], offset=bev, segments=seg, affect="EDGES", profile=.5, clamp_overlap=True)
    me = bpy.data.meshes.new(mat); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(mat, me); sc.collection.objects.link(ob); me.materials.append(MAT[mat])
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    PARTS.append(ob); return ob


def box(x0, x1, y0, y1, z0, z1, mat, bev=0, seg=2, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if rot: bm.transform(rot)
    return add(bm, mat, bev, seg)


def tube(pts, r, mat="steel", n=10):
    """pipe through points with mitred joints"""
    bm = bmesh.new(); P = [Vector(p) for p in pts]; rings = []; up = None
    for i, p in enumerate(P):
        t = ((P[min(i + 1, len(P) - 1)] - p).normalized() + (p - P[max(i - 1, 0)]).normalized()).normalized()
        if up is None: up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized(); s = t.cross(up)
        k = 1 / max(.6, abs(t.dot((P[min(i + 1, len(P) - 1)] - P[max(i, 0)]).normalized() if i < len(P) - 1 else t)))
        rings.append([bm.verts.new(p + (up * math.cos(a) + s * math.sin(a)) * r * k) for a in (2 * math.pi * j / n for j in range(n))])
    for a, b in zip(rings, rings[1:]):
        for j in range(n): bm.faces.new((a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return add(bm, mat)


def extrude(profile, y0, y1, mat, bev=0, seg=2, closed=True, flip=False):
    """(x, z) profile along Y"""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in profile]; b = [bm.verts.new((x, y1, z)) for x, z in profile]; n = len(a)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    if closed: bm.faces.new(a); bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    else:                                                 # single-sided panels must face the cabin (right half: -X / -Z)
        bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.x + f.normal.z > 0])
    return add(bm, mat, bev, seg)


def face_in(bm):
    bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.x + f.normal.z > 0])


def mirror_from(i0):
    for o in PARTS[i0:]:
        me = o.data.copy(); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals()
        q = bpy.data.objects.new(o.name, me); sc.collection.objects.link(q); PARTS.append(q)


Y0, Y1 = -L / 2, L / 2
# ---------------------------------------------------------------- shell
box(-W, W, Y0, Y1, -.05, 0, "floor")
box(-.36, .36, Y0, Y1, 2.13, 2.20, "ceiling", .012)
for y in np.arange(Y0 + 1.2, Y1 - 1, 2.45):            # air-con grilles down the middle
    box(-.24, .24, y, y + 1.3, 2.120, 2.14, "dark")
    for i in range(9): box(-.23 + i * .053, -.23 + i * .053 + .026, y + .02, y + 1.28, 2.108, 2.132, "steel")
i0 = len(PARTS)
box(.365, .535, Y0 + .1, Y1 - .1, 2.085, 2.20, "light", .012)
box(.345, .365, Y0, Y1, 2.118, 2.16, "steel"); box(.535, .555, Y0, Y1, 2.118, 2.16, "steel")
extrude([(.55, 2.135), (.86, 2.11), (1.05, 2.04), (1.15, 1.95)], Y0, Y1, "ceiling", closed=False)
segs = [(Y0, DOORS[0] - DW)] + [(DOORS[i] + DW, DOORS[i + 1] - DW) for i in range(3)] + [(DOORS[3] + DW, Y1)]
for si, (a, b) in enumerate(segs):
    end = si in (0, 4)
    # sloped advertising panel + rail
    extrude([(1.15, 1.95), (1.33, 1.70)], a, b, "wall", closed=False)
    n = 1 if end else 3
    for k in range(n):
        w = (b - a - .12) / n; y = a + .06 + k * w
        bm = bmesh.new(); f = 1.0
        q = [(1.155 + .165 * t, yy, 1.935 - .23 * t) for t, yy in ((.06, y + .02), (.06, y + w - .02), (.94, y + w - .02), (.94, y + .02))]
        q = [(x - .010, yy, z - .008) for x, yy, z in q]; bm.faces.new([bm.verts.new(p) for p in q]); face_in(bm); add(bm, "ad", smooth=False)
    # window band
    win = [(a + .16, b - .16)] if end else [(a + .13, (a + b) / 2 - .06), ((a + b) / 2 + .06, b - .13)]
    box(W - .035, W + .02, a, b, .0, .90, "wall"); box(W - .035, W + .02, a, b, 1.64, 1.72, "wall")
    ys = [a] + [v for w_ in win for v in w_] + [b]
    for p, q in zip(ys[::2], ys[1::2]): box(W - .035, W + .02, p, q, .90, 1.64, "wall")
    for p, q in win:
        box(W + .012, W + .02, p, q, .90, 1.64, "glass")
        for u0, u1, v0, v1 in ((p, q, .90, .925), (p, q, 1.615, 1.64), (p, p + .025, .90, 1.64), (q - .025, q, .90, 1.64)): box(W - .042, W + .015, u0, u1, v0, v1, "rubber")
    # bench: heater box, shells, backs
    ns, sw = (3, .46) if end else (7, .46); m = (a + b) / 2; s0 = m - ns * sw / 2
    box(1.0, W - .03, s0, s0 + ns * sw, .10, .36, "steel", .01); box(.985, 1.0, s0 + .04, s0 + ns * sw - .04, .14, .32, "dark")
    for k in range(ns):
        y = s0 + k * sw; mat = "seatpink" if (not end and k == (0 if si % 2 else 6)) else "seat"
        prof = [(.86, .365), (.855, .405), (.875, .435), (.95, .432), (1.12, .415), (1.20, .42), (1.235, .47), (1.27, .62), (1.292, .82), (1.31, .865), (1.335, .865), (1.335, .365)]
        extrude(prof, y + .006, y + sw - .006, mat, .012, 2)
    # luggage rack
    for x, z in ((1.02, 1.70), (1.12, 1.695), (1.22, 1.69)): tube([(x, a + .1, z), (x, b - .1, z)], .011)
    for y in np.linspace(a + .15, b - .15, 2 if end else 4): tube([(1.32, y, 1.68), (1.02, y, 1.685), (.98, y, 1.72)], .013)
    # seat-end screens: these are the cover positions
    for y, on in ((a + .02, si > 0), (b - .02, si < 4)):
        if not on: continue
        tube([(.84, y, .02), (.84, y, 1.30), (.845, y, 1.42), (.90, y, 1.62), (1.02, y, 1.78), (1.10, y, 1.98)], .016, n=12)
        tube([(.84, y, .42), (1.33, y, .42)], .013); tube([(.84, y, 1.28), (1.33, y, 1.28)], .013)
        box(.86, 1.33, y - .006, y + .006, .44, 1.265, "frost")
    # strap rail
    tube([(.62, a - .1 if si else a + .05, 1.90), (.62, b + .1 if si < 4 else b - .05, 1.90)], .014)
    for y in np.linspace(a + .2, b - .2, 2 if end else 3): tube([(.62, y, 1.90), (.62, y, 2.13)], .011)
for d in DOORS:
    box(W - .02, W + .03, d - DW, d + DW, 1.86, 2.0, "steel"); extrude([(1.13, 1.97), (1.30, 1.86), (1.36, 1.86), (1.36, 1.98)], d - DW - .02, d + DW + .02, "wall", .006)
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((1.155 - .012, d - .34, 1.945), (1.155 - .012, d + .34, 1.945), (1.285 - .012, d + .34, 1.862), (1.285 - .012, d - .34, 1.862))]); face_in(bm); add(bm, "screen", smooth=False)
    for s in (-1, 1):                                     # two leaves with a window each
        y0, y1 = sorted((d + s * .008, d + s * DW)); x = W + .01
        w0, w1 = sorted((d + s * .12, d + s * (DW - .10)))
        box(x, x + .035, y0, y1, .0, .80, "steel"); box(x, x + .035, y0, y1, 1.62, 1.87, "steel")
        box(x, x + .035, y0, w0, .80, 1.62, "steel"); box(x, x + .035, w1, y1, .80, 1.62, "steel"); box(x + .02, x + .03, w0, w1, .80, 1.62, "glass")
        for u0, u1, v0, v1 in ((w0, w1, .80, .822), (w0, w1, 1.598, 1.62), (w0, w0 + .022, .80, 1.62), (w1 - .022, w1, .80, 1.62)): box(x - .006, x + .03, u0, u1, v0, v1, "rubber")
        box(x - .012, x, d + s * .055 - .012, d + s * .055 + .012, .95, 1.18, "dark", .004)
    box(W + .002, W + .04, d - .010, d + .010, 0, 1.87, "rubber")
    for s in (-1, 1): box(W - .035, W + .05, d + s * DW - .015, d + s * DW + .015, 0, 1.88, "steel", .004)
    box(W - .20, W + .05, d - DW, d + DW, -.001, .006, "steel"); box(W - .42, W - .22, d - .5, d + .5, -.001, .005, "tactile")
# end bulkheads + half of the gangway tunnel
GW, GH = .62, 1.96
for s in (-1, 1):
    y0, y1 = sorted((s * (L / 2 - .02), s * (L / 2 + .04)))
    box(GW, W, y0, y1, 0, 2.2, "wall", .006); q = sorted((s * (L / 2 - .05), s * (L / 2)))
    box(GW - .02, GW + .05, y0 - .02, y1 + .02, 0, GH + .04, "steel", .008)
    c0, c1 = sorted((s * (L / 2 - .14), s * (L / 2 - .02))); box(.86, 1.14, c0, c1, .95, 1.55, "red" if s > 0 else "steel", .012)
    for k in range(5):                                    # bellows ribs
        a_, b_ = sorted((s * (L / 2 + .04 + k * .083), s * (L / 2 + .04 + k * .083 + .055)))
        box(GW + .02, GW + .10, a_, b_, 0, GH + .1, "bellows", .015)
mirror_from(i0)
for s in (-1, 1):
    y0, y1 = sorted((s * (L / 2 - .02), s * (L / 2 + .04))); box(-GW, GW, y0, y1, GH, 2.2, "wall")
    box(-GW, GW, y0 - .02, y1 + .02, GH - .02, GH + .04, "steel", .008)
    a_, b_ = sorted((s * (L / 2), s * (L / 2 + GANG / 2))); box(-GW - .1, GW + .1, a_, b_, -.04, .004, "steel"); box(-GW - .1, GW + .1, a_, b_, GH + .04, GH + .12, "bellows")
    a_, b_ = sorted((s * (L / 2 + .06), s * (L / 2 + GANG / 2)))
    for q in (-1, 1): x0, x1 = sorted((q * (GW + .09), q * (GW + .12))); box(x0, x1, a_, b_, 0, GH + .1, "bellows")

# ------------------------------------------------ join, UVs
bm = bmesh.new(); names = list(COL)
for o in PARTS:
    i = len(bm.faces); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); mi = names.index(o.data.materials[0].name)
    for f in bm.faces[i:]: f.material_index = mi
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    n = f.normal; ax = max(range(3), key=lambda k: abs(n[k]))
    k = names[f.material_index]
    if k in ("ad", "screen"):                             # quads: 0..1 so posters and displays map cleanly
        ys = [l.vert.co.y for l in f.loops]; zs = [l.vert.co.z for l in f.loops]; right = f.loops[0].vert.co.x > 0
        for l in f.loops:
            u = (l.vert.co.y - min(ys)) / (max(ys) - min(ys)); l[uv].uv = (1 - u if right else u, (l.vert.co.z - min(zs)) / (max(zs) - min(zs)))
        continue
    for l in f.loops:
        c = l.vert.co; l[uv].uv = ((c.y, c.z), (c.x, c.z), (c.y, c.x))[ax]
me = bpy.data.meshes.new("Car"); bm.to_mesh(me); bm.free()
for o in PARTS: bpy.data.objects.remove(o, do_unlink=True)
car = bpy.data.objects.new("Car", me); sc.collection.objects.link(car)
for n in names: me.materials.append(MAT[n])
me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
me.uv_layers.new(name="Lightmap"); me.uv_layers.active = me.uv_layers["Lightmap"]
bpy.context.view_layer.objects.active = car; car.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0008, area_weight=0)
bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, shape_method="AABB", margin_method="FRACTION", margin=2.5 / PX)
bpy.ops.object.mode_set(mode="OBJECT")
me.calc_loop_triangles(); print("DONE car tris", len(me.loop_triangles), flush=True)

# strap handle: separate so the game can swing every one of them
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.transform(Matrix.Translation((0, 0, -.12)) @ Matrix.Diagonal((.028, .006, .24, 1)))
R, r = .050, .009
ring = [[bm.verts.new(((R + r * math.cos(b)) * math.sin(a), r * 1.2 * math.sin(b), -.295 + (R + r * math.cos(b)) * math.cos(a))) for b in (2 * math.pi * j / 6 for j in range(6))] for a in (2 * math.pi * i / 18 for i in range(18))]
for i in range(18):
    for j in range(6): bm.faces.new((ring[i][j], ring[i][(j + 1) % 6], ring[(i + 1) % 18][(j + 1) % 6], ring[(i + 1) % 18][j])).material_index = 1
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
sm = bpy.data.meshes.new("Strap"); bm.to_mesh(sm); bm.free(); sm.shade_smooth(); sm.set_sharp_from_angle(angle=.7)
strap = bpy.data.objects.new("Strap", sm); sc.collection.objects.link(strap)
for n in ("dark", "tactile"): sm.materials.append(MAT[n])

# ------------------------------------------------ light bake (three modules in a row, so the ends see their neighbours)
nb = []
for s in (-1, 1):
    q = bpy.data.objects.new("nb", me); q.location.y = s * (L + GANG); sc.collection.objects.link(q); nb.append(q)
strap.hide_render = True
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.render.threads_mode = "FIXED"; sc.render.threads = 6
sc.cycles.samples = SPP; sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 5
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0
img = bpy.data.images.new("lightmap", PX, PX, float_buffer=True); img.colorspace_settings.name = "Non-Color"
for m in MAT.values():
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t
bpy.ops.object.select_all(action="DESELECT"); car.select_set(True); bpy.context.view_layer.objects.active = car
b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False
t0 = time.time(); bpy.ops.object.bake(type="DIFFUSE", margin=2, target="IMAGE_TEXTURES"); print("DONE bake", round(time.time() - t0), "s", flush=True)
a = np.empty(PX * PX * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(PX, PX, 4)[..., :3]
np.save(os.path.join(ROOT, "build", "lightmap.npy"), a[::-1])
for q in nb: bpy.data.objects.remove(q, do_unlink=True)
for m in MAT.values():                                    # exporter wants a Principled node; the game swaps materials by name
    nt = m.node_tree; nt.nodes.clear(); p = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    p.inputs["Base Color"].default_value = (*COL[m.name], 1); nt.links.new(p.outputs[0], o.inputs[0])
me.uv_layers.active = me.uv_layers["UVMap"]
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "demo", "car.glb"), export_format="GLB", export_yup=True, export_animations=False, export_cameras=False, export_lights=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "build", "car.blend"))
print("DONE", os.path.getsize(os.path.join(ROOT, "demo", "car.glb")) // 1000, "KB")
