"""Hard- and soft-surface modelling from numbers: character curves -> C2 surface -> real panels.
Axes: X forward, Y left, Z up, metres. NumPy only, except to_object()."""
import numpy as np


def pchip(keys, x):
    """Monotone cubic through (x, value) keys: no overshoot between stations."""
    k = np.array(sorted(keys), float); X, Y = k[:, 0], k[:, 1]; x = np.asarray(x, float)
    h = np.diff(X); d = np.diff(Y) / h; m = np.zeros_like(Y); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    c = np.clip(x, X[0], X[-1]); i = np.clip(np.searchsorted(X, c) - 1, 0, len(h) - 1); s = (c - X[i]) / h[i]
    return ((2*s**3 - 3*s*s + 1) * Y[i] + (s**3 - 2*s*s + s) * h[i] * m[i] + (-2*s**3 + 3*s*s) * Y[i+1] + (s**3 - s*s) * h[i] * m[i+1])


def _basis(n, samples):
    t = np.linspace(0, n - 3, samples); i = np.minimum(t.astype(int), n - 4); f = t - i
    B = np.zeros((samples, n)); r = np.arange(samples)
    for j, w in enumerate([(1 - f)**3 / 6, (3*f**3 - 6*f*f + 4) / 6, (-3*f**3 + 3*f*f + 3*f + 1) / 6, f**3 / 6]): B[r, i + j] = w
    return B


def loft(C, nu, nv, mirror=True):
    """Bicubic B-spline over control net C[stations, ring, xyz]. Ring ends on the mirror plane stay smooth."""
    C = np.asarray(C, float); flip = np.array([1, -1, 1.]) if mirror else np.ones(3)
    C = np.concatenate([C[:, 1:2] * flip, C, C[:, -2:-1] * flip], 1)
    C = np.concatenate([2 * C[:1] - C[1:2], C, 2 * C[-1:] - C[-2:-1]], 0)
    P = np.einsum('ia,jb,abk->ijk', _basis(C.shape[0], nu), _basis(C.shape[1], nv), C)
    if mirror: P[:, 0, 1] = P[:, -1, 1] = 0
    return P


def normals(P, out=None):
    a = np.gradient(P, axis=0); b = np.gradient(P, axis=1); n = np.cross(a, b); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    if out is not None:
        s = np.sign(np.einsum('ijk,ijk->', n, P - out)); n *= s if s else 1
    return n


def poly(pts, closed=True, n=14, sharp=False):
    """2D outline as a dense polyline. Smooth Catmull-Rom unless sharp."""
    p = np.array(pts, float)
    if sharp: return p
    L = len(p); o = []
    for i in range(L if closed else L - 1):
        a, b, c, d = (p[(i + k) % L] if closed else p[np.clip(i + k, 0, L - 1)] for k in (-1, 0, 1, 2)); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        o.append(.5 * (2*b + (c - a)*t + (2*a - 5*b + 4*c - d)*t*t + (3*b - a - 3*c + d)*t**3))
    if not closed: o.append(p[-1:])
    return np.concatenate(o)


def sd(poly_pts, q):
    """Signed distance from points q[...,2] to a closed polyline: negative inside."""
    sh = q.shape[:-1]; q = q.reshape(-1, 2); v = poly_pts; e = np.roll(v, -1, 0) - v; best = np.full(len(q), 1e18); ins = np.zeros(len(q), bool)
    for a, d in zip(v, e):
        w = q - a; t = np.clip((w @ d) / (d @ d + 1e-18), 0, 1); r = w - t[:, None] * d; best = np.minimum(best, (r * r).sum(1))
        c = (a[1] > q[:, 1]) != (a[1] + d[1] > q[:, 1]); 
        if abs(d[1]) > 1e-15: ins ^= c & (q[:, 0] < d[0] * (q[:, 1] - a[1]) / d[1] + a[0])
    return (np.sqrt(best) * np.where(ins, -1, 1)).reshape(sh)


_VOL = None
def fbm(p, scale=1., seed=0.):
    """Smooth fractal noise, about -1..1, at points p[...,3]; scale is the size of the largest lumps."""
    global _VOL
    if _VOL is None:
        n = 64; r = np.random.default_rng(11); f = np.fft.fftn(r.normal(size=(n,) * 3)); k = np.fft.fftfreq(n) * n; K = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None] ** 2); K[0, 0, 0] = 1; f *= np.where(K < 3, 0, K ** -2.5); _VOL = np.fft.ifftn(f).real; _VOL /= _VOL.std() * 2
    n = 64; q = np.asarray(p, float) / scale * n / 4 + seed * 17.3; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); o = 0
    for c in range(8): b = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); j = (i + b) % n; o = o + _VOL[j[..., 0], j[..., 1], j[..., 2]] * np.prod(np.where(b, f, 1 - f), -1)
    return o


