"""Original (fictional) 9mm-style game pistol. Units: 1 = 1 cm, forward = +Y, up = +Z, right = +X.

Run:  Blender -b --factory-startup -P blender/build_pistol.py
Out:  build/pistol_model.blend   (separated parts, procedural materials, not baked yet)
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
os.makedirs(OUT, exist_ok=True)

GRIP_ANGLE = math.radians(-18)
GRIP_ORIGIN = Vector((0, -2.1, -2.4))
GRIP_M = Matrix.Translation(GRIP_ORIGIN) @ Matrix.Rotation(GRIP_ANGLE, 4, "X")
BORE_Z = 0.2

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ------------------------------------------------------------------ helpers
def link(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def fillet(pts, seg=5):
    """[(a, b, radius)] -> rounded 2D polygon."""
    out, n = [], len(pts)
    for i in range(n):
        p = Vector(pts[i][:2])
        r = pts[i][2] if len(pts[i]) > 2 else 0
        if r <= 0:
            out.append(tuple(p))
            continue
        a = (Vector(pts[i - 1][:2]) - p)
        b = (Vector(pts[(i + 1) % n][:2]) - p)
        la, lb = a.length, b.length
        a.normalize(); b.normalize()
        ang = a.angle(b)
        d = min(r / math.tan(ang / 2), la * 0.49, lb * 0.49)
        p0, p2 = p + a * d, p + b * d
        for k in range(seg + 1):
            t = k / seg
            q = p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p2 * t * t
            out.append(tuple(q))
    return out


def prism(name, pts, half_w, x=0.0, seg=5):
    """Side profile (y, z[, r]) extruded across X."""
    bm = bmesh.new()
    vs = [bm.verts.new((x - half_w, p[0], p[1])) for p in fillet(pts, seg)]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(2 * half_w, 0, 0),
                        verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)])
    return link(name, bm)


def section(name, pts, y0, y1, seg=4):
    """Front section (x, z[, r]) extruded along Y."""
    bm = bmesh.new()
    vs = [bm.verts.new((p[0], y0, p[1])) for p in fillet(pts, seg)]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, y1 - y0, 0),
                        verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)])
    return link(name, bm)


def box(name, lo, hi, m=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    lo, hi = Vector(lo), Vector(hi)
    for v in bm.verts:
        v.co = Vector((lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)))
    if m:
        bm.transform(m)
    return link(name, bm)


def lathe(name, prof, axis="Y", seg=40, m=None):
    """prof: [(radius, height)] revolved around axis; closed when radius hits 0."""
    bm = bmesh.new()
    rings = []
    for r, h in prof:
        if r <= 1e-5:
            rings.append([bm.verts.new((0, h, 0))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), h,
                                        r * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[k], a[j], b[0]))
            else:
                bm.faces.new((a[k], a[j], b[j], b[k]))
    if axis == "X":
        bm.transform(Matrix.Rotation(math.radians(-90), 4, "Z"))
    if m:
        bm.transform(m)
    return link(name, bm)


def cyl(name, r, c, length, axis="Y", ch=0.03, seg=32):
    h = length / 2
    return lathe(name, [(0, -h), (r - ch, -h), (r, -h + ch), (r, h - ch), (r - ch, h), (0, h)],
                 axis, seg, Matrix.Translation(c))


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def bevel(ob, w=0.06, seg=2, angle=35):
    m = ob.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = w, seg, "ANGLE", math.radians(angle)
    m.use_clamp_overlap = True
    return apply_mods(ob)


def boolean(ob, tools, op="DIFFERENCE"):
    for t in tools:
        m = ob.modifiers.new("x", "BOOLEAN")
        m.operation, m.object, m.solver = op, t, "EXACT"
        apply_mods(ob)
        bpy.data.objects.remove(t, do_unlink=True)
    return ob


def join(name, obs):
    bm = bmesh.new()
    mats = []
    for o in obs:
        off = len(mats)
        mats += [s.material for s in o.material_slots] or [None]
        start = len(bm.faces)
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[start:]:
            f.material_index += off
    ob = link(name, bm)
    for m in mats:
        ob.data.materials.append(m)
    for o in obs:
        bpy.data.objects.remove(o, do_unlink=True)
    return ob


# ---------------------------------------------------------------- materials
def material(name, base, metallic, rough, wear=0.0, wear_col=(0.55, 0.54, 0.52), grain=0.0,
             var=0.25, stipple=False, radius=0.05, emit=None):
    """Procedural source material. Outputs are routed through named reroutes so bake.py can find them."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math_(op, a, b=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def ramp(v, lo, hi):
        n = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        L.new(v, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
        return n.outputs[0]

    def noise(scale, detail=4, rough_=0.6):
        n = node("ShaderNodeTexNoise")
        L.new(tc.outputs["Object"], n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough_
        return n.outputs[0]

    def mixc(f, a, b):
        n = node("ShaderNodeMix", data_type="RGBA")
        L.new(f, n.inputs[0])
        for s, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, tuple):
                s.default_value = (*v, 1)
            else:
                L.new(v, s)
        return n.outputs[2]

    def mixf(f, a, b):
        n = node("ShaderNodeMix", data_type="FLOAT")
        L.new(f, n.inputs[0])
        for s, v in ((n.inputs[2], a), (n.inputs[3], b)):
            if isinstance(v, (int, float)):
                s.default_value = v
            else:
                L.new(v, s)
        return n.outputs[0]

    tc = node("ShaderNodeTexCoord")
    geo = node("ShaderNodeNewGeometry")
    bev = node("ShaderNodeBevel", samples=8)
    bev.inputs["Radius"].default_value = radius

    # edge mask: where the rounded normal disagrees with the flat one
    dot = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    bev_wide = node("ShaderNodeBevel", samples=8)
    bev_wide.inputs["Radius"].default_value = radius * 1.6
    L.new(bev_wide.outputs[0], dot.inputs[0])
    L.new(geo.outputs["Normal"], dot.inputs[1])
    edge = math_("SUBTRACT", 1.0, dot.outputs["Value"])
    cloud = noise(1.3, 5)
    scratch = noise(9, 6, 0.7)
    chips = math_("MULTIPLY", ramp(edge, 0.03, 0.22), ramp(scratch, 0.44, 0.60))
    chips = math_("MULTIPLY", chips, ramp(cloud, 0.32, 0.55))
    wearmask = math_("MULTIPLY", chips, wear, clamp=True)

    # base tone variation (handling grime / oil)
    dark = tuple(c * (1 - var) for c in base)
    light = tuple(min(1, c * (1 + var)) for c in base)
    col = mixc(ramp(cloud, 0.35, 0.65), dark, light)
    col = mixc(wearmask, col, wear_col)
    ro = mixf(ramp(noise(2.6, 6, 0.65), 0.3, 0.7), rough - 0.04, rough + 0.06)
    ro = mixf(wearmask, ro, 0.28)
    met = mixf(wearmask, metallic, 1.0 if metallic > 0.5 else metallic)

    height = math_("MULTIPLY", noise(55, 2), grain)
    if stipple:
        # grip-space coordinates, so the texture panel follows the raked grip
        sub = node("ShaderNodeVectorMath", operation="SUBTRACT")
        L.new(tc.outputs["Object"], sub.inputs[0])
        sub.inputs[1].default_value = GRIP_ORIGIN
        rot = node("ShaderNodeVectorRotate", rotation_type="X_AXIS")
        L.new(sub.outputs[0], rot.inputs["Vector"])
        rot.inputs["Angle"].default_value = -GRIP_ANGLE
        sep = node("ShaderNodeSeparateXYZ")
        L.new(rot.outputs[0], sep.inputs[0])
        gy, gz = sep.outputs[1], sep.outputs[2]
        # slanted top edge on the panel
        top = math_("ADD", gz, math_("MULTIPLY", gy, -0.35))
        band = math_("MULTIPLY", ramp(top, -1.75, -1.80), ramp(gz, -9.05, -9.0))
        ax = math_("ABSOLUTE", sep.outputs[0])
        side = math_("MULTIPLY", ramp(gy, 1.72, 1.66), ramp(gy, -1.92, -1.86))
        strap = math_("LESS_THAN", ax, 0.72)
        strap_f = math_("MULTIPLY", strap, math_("GREATER_THAN", math_("ABSOLUTE", gy), 1.9))
        strap_f = math_("MULTIPLY", strap_f, math_("LESS_THAN", gy, 2.42))
        strap_f = math_("MULTIPLY", strap_f, math_("LESS_THAN", gz, -3.35))
        side = math_("MULTIPLY", side, math_("GREATER_THAN", ax, 0.72))
        mask = math_("MULTIPLY", band, math_("MAXIMUM", side, strap_f))
        # pyramid-ish checkering on a rotated grid
        vor = node("ShaderNodeTexVoronoi", distance="CHEBYCHEV")
        r45 = node("ShaderNodeVectorRotate", rotation_type="X_AXIS")
        flat = node("ShaderNodeCombineXYZ")
        # project flat: side panels use (y, z), straps use (x, z) -> no moire on curved surfaces
        u = mixf(strap_f, gy, sep.outputs[0])
        L.new(u, flat.inputs[1]); L.new(gz, flat.inputs[2])
        L.new(flat.outputs[0], r45.inputs["Vector"])
        r45.inputs["Angle"].default_value = math.radians(45)
        L.new(r45.outputs[0], vor.inputs["Vector"])
        vor.inputs["Scale"].default_value = 6.2
        vor.inputs["Randomness"].default_value = 0.0
        pyr = math_("SUBTRACT", 1.0, math_("MULTIPLY", vor.outputs["Distance"], 2.0), clamp=True)
        pyr = math_("SUBTRACT", math_("MINIMUM", pyr, 0.62), 0.62)
        height = math_("ADD", height, math_("MULTIPLY", math_("MULTIPLY", pyr, mask), 0.085))
        height = math_("ADD", height, math_("MULTIPLY", mask, -0.02))
        ro = math_("ADD", ro, math_("MULTIPLY", mask, 0.08))

    bump = node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    bump.inputs["Strength"].default_value = 1.0
    L.new(height, bump.inputs["Height"])
    L.new(bev.outputs[0], bump.inputs["Normal"])

    p = node("ShaderNodeBsdfPrincipled", name="PBR")
    out = node("ShaderNodeOutputMaterial", name="OUT")
    L.new(p.outputs[0], out.inputs[0])
    for sock, src in (("Base Color", col), ("Roughness", ro), ("Metallic", met), ("Normal", bump.outputs[0])):
        L.new(src, p.inputs[sock])
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = 1.5
    return mat


M = dict(
    slide=material("M_Slide", (0.052, 0.055, 0.062), 1.0, 0.36, wear=0.75, grain=0.0012, var=0.10),
    steel=material("M_Steel", (0.030, 0.031, 0.034), 1.0, 0.42, wear=0.45, grain=0.0010, var=0.12),
    barrel=material("M_Barrel", (0.42, 0.205, 0.085), 1.0, 0.24, wear=0.35, wear_col=(0.7, 0.55, 0.4), var=0.15),
    polymer=material("M_Polymer", (0.030, 0.031, 0.033), 0.0, 0.56, wear=0.30, wear_col=(0.11, 0.11, 0.11),
                     grain=0.007, stipple=True, var=0.10),
    bore=material("M_Bore", (0.012, 0.012, 0.012), 0.6, 0.55, var=0.1),
    mag=material("M_Mag", (0.035, 0.036, 0.040), 1.0, 0.44, wear=0.9, grain=0.001),
    magbase=material("M_MagBase", (0.028, 0.029, 0.031), 0.0, 0.60, wear=0.35, wear_col=(0.12, 0.12, 0.12), grain=0.007),
    brass=material("M_Brass", (0.72, 0.46, 0.16), 1.0, 0.24, wear=0.2, wear_col=(0.9, 0.7, 0.4), var=0.12, radius=0.015),
    copper=material("M_Copper", (0.62, 0.27, 0.13), 1.0, 0.28, wear=0.0, var=0.12, radius=0.015),
    mark=material("M_Mark", (0.33, 0.33, 0.33), 0.2, 0.55, var=0.1, radius=0.003),
    glow=material("M_Glow", (0.25, 0.9, 0.35), 0.0, 0.4, var=0.0, radius=0.01, emit=(0.10, 0.75, 0.22)),
)


def paint(ob, key):
    ob.data.materials.clear()
    ob.data.materials.append(M[key])
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    return ob


def text(name, s, size, loc, side=-1):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.resolution_u = s, size, 0.004, 3
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    t = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(t)
    # Left side reads front-to-back from -X
    t.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(90 * side), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(dg))
    me.transform(t.matrix_world)
    tb = bmesh.new(); tb.from_mesh(me); tb.normal_update()     # keep only the visible face of the engraving
    bmesh.ops.delete(tb, geom=[f for f in tb.faces if f.normal.x * side < 0.5], context="FACES")
    tb.to_mesh(me); tb.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    bpy.data.objects.remove(t, do_unlink=True)
    return paint(ob, "mark")


