"""Rig the baked pistol, author animations, export GLB.
Blender -b build/pistol_baked_<size>.blend -P blender/rig_export.py -- [out.glb]
Clips (60 fps): Idle, Fire, FireLast, ReloadTac, ReloadEmpty. Recoil of the whole gun is NOT here: game code does it."""
import bpy, os, sys, math
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLB = os.path.join(ROOT, args[0] if args else "demo/pistol.glb"); os.makedirs(os.path.dirname(GLB), exist_ok=True)
sc = bpy.context.scene; sc.render.fps = 60
O = {o.name.split(".")[0]: o for o in sc.objects if o.type == "MESH"}
for k, o in O.items(): o.name = k

arm = bpy.data.objects.new("PistolRig", bpy.data.armatures.new("PistolRig")); sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
HEADS = {"root": (0, -2.2, -4.5), "slide": (0, 0, 0.2), "trigger": (0, 2.75, -2.1), "hammer": (0, -4.6, -2.1),
         "slidestop": (0, 2.6, -2.05), "mag": (0, -3.0, -5.0)}
for n, h in HEADS.items():                       # every bone points +Y with roll 0, so pose axes == world axes
    b = arm.data.edit_bones.new(n); b.head = h; b.tail = Vector(h) + Vector((0, 1, 0)); b.roll = 0
    if n != "root": b.parent = arm.data.edit_bones["root"]
bpy.ops.object.mode_set(mode="OBJECT")

def attach(ob, bone):
    mw = ob.matrix_world.copy(); ob.parent, ob.parent_type, ob.parent_bone = arm, "BONE", bone
    bpy.context.view_layer.update(); ob.matrix_world = mw
for ob, b in (("Frame", "root"), ("Barrel", "root"), ("Slide", "slide"), ("Trigger", "trigger"), ("Hammer", "hammer"),
              ("SlideStop", "slidestop"), ("Magazine", "mag"), ("Round", "mag")):
    attach(O[ob], b)
for n, b, p in (("socket_muzzle", "root", (0, 13.7, .2)), ("socket_eject", "root", (1.0, 2.2, .9)), ("socket_sight", "root", (0, -4.2, 1.95))):
    e = bpy.data.objects.new(n, None); e.location = p; sc.collection.objects.link(e); attach(e, b)

# --------------------------------------------------------------- animation
A = math.radians(18)
def magp(d): return (0, -math.sin(A) * d, -math.cos(A) * d)
COCK, PULL, BACK, LOCK, UP = 50, -13, -4.3, -3.9, -7
arm.animation_data_create()
pb = arm.pose.bones
for b in pb: b.rotation_mode = "XYZ"

def clip(name, keys, linear=("slide", "hammer", "trigger")):
    """keys: {bone: [(frame, loc|None, rot_deg|None)]}"""
    act = bpy.data.actions.new(name); arm.animation_data.action = act
    end = max(k[0] for ks in keys.values() for k in ks)
    for b in pb:
        ks = keys.get(b.name) or [(0, None, None)]
        for f, loc, rot in ks:
            b.location = loc or (0, 0, 0)
            b.rotation_euler = [math.radians(v) for v in (rot or (0, 0, 0))]
            b.keyframe_insert("location", frame=f); b.keyframe_insert("rotation_euler", frame=f)
    for fc in act.layers[0].strips[0].channelbags[0].fcurves:
        lin = any(f'"{b}"' in fc.data_path for b in linear)
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR" if lin else "BEZIER"
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    tr = arm.animation_data.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, 0, act); st.name = name
    if act.slots and not st.action_slot: st.action_slot = act.slots[0]
    tr.mute = True
    arm.animation_data.action = None
    print("DONE clip", name, end, "frames")

H = (0, 0, 0)
S = lambda y: (0, y, 0)
R = lambda x: (x, 0, 0)
clip("Idle", {"hammer": [(0, H, R(COCK)), (2, H, R(COCK))]})
clip("Fire", {
    "trigger": [(0, H, R(PULL)), (5, H, R(PULL)), (10, H, H)],
    "hammer": [(0, H, R(COCK)), (1, H, H), (3, H, R(COCK + 12)), (6, H, R(COCK + 12)), (8, H, R(COCK))],
    "slide": [(0, H, None), (1, H, None), (3, S(BACK), None), (4, S(BACK), None), (8, H, None), (12, H, None)]})
clip("FireLast", {
    "trigger": [(0, H, R(PULL)), (5, H, R(PULL)), (10, H, H)],
    "hammer": [(0, H, R(COCK)), (1, H, H), (3, H, R(COCK + 12)), (12, H, R(COCK + 12))],
    "slidestop": [(0, H, H), (3, H, H), (5, H, R(UP)), (12, H, R(UP))],
    "slide": [(0, H, None), (1, H, None), (3, S(BACK), None), (5, S(LOCK), None), (12, S(LOCK), None)]})

# whole-gun pose while the off hand works: lifted, muzzle up, magwell rolled toward the player
P1 = ((-3.4, -2.0, 7.6), (20, 32, 12))
P2 = ((-3.7, -2.3, 7.4), (23, 37, 15))
def reload(empty):
    off = 0
    root = [(0, H, H), (13, *P1), (17, (-3.2, -1.9, 8.4), (17, 29, 11)), (26, *P2), (50, *P2),
            (58, (-3.5, -2.1, 7.0), (24, 36, 14)), (62, (-3.3, -2.4, 9.0), (28, 32, 13)), (70, *P1)]
    mag = [(0, H, None), (14, H, None), (18, magp(4), None), (23, magp(18), None), (27, magp(44), None), (30, magp(44), None),
           (34, (-7, -11, -27), (-16, 0, 14)), (46, (-.9, -4.1, -12.6), (-6, 0, 4)), (52, magp(10.2), H),
           (59, magp(1.6), None), (62, H, None), (70, H, None)]
    k = {"mag": mag, "hammer": [(0, H, R(COCK))]}
    if empty:
        root += [(75, (-2.6, -1.6, 4.6), (13, 21, 9)), (79, (-2.5, -1.5, 4.4), (12, 20, 8)), (82, (-2.3, .1, 3.7), (5, 17, 7)), (88, (-2.1, -1.0, 3.8), (9, 15, 6)), (108, H, H)]
        k["slide"] = [(0, S(LOCK), None), (79, S(LOCK), None), (82, H, None), (108, H, None)]
        k["slidestop"] = [(0, H, R(UP)), (77, H, R(UP)), (79, H, H), (108, H, H)]
        k["hammer"] = [(0, H, R(COCK + 12)), (79, H, R(COCK + 12)), (81, H, R(COCK)), (108, H, R(COCK))]
    else:
        root += [(92, H, H)]
    k["root"] = root
    return k
clip("ReloadTac", reload(False)); clip("ReloadEmpty", reload(True))

for b in pb: b.location = b.rotation_euler = (0, 0, 0)
O["Shell"].hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "build", "pistol_rigged.blend"))
for t in arm.animation_data.nla_tracks: t.mute = False
bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", export_yup=True, export_apply=True, export_tangents=False,
    export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True,
    export_image_format="WEBP", export_image_quality=88, export_cameras=False, export_lights=False)
print("DONE", GLB, round(os.path.getsize(GLB) / 1e6, 2), "MB")