class Mesh:
    def __init__(s, v=None, f=None, n=None): s.v = np.zeros((0, 3)) if v is None else np.asarray(v, float); s.f = [] if f is None else [tuple(int(i) for i in q) for q in f]; s.n = n
    def add(s, o):
        k = len(s.v); s.n = None if (s.n is None and k) or o.n is None else (o.n if not k else np.concatenate([s.n, o.n])); s.v = np.concatenate([s.v, o.v]); s.f += [tuple(i + k for i in q) for q in o.f]; return s
    def mirrored(s):
        m = np.array([1, -1, 1.]); return Mesh(s.v * m, [q[::-1] for q in s.f], None if s.n is None else s.n * m)
    def both(s): return Mesh(s.v.copy(), s.f, s.n).add(s.mirrored())
    def moved(s, t=(0, 0, 0), R=None, scale=1): 
        v = s.v * scale; n = s.n
        if R is not None: v = v @ np.asarray(R).T; n = None if n is None else n @ np.asarray(R).T
        return Mesh(v + np.asarray(t, float), s.f, n)


def panel(P, N, field, gap=.0025, depth=.022, lip=.0025, mirror=True):
    """Cut the region field<0 out of a lofted surface as its own panel. The edge is snapped to the exact contour,
    pulled back by gap and turned inwards, so neighbouring panels leave a real shut line."""
    nu, nv = P.shape[:2]; d = (field + gap).reshape(-1).copy(); p = P.reshape(-1, 3).copy(); n = N.reshape(-1, 3); idx = np.arange(nu * nv).reshape(nu, nv)
    E = np.concatenate([np.stack([idx[:-1].ravel(), idx[1:].ravel()], 1), np.stack([idx[:, :-1].ravel(), idx[:, 1:].ravel()], 1)])
    a, b = E[:, 0], E[:, 1]; x = (d[a] * d[b]) < 0; a, b = a[x], b[x]; near = np.where(np.abs(d[a]) < np.abs(d[b]), a, b); far = np.where(near == a, b, a)
    t = d[near] / (d[near] - d[far]); order = np.argsort(-t); tgt = p[near] + t[:, None] * (p[far] - p[near]); new = p.copy(); new[near[order]] = tgt[order]; on = np.zeros(len(p), bool); on[near] = True
    d2 = np.where(on, 0, d); Q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); dq = d2[Q]
    full = (dq <= 0).all(1) & (dq < 0).any(1); F = [tuple(q) for q in Q[full]]
    part = ((dq > 0).sum(1) == 1) & ((dq < 0).sum(1) >= 1)
    for q, w in zip(Q[part], dq[part]):
        k = int(np.argmax(w > 0)); F.append((q[(k + 1) % 4], q[(k + 2) % 4], q[(k + 3) % 4]))
    if not F: return Mesh()
    used = np.unique(np.concatenate([np.array(q) for q in F])); remap = -np.ones(len(p), int); remap[used] = np.arange(len(used)); v = new[used]; nn = n[used].copy(); F = [tuple(remap[list(q)]) for q in F]
    c = v[list(F[0])]; 
    if np.dot(np.cross(c[1] - c[0], c[2] - c[0]), nn[F[0][0]]) < 0: F = [q[::-1] for q in F]
    if depth:
        es = {}; 
        for q in F:
            for i in range(len(q)): es[(q[i], q[(i + 1) % len(q)])] = 1
        B = [e for e in es if (e[1], e[0]) not in es and not (mirror and abs(v[e[0], 1]) < 1e-9 and abs(v[e[1], 1]) < 1e-9)]
        bi = sorted({i for e in B for i in e}); out = {i: np.zeros(3) for i in bi}
        for i, j in B:
            o = np.cross(v[j] - v[i], nn[i]); o /= np.linalg.norm(o) + 1e-12; out[i] += o; out[j] += o
        k = len(v); m1 = {i: k + c for c, i in enumerate(bi)}; m2 = {i: k + len(bi) + c for c, i in enumerate(bi)}; o = np.array([out[i] / (np.linalg.norm(out[i]) + 1e-12) for i in bi]); vb, nb = v[bi], nn[bi]
        v = np.concatenate([v, vb + o * lip * .5 - nb * lip, vb + o * lip * .5 - nb * depth]); nn = np.concatenate([nn, (o + nb) / np.linalg.norm(o + nb, axis=1, keepdims=True), o])
        for i, j in B: F += [(j, i, m1[i], m1[j]), (m1[j], m1[i], m2[i], m2[j])]
    m = Mesh(v, F, nn); return m.both() if mirror else m


