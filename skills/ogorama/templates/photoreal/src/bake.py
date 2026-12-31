"""Turns every scattered crumb, grain and bead into one plain mesh per kind of scatter.
Half a million separate objects make Blender walk through all of them, on one core, several times a frame; a mesh it reads once.
blender -b wood.blend -P bake.py -- out.blend"""
import bpy, sys, os, time, numpy as np
t0 = time.time(); dg = bpy.context.evaluated_depsgraph_get(); G, names, proto = {}, {}, {}
for i in dg.object_instances:
    if not i.is_instance or i.parent is None: continue
    o = i.object; k = (i.parent.original.name, o.original.name if o.original else o.name); G.setdefault(k, []).append([c for r in i.matrix_world for c in r][:12])
    if k not in proto: me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); proto[k] = (v.reshape(-1, 3), t.reshape(-1, 3), o.original.data.materials[0])
print('%.0f s, %d instances of %d kinds' % (time.time() - t0, sum(map(len, G.values())), len(G)), flush=True)
for name in sorted({k[0] for k in G}):
    V, T, I, mats, at = [], [], [], [], 0
    for k in sorted(k for k in G if k[0] == name):
        M = np.array(G[k], 'f4').reshape(-1, 3, 4); v, t, m = proto[k]; w = np.einsum('nij,vj->nvi', M[:, :, :3], v) + M[:, None, :, 3]; n = len(M)
        if m not in mats: mats.append(m)
        V.append(w.reshape(-1, 3)); T.append((t[None] + (np.arange(n, dtype='i4') * len(v))[:, None, None] + at).reshape(-1, 3)); I.append(np.full(n * len(t), mats.index(m), 'i4')); at += n * len(v)
    V, T, I = np.concatenate(V), np.concatenate(T), np.concatenate(I); me = bpy.data.meshes.new(name + ' baked'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, T.size, 3, dtype='i4'))
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', I); me.update(calc_edges=True); me.shade_smooth(); old = bpy.data.objects[name]; o = bpy.data.objects.new(name + ' baked', me); bpy.context.scene.collection.objects.link(o); p = old.parent; o.parent = p
    if p: o.matrix_parent_inverse = p.matrix_world.inverted()
    bpy.data.objects.remove(old); print(name, len(T), 'triangles', flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[-1]), compress=False); print('baked in %.0f s' % (time.time() - t0))
