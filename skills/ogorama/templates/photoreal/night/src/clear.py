"""How near the lens comes to anything in the scene, four times a frame. bash film.sh check"""
import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from beat import *; import fly
from mathutils import Vector; from mathutils.bvhtree import BVHTree
P = np.array([fly.lens(i / 4 / BEAT)[:3] for i in range(N * 4)]); best = np.full(len(P), 9.); who = [''] * len(P); dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type not in ('MESH', 'CURVE', 'FONT') or o.name.startswith('Traffic') or (o.parent and o.parent.name.startswith('Traffic')): continue
    try: b = BVHTree.FromObject(o, dg)
    except Exception: continue
    m = o.matrix_world; k = m.inverted(); 
    for i, p in enumerate(P):
        h = b.find_nearest(k @ Vector(p), best[i] / max(1e-6, min(m.to_scale())))
        if h[0] is not None:
            d = (m @ h[0] - Vector(p)).length
            if d < best[i]: best[i] = d; who[i] = o.name
v = np.linalg.norm(np.diff(P, axis=0), axis=1) * 4 * FPS; print('NEAREST %.3f m' % best.min(), 'FASTEST %.1f m/s' % v.max())
for q in range(BEATS): s = slice(q * BEAT * 4, (q + 1) * BEAT * 4); i = s.start + int(best[s].argmin()); print('BEAT %2d  %.3f m  %-18s at %.2f' % (q, best[i], who[i], i / 4 / BEAT))
