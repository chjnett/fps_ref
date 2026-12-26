"""UV-unwrap into one shared atlas and bake the procedural look to game textures.
Blender -b build/pistol_model.blend -P blender/bake.py -- [size]
Out: build/textures_<size>/{basecolor,orm,normal}.png, build/pistol_baked_<size>.blend"""
import bpy, os, sys, time, math
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SIZE = int(args[0]) if args else 4096
TAG = f"_{SIZE}"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "build", "textures" + TAG); os.makedirs(TEX, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
# CPU on purpose: 4K baking next to another GPU render runs out of Metal memory
sc.cycles.device = "CPU"
sc.render.threads_mode = "FIXED"; sc.render.threads = 6
sc.cycles.use_denoising = False
obs = [o for o in sc.objects if o.type == "MESH"]
for o in obs: o.hide_render = False
bpy.ops.object.select_all(action="DESELECT")
for o in obs:
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(45), island_margin=0.0012, area_weight=0.0)
GAP = 8 / 4096                       # island spacing; bake margin must stay below half of it
bpy.ops.uv.select_all(action="SELECT")
_t = time.time()
bpy.ops.uv.pack_islands(rotate=True, shape_method="CONCAVE", margin_method="FRACTION", margin=GAP)
print("DONE pack", round(time.time() - _t, 1), "s", flush=True)
bpy.ops.object.mode_set(mode="OBJECT")

imgs = {k: bpy.data.images.new(k, SIZE, SIZE, float_buffer=False) for k in ("basecolor", "orm", "normal")}
for k in ("orm", "normal"): imgs[k].colorspace_settings.name = "Non-Color"
mats = {s.material for o in obs for s in o.material_slots if s.material}
rig = {}
for m in mats:
    nt = m.node_tree; N, L = nt.nodes, nt.links
    p, out = N["PBR"], N["OUT"]
    em = N.new("ShaderNodeEmission")
    tex = N.new("ShaderNodeTexImage"); N.active = tex
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.samples = 8
    ao.inputs["Distance"].default_value = 1.2
    comb = N.new("ShaderNodeCombineColor")
    L.new(ao.outputs["AO"], comb.inputs[0])
    L.new(p.inputs["Roughness"].links[0].from_socket, comb.inputs[1])
    L.new(p.inputs["Metallic"].links[0].from_socket, comb.inputs[2])
    rig[m] = (nt, em, tex, comb, p, out)

def run(key, kind, samples):
    t = time.time(); sc.cycles.samples = samples
    for m, (nt, em, tex, comb, p, out) in rig.items():
        tex.image = imgs[key]; nt.nodes.active = tex
        if key == "basecolor": nt.links.new(p.inputs["Base Color"].links[0].from_socket, em.inputs[0])
        if key == "orm": nt.links.new(comb.outputs[0], em.inputs[0])
        nt.links.new((p if key == "normal" else em).outputs[0], out.inputs[0])
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True); bpy.context.view_layer.objects.active = o
        for q in obs: q.hide_render = q is not o      # exploded bake: neighbours never occlude
        bpy.ops.object.bake(type=kind, margin=max(1, int(GAP * SIZE / 2) - 1), use_clear=False, target="IMAGE_TEXTURES")
        o.select_set(False)
    im = imgs[key]; im.filepath_raw = os.path.join(TEX, key + ".png"); im.file_format = "PNG"; im.save()
    print("DONE", key, round(time.time() - t, 1), "s", flush=True)

run("basecolor", "EMIT", 12)
run("orm", "EMIT", 16)
run("normal", "NORMAL", 16)

# one shared game material (+ emissive one for the sight dots)
def game_mat(name, emissive=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    p = N.new("ShaderNodeBsdfPrincipled"); o = N.new("ShaderNodeOutputMaterial"); L.new(p.outputs[0], o.inputs[0])
    def t(k):
        n = N.new("ShaderNodeTexImage"); n.image = imgs[k]; return n
    L.new(t("basecolor").outputs[0], p.inputs["Base Color"])
    sp = N.new("ShaderNodeSeparateColor"); L.new(t("orm").outputs[0], sp.inputs[0])
    L.new(sp.outputs[1], p.inputs["Roughness"]); L.new(sp.outputs[2], p.inputs["Metallic"])
    nm = N.new("ShaderNodeNormalMap"); L.new(t("normal").outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], p.inputs["Normal"])
    if emissive:
        p.inputs["Emission Color"].default_value = (.10, .75, .22, 1); p.inputs["Emission Strength"].default_value = 1.0
    return m
G, E = game_mat("Pistol"), game_mat("PistolGlow", True)
for o in obs:
    me = o.data
    glow = [s.material and s.material.name == "M_Glow" for s in o.material_slots]
    idx = [int(glow[p.material_index]) for p in me.polygons]
    me.materials.clear(); me.materials.append(G)
    if any(idx): me.materials.append(E)
    me.polygons.foreach_set("material_index", idx)
    o.hide_render = o.name.startswith("Shell")
for i in imgs.values(): i.pack()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "build", f"pistol_baked{TAG}.blend"))
