"""Coffee as a surface, for Blender: beads under the basket with the strands they let go, the coffee in the glass, rings of a drop. film60.npz says
what hangs and where it lets go, gravity how it falls, and the rings are the sum of water's own waves. Set by hand: the main strand never thins below what keeps it whole,
and the layers in the glass."""
import os, math, bpy, openvdb, numpy as np
from bars import *
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); rng = np.random.default_rng(11); LAT = rng.random((32, 32, 32)).astype('f4'); D = {}


def noise(x, y, z):
    """Soft lumps one unit wide, -1..1."""
    p = [np.asarray(q, 'f4') for q in np.broadcast_arrays(x, y, z)]; i = [np.floor(q).astype(int) for q in p]; f = [q - j for q, j in zip(p, i)]; f = [q * q * (3 - 2 * q) for q in f]; o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + LAT[(i[0] + a) % 32, (i[1] + b) % 32, (i[2] + c) % 32] * (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
    return o * 2 - 1
def soft(a, b, x): return ease((x - a) / (b - a))


# ---------------------------------------------------------------- under the basket
def load():
    d = np.load(CACHE + '/film60.npz'); D.update(h=d['h'], fps=int(d['fps'])); J = d['strands']; T = []                  # follow every bead that lets go through time
    for i in range(len(J)):
        used = set()
        for x, y, q, hm in J[i]:
            if q <= 0: continue
            best = min(((math.hypot(t['x'][-1] - x, t['y'][-1] - y), k) for k, t in enumerate(T) if i - t['i'][-1] <= 5 and k not in used), default=(9, -1))
            if best[0] < .34: t = T[best[1]]; used.add(best[1])
            else: t = dict(i=[], x=[], y=[], q=[], h=[]); T.append(t); used.add(len(T) - 1)
            t['i'].append(i); t['x'].append(x); t['y'].append(y); t['q'].append(q); t['h'].append(hm)
    T = [{k: np.array(v, float) for k, v in t.items()} for t in T if len(t['i']) > 2]; first = min(T, key=lambda t: t['i'][0] - 20 * (t['q'].max() > 1)); a = int(first['i'][0]); x, y = first['x'][0], first['y'][0]; X = []      # where a bead is swallowed by its neighbour the strand slides over, it does not break: one strand all the way
    for i in range(a, len(J)):
        c = [v for v in J[i] if v[2] > 0 and math.hypot(v[0] - x, v[1] - y) < 1.3]; k = 1 - math.exp(-1 / D['fps'] / .045)
        if c: v = max(c, key=lambda v: v[2] - 1.2 * math.hypot(v[0] - x, v[1] - y)); x += (v[0] - x) * k; y += (v[1] - y) * k
        X.append((i, x, y, (v[2] if c else .9), v[3]))
    X = np.array(X); w = np.exp(-np.linspace(-2, 2, 15) ** 2); w /= w.sum(); w2 = np.exp(-np.linspace(-2, 2, 31) ** 2); w2 /= w2.sum(); X[:, 1], X[:, 2] = (np.convolve(np.pad(X[:, c_], 15, 'edge'), w2, 'valid') for c_ in (1, 2)); qs = np.convolve(np.pad(X[:, 3], 7, 'edge'), w, 'valid'); grow = np.clip((X[:, 0] - a) / 9, .35, 1); main = dict(i=X[:, 0], x=X[:, 1], y=X[:, 2], q=np.maximum(qs, .95) * grow, h=X[:, 4]); D['tracks'] = [main]
    for t in T:
        near = np.hypot(np.interp(t['i'], X[:, 0], X[:, 1]) - t['x'], np.interp(t['i'], X[:, 0], X[:, 2]) - t['y'])
        if near.min() > .55 or t['i'][-1] < a: D['tracks'].append(t)
    print('strands', len(D['tracks']), 'first lets go at %.2f s' % (a / D['fps']))


def depth(t): h = D['h']; x = np.clip(t * D['fps'], 0, len(h) - 1.001); i = int(x); f = x - i; return h[i].astype('f4') * (1 - f) + h[i + 1].astype('f4') * f
THREAD = .32                                                                  # cm3 a second: less than this falls as drops


def falls(t, low):
    """Every strand at time t: axis and radius for heights below the plate; and the single drops in the air."""
    S_, drops = [], []; z = np.concatenate([np.linspace(0, 1.2, 50), np.linspace(1.25, low, 110)])
    for k, c in enumerate(D['tracks']):
        ti = c['i'] / D['fps']; r0 = .20; q = lambda s: np.interp(s, ti, c['q'], left=0, right=0); hm = float(np.interp(t, ti, c['h'])); q0 = max(float(q(min(max(t, ti[0]), ti[-1]))), .2); v0 = q0 * 1.3 / (math.pi * r0 ** 2); tau = (np.sqrt(v0 ** 2 + 2 * G * z) - v0) / G; te = t - tau; Q = q(te) * 1.3; v = np.sqrt(v0 ** 2 + 2 * G * z); rad = np.sqrt(Q / (math.pi * v)); rad = np.where(Q > THREAD, rad, 0)
        x, y = np.interp(te, ti, c['x']), np.interp(te, ti, c['y']); w = 1 + .07 * noise(te * 40, k * 3.3, 0.) * np.clip(z / 3, 0, 1)
        if rad.max() > 0:
            j = np.nonzero(rad > 0)[0]; last = j[-1]; head = np.zeros_like(z)
            if last < len(z) - 1: head = .17 * np.sqrt(np.clip(1 - ((z - z[last] + .10) / .19) ** 2, 0, 1)); rad = np.maximum(rad, np.where(z <= z[last] + .09, head, 0))      # the first of it falls as a heavy head
            S_.append((np.concatenate([[-.02], hm * .6 + z]), *(np.concatenate([q_[:1], q_]) for q_ in (x, y, rad * w, te)), k))
        g = np.arange(ti[0], min(t, ti[-1]), .004)
        if len(g) > 2:
            V = np.cumsum(np.where(q(g) * 1.3 <= THREAD, q(g) * 1.3, 0)) * .004 + .012; n = np.floor(V / .030); hit = np.nonzero(np.diff(n) > 0)[0]
            for m in hit:
                s = t - g[m]; fall = .5 * G * s * s
                if fall < low: drops.append((float(np.interp(g[m], ti, c['x'])), float(np.interp(g[m], ti, c['y'])), .30 + fall, G * s, .192))
    return S_, drops


def hang(t, low=1.9, cell=.021):
    """One skin over beads and the beginnings of strands, and its colour."""
    h = depth(t); n = h.shape[0]; W = 6.4; m = int(round(W / cell)); g = (np.arange(m) + .5) * cell - W / 2; zz = np.arange(int((low + .45) / cell)) * cell - low; i = np.clip((g + W / 2) / W * n - .5, 0, n - 1.001); a = i.astype(int); f = (i - a).astype('f4'); R1 = h[a] * (1 - f)[:, None] + h[a + 1] * f[:, None]; H = R1[:, a] * (1 - f)[None] + R1[:, a + 1] * f[None]; H = H.T            # x first
    X, Y = np.meshgrid(g, g, indexing='ij'); R2 = X * X + Y * Y; H = np.where(H < .016, -.06, H - .008); S0 = DISH * R2 - H; gx, gy = np.gradient(S0, cell); sl = np.sqrt(1 + np.minimum(gx ** 2 + gy ** 2, 6.)); F = ((S0[..., None] - zz) / sl[..., None]).astype('f4')
    top = (zz[None, None] - DISH * R2[..., None] - .012) ; F = np.maximum(F, top); S_, drops = falls(t, 14.)
    for z, x, y, rad, te, k in S_:
        d = -zz; X0, Y0, R0 = np.interp(d, z, x), np.interp(d, z, y), np.interp(d, z, rad, left=rad[0], right=0); near = np.abs(g - x[0]) < .8; ny = np.abs(g - y[0]) < .8; ix, iy = np.nonzero(near)[0], np.nonzero(ny)[0]
        if not len(ix) or not len(iy): continue
        sl_ = np.s_[ix[0]:ix[-1] + 1, iy[0]:iy[-1] + 1]; P = np.sqrt((X[sl_][..., None] - X0) ** 2 + (Y[sl_][..., None] - Y0) ** 2) - np.where(R0 > 0, R0, -.5); A = F[sl_]; kk = .16; u = np.clip(.5 + .5 * (P - A) / kk, 0, 1); F[sl_] = P * (1 - u) + A * u - kk * u * (1 - u)
    b = 3 * cell; q = openvdb.FloatGrid(b); q.copyFromArray(np.ascontiguousarray(np.clip(F, -b, b).astype('f4'))); P, T3, Q4 = q.convertToPolygons(0., 0.); P = P * cell + np.array([g[0], g[0], zz[0]]); keep = None
    r_ = np.hypot(P[:, 0], P[:, 1]); tone = .10 + .50 * soft(.9, 3.2, t) + .30 * noise(P[:, 0] * 2.2 + 3, P[:, 1] * 2.2, t * .8) + .16 * noise(P[:, 0] * 7, P[:, 1] * 7, t * 2 + 5)
    for z, x, y, rad, te, k in S_:                                            # where the skin runs into a strand it takes the strand's own streaks, so the two meet without a step
        dn = -P[:, 2]; ax, ay = P[:, 0] - np.interp(dn, z, x), P[:, 1] - np.interp(dn, z, y); l = np.hypot(ax, ay); i = np.nonzero((l < .5) & (dn > .3))[0]; l = l[i] + 1e-6; w = soft(.35, 1.25, dn[i]); tone[i] = tone[i] * (1 - w) + streaks(np.interp(dn[i], z, te), ax[i] / l, ay[i] / l, k) * w
    return P, T3, Q4, np.clip(tone, 0, 1), S_, drops


def build(name, P, faces, attrs, mat):
    """Puts a new surface into an object that stays."""
    o = bpy.data.objects.get(name); me = bpy.data.meshes.new(name); tri, quad = faces; nt, nq = len(tri), len(quad); me.vertices.add(len(P)); me.vertices.foreach_set('co', np.asarray(P, 'f4').ravel()); me.loops.add(nt * 3 + nq * 4); me.loops.foreach_set('vertex_index', np.concatenate([np.asarray(tri, 'i4').ravel(), np.asarray(quad, 'i4').ravel()]).astype('i4')); me.polygons.add(nt + nq); me.polygons.foreach_set('loop_start', np.concatenate([np.arange(nt) * 3, nt * 3 + np.arange(nq) * 4]).astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(nt + nq, bool))
    for k, v in attrs.items(): at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(v, 'f4'))
    me.update(calc_edges=True); me.materials.append(bpy.data.materials[mat])
    if o is None: o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    else: old = o.data; o.data = me; bpy.data.meshes.remove(old)
    return o
