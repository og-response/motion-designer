"""The water in the room: what it bends and mirrors is the finished frame itself. blender -b -P wet.py -- first last step [clay]
   Film frames. clay: the water alone in blue on a dark wall, into clay/, to judge its shape and to show it."""
import bpy, json, math, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import shot, chip, numpy as np
E=json.load(open("cache/sill.json")); G=shot.WATER; F,W,H,FPS=shot.LENS,shot.W,shot.H,shot.FPS; D=G["distance"]; W0=G["start"]; LAST=shot.END-W0+1
px=lambda u,v,d=D:((u-W/2)/F*d,-(v-H/2)/F*d,-d); SILL=px(0,E["sill"])[1]; FLOOR=px(0,G["floor"])[1]; LEFT,RIGHT=px(E["left"],0)[0],px(E["right"],0)[0]; EDGE=px(W,0)[0]
LO,HI=(LEFT-.42,FLOOR-.04,-D-.04),(RIGHT+.06,SILL+.14,-D+.52)            # the box the water is solved in
arg=sys.argv[sys.argv.index('--')+1:]; a,b,st=[int(x) for x in arg[:3]]; CLAY='clay' in arg; a=max(a,W0); b=min(b,shot.END); TO='clay' if CLAY else 'wet'; os.makedirs(TO,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.fps=FPS; chip.setup(S,32 if CLAY else 96); c=S.cycles
c.max_bounces=10; c.transmission_bounces=8; c.caustics_refractive=c.caustics_reflective=True; c.sample_clamp_indirect=4; S.render.use_persistent_data=False
S.render.resolution_x,S.render.resolution_y=W,H; S.render.resolution_percentage=100; S.view_settings.view_transform="Standard"; S.render.image_settings.file_format="OPEN_EXR"; S.render.image_settings.color_depth="16"; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5
S.render.use_border=True; S.render.border_min_x,S.render.border_max_x,S.render.border_min_y,S.render.border_max_y=0,1,0,1 if CLAY else 1-max(E['sill']-40,0)/H
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); S.collection.objects.link(co); S.camera=co; cam.sensor_fit="VERTICAL"; cam.sensor_height=24; cam.lens=F/H*24; cam.clip_start=.01
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.030,.022,.018,1)
img=None                                                                 # clay needs no room
if not CLAY: img=bpy.data.images.load(os.path.abspath("base/%04d.exr"%W0)); img.source="SEQUENCE"; img.colorspace_settings.name="Linear Rec.709"
def room(n,wet):
    M=bpy.data.materials.new(n); M.use_nodes=True; t=M.node_tree; t.nodes.clear(); o=t.nodes.new("ShaderNodeOutputMaterial"); e=t.nodes.new("ShaderNodeEmission"); i=t.nodes.new("ShaderNodeTexImage"); i.image=img; i.extension="EXTEND"; i.image_user.use_auto_refresh=True; i.image_user.frame_duration=9999; i.image_user.frame_start=1; i.image_user.frame_offset=W0-1
    u=t.nodes.new("ShaderNodeTexCoord"); t.links.new(u.outputs["Window"],i.inputs[0]); t.links.new(i.outputs[0],e.inputs[0]); l=t.nodes.new('ShaderNodeLightPath'); g=t.nodes.new('ShaderNodeMapRange'); g.inputs[3].default_value=1.; g.inputs[4].default_value=1.5; t.links.new(l.outputs['Is Glossy Ray'],g.inputs[0]); t.links.new(g.outputs[0],e.inputs[1]); t.links.new(e.outputs[0],o.inputs[0]); M.cycles.emission_sampling='NONE'; return M
