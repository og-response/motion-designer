"""What travels, in Cycles on nothing: things/0005.exr and on. blender -b -P things.py -- first last
   Another thing: change make(). It is about 1 wide, faces +Z, stands on its own; `open` turns what it returns second."""
import bpy, json, math, os, sys
from mathutils import Euler
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import shot, chip
F,W,H=shot.LENS,shot.W,shot.H; J=json.load(open("cache/travel.json")); os.makedirs("things",exist_ok=True); a,b=[int(x) for x in sys.argv[-2:]]
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
chip.setup(S,48); S.render.film_transparent=True; S.render.use_persistent_data=True
S.render.resolution_x,S.render.resolution_y=W,H; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5
S.view_settings.view_transform="Standard"; S.render.image_settings.file_format="OPEN_EXR"; S.render.image_settings.color_mode="RGBA"; S.render.image_settings.color_depth="16"
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); S.collection.objects.link(co); S.camera=co; cam.sensor_fit="VERTICAL"; cam.sensor_height=24; cam.lens=F/H*24; cam.clip_start=.01
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; n=w.node_tree; bg=n.nodes["Background"]; tc=n.nodes.new("ShaderNodeTexCoord"); sp=n.nodes.new("ShaderNodeSeparateXYZ"); r=n.nodes.new("ShaderNodeValToRGB")
n.links.new(tc.outputs["Generated"],sp.inputs[0]); m=n.nodes.new("ShaderNodeMapRange"); m.inputs[1].default_value=-1; n.links.new(sp.outputs[1],m.inputs[0]); n.links.new(m.outputs[0],r.inputs[0]); n.links.new(r.outputs[0],bg.inputs[0])
e=r.color_ramp.elements; e[0].color=(.55,.6,.75,1); e[1].position=.75; e[1].color=(.015,.013,.02,1); k=e.new(.38); k.color=(.12,.13,.17,1); bg.inputs[1].default_value=.8
def sun(rot,c,s): l=bpy.data.lights.new("s","SUN"); l.energy=s; l.color=c; l.angle=.5; o=bpy.data.objects.new("s",l); o.rotation_euler=rot; S.collection.objects.link(o)
sun((.9,-.5,0),(.85,.9,1),.9); sun((-1.0,.9,0),(.35,.55,1),1.6)
def mat(c0,c1,glow,rough=.22):
    M=bpy.data.materials.new("m"); M.use_nodes=True; t=M.node_tree; B=t.nodes["Principled BSDF"]; g=t.nodes.new("ShaderNodeTexCoord"); s=t.nodes.new("ShaderNodeSeparateXYZ"); R=t.nodes.new("ShaderNodeValToRGB")
    t.links.new(g.outputs["Generated"],s.inputs[0]); t.links.new(s.outputs[1],R.inputs[0]); R.color_ramp.elements[0].color=(*c0,1); R.color_ramp.elements[1].color=(*c1,1)
    t.links.new(R.outputs[0],B.inputs["Base Color"]); t.links.new(R.outputs[0],B.inputs["Emission Color"]); B.inputs["Emission Strength"].default_value=glow; B.inputs["Roughness"].default_value=rough; B.inputs["Coat Weight"].default_value=.6; B.inputs["Coat Roughness"].default_value=.08
    return M
back=mat((.05,.22,.75),(.10,.38,.95),.05); front=mat((.62,.80,.98),(.30,.60,.98),.07); paper=mat((.9,.95,1),(1,1,1),.75,.6)
def plate(pts,th,M,name):
    """A rounded outline with thickness; pts are (x, y, corner radius)."""
    P=[]
    for i,(x,y,r) in enumerate(pts):
        q,s=pts[i-1],pts[(i+1)%len(pts)]; u=(q[0]-x,q[1]-y); v=(s[0]-x,s[1]-y); lu,lv=math.hypot(*u),math.hypot(*v); A=(x+u[0]/lu*r,y+u[1]/lu*r); B=(x+v[0]/lv*r,y+v[1]/lv*r)
        P+=[((1-t)**2*A[0]+2*t*(1-t)*x+t*t*B[0],(1-t)**2*A[1]+2*t*(1-t)*y+t*t*B[1]) for t in [j/8 for j in range(9)]]
    me=bpy.data.meshes.new(name); n=len(P); me.from_pydata([(x,y,0) for x,y in P]+[(x,y,th) for x,y in P],[],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
    me.materials.append(M); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); bv=o.modifiers.new("b","BEVEL"); bv.width=.012; bv.segments=3; bv.limit_method="ANGLE"; return o
def make(i):
    """A folder: back, paper, front on a hinge."""
    root=bpy.data.objects.new("thing%d"%i,None); S.collection.objects.link(root)
    bk=plate([(-.5,-.38,.07),(.5,-.38,.07),(.5,.30,.07),(-.02,.30,.05),(-.10,.39,.05),(-.5,.39,.07)],.035,back,"back"); bk.parent=root; bk.location.z=-.045
    pp=plate([(-.44,-.34,.03),(.44,-.34,.03),(.44,.25,.03),(-.44,.25,.03)],.02,paper,"paper"); pp.parent=root; pp.location.z=-.004
    hg=bpy.data.objects.new("hinge",None); S.collection.objects.link(hg); hg.parent=root; hg.location=(0,-.38,.03)
    fr=plate([(-.5,0,.07),(.5,0,.07),(.5,.60,.07),(-.5,.60,.07)],.035,front,"front"); fr.parent=hg; return root,hg
fs={i:make(i) for i in range(len(shot.TRAVEL))}
for i,(root,hg) in fs.items():
    K=[int(f) for f in J if str(i) in J[f]]
    for f in K:
        d=J[str(f)][str(i)]; z=F*.3/d["size"]; u,v=d["p"]
        root.location=((u-W/2)/F*z,-(v-H/2)/F*z,-z); root.scale=(.3,)*3; root.rotation_euler=Euler((d["pitch"],d["yaw"],-d["roll"]),"XYZ"); hg.rotation_euler=(d["open"],0,0)
        for o,pr in((root,"location"),(root,"rotation_euler"),(hg,"rotation_euler")): o.keyframe_insert(pr,frame=f)
    root.scale=(.3,)*3
    for o in [c for c in root.children if c.type=="MESH"]+[c for c in hg.children]:
        for f,h in((K[0]-1,True),(K[0],False),(K[-1]+1,True)): o.hide_render=h; o.keyframe_insert("hide_render",frame=f)
for f in range(a,b+1):
    if str(f) in J: S.frame_set(f); S.render.filepath=os.path.abspath("things/%04d.exr"%f); bpy.ops.render.render(write_still=True); print("frame",f)