NONE = np.zeros((0, 3), 'i4'), np.zeros((0, 4), 'i4')


def ring_faces(rows, n, start=0): i, j = np.meshgrid(np.arange(rows - 1), np.arange(n), indexing='ij'); a = start + i * n + j; b = start + i * n + (j + 1) % n; return np.stack([a, b, b + n, a + n], -1).reshape(-1, 4)


def streaks(te, c, s, k): return .52 + .30 * noise(te * 9, c * 1.3 + 7, s * 1.3 + k) + .18 * noise(te * 30, c * 2.5, s * 2.5)
def strands(S_, t, low, floor):
    """The long thin part of every strand below the skin."""
    V, Q, T = [], [], []; n = 40; k0 = 0; th = np.arange(n) * TAU / n
    for z, x, y, rad, te, k in S_:
        m = (z > 1.35) & (z < low) & (rad > 0); z_, x_, y_, r_, u = (q[m] for q in (z, x, y, rad, te))
        if len(z_) < 3: continue
        zf = np.linspace(z_[0], z_[-1], 260); x_, y_, r_, u = (np.interp(zf, z_, q) for q in (x_, y_, r_, u)); r_ = r_ * (1 + .05 * np.sin(zf * 9 - t * 60) * np.clip(zf / 9, 0, 1)); oval = 1 + .22 * np.sin(zf * 1.9 + t * 9)[:, None] * np.cos(2 * th)[None] * np.exp(-zf / 6)[:, None]; R = r_[:, None] * oval
        V.append(np.stack([x_[:, None] + R * np.cos(th), y_[:, None] + R * np.sin(th), np.broadcast_to(-zf[:, None], R.shape)], -1).reshape(-1, 3)); T.append(np.clip(streaks(u[:, None], np.cos(th)[None], np.sin(th)[None], k), 0, 1).ravel()); Q.append(ring_faces(260, n, k0)); k0 += 260 * n
    return (np.vstack(V), np.vstack(Q), np.concatenate(T)) if V else None


