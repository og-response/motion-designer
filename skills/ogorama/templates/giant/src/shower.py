"""Puts what spray.py worked out into the scene."""
import bpy, os, numpy as np, openvdb
LO=(-13.,-12.,-1.); FINE=.125


def load(S,I):
    def mat(n): M=bpy.data.materials.new(n); M.use_nodes=True; return M,M.node_tree,M.node_tree.nodes["Principled BSDF"]
    SNOW,_,P=mat("flake"); P.inputs["Base Color"].default_value=(.85,.89,.93,1); P.inputs["Roughness"].default_value=.8; P.inputs["Subsurface Weight"].default_value=.3
    DROP,_,P=mat("drop"); P.inputs["Base Color"].default_value=(.9,.95,1,1); P.inputs["Roughness"].default_value=.03; P.inputs["IOR"].default_value=1.33; P.inputs["Transmission Weight"].default_value=1
    CRUMB,_,P=mat("crumb"); P.inputs["Base Color"].default_value=(.66,.75,.80,1); P.inputs["Roughness"].default_value=.35; P.inputs["Subsurface Weight"].default_value=.5; P.inputs["Subsurface Radius"].default_value=(.02,.04,.05)
    AIR=bpy.data.materials.new("air"); AIR.use_nodes=True; t=AIR.node_tree; t.nodes.clear(); o=t.nodes.new("ShaderNodeOutputMaterial"); v=t.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value=(.995,.997,1,1); v.inputs["Density"].default_value=.20; v.inputs["Anisotropy"].default_value=.25; t.links.new(v.outputs[0],o.inputs[1])
    obs={k:bpy.data.objects.new(k,bpy.data.meshes.new(k)) for k in("crumb",)}; [S.collection.objects.link(o) for o in obs.values()]; held=[]
    R=np.random.default_rng(2); import bmesh; shapes=[]
    for i in range(6):                                                  # a few broken bits
        b=bmesh.new(); [b.verts.new(p) for p in R.normal(size=(14,3))*(1,.8,.6)]; bmesh.ops.convex_hull(b,input=b.verts); bmesh.ops.delete(b,geom=[q for q in b.verts if not q.link_faces],context="VERTS"); b.verts.index_update(); shapes.append((np.array([q.co[:] for q in b.verts]),np.array([[q.index for q in f.verts] for f in b.faces]))); b.free()
    def cloud(name,p,v,r,M):
        if not len(p): return
        pc=bpy.data.pointclouds.new(name); pc.resize(len(p)); pc.attributes["position"].data.foreach_set("vector",np.float32(p).ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius","FLOAT","POINT")).data.foreach_set("value",np.float32(r)); pc.attributes.new("velocity","FLOAT_VECTOR","POINT").data.foreach_set("vector",np.float32(v).ravel()); pc.materials.append(M); o=bpy.data.objects.new(name,pc); S.collection.objects.link(o); held.append((o,bpy.data.pointclouds))
    def rain(f):
        while held: o,where=held.pop(); d=o.data; bpy.data.objects.remove(o); where.remove(d)
        p="cache/spray/%04d.npz"%f
        if not os.path.exists(p): return
        Z=np.load(p); cloud("snow",Z["snow_p"],Z["snow_v"],Z["snow_r"],SNOW); cloud("drop",Z["drop_p"],Z["drop_v"],Z["drop_r"],DROP); rho=Z["rho"].astype(np.float32)
        if rho.max()>.05:
            g=openvdb.FloatGrid(0.); g.copyFromArray(rho,tolerance=.02); g.name="density"; g.gridClass=openvdb.GridClass.FOG_VOLUME; T=openvdb.createLinearTransform(FINE); T.postTranslate(tuple(l+FINE/2 for l in LO)); g.transform=T; path=os.path.abspath("cache/spray/now%d.vdb"%f); openvdb.write(path,[g]); d=bpy.data.volumes.new("air"); d.filepath=path; d.materials.append(AIR); o=bpy.data.objects.new("air",d); S.collection.objects.link(o); held.append((o,bpy.data.volumes))
        c=obs["crumb"]; old=c.data; me=bpy.data.meshes.new("crumb"); q,r,s,vel=Z["crumb_p"],Z["crumb_r"],Z["crumb_s"],Z["crumb_v"]
        if len(q):
            V,F,U,n=[],[],[],0
            for k,(sv,sf) in enumerate(shapes):
                w=np.where(np.int32(s)%6==k)[0]
                if not len(w): continue
                moving=np.linalg.norm(vel[w],axis=1)>.3; a=s[w]*7+np.where(moving,f*.35,0)*(1+s[w]%3); ca,sa=np.cos(a),np.sin(a); b_=s[w]*3; cb,sb=np.cos(b_),np.sin(b_); M=np.stack([np.stack([ca*cb,-sa,ca*sb],1),np.stack([sa*cb,ca,sa*sb],1),np.stack([-sb,0*a,cb],1)],1); v=np.einsum("nij,kj->nki",M,sv)*r[w][:,None,None]+q[w][:,None]; V.append(v.reshape(-1,3)); U.append(np.repeat(vel[w],len(sv),0)); F.append((sf[None]+(np.arange(len(w))*len(sv))[:,None,None]+n).reshape(-1,3)); n+=v.shape[0]*v.shape[1]
            V,F,U=np.concatenate(V),np.concatenate(F),np.concatenate(U); me.vertices.add(len(V)); me.vertices.foreach_set("co",np.float32(V).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index",np.int32(F).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(0,F.size,3,dtype=np.int32)); me.update(calc_edges=True); me.attributes.new("velocity","FLOAT_VECTOR","POINT").data.foreach_set("vector",np.float32(U).ravel()); me.materials.append(CRUMB)
        c.data=me; bpy.data.meshes.remove(old)
    return rain
