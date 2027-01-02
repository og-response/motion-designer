"""The picture's water comes over its lower side: solved, one file a frame, into cache/water. blender -b -P water.py
   Metres; the camera is the origin, looks along -Z, Y is up."""
import bpy, json, math, os, shutil, sys
from mathutils import noise
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import shot, chip, numpy as np
E=json.load(open("cache/sill.json")); G=shot.WATER; F,W,H,FPS=shot.LENS,shot.W,shot.H,shot.FPS; D=G["distance"]; W0=G["start"]; LAST=shot.END-W0+1
px=lambda u,v,d=D:((u-W/2)/F*d,-(v-H/2)/F*d,-d); SILL=px(0,E["sill"])[1]; FLOOR=px(0,G["floor"])[1]; LEFT,RIGHT=px(E["left"],0)[0],px(E["right"],0)[0]; EDGE=px(W,0)[0]
LO,HI=(LEFT-.42,FLOOR-.04,-D-.04),(RIGHT+.06,SILL+.14,-D+.52)            # the box the water is solved in
C=os.path.abspath("cache/water"); shutil.rmtree(C,ignore_errors=True); A,B=1,LAST; Z=-D          # frame 1 is the first drop
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.fps=FPS; S.frame_start,S.frame_end=A,B; S.gravity=(0,-9.81,0)
def box(n,a,b):
    bpy.ops.mesh.primitive_cube_add(size=1,location=[(p+q)/2 for p,q in zip(a,b)]); o=bpy.context.object; o.name=n; o.scale=[q-p for p,q in zip(a,b)]; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return o
dom=box("domain",LO,HI); m=dom.modifiers.new("f","FLUID"); m.fluid_type="DOMAIN"; d=m.domain_settings
d.domain_type="LIQUID"; d.resolution_max=G['detail']; d.use_adaptive_timesteps=True; d.cfl_condition=3; d.timesteps_max=6; d.flip_ratio=.96; d.cache_directory=C; d.cache_type="ALL"; d.cache_frame_start,d.cache_frame_end=A,B
d.use_mesh=True; d.mesh_scale=2; d.mesh_particle_radius=1.6; d.mesh_smoothen_pos=1; d.mesh_smoothen_neg=1; d.use_collision_border_top=False          # the room holds what falls into it
d.surface_tension=.0
def solid(o): q=o.modifiers.new("f","FLUID"); q.fluid_type="EFFECTOR"; q.effector_settings.effector_type="COLLISION"; q.effector_settings.surface_distance=.3
solid(box("wall",(LEFT-.9,FLOOR-.3,Z-.25),(RIGHT+.7,SILL-.012,Z))); solid(box("back",(LEFT-.9,SILL-.012,Z-.25),(RIGHT+.7,SILL+.4,Z-.02))); solid(box("ground",(LEFT-.9,FLOOR-.3,Z-.25),(RIGHT+.7,FLOOR,Z+2)))
# mouths along the sill, each opening in its own time: three threads first, then one sheet
SEEN=min(RIGHT,EDGE)-LEFT; MANY=int((RIGHT-LEFT-.04)/.085); MOUTHS=[(.20*SEEN,.20*SEEN+.04,1,1.0),(.55*SEEN,.55*SEEN+.05,11,.9),(.84*SEEN,.84*SEEN+.05,6,1.1)]+[(.04+.085*k,.04+.085*(k+.96),int(28+10*noise.noise((k*.7,0,0))+6*noise.noise((k*2.9,5,0))+min(abs(k-6),15)),1+.35*noise.noise((k*1.9,9,0))) for k in range(MANY)]
for i,(a,b,t,v) in enumerate(MOUTHS):
    o=box("in%d"%i,(LEFT+a,SILL+.004,Z-.015),(LEFT+b,SILL+.022+(.030+.012*noise.noise((i*1.7,2,0)))*(i>2),Z+.035)); q=o.modifiers.new("f","FLUID"); q.fluid_type="FLOW"; s=q.flow_settings; s.flow_type="LIQUID"; s.flow_behavior="INFLOW"; s.use_initial_velocity=True
    for f in range(t,B+1,2):
        k=min((f-t)/40,1); s.velocity_coord=(0,0,(.12+.75*k)*v*(1+.7*noise.noise((i*3.1,f*.13,0)))); s.keyframe_insert("velocity_coord",frame=f)
    s.use_inflow=False; s.keyframe_insert("use_inflow",frame=0); s.keyframe_insert("use_inflow",frame=max(t-1,0)); s.use_inflow=True; s.keyframe_insert("use_inflow",frame=t)
os.makedirs(C,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("cache/water.blend")); bpy.context.view_layer.objects.active=dom; dom.select_set(True)
bpy.ops.fluid.bake_all(); print("DONE",len(os.listdir(os.path.join(C,"mesh"))),"frames of water")     # opening water.blend again would throw the meshes away: wet.py reads the files