def lathe(profile, n=96, axis='y'):
    """Revolve (radius, offset) points about an axis."""
    p = np.array(profile, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); r, h = p[:, 0], p[:, 1]
    v = np.stack([np.outer(np.cos(a), r), np.broadcast_to(h, (n, len(h))), np.outer(np.sin(a), r)], -1); v = v if axis == 'y' else v[..., [1, 0, 2]] if axis == 'x' else v[..., [0, 2, 1]]
    k = len(p); return Mesh(v.reshape(-1, 3), [(i*k + j, i*k + j + 1, ((i + 1) % n)*k + j + 1, ((i + 1) % n)*k + j) for i in range(n) for j in range(k - 1)])


def tube(pts, r, n=10, closed=False, flat=1.):
    p = np.asarray(pts, float); L = len(p); t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    r = np.broadcast_to(np.asarray(r, float), (L,)); u = np.cross(t[0], [0, 0, 1.] if abs(t[0][2]) < .9 else [0, 1., 0]); U = []
    for k in t: u = u - k * (u @ k); u = u / (np.linalg.norm(u) + 1e-12); U.append(u)
    U = np.array(U); W = np.cross(t, U); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] + flat * np.sin(a)[None, :, None] * W[:, None]); f = [(i*n + j, i*n + (j + 1) % n, ((i + 1) % L)*n + (j + 1) % n, ((i + 1) % L)*n + j) for i in range(L if closed else L - 1) for j in range(n)]
    if not closed: f += [tuple(range(n))[::-1], tuple(range((L - 1)*n, L*n))]
    return Mesh(v.reshape(-1, 3), f)


def slab(outline, thick, bevel=.004, center=0.):
    """Extruded XZ outline with chamfered edges, thickness along Y. thick may vary per vertex."""
    p = np.array(outline, float); area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); p = p if area > 0 else p[::-1]; L = len(p)
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0); nrm = np.stack([d[:, 1], -d[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12; h = np.broadcast_to(np.asarray(thick, float) / 2, (L,)); q = p - nrm * bevel; b = np.minimum(bevel, h * .8)
    R = [(q, -h), (p, -h + b), (p, h - b), (q, h)]; v = np.concatenate([np.stack([a[:, 0], c + center, a[:, 1]], 1) for a, c in R]); f = [(i*L + (j + 1) % L, i*L + j, (i + 1)*L + j, (i + 1)*L + (j + 1) % L) for i in range(3) for j in range(L)]
    return Mesh(v, f + [tuple(range(L)), tuple(range(3*L, 4*L))[::-1]])


def ellipsoid(c, r, nu=28, nv=18, power=1.):
    a = np.linspace(0, 2*np.pi, nu, endpoint=False); b = np.linspace(-np.pi/2, np.pi/2, nv); s = lambda x: np.sign(x) * np.abs(x)**power
    v = np.stack([np.outer(s(np.cos(b)), s(np.cos(a))), np.outer(s(np.cos(b)), s(np.sin(a))), np.outer(s(np.sin(b)), np.ones(nu))], -1) * np.array(r) + np.array(c)
    return Mesh(v.reshape(-1, 3), [(i*nu + j, i*nu + (j+1) % nu, (i+1)*nu + (j+1) % nu, (i+1)*nu + j) for i in range(nv-1) for j in range(nu)])


def to_object(name, m, mat, parent=None, smooth=True, collection=None, weld=1e-6):
    import bpy
    me = bpy.data.meshes.new(name); me.from_pydata(m.v.tolist(), [], m.f); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if smooth and m.n is not None and len(m.n) == len(m.v): me.normals_split_custom_set_from_vertices(m.n.tolist())
    elif smooth: me.set_sharp_from_angle(angle=.6)
    for k in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(k)
    o = bpy.data.objects.new(name, me); (collection or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent = parent
    return o