# ---------------------------------------------------------------- in the glass
ZW, RW = np.array([.69, .71, .76, .85, 1.05, 5.6]), np.array([.8, 1.3, 1.8, 1.98, 2.08, 2.44]); _z = np.linspace(.69, 5.5, 2000); _v = np.cumsum(math.pi * np.interp(_z, ZW, RW) ** 2) * (_z[1] - _z[0])
def level(v): return float(np.interp(v, _v, _z))


def _j0(): x = np.linspace(0, 400, 20001); th = (np.arange(128) + .5) * np.pi / 128; return x, np.cos(x[:, None] * np.sin(th)[None]).mean(1)
def waves(rho, t, a=.20, strike=-78., nu=.035):
    """Rings round the place a drop struck t seconds ago: every length of wave at its own speed, held by gravity and by the skin of the water. Open water: true for the first tenths of a second, until the rings come to a wall."""
    if t <= 0: return np.zeros_like(rho)
    if 'J' not in D: D['J'] = _j0()
    k = np.linspace(.3, 46, 420); dk = k[1] - k[0]; w = np.sqrt((G * k + 45. * k ** 3) * np.tanh(k * 2.6)); A = strike * a ** 2 * (k * a) ** 2 / 4 * np.exp(-(k * a) ** 2 / 4) * 2.2; c = A * np.sin(w * t) / w * np.exp(-2 * nu * k * k * t) * k * dk; u, i = np.unique(np.round(rho.ravel() * 400) / 400, return_inverse=True); return (np.interp(np.outer(u, k), *D['J']) @ c)[i].reshape(rho.shape)


