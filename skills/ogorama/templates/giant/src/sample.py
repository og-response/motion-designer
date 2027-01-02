"""Footage to try the kit on: a frozen lake under mountains, a camera carried along the bank. blender -b -P sample.py
   Writes cache/sample/0001.png and the camera as it really was, cache/truth.json."""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector, noise
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import shot, chip, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; chip.setup(S,64); W,H,F=shot.W,shot.H,shot.LENS*1.035          # the phone's lens is never quite what its maker says
S.render.resolution_x,S.render.resolution_y=W,H; S.render.fps=shot.FPS; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.35; S.view_settings.view_transform="Standard"; S.render.use_persistent_data=True
R=np.random.default_rng(4)
def nodes(name):
    M=bpy.data.materials.new(name); M.use_nodes=True; t=M.node_tree; return M,t,t.nodes["Principled BSDF"],t.nodes.new,t.links.new
def ramp(new,a,b,c0=(0,0,0),c1=(1,1,1)): r=new("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].position,e[1].position=a,b; e[0].color=(*c0,1); e[1].color=(*c1,1); return r
def noisy(new,link,scale,detail=8,rough=.6,kind="FBM",src=None):
    n=new("ShaderNodeTexNoise"); n.noise_type=kind; n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=detail; n.inputs["Roughness"].default_value=rough; g=new("ShaderNodeNewGeometry"); link(g.outputs["Position"],n.inputs["Vector"]); return n
# ice: dark and glossy where the wind has swept it, snow over the rest, white cracks
M,t,B,new,link=nodes("ice"); n=noisy(new,link,.16,10,.62); r=ramp(new,.47,.56); link(n.outputs[0],r.inputs[0]); fine=noisy(new,link,2.2,8,.7); col=ramp(new,.3,.75,(.60,.67,.76),(.80,.84,.90)); link(fine.outputs[0],col.inputs[0])
dark=noisy(new,link,.7,9,.7); dc=ramp(new,.3,.7,(.018,.055,.075),(.10,.20,.25)); link(dark.outputs[0],dc.inputs[0])
v=new("ShaderNodeTexVoronoi"); v.feature="DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value=.33; wob=noisy(new,link,.8,5); ad=new("ShaderNodeVectorMath"); ad.operation="MULTIPLY_ADD"; g=new("ShaderNodeNewGeometry"); link(wob.outputs["Color"],ad.inputs[0]); ad.inputs[1].default_value=(1.6,1.6,0); link(g.outputs["Position"],ad.inputs[2]); link(ad.outputs[0],v.inputs["Vector"])
cr=ramp(new,.0,.016,(1,1,1),(0,0,0)); link(v.outputs["Distance"],cr.inputs[0]); m1=new("ShaderNodeMix"); m1.data_type="RGBA"; link(cr.outputs[0],m1.inputs["Factor"]); link(dc.outputs[0],m1.inputs[6]); m1.inputs[7].default_value=(.55,.68,.74,1)
m2=new("ShaderNodeMix"); m2.data_type="RGBA"; link(r.outputs[0],m2.inputs["Factor"]); link(m1.outputs[2],m2.inputs[6]); link(col.outputs[0],m2.inputs[7]); link(m2.outputs[2],B.inputs["Base Color"])
ro=new("ShaderNodeMapRange"); link(r.outputs[0],ro.inputs[0]); ro.inputs[3].default_value=.16; ro.inputs[4].default_value=.85; link(ro.outputs[0],B.inputs["Roughness"])
b=new("ShaderNodeBump"); b.inputs["Distance"].default_value=.10; mu=new("ShaderNodeMath"); mu.operation="MULTIPLY"; link(r.outputs[0],mu.inputs[0]); link(fine.outputs[0],mu.inputs[1]); link(mu.outputs[0],b.inputs["Height"]); link(b.outputs[0],B.inputs["Normal"]); ICE=M
# rock with snow where it is flat enough to lie
M,t,B,new,link=nodes("rock"); n=noisy(new,link,1.3,10,.65); c=ramp(new,.3,.7,(.025,.024,.025),(.13,.12,.115)); link(n.outputs[0],c.inputs[0]); g=new("ShaderNodeNewGeometry"); z=new("ShaderNodeSeparateXYZ"); link(g.outputs["Normal"],z.inputs[0]); ad=new("ShaderNodeMath"); ad.operation="MULTIPLY_ADD"; link(n.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=.7; link(z.outputs[2],ad.inputs[2]); sn=ramp(new,.93,1.06); link(ad.outputs[0],sn.inputs[0]); mx=new("ShaderNodeMix"); mx.data_type="RGBA"; link(sn.outputs[0],mx.inputs["Factor"]); link(c.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.78,.82,.88,1); link(mx.outputs[2],B.inputs["Base Color"]); B.inputs["Roughness"].default_value=.9; ROCK=M
def mesh(name,v,f,mat): me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.materials.append(mat); me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); return o
def sheet(x,y,z): a,b=x.shape; i=(np.arange(a-1)[:,None]*b+np.arange(b-1)).ravel(); return np.stack([x,y,z],-1).reshape(-1,3).tolist(),np.stack([i,i+1,i+b+1,i+b],1).tolist()
mesh("lake",[(-300,-60,0),(300,-60,0),(300,300,0),(-300,300,0)],[(0,1,2,3)],ICE)
def rid(x,y,k): return noise.ridged_multi_fractal((x*k,y*k,3.1),.95,2.1,9,1.,2.)
x,y=np.meshgrid(np.linspace(-420,420,560),np.linspace(95,760,440)); up=np.clip((y-150-18*np.sin(x*.021)-9*np.sin(x*.06))/360,0,1)**.85
z=np.array([[rid(a,b,.0052) for a,b in zip(p,q)] for p,q in zip(x,y)]); z=up**1.25*(70+95*z)-1.5; mesh("hills",*sheet(x,y,z),ROCK)
for i in range(46):                                                     # boulders frozen in, near and far
    far=R.uniform(0,1)**1.3; p=(R.uniform(-1,1)*(9+62*far),4+120*far) if i>5 else [(-7.5,9),(8.5,13),(-11,24),(13,31),(-15,40),(7,-1)][i]; s=R.uniform(.35,1.5)*(1+1.3*far) if i>5 else (.9,1.3,1.6,1.9,2.3,.8)[i]
    if math.hypot(p[0],p[1]-27)<12: continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1); o=bpy.context.object; k=R.uniform(0,99); sh=R.uniform(.6,1.2,3)
    for w in o.data.vertices: q=w.co.copy(); d=1+.55*noise.noise(q*.9+Vector((k,0,0)))+.25*noise.noise(q*2.3+Vector((0,k,0)))-.28*abs(noise.noise(q*4.7+Vector((0,0,k)))); w.co=Vector(q[i]*d*sh[i]*s for i in range(3))
    o.location=(*p,s*.12); o.data.materials.append(ROCK); o.data.polygons.foreach_set("use_smooth",[True]*len(o.data.polygons))
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; t=w.node_tree; s=t.nodes.new("ShaderNodeTexSky"); s.sky_type="MULTIPLE_SCATTERING"; s.sun_elevation=math.radians(27); s.sun_rotation=math.radians(-96); s.sun_intensity=.55; s.aerosol_density=1.6; bg=t.nodes["Background"]; bg.inputs[1].default_value=.085
# thin cloud over the sky
tc=t.nodes.new("ShaderNodeTexCoord"); n=t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=2.4; n.inputs["Detail"].default_value=9; mp=t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(1,1,4.5); t.links.new(tc.outputs["Generated"],mp.inputs[0]); t.links.new(mp.outputs[0],n.inputs["Vector"]); r=t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position=.46; r.color_ramp.elements[1].position=.74; t.links.new(n.outputs[0],r.inputs[0]); mx=t.nodes.new("ShaderNodeMix"); mx.data_type="RGBA"; mx.inputs[7].default_value=(7.5,7.8,8.4,1); ml=t.nodes.new("ShaderNodeMath"); ml.operation="MULTIPLY"; ml.inputs[1].default_value=.75; t.links.new(r.outputs[0],ml.inputs[0]); t.links.new(ml.outputs[0],mx.inputs["Factor"]); t.links.new(s.outputs[0],mx.inputs[6]); t.links.new(mx.outputs[2],bg.inputs[0])
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); S.collection.objects.link(co); S.camera=co; cam.sensor_fit="VERTICAL"; cam.sensor_height=24; cam.lens=F/H*24; cam.clip_end=2000; co.rotation_mode="QUATERNION"
truth=dict(lens=F,view=[]); hand=lambda f,k,a:a*(noise.noise((f*.045,k*7.3,0))+.45*noise.noise((f*.17,k*3.1,5))+.12*noise.noise((f*.5,k*1.7,9)))
for f in range(0,shot.LAST+2):
    e=(f-1)/(shot.LAST-1); at=Vector((-3.2+6.4*(e-.35*math.sin(2*math.pi*e)/(2*math.pi)),hand(f,1,.5)+.9*e,5+hand(f,2,.35))); to=Vector((.6*(e-.5)+hand(f,3,1.1),27,5.2+hand(f,4,1.1))); q=(to-at).to_track_quat("-Z","Y"); q=q@Matrix.Rotation(hand(f,5,.03),4,"Z").to_quaternion()
    co.location=at; co.rotation_quaternion=q; co.keyframe_insert("location",frame=f); co.keyframe_insert("rotation_quaternion",frame=f)
for f in range(1,shot.LAST+1): S.frame_set(f); truth["view"].append([list(r) for r in co.matrix_world.inverted()])
json.dump(truth,open("cache/truth.json","w")); os.makedirs("cache/sample",exist_ok=True); arg=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
for f in [int(a) for a in arg] or range(1,shot.LAST+1): S.frame_set(f); S.render.filepath=os.path.abspath("cache/sample/%04d.png"%f); bpy.ops.render.render(write_still=True)
print("DONE sample")
