"""Parks the supercar at the kerb in front of the alley, lights it with the street's own lamps and exports it in world position.
Blender -b --factory-startup -P blender/light_supercar.py -- [samples]      (after build_supercar.py and build_alley.py)
Out: demo/supercar.glb (light per vertex in _LM, like the alley's props), demo/supercar_shadow.webp (how much of the light the car keeps off the road)"""
import bpy, os, sys, numpy as np
from mathutils import Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; SPP = int(A[0]) if A else 128
AT = (5.78, 15.2, -.15); SX, SY, PX = 4.2, 7.0, 192                       # where it stands (kerb at x = 4.6, road at -0.15); size of the shadow patch and its pixels per 4.2 m
bpy.ops.wm.open_mainfile(filepath=ROOT + "/build/alley/alley.blend"); sc = bpy.context.scene
with bpy.data.libraries.load(ROOT + "/build/supercar.blend") as (a, b): b.objects = ["Supercar"]
car = b.objects[0]; sc.collection.objects.link(car); car.data.transform(Matrix.Translation(AT)); mats = [s.material for s in car.material_slots]
sc.render.engine = "CYCLES"; P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "METAL"; P.get_devices()
for d in P.devices: d.use = d.type == "METAL"
sc.cycles.device = "GPU"; sc.cycles.samples = SPP; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False
def only(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
def flat(name, v): m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); d = n.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (v, v, v, 1); o = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(d.outputs[0], o.inputs[0]); return m
grey, clear = flat("grey", .35), bpy.data.materials.new("clear"); clear.use_nodes = True; n = clear.node_tree; n.nodes.clear(); t = n.nodes.new("ShaderNodeBsdfDiffuse"); o = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(t.outputs[0], o.inputs[0])
for s in car.material_slots: s.material = grey
only(car); c = car.data.color_attributes.new("bk", "FLOAT_COLOR", "POINT"); car.data.color_attributes.active_color = c; bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
nv = len(car.data.vertices); a = np.empty(nv * 4, np.float32); car.data.color_attributes["bk"].data.foreach_get("color", a); a = a.reshape(nv, 4)[:, :3]
# one round of smoothing over the edges takes the grain out without washing the creases
e = np.empty(len(car.data.edges) * 2, np.int64); car.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); acc, cnt = a.copy(), np.ones(nv)
for i, j in ((0, 1), (1, 0)): np.add.at(acc, e[:, i], a[e[:, j]]); np.add.at(cnt, e[:, i], 1)
a = (acc / cnt[:, None]).astype(np.float32); print("DONE car light", a.mean(0).round(3), "max", a.max().round(2)); v = car.data.attributes.new("_LM", "FLOAT_VECTOR", "POINT"); v.data.foreach_set("vector", a.ravel()); car.data.color_attributes.remove(car.data.color_attributes["bk"])
# shadow = road light with the car / without it
bpy.ops.mesh.primitive_plane_add(size=1, location=(AT[0], AT[1], AT[2] + .004)); pl = bpy.context.object; pl.scale = (SX, SY, 1); w, h = PX, round(PX * SY / SX); img = bpy.data.images.new("sh", w, h, float_buffer=True); img.colorspace_settings.name = "Non-Color"
m = flat("road", .1); pl.data.materials.append(m); t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t; R = []
for hide in (False, True): car.hide_render = hide; only(pl); bpy.ops.object.bake(type="DIFFUSE", margin=0); p = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(p); R.append(p.reshape(h, w, 4)[:, :, :3].sum(2))
car.hide_render = False; k = np.clip(1 - R[0] / np.maximum(R[1], 1e-5), 0, 1)
for _ in range(2): q = np.pad(k, 1, mode="edge"); k = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + 2 * q[1:-1, 1:-1]) / 6
f = np.minimum(np.minimum(np.arange(w), np.arange(w)[::-1])[None, :], np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]) / 14.; k *= np.clip(f, 0, 1)
out = bpy.data.images.new("out", w, h, alpha=False); px = np.ones((h, w, 4), np.float32); px[:, :, :3] = k[:, :, None]; out.colorspace_settings.name = "Non-Color"; out.pixels.foreach_set(px.ravel()); out.filepath_raw = ROOT + "/demo/supercar_shadow.webp"; out.file_format = "WEBP"; out.save(); print("DONE shadow mean", k.mean().round(3), "max", k.max().round(2))
for s, m in zip(car.material_slots, mats): s.material = m
only(car); bpy.ops.export_scene.gltf(filepath=ROOT + "/demo/supercar.glb", export_format="GLB", export_yup=True, export_animations=False, export_cameras=False, export_lights=False, export_attributes=True, export_vertex_color="NONE", use_selection=True); print("DONE", os.path.getsize(ROOT + "/demo/supercar.glb") // 1000, "KB")