def in_glass(vol, t, top=None, crema=.45, fine=False):
    """All of the coffee in the glass, from its floor to its skin. Its side is what the glass shows: light foam above, dark below, and threads of foam still rising."""
    L_ = level(vol); n = 384 if fine else 224; th = np.arange(n) * TAU / n; rows = 120; z = np.linspace(.70, L_, rows); rim = np.clip((z - L_ + .16) / .16, 0, 1) ** 3 * .07; R = np.interp(z, ZW, RW) + .006; P = [np.stack([R[:, None] * np.cos(th), R[:, None] * np.sin(th), np.broadcast_to((z + rim)[:, None], (rows, n))], -1).reshape(-1, 3)]; d = (L_ - z)[:, None]; c, s = np.cos(th)[None], np.sin(th)[None]
    edge = crema * (1 + .16 * noise(c * 2.2 + 9, s * 2.2, t * .5)); u = soft(.20, -.03, d - edge); wisp = np.clip(noise(c * 5, s * 5, z[:, None] * 1.3 + t * 1.1) + .15, 0, 1) * np.exp(-np.maximum(d - edge, 0) / .55) * .55 + .10 * np.exp(-np.maximum(d - edge, 0) / 1.1); tone = np.clip(np.maximum(u * (.90 + .14 * noise(c * 7, s * 7, z[:, None] * 6 + t * .5)), wisp), 0, 1); T = [np.broadcast_to(tone, (rows, n)).ravel()]; U = [np.zeros(rows * n)]
    m = 260 if fine else 90; rr = np.linspace(1, 0, m + 1)[1:-1] ** (1. if fine else .9); rad = rr * R[-1]; X, Y = rad[:, None] * np.cos(th), rad[:, None] * np.sin(th); Z = L_ + .07 * np.exp(-(R[-1] - rad) / .11)[:, None] + (top(X, Y) if top else 0.); P.append(np.stack([X, Y, np.broadcast_to(Z, X.shape)], -1).reshape(-1, 3)); T.append(np.full(X.size, .7)); U.append(np.ones(X.size)); k = (rows + m - 1) * n; P.append([[0, 0, float(np.mean(Z[-1]))], [0, 0, .70]]); T.append([.7, 0]); U.append([1, 0]); j = np.arange(n); tri = np.concatenate([np.stack([k - n + j, k - n + (j + 1) % n, np.full(n, k)], 1), np.stack([(j + 1) % n, j, np.full(n, k + 1)], 1)])
    return np.vstack(P), (tri, ring_faces(rows + m - 1, n)), dict(tone=np.concatenate(T), skin=np.concatenate(U)), L_