# the room shines because it is a photograph, not because it is a lamp: aiming rays at it costs a third of the time and changes nothing
def quad(n,v,m): me=bpy.data.meshes.new(n); me.from_pydata(v,[],[(0,1,2,3)]); me.materials.append(m); ob=bpy.data.objects.new(n,me); S.collection.objects.link(ob)
quad("w",[(-9,FLOOR-.05,-D-.001),(9,FLOOR-.05,-D-.001),(9,5.,-D-.001),(-9,5.,-D-.001)],room("wall",0)); quad("g",[(-9,FLOOR-.001,-D-.01),(9,FLOOR-.001,-D-.01),(9,FLOOR-.001,-.1),(-9,FLOOR-.001,-.1)],room("floor",1))
# two waters: what falls (clear at the lip, torn and white with air further down) and what has gathered
N=None
def water_mat(name,falls):
    global N
    M=bpy.data.materials.new(name); M.use_nodes=True; t=M.node_tree; N=lambda n:t.nodes.new(n); L=t.links.new
    def attr(n): q=N("ShaderNodeAttribute"); q.attribute_name=n; return q
    def op(o,a,b=0.,clamp=False):
        m=N("ShaderNodeMath"); m.operation=o; m.use_clamp=clamp
        for k,v in enumerate((a,b)):
            if hasattr(v,"links"): L(v,m.inputs[k])
            else: m.inputs[k].default_value=v
        return m.outputs[0]
    def ramp(v,a,b,c=0.,d=1.):
        m=N("ShaderNodeMapRange"); m.interpolation_type="SMOOTHSTEP"; L(v,m.inputs[0]); m.inputs[1].default_value=a; m.inputs[2].default_value=b; m.inputs[3].default_value=c; m.inputs[4].default_value=d; return m.outputs[0]
    flow=attr("flow").outputs["Vector"]; drop=attr("fall").outputs["Fac"]; foam=attr("foam").outputs["Fac"]
    def noise(scale,detail=3.,rough=.55,warp=0.):
        m=N("ShaderNodeMapping"); m.inputs["Scale"].default_value=scale; L(flow,m.inputs[0]); z=N("ShaderNodeTexNoise"); z.inputs["Scale"].default_value=1; z.inputs["Detail"].default_value=detail; z.inputs["Roughness"].default_value=rough; z.inputs["Distortion"].default_value=warp; L(m.outputs[0],z.inputs["Vector"]); return z.outputs["Fac"]
    B=t.nodes["Principled BSDF"]; B.inputs["Transmission Weight"].default_value=1; B.inputs["IOR"].default_value=1.33; B.inputs["Roughness"].default_value=.04; B.inputs["Base Color"].default_value=(.93,.98,.97,1)
    d=N("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value=(.86,.92,.93,1); tl=N("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value=(.86,.92,.93,1); air=N("ShaderNodeMixShader"); L(d.outputs[0],air.inputs[1]); L(tl.outputs[0],air.inputs[2]); wet=N("ShaderNodeBsdfGlossy"); wet.inputs["Roughness"].default_value=.16; a2=N("ShaderNodeMixShader"); a2.inputs[0].default_value=.10; L(air.outputs[0],a2.inputs[1]); L(wet.outputs[0],a2.inputs[2])
    bump=N("ShaderNodeBump")
    if falls:
        clump=noise((9,3.2,0),3,.6,.6); thread=noise((120,5.,0),4,.62,.3); fine=noise((330,11,0),2); churn=noise((75,30,0),5,.7,.8)
        torn=op("ADD",op("MULTIPLY",clump,.55),op("MULTIPLY",thread,.45))                             # where the sheet is thick and where it is thin
        white=op("MULTIPLY",ramp(torn,.47,.62),op("ADD",.25,op("MULTIPLY",fine,1.4))); white=op("MULTIPLY",white,ramp(drop,.05,.55,.10,1.))
        foot=op("MULTIPLY",ramp(churn,.40,.66),foam); white=op("MAXIMUM",white,foot); white=op("MULTIPLY",white,.92,True)
        hole=op("MULTIPLY",ramp(torn,.47,.40),ramp(drop,.10,.6)); hole=op("MULTIPLY",hole,op("SUBTRACT",1.,foam,True))
        bump.inputs["Distance"].default_value=.012; bump.inputs["Strength"].default_value=.8; L(op("ADD",op("MULTIPLY",thread,.7),op("MULTIPLY",fine,.25)),bump.inputs["Height"])
    else:
        lace=noise((13,21,0),9,.66,.75); fizz=noise((170,210,0),4,.75); big=noise((4,6,0),2); v=op("ADD",op("MULTIPLY",lace,.62),op("ADD",op("MULTIPLY",fizz,.24),op("MULTIPLY",big,.14))); white=op("MULTIPLY",ramp(op("ADD",v,op("MULTIPLY",foam,.27)),.57,.84),op("ADD",.38,op("MULTIPLY",fizz,.95)),True); hole=None
        bump.inputs["Distance"].default_value=.004; bump.inputs["Strength"].default_value=.35; L(noise((38,38,0),4),bump.inputs["Height"]); B.inputs["Specular IOR Level"].default_value=1.; B.inputs["Base Color"].default_value=(.80,.93,.91,1)
    L(bump.outputs[0],B.inputs["Normal"]); m=N("ShaderNodeMixShader"); L(white,m.inputs[0]); L(B.outputs[0],m.inputs[1]); L(a2.outputs[0],m.inputs[2]); out=m.outputs[0]
    if not falls: fr=N("ShaderNodeFresnel"); fr.inputs[0].default_value=1.33; L(bump.outputs[0],fr.inputs["Normal"]); gl=N("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value=.05; L(bump.outputs[0],gl.inputs["Normal"]); h=N("ShaderNodeMixShader"); L(op("MULTIPLY",op("MULTIPLY",fr.outputs[0],3.),op("SUBTRACT",1.,white,True),True),h.inputs[0]); L(out,h.inputs[1]); L(gl.outputs[0],h.inputs[2]); out=h.outputs[0]
    if hole: g=N("ShaderNodeBsdfTransparent"); h=N("ShaderNodeMixShader"); L(hole,h.inputs[0]); L(out,h.inputs[1]); L(g.outputs[0],h.inputs[2]); out=h.outputs[0]
    L(out,t.nodes["Material Output"].inputs[0]); return M
FALL,POOL=water_mat("falls",True),water_mat("pool",False)
def soft(x,y,seed):
    """Smooth noise in -1..1, for folds that are really there and not only painted."""
    r=np.random.default_rng(seed).uniform(-1,1,(256,256)); i,j=np.floor(x).astype(int),np.floor(y).astype(int); u,v=x-i,y-j; u=u*u*(3-2*u); v=v*v*(3-2*v); g=lambda a,b:r[a%256,b%256]
    return (g(i,j)*(1-u)+g(i+1,j)*u)*(1-v)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*v
import bobj
MID=np.float32([(p+q)/2 for p,q in zip(LO,HI)]); SIZE=max(q-p for p,q in zip(LO,HI)); RISE=G["rise"]; TALL=SILL-FLOOR; SEEN=min(RIGHT,EDGE)-LEFT; FIRST=[LEFT+.20*SEEN+.02,LEFT+.55*SEEN+.025,LEFT+.84*SEEN+.025]
DEEP=min(max(.85,D+.8*(FLOOR+RISE)*F/(H/2)),D-.15)          # the pool reaches under the lower edge of the frame
HIT=next((f for f in range(1,min(LAST,70)) if (bobj.read("cache/water/mesh/fluid_mesh_%04d.bobj.gz"%f)[0][:,1]*SIZE+MID[1]).min(initial=9.)<FLOOR+.05),12)          # the first drop on the floor: nothing splashes before it
def level(f): e=np.clip((f-34)/max(LAST-34.,40.),0,1); return FLOOR-.01+RISE*e**1.15
rng=np.random.default_rng(8); WV=[(rng.uniform(.035,.30),rng.uniform(-.9,.9),rng.uniform(0,6.3)) for _ in range(46)]
def pool(f):
    """The water that has gathered: waves that run out from where the fall strikes, each length at its own speed."""
    if f<max(30,HIT+6): return None
    k=np.clip((f-28)/24,0,1); x,z=np.meshgrid(np.linspace(-EDGE-.15,min(EDGE+.25,RIGHT+.3),900),-D+np.linspace(0,1,300)**1.3*DEEP); dz=z+D; y=np.zeros_like(x); T=f/FPS
    for L,an,ph in WV:
        n=2*np.pi/L; w=np.sqrt(9.81*n+7.3e-5*n**3); d=np.sin(an)*x+np.cos(an)*dz; y+=.020*L**.75*.33*np.sin(n*d-w*T+ph)
    beside=1/(1+np.exp(-(x-LEFT+.02)/.035)); y*=k*(.45+.75*np.exp(-dz/.16))*(.35+.65*beside); near_=np.exp(-dz/.16); y+=k*beside*near_*(soft(x*21,dz*21-T*3.1,11)*.011+soft(x*55+9,dz*55-T*5,12)*.007+soft(x*130,dz*130-T*9,13)*.003)+k*.0016*soft(x*60,dz*60-T*2,14); foam=k*beside*(np.exp(-dz/.10)*.75+np.exp(-dz/.42)*.42)*(1+9*y.clip(-.03,.03)); nx,nz=x.shape[1],x.shape[0]; i=(np.arange(nz-1)[:,None]*nx+np.arange(nx-1)).ravel()
    v=np.stack([x,level(f)+y,z],-1).reshape(-1,3); t=np.concatenate([np.stack([i,i+nx,i+1],1),np.stack([i+1,i+nx,i+nx+1],1)]); return v,t,np.zeros(len(v)),foam.ravel().clip(0,1),np.zeros_like(v),np.stack([x,dz-.30*T,0*x],-1).reshape(-1,3)
import bmesh
_b=bmesh.new(); bmesh.ops.create_icosphere(_b,subdivisions=2,radius=1); _b.verts.ensure_lookup_table(); IV=np.array([q.co[:] for q in _b.verts]); IT=np.array([[q.index for q in g_.verts] for g_ in _b.faces])
R=np.random.default_rng(4); n_=30000; BT=HIT+R.random(n_)**.85*LAST; early=BT<HIT+24; FIRST=np.array(FIRST)
BX=np.where(early,R.choice(FIRST,n_)+R.normal(0,.02,n_),R.uniform(LEFT,RIGHT,n_)); far=R.random(n_)<.16
VV=np.stack([R.normal(0,np.where(far,.55,.30),n_),R.gamma(3,np.where(far,.62,.34),n_),R.gamma(2,np.where(far,.34,.16),n_)],1); RR=.0006+.0030*R.random(n_)**5; BZ=-D+R.uniform(.01,.16,n_)
n2=5200; T2=R.uniform(max(HIT-9,1),LAST+2,n2); X2=np.where(T2<30,R.choice(FIRST,n2)+R.normal(0,.03,n2),R.uniform(LEFT-.02,RIGHT,n2)); U2=np.stack([R.normal(0,.10,n2),R.normal(-.1,.15,n2),R.gamma(2,.10,n2)],1); R2=.0008+.0022*R.random(n2)**3      # drops that leave the sheet on the way down
def spray(f):
    """Drops thrown up by the fall, each on its own parabola until it is back in the water."""
    a=(f-BT)/FPS; y0=level(BT); y=y0+VV[:,1]*a-4.905*a*a; ok=(a>0)&(y>level(f))
    b2=(f-T2)/FPS; y2=SILL-.02+U2[:,1]*b2-4.905*b2*b2; o2=(b2>.03)&(y2>level(f))
    c=np.concatenate([np.stack([BX+VV[:,0]*a,y,BZ+VV[:,2]*a],1)[ok],np.stack([X2+U2[:,0]*b2,y2,-D+.03+U2[:,2]*b2],1)[o2]]); u=np.concatenate([VV[ok],U2[o2]]); u[:,1]-=9.81*np.concatenate([a[ok],b2[o2]]); m=len(c); rr=np.concatenate([RR[ok],R2[o2]])
    if not m: return None
    v=(IV[None]*rr[:,None,None]+c[:,None]).reshape(-1,3); t=(IT[None]+np.arange(m)[:,None,None]*len(IV)).reshape(-1,3); return v,t,np.zeros(len(v)),np.zeros(len(v)),np.repeat(u,len(IV),0),v
def mesh(name,M,v,t,fall,foam,q,flow):
    v=np.float32(v); me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index",np.int32(t).ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start",np.arange(0,t.size,3)); me.update(calc_edges=True); me.shade_smooth(); me.materials.append(M)
    for n,x in (("velocity",q),("flow",flow)): me.attributes.new(n,"FLOAT_VECTOR","POINT").data.foreach_set("vector",np.float32(x).ravel())
    for n,x in (("fall",fall),("foam",foam)): me.attributes.new(n,"FLOAT","POINT").data.foreach_set("value",np.float32(x))
    return me
def falls(f):
    """The solver's surface of this frame, in metres, with folds that run down as fast as water falls."""
    v,t=bobj.read("cache/water/mesh/fluid_mesh_%04d.bobj.gz"%f); v=v*SIZE+MID; lev=level(f); c_=v[t].mean(1); t=t[(c_[:,1]>lev-.02)&((c_[:,2]<-D+.13)|(c_[:,1]>SILL-.20))]
    xb=lambda a:np.clip(((a-LEFT+.5)*100).astype(int),0,999); up=np.zeros(1000,bool); g_=(SILL-v[:,1]>.59*TALL)&(SILL-v[:,1]<.72*TALL); up[xb(v[g_,0])]=True; c_=v[t].mean(1); t=t[(SILL-c_[:,1]<.74*TALL)|up[xb(c_[:,0])]]      # what the solver throws up from the floor goes: the spray does that part
    use=np.unique(t); m=np.zeros(len(v),int); m[use]=np.arange(len(use)); v=v[use]; t=m[t]
    h=np.clip(SILL-v[:,1],0,None); tau=np.sqrt(2*h/9.81); w=tau-f/FPS; x=v[:,0]; drop=np.clip(h/(.91*TALL),0,1); fold=soft(x*16,w*5,1)*.016+soft(x*41,w*9,2)*.009+soft(x*95,w*16,3)*.004; v=v.copy(); v[:,2]=np.maximum(v[:,2]+fold*np.clip(h/.18,0,1),-D+.003); v[:,0]+=soft(x*12,w*7,4)*.010*drop
    q=np.zeros_like(v); q[:,1]=-9.81*tau; foam=np.exp(-((v[:,1]-lev)/.055)**2)*np.clip((f-30)/25,.0,1); flow=np.stack([x+soft(x*7,w*4,5)*.02,w,0*x],1); return v,t,drop,foam,q,flow
def water(f):
    a=falls(f); b=spray(f)
    if b: a=(np.concatenate([a[0],b[0]]),np.concatenate([a[1],b[1]+len(a[0])]))+tuple(np.concatenate([x,y]) for x,y in zip(a[2:],b[2:]))
    return mesh("falls",FALL,*a),(mesh("pool",POOL,*c_) if (c_:=pool(f)) else bpy.data.meshes.new("none"))
ob=bpy.data.objects.new("water",bpy.data.meshes.new("e")); op_=bpy.data.objects.new("pool",bpy.data.meshes.new("e")); S.collection.objects.link(ob); S.collection.objects.link(op_)
def area(loc,to,sx,sy,col,e):
    from mathutils import Vector
    l=bpy.data.lights.new("a","AREA"); l.shape="RECTANGLE"; l.size,l.size_y=sx,sy; l.color=col; l.energy=e; o=bpy.data.objects.new("a",l); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); S.collection.objects.link(o); o.visible_camera=False; o.visible_transmission=False; o.visible_glossy=False; return o