# -------------------------------------------------------------------- slide
slide = section("Slide", [(-1.30, -1.25), (-1.30, 0.62, .10), (-0.86, 1.50, .16), (0.86, 1.50, .16),
                          (1.30, 0.62, .10), (1.30, -1.25)], -4.5, 13.4)
bevel(slide, 0.09, 3, 50)
cut = []
# nose taper: sides, top corners, lower front
for s in (-1, 1):
    cut.append(box("c", (-1, 0, -4), (1, 4, 4),
                   Matrix.Translation((s * 1.30, 11.4, 0)) @ Matrix.Rotation(s * math.radians(7.5), 4, "Z") @ Matrix.Translation((s * 1.0, 0, 0))))
cut.append(prism("c", [(11.6, 1.7), (14, 1.7), (14, 0.95), (13.2, 1.18)], 2))
# waistline step running along the lower flank
for s in (-1, 1):
    cut.append(prism("c", [(0.2, -1.4), (0.9, -0.62, .15), (8.4, -0.62, .15), (9.1, -1.4)], 0.09, x=s * 1.30))
# internals
cut.append(box("c", (-0.86, -2.6, -1.6), (0.86, 12.5, 0.98)))
cut.append(cyl("c", 0.71, (0, 13, BORE_Z), 2.4))
cut.append(cyl("c", 0.33, (0, 13, -0.86), 2.4))
# ejection port (top + right)
cut.append(prism("c", [(1.75, 0.22, .15), (5.45, 0.22, .15), (5.45, 2.0), (1.75, 2.0)], 1.0, x=1.02))
# serrations, slightly raked
for s in (-1, 1):
    for y0, n in ((-4.0, 7), (8.95, 5)):
        for i in range(n):
            y = y0 + i * 0.44
            cut.append(prism("c", [(y, -1.02), (y + .21, -1.02), (y + .21 + .42, 0.72), (y + .42, 0.72)], 0.10, x=s * 1.31))
