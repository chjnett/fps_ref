import bpy,sys,math
from mathutils import Vector
o=sys.argv[sys.argv.index("--")+1]; sc=bpy.context.scene
m=bpy.data.materials["light"]; nt=m.node_tree; e=nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value=7.5; nt.links.new(e.outputs[0],next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL").inputs[0])
for n,r,me in (("steel",.28,1),("floor",.35,0),("seat",.5,0),("wall",.35,0),("glass",.05,0)):
    p=next(x for x in bpy.data.materials[n].node_tree.nodes if x.type=="BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value=r; p.inputs["Metallic"].default_value=me
sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.render.threads_mode="FIXED"; sc.render.threads=7; sc.cycles.samples=24; sc.cycles.use_denoising=True
s=bpy.data.objects["Strap"]; s.hide_render=False
for y in range(-30,31):
  for q in(-1,1):
    c=bpy.data.objects.new("s",s.data); c.location=(q*.62,y*.32,1.90); c.rotation_euler.z=math.pi/2; sc.collection.objects.link(c)
sc.render.resolution_x,sc.render.resolution_y=960,540; sc.view_settings.view_transform="AgX"
c=bpy.data.objects.new("C",bpy.data.cameras.new("C")); sc.collection.objects.link(c); sc.camera=c
for i,(a,b,l) in enumerate((((0,-9.2,1.6),(0,0,1.35),20),((-.7,-4.4,1.55),(1.3,-1.2,.9),20))):
    c.location=a; c.rotation_euler=(Vector(b)-Vector(a)).to_track_quat("-Z","Y").to_euler(); c.data.lens=l; sc.render.filepath=f"{o}{i}.png"; bpy.ops.render.render(write_still=True); print("Saved",i)
