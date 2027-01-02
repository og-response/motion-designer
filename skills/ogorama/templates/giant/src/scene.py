"""The beast, the ice and the water in the camera of the footage: cg/0001.exr and on. blender -b -P scene.py -- first last [step] [samples]
   With LAYER=ice, clay or powder only that, in plain matter, for the breakdown: layers/ice/0001.exr and on."""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import chip, rig, shot, skin, numpy as np
from noise3 import fbm
arg=[int(v) for v in sys.argv[sys.argv.index("--")+1:]]; A,B=arg[:2]; STEP=arg[2] if len(arg)>2 else 1; FR=list(range(A,B+1,STEP)); W,H=shot.W,shot.H; J=json.load(open("cache/camera.json")); I=json.load(open("cache/light.json")); T=shot.ICE["thick"]; LEVEL=-shot.ICE["water"]; FIRST=shot.BLOWS[0][0]
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; chip.setup(S,arg[3] if len(arg)>3 else 96); c=S.cycles; c.max_bounces=8; c.transmission_bounces=6; c.volume_bounces=7; c.sample_clamp_indirect=4; c.use_adaptive_sampling=True; c.adaptive_threshold=.015; S.render.film_transparent=True; S.render.fps=shot.FPS
S.render.resolution_x,S.render.resolution_y=W,H; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.4; S.view_settings.view_transform="Standard"; im=S.render.image_settings; im.media_type="MULTI_LAYER_IMAGE"; im.file_format="OPEN_EXR_MULTILAYER"; im.color_mode="RGBA"; im.color_depth="16"; im.exr_codec="DWAA"; S.view_layers[0].cycles.use_pass_shadow_catcher=True
near=sorted({g for f in FR for g in(f-1,f,f+1)})
def link(n,me): o=bpy.data.objects.new(n,me); S.collection.objects.link(o); return o
def straight(o):
    for l in o.animation_data.action.layers:
        for st in l.strips:
            for b in st.channelbags:
                for fc in b.fcurves:
                    for k in fc.keyframe_points: k.interpolation="LINEAR"
# camera
cam=bpy.data.cameras.new("c"); co=link("c",cam); S.camera=co; cam.sensor_fit="VERTICAL"; cam.sensor_height=24; cam.lens=J["lens"]/H*24; cam.clip_end=3000; co.rotation_mode="QUATERNION"; q0=None
for f in near:
    i=min(max(f,1),len(J["C"]))-1; R=np.array(J["R"][i]); q=Matrix((np.diag([1,-1,-1])@R).T.tolist()).to_quaternion()
    if q0 and q0.dot(q)<0: q.negate()
    q0=q.copy(); co.location=J["C"][i]; co.rotation_quaternion=q; co.keyframe_insert("location",frame=f); co.keyframe_insert("rotation_quaternion",frame=f)
straight(co)
# light: the sun and what the frame itself shows, turned all the way round
yaw=math.atan2(-(np.array(J["R"][shot.GROUND["at"]-1])[2][0]),np.array(J["R"][shot.GROUND["at"]-1])[2][1]); z=math.radians(shot.SUN[0])-yaw; e=math.radians(shot.SUN[1]); l=bpy.data.lights.new("s","SUN"); o=link("s",l); col=np.array(I["sun"]); l.energy=float(col.max()); l.color=(col/col.max()).tolist(); l.angle=math.radians(.6); o.rotation_euler=Vector((-math.sin(z)*math.cos(e),-math.cos(z)*math.cos(e),-math.sin(e))).to_track_quat("-Z","Y").to_euler()
rows=np.array(I["rows"],np.float32); pic=bpy.data.images.new("env",8,len(rows),float_buffer=True,is_data=True); px=np.ones((len(rows),8,4),np.float32); px[...,:3]=rows[:,None]; pic.pixels.foreach_set(px.ravel()); w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; n=w.node_tree.nodes.new("ShaderNodeTexEnvironment"); n.image=pic; w.node_tree.links.new(n.outputs[0],w.node_tree.nodes["Background"].inputs[0])
# materials
def new(name): M=bpy.data.materials.new(name); M.use_nodes=True; t=M.node_tree; return M,t,t.nodes["Principled BSDF"],t.nodes.new,t.links.new
def noise(N,L,scale,detail=7,rough=.62,src="Object"): a=N("ShaderNodeTexNoise"); a.inputs["Scale"].default_value=scale; a.inputs["Detail"].default_value=detail; a.inputs["Roughness"].default_value=rough; g=N("ShaderNodeTexCoord"); L(g.outputs[src],a.inputs["Vector"]); return a.outputs[0]
def ramp(N,L,v,*stops):
    r=N("ShaderNodeValToRGB"); L(v,r.inputs[0]); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for k,(p,c_) in zip(e,stops): k.position=p; k.color=(*c_,1)
    return r.outputs[0]