def material():
    """Foam and coffee: dark is almost black with red in thin places, light is caramel; sunlight goes a little way in."""
    from mats import principled, node
    m = principled('Coffee', (.1, .04, .01), .10, ior=1.36, coat=.0); t = m.node_tree; k = t.links.new; b = t.nodes['Principled BSDF']; a = node(m, 'ShaderNodeAttribute', attribute_name='tone'); s = node(m, 'ShaderNodeAttribute', attribute_name='skin'); rp = node(m, 'ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position, e[0].color = 0., (.014, .0035, .0012, 1); e[1].position, e[1].color = 1., (.74, .48, .20, 1)
    for p, c in ((.22, (.075, .020, .005, 1)), (.50, (.285, .122, .036, 1)), (.75, (.540, .315, .115, 1))): q = e.new(p); q.color = c
    k(a.outputs['Fac'], rp.inputs[0]); c = node(m, 'ShaderNodeTexCoord'); mp = node(m, 'ShaderNodeMapping'); w = 2.28 / .93 * 2; mp.inputs['Scale'].default_value = (1 / w, 1 / w, 1); mp.inputs['Location'].default_value = (.5, .5, 0); k(c.outputs['Object'], mp.inputs[0]); tx = os.path.join(CACHE, 'tex'); I = []
    for f in ('crema_col.png', 'crema_height.png'): i = node(m, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(tx, f)); i.interpolation = 'Cubic'; k(mp.outputs[0], i.inputs[0]); I.append(i)
    I[1].image.colorspace_settings.name = 'Non-Color'; x = node(m, 'ShaderNodeMix', data_type='RGBA'); k(s.outputs['Fac'], x.inputs[0]); k(rp.outputs[0], x.inputs[6]); gold = node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); gold.inputs[0].default_value = 1.; gold.inputs[7].default_value = (.90, 1.02, .66, 1); k(I[0].outputs[0], gold.inputs[6]); k(gold.outputs[2], x.inputs[7]); k(x.outputs[2], b.inputs['Base Color']); h = node(m, 'ShaderNodeMath', operation='MULTIPLY'); k(I[1].outputs[0], h.inputs[0]); k(s.outputs['Fac'], h.inputs[1]); p = node(m, 'ShaderNodeBump', Strength=.7, Distance=.035); k(h.outputs[0], p.inputs['Height']); k(p.outputs[0], b.inputs['Normal'])
    rf = node(m, 'ShaderNodeMapRange'); k(s.outputs['Fac'], rf.inputs[0]); rf.inputs[3].default_value, rf.inputs[4].default_value = .07, .22; k(rf.outputs[0], b.inputs['Roughness']); b.inputs['Subsurface Weight'].default_value = .45; b.inputs['Subsurface Radius'].default_value = (1., .46, .20); b.inputs['Subsurface Scale'].default_value = .07; return m
