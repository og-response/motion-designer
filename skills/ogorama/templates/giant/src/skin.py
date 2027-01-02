"""How the beast looks, and how its parts are put together in Blender."""
import bpy, os, numpy as np, rig


def paint(ice=.6):
    """hide: dark plates, bone where there is horn, pale along worn edges, snow where it lies. eye: a wet ember."""
    M=bpy.data.materials["hide"]; M.use_nodes=True; t=M.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new; out=N("ShaderNodeOutputMaterial"); B=N("ShaderNodeBsdfPrincipled"); L(B.outputs[0],out.inputs[0])
    def attr(n): a=N("ShaderNodeAttribute"); a.attribute_name=n; return a.outputs["Fac"]
    tc=N("ShaderNodeTexCoord").outputs["Object"]
    def tex(scale,detail=8,rough=.6): n=N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=detail; n.inputs["Roughness"].default_value=rough; L(tc,n.inputs["Vector"]); return n.outputs[0]
    def span(v,a,b,c=0.,d=1.): m=N("ShaderNodeMapRange"); m.interpolation_type="SMOOTHSTEP"; L(v,m.inputs[0]); [setattr(m.inputs[i+1],"default_value",q) for i,q in enumerate((a,b,c,d))]; return m.outputs[0]
    def op(o,a,b): m=N("ShaderNodeMath"); m.operation=o; [L(v,m.inputs[i]) if hasattr(v,"links") else setattr(m.inputs[i],"default_value",v) for i,v in enumerate((a,b))]; return m.outputs[0]
    def mix(f,a,b): m=N("ShaderNodeMix"); m.data_type="RGBA"; L(f,m.inputs["Factor"]) if hasattr(f,"links") else setattr(m.inputs["Factor"],"default_value",f); [L(v,m.inputs[6+i]) if hasattr(v,"links") else setattr(m.inputs[6+i],"default_value",(*v,1)) for i,v in enumerate((a,b))]; return m.outputs[2]
    horn,high,seam,top,maw=[attr(n) for n in("horn","high","seam","top","maw")]; fine=tex(5.,10,.68); broad=tex(.8,6)
    hide=mix(span(broad,.35,.65),(.016,.021,.025),(.044,.045,.040)); hide=mix(span(fine,.45,.8,0,.7),hide,(.075,.070,.058)); hide=mix(op("MULTIPLY",span(high,.55,.95),span(fine,.38,.62)),hide,(.17,.155,.13)); hide=mix(span(seam,.35,.95),hide,(.006,.006,.007))
    bone=mix(span(fine,.3,.75),(.17,.13,.085),(.42,.36,.27)); hide=mix(span(horn,.10,.75),hide,bone); hide=mix(span(maw,.2,.8,0,.9),hide,(.16,.018,.014))
    snow=op("MULTIPLY",span(op("ADD",top,op("MULTIPLY",fine,.55)),1.10-.35*ice,1.24-.35*ice),span(horn,.5,.15)); rime=op("MULTIPLY",span(op("ADD",broad,op("MULTIPLY",fine,.6)),.84,.98),.55); white=op("MAXIMUM",snow,rime); white=op("MULTIPLY",white,span(maw,.3,.05)); L(mix(white,hide,(.72,.78,.84)),B.inputs["Base Color"])
    wet=op("SUBTRACT",span(fine,.3,.7,.20,.48),op("MULTIPLY",span(maw,.1,.6),.16)); rough=N("ShaderNodeMix"); L(white,rough.inputs[0]); L(wet,rough.inputs[2]); rough.inputs[3].default_value=.75; L(rough.outputs[0],B.inputs["Roughness"]); B.inputs["Coat Weight"].default_value=.25; B.inputs["Coat Roughness"].default_value=.12; B.inputs["Specular IOR Level"].default_value=.55
    b=N("ShaderNodeBump"); b.inputs["Distance"].default_value=.05; b.inputs["Strength"].default_value=.55; L(op("ADD",tex(26.,6,.7),op("MULTIPLY",white,.6)),b.inputs["Height"]); L(b.outputs[0],B.inputs["Normal"])
    M=bpy.data.materials["eye"]; M.use_nodes=True; t=M.node_tree; N=t.nodes.new; L=t.links.new; B=t.nodes["Principled BSDF"]; g=N("ShaderNodeLayerWeight"); g.inputs[0].default_value=.35; r=N("ShaderNodeValToRGB"); L(g.outputs["Facing"],r.inputs[0]); e=r.color_ramp.elements; e[0].position=.0; e[0].color=(1.,.30,.03,1); e[1].position=.75; e[1].color=(.25,.02,.0,1); sl=N("ShaderNodeTexCoord"); sx=N("ShaderNodeSeparateXYZ"); L(sl.outputs["Generated"],sx.inputs[0]); wv=N("ShaderNodeMath"); wv.operation="SUBTRACT"; L(sx.outputs[1],wv.inputs[0]); wv.inputs[1].default_value=.66; ab=N("ShaderNodeMath"); ab.operation="ABSOLUTE"; L(wv.outputs[0],ab.inputs[0]); pr=N("ShaderNodeMapRange"); pr.inputs[1].default_value=.035; pr.inputs[2].default_value=.075; L(ab.outputs[0],pr.inputs[0]); mm=N("ShaderNodeMix"); mm.data_type="RGBA"; mm.inputs[6].default_value=(0,0,0,1); L(pr.outputs[0],mm.inputs["Factor"]); L(r.outputs[0],mm.inputs[7]); L(mm.outputs[2],B.inputs["Emission Color"]); B.inputs["Emission Strength"].default_value=.42; B.inputs["Base Color"].default_value=(.02,.01,.005,1); B.inputs["Roughness"].default_value=.06


def gather(scene):
    """The sculpted parts, one object for each bone. Returns name of the bone: its objects."""
    with bpy.data.libraries.load(os.path.abspath("cache/beast.blend")) as (a,b): b.objects=a.objects; b.materials=[m for m in a.materials if m in("hide","eye")]
    made={o.name:o for o in b.objects}; own={}; P=np.load("cache/pose.npz")
    def put(bone,mesh,mirror=1): o=bpy.data.objects.new(bone,mesh); scene.collection.objects.link(o); o.rotation_mode="QUATERNION"; own.setdefault(bone,[]).append((o,mirror))
    for n,o in made.items():
        part=o["part"]
        if n.startswith("eye"):
            o.data.transform(o.matrix_world if o.matrix_world.translation.length else __import__("mathutils").Matrix.Translation(o.location)); put(part,o.data)
        elif part in P.files: put(part,o.data)
        else:
            for s in("right","left"):
                for bone in P.files:
                    if bone.startswith(s+"_") and bone.split("_")[1].rstrip("012")==part: put(bone,o.data,-1 if s=="right" else 1)
    return own,P


def keys(own,P,frames):
    """Writes the pose of these frames as keys, straight lines between them: the blur needs the frames next to it too."""
    from mathutils import Matrix
    for bone,obs in own.items():
        for o,m in obs:
            q0=None
            for f in frames:
                w=P[bone][min(max(f,1),len(P[bone]))-1].copy(); w[:3,:3]*=rig.SIZE; w[:3,0]*=m; l,q,s=Matrix(w).decompose()
                if q0 is not None and q0.dot(q)<0: q.negate()
                q0=q.copy(); o.location,o.rotation_quaternion,o.scale=l,q,s
                for c in("location","rotation_quaternion","scale"): o.keyframe_insert(c,frame=f)
            for layer in o.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for c in bag.fcurves:
                            for k in c.keyframe_points: k.interpolation="LINEAR"
