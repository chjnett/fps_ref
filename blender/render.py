"""Studio renders.  Blender -b <file.blend> -P blender/render.py -- <out_prefix> <view,view..> [samples] [width]"""
import bpy, sys, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
prefix, views = args[0], args[1].split(",")
samples = int(args[2]) if len(args) > 2 else 48
width = int(args[3]) if len(args) > 3 else 1400

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "METAL"
    sc.cycles.device = "GPU"
except Exception as e:
    print("GPU unavailable:", e)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"

w = bpy.data.worlds.new("W"); sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
bg.inputs[0].default_value = (0.05, 0.055, 0.065, 1)
bg.inputs[1].default_value = 0.5


def area(loc, target, size, power, color=(1, 1, 1), size_y=None):
    li = bpy.data.lights.new("L", "AREA")
    li.energy, li.color, li.size = power, color, size
    if size_y:
        li.shape, li.size_y = "RECTANGLE", size_y
    ob = bpy.data.objects.new("L", li)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ob)


C = (0, 3, -4)
for s in (-1, 1):
    area((s * 28, 2, 26), C, 34, 21000, (1, .97, .93), 8)       # long strip above each side
    area((s * 40, 30, -2), C, 10, 9000, (.72, .84, 1), 40)      # cool front rim
    area((s * 34, -30, 4), C, 24, 7500, (1, .86, .72))          # warm rear fill
area((0, 4, 45), C, 26, 9000)

me = bpy.data.meshes.new("floor")
me.from_pydata([(-300, -300, -13.6), (300, -300, -13.6), (300, 300, -13.6), (-300, 300, -13.6)], [], [(0, 1, 2, 3)])
fl = bpy.data.objects.new("floor", me); sc.collection.objects.link(fl)
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (.045, .047, .052, 1); b.inputs["Roughness"].default_value = .42
me.materials.append(fm)

VIEWS = {
    "left": ((-60, 3.5, -2), (0, 3.6, -5.2), 72),
    "right": ((60, 3.5, 0), (0, 3.6, -5.2), 72),
    "hero": ((-38, 35, 9), (0, 2.6, -4.9), 66),
    "rear": ((-24, -38, 15), (0, 2.0, -4.6), 62),
    "righthero": ((38, 32, 14), (0, 2.6, -4.7), 66),
    "closeup": ((-20, -9, 9), (0, 0.5, -1.6), 70),
    "port": ((17, 14, 13), (0.4, 4.5, 0.1), 70),
    "fps": ((-5.5, -27, 9.5), (-1.5, 14, 0), 35),
}
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = width, int(width * 9 / 16)
for v in views:
    loc, tgt, lens = VIEWS[v]
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 2000
    sc.render.filepath = f"{prefix}_{v}.png"
    bpy.ops.render.render(write_still=True)
