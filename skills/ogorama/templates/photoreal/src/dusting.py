"""Snow that has settled on the car: a broken crust with real thickness on the body, and crumbs on everything that faces up."""
import bpy, math, numpy as np
from surf import panel, to_object, normals
import nature as W

def cloud(p, size, seed=0.):
    """3D-ish noise from three 2D slices, so it does not smear on steep sides."""
    return (W.noise(p[..., 0] + .37 * p[..., 2], p[..., 1] + .21 * p[..., 2], size, 40 + seed, 1.55) + .6 * W.noise(p[..., 1] - .5 * p[..., 0], p[..., 2] * 1.3 + .4 * p[..., 0], size * .7, 50 + seed, 1.55)) / 1.25

def cover(p, n, side):
    """How much snow wants to lie here, 0 is the edge of a patch, more is deeper. p in the car's own space."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; up = n[..., 2]; g = lambda v, c, w: np.exp(-((v - c) / w) ** 2)
    like = -1.55 + 1.15 * np.clip(up, 0, 1) ** 1.5; like += .55 * g(x, 1.02, .16) * (np.abs(y) < .7) + .35 * g(x, 1.45, .28) * g(np.abs(y), .30, .35) + .45 * g(x, 2.05, .16) + .25 * g(x, -.05, .30) * (z > 1.) + .40 * g(x, -1.75, .30) + .22 * g(z, .82, .10) * (np.abs(y) > .6)
    like += .42 * cloud(p, 1.1, side) + .50 * cloud(p, .30, side + 2) + .46 * cloud(p, .085, side + 4) + .40 * cloud(p, .030, side + 6); return like - .9 * np.clip((.55 - up) / .4, 0, 1) - .35 * g(z, 1.0, .12) * (x > -.2) * (x < .95)

def crust(root, snow, file, amount=0., deep=1.):
    d = np.load(file); P0, N0, holes = d['P'].astype(float), d['N'].astype(float), d['holes'].astype(float); out = []
    for s in (1, -1):
        k = np.array([1, s, 1]); P, N = P0 * k, N0 * k; c = cover(P, N, 3 if s > 0 else 11) + amount - 3 * (N[..., 2] < .30); f = np.maximum(-c * .02, holes + .004); th = .0012 + .0045 * np.clip(c, 0, 1.2) ** .7 * (1 + .35 * cloud(P, .02, 9)) ; th = th + deep * .010 * np.clip(c - .10, 0, 1.6) ** .8 * (1 + .30 * cloud(P, .28, 13) + .16 * cloud(P, .07, 14)); Q = P + N * np.clip(th, .0006, None)[..., None]; M = normals(Q[:, ::1], np.array([0, 0, .55])); M = M * np.sign((M * N).sum(-1, keepdims=True)); m = panel(Q, M, f, gap=0, depth=.004, lip=.0008, mirror=False)
        if len(m.v): m.n = None; o = to_object('Crust', m, snow, root); out.append(o)
    return out

def stuck(objs, root, protos, count=80000, seed=9, sizes=(.0008, .0085)):
    """Snow a turning wheel has thrown at itself: on the tyre wall, in the corners of the spokes, most of it low down."""
    r = np.random.default_rng(seed); T, Nn = [], []; inv = np.array(root.matrix_world.inverted())
    for o in objs:
        me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = inv @ np.array(o.matrix_world); v = v @ m[:3, :3].T + m[:3, 3]; t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); t = v[t.reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1) / 2; n = n / (2 * a[:, None] + 1e-12); out = np.sign(t[:, 0, 1])
        n *= np.where(n[:, 1] * out < 0, -1, 1)[:, None]; k = (n[:, 1] * out > .10) & (a > 1e-10); T.append(t[k]); Nn.append(n[k])
    T, Nn = np.concatenate(T), np.concatenate(Nn); a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); i = r.choice(len(T), count * 7, p=a / a.sum()); b = r.dirichlet((1, 1, 1), len(i)); p = (T[i] * b[..., None]).sum(1); n = Nn[i]; low = np.clip((.62 - p[:, 2]) / .5, 0, 1); c = -.75 + .62 * cloud(p, .22, 21) + .55 * cloud(p, .06, 23) + .35 * cloud(p, .02, 25) + .95 * low + .45 * np.clip(n[:, 2], 0, 1); keep = r.random(len(p)) < np.clip(c * 1.3, .006, 1) ** 1.8; p, n = p[keep][:count], n[keep][:count]
    s = sizes[0] + (sizes[1] - sizes[0]) * r.random(len(p)) ** 6; o = W.scatter('Wheel snow', p + n * s[:, None] * .22, s, protos, seed=seed); o.parent = root; return o

def drops(root, file, m, count=60000, seed=31):
    """Meltwater: beads on the paint, thickest where snow lay a while ago."""
    import bmesh; d = np.load(file); r = np.random.default_rng(seed); P, N, H = (d[k].astype(float) for k in ('P', 'N', 'holes')); n0, n1 = H.shape; k = count * 9; u, v = r.uniform(0, n0 - 1.001, k), r.uniform(0, n1 - 1.001, k); i, j = u.astype(int), v.astype(int); a, b = (u - i)[:, None], (v - j)[:, None]; mix = lambda A: (A[i, j] * (1 - a) + A[i + 1, j] * a) * (1 - b) + (A[i, j + 1] * (1 - a) + A[i + 1, j + 1] * a) * b; p, n = mix(P), mix(N); h = H[i, j]; area = np.linalg.norm(np.cross(P[i + 1, j] - P[i, j], P[i, j + 1] - P[i, j]), axis=1); s = r.choice([-1., 1.], k); p[:, 1] *= s; n[:, 1] *= s; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    w = np.clip(.42 + .45 * cloud(p, .5, 61) + .35 * cloud(p, .12, 63), .02, 1.2) * area / np.percentile(area, 95); keep = (h < -.004) & (p[:, 2] > .22) & (r.random(k) < w); p, n = p[keep][:count], n[keep][:count]; q = .0011 + .0032 * r.random(len(p)) ** 3.5
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.5)
    for e in bm.verts: e.co.z = max(e.co.z, -.06) * .62
    me = bpy.data.meshes.new('Bead'); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new('Bead', me); bpy.context.scene.collection.objects.link(o); rot = np.stack([np.zeros(len(n)), np.arccos(np.clip(n[:, 2], -1, 1)), np.arctan2(n[:, 1], n[:, 0])], 1); g = W.scatter('Drops', p, q, [o], rot=rot, seed=seed); g.parent = root; print('drops', len(p)); return g

def crumbs(objs, root, protos, count=90000, seed=5, thr=-.42, sizes=(.0011, .0055)):
    """Grains on every upward face of objs, thick where cover() is high."""
    r = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get(); T, Nn = [], []; inv = np.array(root.matrix_world.inverted())
    for o in objs:
        me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = inv @ np.array(o.matrix_world); v = v @ m[:3, :3].T + m[:3, 3]; t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); t = v[t.reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1) / 2; n = n / (2 * a[:, None] + 1e-12)
        if o.get('mat') in ('carbon', 'machined', 'rim', 'rubber', 'red', 'black', 'gloss', 'yellow', 'wire'): n[:, 2] = np.abs(n[:, 2])
        k = (n[:, 2] > .15) & (a > 1e-9); T.append(t[k]); Nn.append(n[k])
    T, Nn = np.concatenate(T), np.concatenate(Nn); a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) * Nn[:, 2]; i = r.choice(len(T), count * 6, p=a / a.sum()); b = r.dirichlet((1, 1, 1), len(i)); p = (T[i] * b[..., None]).sum(1); n = Nn[i]
    c = cover(p, n, 3) * (p[:, 1] > 0) + cover(p, n, 11) * (p[:, 1] <= 0); keep = r.random(len(p)) < np.clip((c - thr) * 1.7, .010, 1) ** 2.; p, n, c = p[keep][:count], n[keep][:count], c[keep][:count]
    s = sizes[0] + (sizes[1] - sizes[0]) * r.random(len(p)) ** 5; o = W.scatter('Grains', p + n * s[:, None] * .25, s, protos, seed=seed); o.parent = root; return o
