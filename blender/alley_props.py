"""Poly Haven props (CC0) -> light versions for the alley: fewer triangles, small textures, metres, origin on the ground or wall.
./run.sh alley_props     Out: build/alley/props.blend (one mesh object per prop), build/alley/props.png (check sheet)"""
import bpy, bmesh, os, math
import numpy as np
from mathutils import Matrix, Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = R + "/assets/polyhaven/"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
#  source object: (new name, share of triangles kept, texture size)
KEEP = {"exterior_aircon_unit": ("ac", .20, 512), "exterior_aircon_unit_rusted": ("acr", .20, 512), "korean_fire_extinguisher_01": ("ext", .28, 512), "korean_public_payphone_01": ("phone", .16, 1024),
        "plastic_monobloc_chair_01": ("chair", .42, 512), "rollershutter_door": ("shut", 1, 512), "rollershutter_door_graffiti": ("shutg", 1, 1024), "trashbag": ("bag", .22, 512), "utility_box_02": ("util", .38, 1024),
        "water_manhole_cover": ("mhc", .22, 512), "water_manhole_cover_frame": ("mhf", 1, 512)}
OUT = {}
for a in sorted(os.listdir(P)):
    f = f"{P}{a}/{a}.gltf"
    if os.path.exists(f): bpy.ops.import_scene.gltf(filepath=f, merge_vertices=True)
for o in list(bpy.data.objects):
    if o.name not in KEEP: bpy.data.objects.remove(o); continue
    n, k, px = KEEP[o.name]; o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o.name = o.data.name = "ph_" + n; OUT[n] = o
    if k < 1:                                              # weld first: the source is split along every UV seam and tears open otherwise
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.to_mesh(o.data); bm.free()
        bpy.context.view_layer.objects.active = o; m = o.modifiers.new("d", "DECIMATE"); m.ratio = k; m.use_collapse_triangulate = True
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.modifier_apply(modifier="d")
    lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]
    back = n.startswith(("ac", "phone"))                                   # origin: middle of the footprint
    o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0 if n[:2] == "mh" else -lo[2])))
    for m in o.data.materials:
        for t in m.node_tree.nodes:
            if t.type == "TEX_IMAGE" and t.image and max(t.image.size) > px: t.image.scale(px, px); t.image.pack()
            if t.type == "TEX_IMAGE" and t.image and "opacity" in t.image.name:                # colour + alpha merged on import: store as a plain RGBA image, the exporter cannot write the merged one
                a = t.image; b = bpy.data.images.get(a.name[:40] + "_rgba")
                if not b: b = bpy.data.images.new(a.name[:40] + "_rgba", a.size[0], a.size[1], alpha=True); buf = np.empty(len(a.pixels), np.float32); a.pixels.foreach_get(buf); b.pixels.foreach_set(buf); b.update(); b.pack()
                t.image = b
    o.data.calc_loop_triangles(); print("DONE", n, "tris", len(o.data.loop_triangles), "size", [round(hi[i] - lo[i], 2) for i in range(3)], [m.name for m in o.data.materials])
for i, (n, o) in enumerate(sorted(OUT.items())): o.location = (i * .95 - 1.6, -(i % 2) * 1.2, 0)
bpy.ops.wm.save_as_mainfile(filepath=R + "/build/alley/props.blend")
sc.render.engine = "BLENDER_EEVEE"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.5, .55, .6, 1); bg.inputs[1].default_value = .7
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3; s.rotation_euler = (.7, .3, .4); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 42; c.location = (3.1, -9.5, 4.6); c.rotation_euler = (Vector((3.1, -.9, .6)) - c.location).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = 1500, 760; sc.render.filepath = R + "/build/alley/props.png"; bpy.ops.render.render(write_still=True)