def mix(N,L,f,a,b): m=N("ShaderNodeMix"); m.data_type="RGBA"; L(f,m.inputs["Factor"]) if hasattr(f,"links") else setattr(m.inputs["Factor"],"default_value",f); [L(v,m.inputs[6+i]) if hasattr(v,"links") else setattr(m.inputs[6+i],"default_value",(*v,1)) for i,v in enumerate((a,b))]; return m.outputs[2]
# the top of a piece is the ice that was filmed: its picture, with the light it was filmed in taken out
TOP,t,P,N,L=new("top"); tx=N("ShaderNodeTexImage"); ref=bpy.data.images.load(os.path.abspath("plate/%04d.png"%(FIRST-1))); ref.colorspace_settings.name="Non-Color"; tx.image=ref; tx.extension="EXTEND"; uv=N("ShaderNodeUVMap"); uv.uv_map="film"; L(uv.outputs[0],tx.inputs[0]); g=N("ShaderNodeGamma"); g.inputs[1].default_value=2.2; L(tx.outputs[0],g.inputs[0]); d=N("ShaderNodeVectorMath"); d.operation="DIVIDE"; L(g.outputs[0],d.inputs[0]); d.inputs[1].default_value=[v/math.pi for v in I["flat"]]; fine=noise(N,L,7,9,.7); m=N("ShaderNodeVectorMath"); m.operation="MULTIPLY"; L(d.outputs[0],m.inputs[0]); L(ramp(N,L,fine,(.3,(.8,.8,.8)),(.7,(1.2,1.2,1.2))),m.inputs[1]); L(m.outputs[0],P.inputs["Base Color"]); P.inputs["Roughness"].default_value=.6; P.inputs["Specular IOR Level"].default_value=.15; b=N("ShaderNodeBump"); b.inputs["Distance"].default_value=.03; L(fine,b.inputs["Height"]); L(b.outputs[0],P.inputs["Normal"])
# a fresh break: white where it is crushed, blue and deep where it is clean
RAW,t,P,N,L=new("raw"); a=noise(N,L,1.7,9,.66); f_=noise(N,L,9,8,.7); cl=mix(N,L,ramp(N,L,a,(.36,(0,0,0)),(.56,(1,1,1))),(.34,.50,.56),(.66,.74,.79)); cl=mix(N,L,ramp(N,L,f_,(.55,(0,0,0)),(.72,(.8,.8,.8))),cl,(.80,.86,.90)); L(cl,P.inputs["Base Color"]); P.inputs["Subsurface Weight"].default_value=.55; P.inputs["Subsurface Radius"].default_value=(.16,.26,.30); P.inputs["Subsurface Scale"].default_value=.8; P.inputs["IOR"].default_value=1.31; L(ramp(N,L,f_,(.35,(.10,)*3),(.65,(.55,)*3)),P.inputs["Roughness"]); b=N("ShaderNodeBump"); b.inputs["Distance"].default_value=.06; L(f_,b.inputs["Height"]); L(b.outputs[0],P.inputs["Normal"])
SEA,t,P,N,L=new("sea"); a=noise(N,L,.9,9,.68); f_=noise(N,L,6,8,.7); k=N("ShaderNodeMath"); k.operation="MULTIPLY_ADD"; L(f_,k.inputs[0]); k.inputs[1].default_value=.5; L(a,k.inputs[2]); slush=ramp(N,L,k.outputs[0],(.74,(0,0,0)),(.84,(1,1,1))); L(mix(N,L,slush,(.006,.022,.028),(.58,.68,.74)),P.inputs["Base Color"]); L(ramp(N,L,k.outputs[0],(.72,(.04,)*3),(.84,(.7,)*3)),P.inputs["Roughness"]); P.inputs["IOR"].default_value=1.33; b=N("ShaderNodeBump"); b.inputs["Distance"].default_value=.04; L(k.outputs[0],b.inputs["Height"]); L(b.outputs[0],P.inputs["Normal"])
def grain(p,amount=.11): return np.stack([fbm(np.float32(p*(1.9,1.9,2.6)+o),4,.62) for o in(0,31.7,77.1)],1)*(amount*2.2,amount*2.2,amount*.5)
def mesh(name,v,f,mats,which=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata(v.tolist(),[],f)
    for q in mats: me.materials.append(q)
    if which is not None: me.polygons.foreach_set("material_index",which)
    if smooth: me.polygons.foreach_set("use_smooth",[True]*len(f))
    return me
def film(p):
    """Where a point of the ice was in the frame before the first blow, as a place in the picture."""
    i=FIRST-2; Y=(p-np.array(J["C"][i]))@np.array(J["R"][i]).T; u=Y[:,:2]/Y[:,2:]; r=(u**2).sum(1,keepdims=True); q=J["lens"]*u*(1+J["bend"]*r)+(W/2,H/2); return np.c_[q[:,0]/W,1-q[:,1]/H]
Z=np.load("cache/ice.npz"); F=np.load("cache/fall.npz"); rings,start=Z["ring"],Z["start"]; X,Q,com=F["x"],F["q"],F["com"]; K=7; part=np.array([0,.03,.16,.38,.62,.84,1.]); depth=part*-T; span=Z["deep"]
for i in range(len(com)):
    r=rings[start[i]:start[i+1]]; n=len(r); a_,b_=span[i]; v=np.concatenate([np.c_[r,np.full(n,a_+(b_-a_)*z_)] for z_ in part]); mid=v[:,:2]-com[i,:2]; v=v+grain(v)*np.where(np.abs(v[:,2:])>.01,1,(1,1,0)); chip_=np.tile([.035,0,0,0,0,0,.05],(n,1)).T.ravel(); v[:,:2]-=mid/np.maximum(np.linalg.norm(mid,axis=1,keepdims=True),.1)*chip_[:,None]
    f=[list(range(n))]+[[a*n+j,(a+1)*n+j,(a+1)*n+(j+1)%n,a*n+(j+1)%n] for a in range(K-1) for j in range(n)]+[list(range(K*n-1,(K-1)*n-1,-1))]
    if (np.roll(r[:,0],-1)*r[:,1]-np.roll(r[:,1],-1)*r[:,0]).sum()>0: f=[a[::-1] for a in f]
    me=mesh("p%d"%i,v-com[i],f,(TOP,RAW),[0 if a_==0 else 1]+[1]*(len(f)-1)); u=me.uv_layers.new(name="film"); uv_=film(v); ix=np.zeros(len(me.loops),np.int32); me.loops.foreach_get("vertex_index",ix); u.data.foreach_set("uv",np.float32(uv_[ix]).ravel()); o=link("p%d"%i,me); o.rotation_mode="QUATERNION"; last=None
    for g_ in near:
        k=min(max(g_,1),len(X))-1; q=Q[k,i]; q=-q if last is not None and q@last<0 else q; last=q; o.location=X[k,i]; o.rotation_quaternion=q; o.keyframe_insert("location",frame=g_); o.keyframe_insert("rotation_quaternion",frame=g_)
    straight(o); o.hide_render=True; o["ice"]=1
# the outline of the hole: every side that only one cell has
away=Z["away"]; k=len(away); CELL=.06; HALF=k*CELL/2; ang=np.linspace(0,2*np.pi,720,endpoint=False); rad=[]
for a in ang:
    s=np.arange(2,HALF-1,.02); p=np.stack([np.cos(a)*s,np.sin(a)*s],1); v=away[tuple(np.int32((p+HALF)/CELL).T)]; rad.append(s[np.where(v<0)[0][-1]]+.03)
out_=np.c_[np.cos(ang),np.sin(ang)]; loop=out_*np.array(rad)[:,None]; n=len(loop); loop=loop+out_*(grain(np.c_[loop,loop[:,:1]*0])[:,:2]*out_).sum(1,keepdims=True)          # moved in and out only: an edge that crosses itself throws wedges across the whole ground
far=np.c_[np.cos(ang),np.sin(ang)]*400; v=np.concatenate([np.c_[loop,loop[:,:1]*0],np.c_[far,far[:,:1]*0]]); GM,t,P,N,L=new("ground"); P.inputs["Base Color"].default_value=(.6,.65,.7,1); P.inputs["Roughness"].default_value=.28; P.inputs["IOR"].default_value=1.31
hole=link("ground",mesh("ground",v,[[j,(j+1)%n,n+(j+1)%n,n+j] for j in range(n)][::-1],(GM,))); hole.is_shadow_catcher=True; whole=link("whole",mesh("whole",np.float64([[-400,-400,0],[400,-400,0],[400,400,0],[-400,400,0]]),[[0,1,2,3]],(GM,))); whole.is_shadow_catcher=True
v=np.concatenate([np.c_[loop,np.full(n,z_)] for z_ in depth]); v[n:]+=grain(v[n:])*(np.abs(v[n:,2:])/T); rim=link("rim",mesh("rim",v,[[a*n+j,a*n+(j+1)%n,(a+1)*n+(j+1)%n,(a+1)*n+j] for a in range(K-1) for j in range(n)],(RAW,)))
sea=link("sea",bpy.data.meshes.new("none")); gs=np.linspace(-HALF+2,HALF-2,260); GX,GY=np.meshgrid(gs,gs,indexing="ij"); idx=(np.arange(259)[:,None]*260+np.arange(259)).ravel(); quads=np.stack([idx,idx+260,idx+261,idx+1],1).tolist(); SW=np.load("cache/sea.npy",mmap_mode="r") if os.path.exists("cache/sea.npy") else None
def water(f): z_=np.full(GX.shape,LEVEL) if SW is None else LEVEL+SW[min(f,len(SW))-1]; return mesh("sea",np.stack([GX,GY,z_],-1).reshape(-1,3),quads,(SEA,),smooth=True)
own,PO=skin.gather(S); skin.paint(); skin.keys(own,PO,near)
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),"spray.py")) and os.path.isdir("cache/spray"): import shower; rain=shower.load(S,I)
else: rain=lambda f:None
LAYER=os.environ.get("LAYER",""); DEST=f"layers/{LAYER}" if LAYER else "cg"; os.makedirs(DEST,exist_ok=True); beast=[o for obs in own.values() for o,_ in obs]; gone=set()
if LAYER:
    S.render.resolution_percentage=75; hole.is_shadow_catcher=whole.is_shadow_catcher=False
    if LAYER=="powder":
        for o in S.objects:
            if "ice" in o or o in beast or o in(rim,sea): o.is_holdout=True
        gone={hole,whole}
    else:
        M,t,P,N,L=new("clay"); a=N("ShaderNodeObjectInfo"); L(ramp(N,L,a.outputs["Random"],(0,(.10,.34,.62)),(.5,(.30,.62,.80)),(1,(.80,.88,.92))) if LAYER=="ice" else mix(N,L,0.,(.42,.42,.42),(.42,.42,.42)),P.inputs["Base Color"]); P.inputs["Roughness"].default_value=.75; still=bpy.data.materials.new("still"); still.use_nodes=True; still.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.05,.06,.07,1)
        for o in S.objects:
            if o.type=="MESH" and o is not sea:
                for k in o.material_slots: k.link="OBJECT"; k.material=still if o in(hole,whole,rim) else M
        gone=set(beast)|{sea} if LAYER=="ice" else set()