CX=(LEFT+RIGHT)/2; Q=D/2
area((CX,SILL+.55,-D+.05),(CX,SILL-.2,-D+.6),RIGHT-LEFT,1.0,(.84,1.,.80),40 if CLAY else 66)          # the picture, throwing its light forward and down
area((CX+.3,1.3,-D/2),(CX,SILL-.3,-D),1.6,.5,(1.,.88,.78),30)                       # the ceiling
# what the falling water glints with: the screen and the ceiling, as shapes it can mirror. Only it sees them, or they would lie on the pool as white blobs
only=bpy.data.collections.new("only"); only.objects.link(ob)
for loc,to,sx,sy,col,e in (((-.5*Q,-.35*Q,-.75*Q),(.3*Q,FLOOR+.35,-D),.10,.9,(.62,.76,1.),5),((1.*Q,.5*Q,-.9*Q),(.5*Q,FLOOR+.4,-D),.16,1.2,(1.,.93,.84),9),((.25*Q,.75*Q,-1.1*Q),(.4*Q,SILL-.1,-D),1.5,.08,(.92,1.,.9),8)) if not CLAY else ():
    l=area(loc,to,sx,sy,col,e); l.visible_glossy=True; l.light_linking.receiver_collection=only
# the fine mist over the place where it strikes
K=bpy.data.materials.new("mist"); K.use_nodes=True; t=K.node_tree; t.nodes.clear(); o_=t.nodes.new("ShaderNodeOutputMaterial"); mx=t.nodes.new("ShaderNodeMixShader"); tr=t.nodes.new("ShaderNodeBsdfTransparent"); df=t.nodes.new("ShaderNodeBsdfTranslucent"); d2=t.nodes.new("ShaderNodeBsdfDiffuse"); ad=t.nodes.new("ShaderNodeMixShader"); t.links.new(df.outputs[0],ad.inputs[1]); t.links.new(d2.outputs[0],ad.inputs[2]); at=t.nodes.new("ShaderNodeAttribute"); at.attribute_name="thick"
fl=t.nodes.new("ShaderNodeAttribute"); fl.attribute_name="flow"; nz=t.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=7; nz.inputs["Detail"].default_value=5; t.links.new(fl.outputs["Vector"],nz.inputs["Vector"]); mr=t.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value=.36; mr.inputs[2].default_value=.75; t.links.new(nz.outputs["Fac"],mr.inputs[0]); mu=t.nodes.new("ShaderNodeMath"); mu.operation="MULTIPLY"; t.links.new(mr.outputs[0],mu.inputs[0]); t.links.new(at.outputs["Fac"],mu.inputs[1]); t.links.new(mu.outputs[0],mx.inputs[0]); t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(ad.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o_.inputs[0])
cards=[bpy.data.objects.new("mist%d"%k,bpy.data.meshes.new("e")) for k in range(3)]; [S.collection.objects.link(c_) for c_ in cards]
def mist(f,k):
    x,h=np.meshgrid(np.linspace(-EDGE-.1,min(EDGE+.5,RIGHT),90),np.linspace(0,1,24)); z=-D+.14+.13*k; top=.30+.07*k; side=np.clip((x-LEFT+.10)/.16,0,1); th=np.clip((f-34)/45,0,1)*(.62,.40,.16)[k]*np.exp(-h*2.6)*np.clip(h*9,0,1)*np.clip((1-h)*3,0,1)*side; v=np.stack([x,level(f)+h*top,0*x+z],-1).reshape(-1,3); i=(np.arange(23)[:,None]*90+np.arange(89)).ravel(); me=bpy.data.meshes.new("mist"); me.from_pydata(v.tolist(),[],np.stack([i,i+1,i+91,i+90],1).tolist()); me.materials.append(K); T=f/FPS
    me.attributes.new("thick","FLOAT","POINT").data.foreach_set("value",np.float32(th.ravel())); me.attributes.new("flow","FLOAT_VECTOR","POINT").data.foreach_set("vector",np.float32(np.stack([x+.08*T*(k-1),h*top-.22*T,0*x+k*3+.25*T],-1)).ravel()); return me
S.cycles.transparent_max_bounces=24
if CLAY:
    for m,c_ in ((FALL,(.20,.52,.95,1)),(POOL,(.20,.52,.95,1)),(bpy.data.objects["w"].data.materials[0],(.05,.05,.055,1)),(bpy.data.objects["g"].data.materials[0],(.05,.05,.055,1))): t=m.node_tree; d_=t.nodes.new("ShaderNodeBsdfDiffuse"); d_.inputs[0].default_value=c_; t.links.new(d_.outputs[0],next(n for n in t.nodes if n.type=="OUTPUT_MATERIAL").inputs[0])
    for c_ in cards: c_.hide_render=True
for n in range(a,b+1,st):
    f=n-W0+1
    for o,m in zip([ob,op_]+cards,list(water(f))+[mist(f,k) for k in range(3)]): old=o.data; o.data=m; bpy.data.meshes.remove(old)
    S.frame_set(f); S.render.filepath=os.path.abspath(TO+"/%04d.exr"%n); bpy.ops.render.render(write_still=True); print("frame",n)
