"""Clean build/<name>.npy (default name: lightmap) with Intel OIDN (through a tiny Cycles-free compositor job) and write demo/lightmap.webp."""
import bpy, numpy as np, os, sys
NAME = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else "lightmap"
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = np.load(R + f"/build/{NAME}.npy").astype(np.float32); h, w, _ = a.shape
m = a.sum(2) > 0
for _ in range(10):                                         # grow islands into the gaps so the filter never mixes in black
    s = np.zeros_like(a); c = np.zeros((h, w), np.float32)
    for d in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): q = np.roll(m, d, (0, 1)); s += np.roll(a, d, (0, 1)) * q[..., None]; c += q
    n = ~m & (c > 0); a[n] = s[n] / c[n][:, None]; m |= n
im = bpy.data.images.new("lm", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"
px = np.ones((h, w, 4), np.float32); px[..., :3] = a[::-1]; im.pixels.foreach_set(px.ravel()); im.update()
S = bpy.context.scene; t = bpy.data.node_groups.new("dn", "CompositorNodeTree"); S.compositing_node_group = t; t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
i, d, o = t.nodes.new("CompositorNodeImage"), t.nodes.new("CompositorNodeDenoise"), t.nodes.new("NodeGroupOutput"); i.image = im; t.links.new(i.outputs[0], d.inputs["Image"]); t.links.new(d.outputs[0], o.inputs[0])
for ob in list(bpy.data.objects):
    if ob.type != "CAMERA": bpy.data.objects.remove(ob)
S.render.engine = "BLENDER_WORKBENCH"; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, 100; S.view_settings.view_transform = "Raw"; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_depth = "32"; S.render.filepath = R + "/build/lm_dn.exr"; bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(R + "/build/lm_dn.exr"); r.colorspace_settings.name = "Non-Color"; q = np.empty(w * h * 4, np.float32); r.pixels.foreach_get(q); b = q.reshape(h, w, 4)[::-1, :, :3]
np.save(R + f"/build/{NAME}_dn.npy", b); print("DONE denoise", b.shape, float(a.mean()), float(b.mean()))
