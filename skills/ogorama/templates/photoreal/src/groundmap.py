"""The snow as a height map, for whatever has to land on it. blender -b cache/wood-fast.blend -P groundmap.py"""
import bpy, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); h, x0, y0, nx, ny = .02, -7.6, -3.4, 930, 400; H = np.full((nx, ny), -9., 'f4')
for n in ('Snowfield', 'Track'):
    o = bpy.data.objects[n]; v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); i, j = ((v[:, 0] - x0) / h).astype(int), ((v[:, 1] - y0) / h).astype(int); k = (i >= 0) & (i < nx) & (j >= 0) & (j < ny); np.maximum.at(H, (i[k], j[k]), v[k, 2]); print(n, len(v), v.min(0), v.max(0))
print('holes %.3f' % (H < -8).mean())
for _ in range(60):                                               # cells no vertex fell into take their neighbours' height
    e = H < -8
    if not e.any(): break
    P = np.pad(H, 1, constant_values=-9.); N = np.stack([P[2:, 1:-1], P[:-2, 1:-1], P[1:-1, 2:], P[1:-1, :-2]]); ok = N > -8; H = np.where(e & ok.any(0), np.where(ok, N, 0).sum(0) / np.maximum(ok.sum(0), 1), H)
np.savez(os.path.join(HERE, '..', 'cache', 'ground.npz'), H=H, h=h, x0=x0, y0=y0); print('GROUND OK', H.shape, float(H.min()), float(H.max()))
