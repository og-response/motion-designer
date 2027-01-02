"""The beast by itself, from a few sides: out/model/*.png. blender -b -P model.py -- frame [side high far name]"""
import bpy, math, os, sys
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import chip, skin, shot
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; chip.setup(S,48); own,P=skin.gather(S); skin.paint(); f=int(a[0]); skin.keys(own,P,[f]); S.frame_set(f)
S.render.resolution_x,S.render.resolution_y=1100,1100; S.view_settings.view_transform="AgX"; w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.35,.5,.8,1); w.node_tree.nodes["Background"].inputs[1].default_value=.7
l=bpy.data.lights.new("s","SUN"); l.energy=4; l.angle=.01; l.color=(1,.9,.76); o=bpy.data.objects.new("s",l); z=math.radians(shot.SUN[0]); e=math.radians(shot.SUN[1]); o.rotation_euler=Vector((-math.sin(z)*math.cos(e),-math.cos(z)*math.cos(e),-math.sin(e))).to_track_quat("-Z","Y").to_euler(); S.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=300); g=bpy.data.materials.new("g"); g.use_nodes=True; g.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(.5,.55,.6,1); bpy.context.object.data.materials.append(g)
c=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",c); S.collection.objects.link(co); S.camera=co; c.lens=55; os.makedirs("out/model",exist_ok=True)
for side,high,far,aim,name in ((float(a[1]),float(a[2]),float(a[3]),a[4],a[5]),) if len(a)>4 else ((0,5,44,"shield","front"),(55,6,44,"shield","side"),(14,3,17,"head","head"),(0,16,44,"shield","above")):
    to=Vector(P[aim][f-1][:3,3]); r=math.radians(side); co.location=to+Vector((math.sin(r)*far,-math.cos(r)*far,high-to.z if aim=="shield" else high-2)); co.rotation_euler=(to+Vector((0,0,.5))-co.location).to_track_quat("-Z","Y").to_euler(); S.render.filepath=os.path.abspath(f"out/model/{name}.png"); bpy.ops.render.render(write_still=True)
print("DONE model")
