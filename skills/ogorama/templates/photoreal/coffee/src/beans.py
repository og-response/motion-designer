"""Beans poured on the counter: every one a body that falls, hits and rolls. blender -b cache/coffee.blend -P beans.py   writes cache/beans.npz"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from bars import *
CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); q = np.random.default_rng(21); COUNT, RATE, PRE = 620, 250, 1.15; LAST = BAR / FPS * SPEED['beans'] + .02; me = bpy.data.meshes['Bean']; sc = bpy.data.scenes.new('Fall'); bpy.context.window.scene = sc; sc.gravity = (0, 0, -G); sc.render.fps = RATE; n = int((PRE + LAST) * RATE); sc.frame_start, sc.frame_end = 1, n
bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 6; w.solver_iterations = 20; w.point_cache.frame_start, w.point_cache.frame_end = 1, n
def body(o, kind, **k): bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type=kind); [setattr(o.rigid_body, a, v) for a, v in k.items()]
g = bpy.data.meshes.new('Ground'); g.from_pydata([(x, y, z) for z in (-4, 0) for x, y in ((-60, -60), (60, -60), (60, 60), (-60, 60))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); o = bpy.data.objects.new('Ground', g); sc.collection.objects.link(o); body(o, 'PASSIVE', friction=.6, restitution=.30, collision_shape='BOX')
B = []; t0 = time.time()
for i in range(COUNT):
    o = bpy.data.objects.new('B%d' % i, me); sc.collection.objects.link(o); start = 2 + int(i / COUNT * (PRE + LAST + .04) * RATE); a, rr = q.uniform(0, TAU), 1.7 * math.sqrt(q.random()); v = (q.normal(0, 7), q.normal(0, 7), -95); at = np.array([rr * math.cos(a), rr * math.sin(a), 15.]); o.scale = (q.uniform(.88, 1.1),) * 3; e = q.uniform(0, TAU, 3); s = q.normal(0, 6, 3); body(o, 'ACTIVE', mass=1., friction=.45, restitution=.34, collision_shape='CONVEX_HULL', use_margin=True, collision_margin=.01, linear_damping=.01, angular_damping=.05, kinematic=True)
    for f in (1, start - 3, start): p = at - np.array(v) * (start - f) / RATE if f != 1 else np.array([200 + i * 2., 200, 50]); o.location = p; o.rotation_euler = e + s * (f - start) / RATE; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    bag = o.animation_data.action.layers[0].strips[0].channelbags[0]
    for c in bag.fcurves:
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
        c.keyframe_points[0].interpolation = 'CONSTANT'
    o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert('kinematic', frame=start); o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert('kinematic', frame=start + 1); B.append(o)
P, R = [], []
for f in range(1, n + 1):
    sc.frame_set(f)
    if f >= PRE * RATE: M = [o.matrix_world.decompose() for o in B]; P.append([tuple(m[0]) for m in M]); R.append([tuple(m[1]) for m in M])
P, R = np.array(P, 'f4'), np.array(R, 'f4'); np.savez(CACHE + '/beans.npz', p=P, r=R, s=np.array([o.scale[0] for o in B], 'f4'), rate=RATE); print('BEANS', P.shape, 'lowest %.2f' % P[..., 2].min(), 'in the air %d' % (P[-1, :, 2] > 5).sum(), 'spread %.1f' % np.percentile(np.hypot(P[-1, :, 0], P[-1, :, 1])[P[-1, :, 2] < 40], 95), '%.0f s' % (time.time() - t0))