# raked ports on the shoulder, barrel shows through
for s in (-1, 1):
    for i in range(3):
        y = 6.35 + i * 1.0
        cut.append(prism("c", [(y, .70, .08), (y + .52, .70, .08), (y + .95, 1.40, .08), (y + .43, 1.40, .08)], .42, x=s * 1.12))
# recess for optic plate on top
cut.append(box("c", (-0.72, -2.75, 1.40), (0.72, 0.95, 2.0)))
# notch for slide stop, left
cut.append(prism("c", [(1.2, -1.4), (1.2, -0.98, .06), (1.75, -0.98, .06), (1.75, -1.4)], 0.2, x=-1.3))
boolean(slide, cut)
paint(slide, "slide")

plate = box("p", (-0.69, -2.71, 1.28), (0.69, 0.91, 1.485)); bevel(plate, 0.035, 2); paint(plate, "steel")
bits = [plate]
for y in (-2.25, 0.45):
    sc = lathe("s", [(0, 0.0), (.21, 0.0), (.21, .03), (.18, .05), (.10, .05), (.085, -.02), (0, -.02)], seg=24,
               m=Matrix.Translation((0, y, 1.47)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    bits.append(paint(sc, "steel"))
# sights
rear = prism("rs", [(-4.25, 1.42), (-4.25, 1.70), (-4.02, 2.14, .06), (-3.25, 2.14, .06), (-2.95, 1.42)], 0.95)
boolean(rear, [box("c", (-0.19, -5, 1.80), (0.19, 0, 3))]); bevel(rear, 0.03, 2); bits.append(paint(rear, "steel"))
front = prism("fs", [(11.0, 1.42), (11.75, 2.12, .05), (12.3, 2.12, .05), (12.3, 1.30)], 0.17)
bevel(front, 0.02, 2); bits.append(paint(front, "steel"))
for x, y in ((-0.52, -4.19), (0.52, -4.19)):
    # small tritium-style dots facing the shooter
    bits.append(paint(cyl("d", 0.095, (x, y + .06, 1.93), 0.20, ch=.015, seg=20), "glow"))
bits.append(paint(cyl("d", 0.095, (0, 11.62, 1.93), 0.30, ch=.015, seg=20), "glow"))
# extractor + firing pin plate
ex = box("e", (1.24, 0.15, 0.30), (1.325, 1.74, 0.55)); bevel(ex, 0.025, 2); bits.append(paint(ex, "steel"))
bp = prism("bp", [(-4.53, -0.95), (-4.53, 0.75), (-4.40, 0.75), (-4.40, -0.95)], 0.55); bevel(bp, 0.02, 1); bits.append(paint(bp, "steel"))
bits.append(paint(cyl("fp", 0.13, (0, -4.52, BORE_Z), 0.10, ch=.02, seg=20), "barrel"))
bits.append(text("t1", "KESTREL K9", 0.58, (-1.302, 4.0, 0.05)))
bits.append(text("t2", "9x19  /  MOD.2", 0.25, (-1.302, 4.0, -0.36)))
slide = join("Slide", [slide] + bits)

# ------------------------------------------------------------------- barrel
barrel = lathe("Barrel", [(0, 5.0), (.45, 5.0), (.45, 13.45), (.50, 13.62), (.62, 13.62), (.665, 13.56), (.665, 5.0 - .4), (0, 5.0 - .4)], seg=48)
barrel.data.transform(Matrix.Translation((0, 0, BORE_Z)))
bore = lathe("bore", [(0, 7.0), (.44, 7.0), (.44, 13.40)], seg=48, m=Matrix.Translation((0, 0, BORE_Z)))
bore.data.flip_normals()
hood = section("h", [(-.80, -.5), (-.80, .85, .1), (-.55, 1.22, .15), (.62, 1.22, .15), (.83, .85, .1), (.83, -.5)], 1.80, 5.38)
bevel(hood, 0.04, 2)
boolean(hood, [cyl("c", .49, (0, 1.8, BORE_Z), 1.6)])
guide = lathe("g", [(0, 0), (.27, 0), (.27, 11.6), (.29, 11.6), (.29, 13.40), (.25, 13.44), (.13, 13.44), (.11, 13.36), (0, 13.36)],
              seg=28, m=Matrix.Translation((0, 0, -0.86)))
paint(bore, "bore"); paint(barrel, "barrel"); paint(hood, "barrel"); paint(guide, "steel")
barrel = join("Barrel", [barrel, hood, guide, bore])

# -------------------------------------------------------------------- frame
frame = prism("Frame", [
    (12.7, -1.30, .05), (12.7, -2.35, .18), (12.35, -2.62, .1), (5.6, -2.62, .3), (4.6, -2.95, .4), (0.6, -3.10, .3),
    (-4.6, -3.10, .1), (-5.4, -2.75, .4), (-6.35, -2.42, .20), (-6.30, -1.95, .16), (-5.0, -1.62, .3), (-4.75, -1.30, .05)], 1.24)
bevel(frame, 0.13, 3, 40)

# grip: lofted super-ellipse rings in grip space
bm = bmesh.new()
rings, SEG, ST = [], 48, 40
def lerp_keys(keys, t):
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]
for i in range(ST + 1):
    t = i / ST
    z = 0.3 - t * 10.1
    fr = lerp_keys([(0, 2.75), (.16, 2.12), (.42, 2.30), (.72, 2.14), (.93, 2.28), (1, 2.45)], t)
    bk = lerp_keys([(0, -4.1), (.07, -3.25), (.20, -2.38), (.52, -2.78), (.85, -2.50), (1, -2.62)], t)
    hw = lerp_keys([(0, 1.24), (.25, 1.40), (.6, 1.56), (.9, 1.50), (1, 1.58)], t)
    c, h = (fr + bk) / 2, (fr - bk) / 2
    ring = []
    for k in range(SEG):
        a = 2 * math.pi * k / SEG
        ca, sa = math.cos(a), math.sin(a)
        e = 2 / 3.3
        ring.append(bm.verts.new((hw * math.copysign(abs(sa) ** e, sa), c + h * math.copysign(abs(ca) ** e, ca), z)))
    rings.append(ring)
for a, b in zip(rings, rings[1:]):
    for k in range(SEG):
        j = (k + 1) % SEG
        bm.faces.new((a[k], a[j], b[j], b[k]))
bm.faces.new(rings[0]); bm.faces.new(rings[-1])
bm.transform(GRIP_M)
grip = link("grip", bm)
boolean(grip, [box("c", (-5, -12, -2.55), (5, 8, 5))])

guard = prism("guard", [(5.9, -2.4), (5.62, -5.62, 1.15), (0.2, -5.50, .9), (-0.7, -4.4, .1), (-0.8, -2.4)], 0.62, seg=8)
boolean(guard, [prism("c", [(5.28, -2.0), (5.06, -5.10, .85), (0.35, -4.98, 1.0), (0.35, -2.0)], 2, seg=8)])
bevel(guard, 0.12, 3, 40)
boolean(frame, [grip, guard], "UNION")

cut = [prism("c", [(5.22, -2.72, .2), (5.05, -5.09, .85), (0.36, -4.97, 1.0), (0.45, -2.80, .4)], 2, seg=8)]
# magazine well + flare
cut.append(box("c", (-1.02, -1.72, -14), (1.02, 1.72, 5), GRIP_M))
# top channel for slide internals, hammer slot
cut.append(box("c", (-0.80, -4.0, -1.95), (0.80, 11.8, 0)))
cut.append(box("c", (-0.42, -8, -2.12), (0.42, -3.6, 0)))
# accessory rail: side grooves + cross slots
for s in (-1, 1):
    cut.append(prism("c", [(6.6, -2.02), (6.75, -1.86), (13, -1.86), (13, -2.20), (6.75, -2.20)], 0.16, x=s * 1.26))
for y in (7.5, 8.9, 10.3, 11.7):
    cut.append(box("c", (-2, y - .26, -3), (2, y + .26, -2.40)))
boolean(frame, cut)
paint(frame, "polymer")

fb = []
for y, z, r in ((-3.35, -2.35, .17), (2.75, -2.10, .15), (-0.3, -2.05, .13)):
    fb.append(paint(cyl("pin", r, (0, y, z), 2.53, "X", .03, 24), "steel"))
# takedown lever, magazine release (left), steel rails, chassis serial plate
tk = prism("tk", [(3.55, -1.62, .1), (4.75, -1.62, .22), (4.75, -2.05, .22), (4.2, -2.05, .1), (3.9, -1.9, .1), (3.55, -1.9, .1)], .10, x=-1.28)
bevel(tk, .03, 2); fb.append(paint(tk, "steel"))
rel = lathe("rel", [(0, -.18), (.40, -.18), (.40, .06), (.35, .11), (0, .11)], "X", 32, Matrix.Translation((-1.36, 0.35, -3.72)) @ Matrix.Rotation(math.pi, 4, "Z"))
boolean(rel, [box("c", (-2, .35 - .5, -3.72 + d - .025), (-1.42, .35 + .5, -3.72 + d + .025)) for d in (-.2, -.1, 0, .1, .2)])
fb.append(paint(rel, "steel"))
for s in (-1, 1):
    r = box("r", (s * .98 - .12, -4.3, -1.42), (s * .98 + .12, 11.9, -1.20)); bevel(r, .02, 1); fb.append(paint(r, "steel"))
# safety lever
sf = prism("sf", [(-4.75, -1.52, .12), (-3.7, -1.45, .12), (-3.05, -1.62, .1), (-3.05, -1.90, .1), (-3.9, -1.98, .2), (-4.75, -1.80, .12)], .13, x=-1.33)
boolean(sf, [box("c", (-2, -4.6 + i * .14, -1.62), (-1.42, -4.6 + i * .14 + .06, -1.3)) for i in range(6)])
fb.append(paint(sf, "steel"))
fb.append(paint(cyl("dot", .055, (-1.255, -2.75, -1.75), .04, "X", .005, 16), "copper"))
fb.append(text("t3", "K9-026417", 0.25, (-1.243, 7.4, -1.60)))
frame = join("Frame", [frame] + fb)

# ------------------------------------------------------------ small movers
trigger = prism("Trigger", [(2.45, -1.95), (3.05, -1.95), (3.05, -2.7, .3), (2.72, -3.55, .8), (3.02, -4.62, .12), (2.78, -4.72, .08), (2.28, -3.7, .9), (2.35, -2.7, .4)], .36, seg=8)
bevel(trigger, .09, 3, 40); paint(trigger, "barrel")
tb = prism("tb", [(3.0, -2.9), (2.80, -3.55, .6), (3.02, -4.35), (2.80, -4.35), (2.6, -3.55), (2.7, -2.9)], .11, seg=6)
bevel(tb, .03, 2); tb.data.transform(Matrix.Translation((0, .06, 0))); paint(tb, "steel")
trigger = join("Trigger", [trigger, tb])

hammer = prism("Hammer", [(-4.95, -2.35, .25), (-4.25, -2.35, .25), (-4.35, -1.4, .3), (-4.62, -0.55, .1), (-4.62, 0.10, .10), (-5.10, 0.30, .15), (-5.75, 0.42, .12), (-5.72, 0.16, .1), (-5.22, -0.30, .25), (-5.10, -1.2, .3)], .33)
boolean(hammer, [cyl("c", .17, (0, -4.92, -0.22), 2, "X", 0.01, 24)]); bevel(hammer, .035, 2, 40)
paint(hammer, "steel")

stop = prism("SlideStop", [(-0.55, -1.42, .15), (1.25, -1.36, .05), (1.25, -1.06, .04), (1.66, -1.06, .04), (1.72, -1.55, .1), (2.9, -1.9, .2), (2.9, -2.2, .2), (1.3, -1.86, .1), (-0.55, -1.72, .12)], .09, x=-1.36)
boolean(stop, [box("c", (-2, -.45 + i * .14, -1.8), (-1.42, -.45 + i * .14 + .06, -1.3)) for i in range(5)])
bevel(stop, .02, 1, 50); paint(stop, "steel")

# ---------------------------------------------------------------- cartridge
def cartridge(prefix, m, bullet=True):
    case = lathe(prefix, [(0, 0), (.47, 0), (.49, .03), (.49, .11), (.43, .15), (.43, .21), (.485, .28), (.485, 1.88), (.455, 1.90), (.43, 1.86), (.43, 1.5), (0, 1.5)], seg=32, m=m)
    paint(case, "brass")
    primer = paint(lathe("pr", [(0, -.012), (.20, -.012), (.22, .01), (.22, .05), (0, .05)], seg=24, m=m), "copper")
    parts = [case, primer]
    if bullet:
        parts.append(paint(lathe("bl", [(0, 1.7), (.45, 1.7), (.45, 1.95), (.44, 2.2), (.39, 2.5), (.29, 2.76), (.15, 2.90), (0, 2.94)], seg=32, m=m), "copper"))
    return parts

# ----------------------------------------------------------------- magazine
mag = box("Magazine", (-.92, -1.60, -10.05), (.92, 1.60, 1.30))
bevel(mag, .22, 3)
cut = [box("c", (-.74, -1.42, 0.2), (.74, 1.42, 4))]
cut.append(prism("c", [(0.6, 0.55), (2, 0.2), (2, 3), (0.6, 3)], 2))
for s in (-1, 1):
    for i in range(6):
        cut.append(cyl("c", .15, (s * .92, -.75, -2.2 - i * 1.25), .24, "X", .01, 20))
    cut.append(prism("c", [(0.35, -1.2, .1), (.62, -1.2, .1), (.62, -9.2, .1), (.35, -9.2, .1)], .05, x=s * .92))
boolean(mag, cut); mag.data.transform(GRIP_M); paint(mag, "mag")
base = prism("base", [(-2.55, -9.86, .1), (-2.62, -10.45, .25), (2.35, -10.62, .3), (2.62, -10.15, .2), (2.42, -9.86, .1)], 1.52)
bevel(base, .12, 3, 40)
boolean(base, [box("c", (-3, -1.6, -10.30), (-1.46, 1.5, -10.20)), box("c", (1.46, -1.6, -10.30), (3, 1.5, -10.20))])
base.data.transform(GRIP_M); paint(base, "magbase")
follower = cartridge("top", Matrix.Translation((0, -3.0, 0)) @ Matrix.Translation((0, 1.55, -1.02)) @ Matrix.Rotation(math.radians(4), 4, "X"))
ROUND = join("Round", follower)       # shown/hidden by game code when empty
mag = join("Magazine", [mag, base])

shell = join("Shell", cartridge("shell", Matrix.Translation((0, -.95, 0)), bullet=False))

# ------------------------------------------------------------------- finish
PARTS = [slide, barrel, frame, trigger, hammer, stop, mag, ROUND, shell]
stats = {}
for ob in PARTS:
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0008, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
    bm.to_mesh(ob.data); bm.free()
    ob.data.shade_smooth()
    ob.data.set_sharp_from_angle(angle=math.radians(38))
    ob.data.calc_loop_triangles()
    stats[ob.name] = len(ob.data.loop_triangles)
shell.location = (0, 0, 0); shell.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pistol_model.blend"))
print("TRIS", sum(stats.values()), stats)