def split(p,f):
    """One file with both passes becomes two: the picture, and what the light on the ground is multiplied by, colour by colour (a shadow under a blue sky is blue)."""
    import OpenImageIO as io
    i=io.ImageInput.open(p); n=0
    while i.seek_subimage(n,0):
        t_=i.spec(); out={"ViewLayer.Combined":DEST+"/%04d.exr","ViewLayer.Shadow Catcher":"" if LAYER else DEST+"/%04d_shade.exr"}.get(t_.getattribute("name")); n+=1
        if out: a=i.read_image(n-1,0,0,t_.nchannels,"half"); o=io.ImageOutput.create(out%f); h=io.ImageSpec(t_.width,t_.height,t_.nchannels,"half"); h.attribute("compression","zip"); o.open(out%f,h); o.write_image(a); o.close()
    i.close()
    os.remove(p)
for f in FR:
    open_=f>=FIRST; old=sea.data; sea.data=water(f); bpy.data.meshes.remove(old); whole.hide_render=open_
    for o in S.objects:
        if "ice" in o or o in(hole,rim,sea): o.hide_render=not open_
    for o in beast: o.hide_render=not open_
    for o in gone: o.hide_render=True
    if LAYER in("","powder"): rain(f)
    S.frame_set(f); p=os.path.abspath(DEST+"/raw%d.exr"%f); S.render.filepath=p; bpy.ops.render.render(write_still=True); split(p,f); print("frame",f,flush=True)
print("DONE scene")
