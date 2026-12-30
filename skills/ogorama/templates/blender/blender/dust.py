"""Sand, dust, spray or snow in the air: tens of thousands of parcels whose flight is one formula, so any frame can be drawn by itself and a loop closes.

    def emit(add, many, r):                     # called twice: for the soft cloud, then for the flying grains (three times as many)
        n = many(9000); born = r.uniform(0, 4, n)
        add(born, at=np.column_stack([...]), v=np.column_stack([...]), drag=.5, weight=1, size=.16, grow=.6, life=2.5)
    sand = Dust(emit, lo=(-46, -14, 0), hi=(20, 24, 27), wind=(-22, 0, 0)); each_frame(sand.at)

lo, hi: the box in metres the cloud lives in; keep it tight. wind: what the air carries it to; the drag time says how soon. lap: seconds of a loop, None for a film with an end."""
from kit import *
import mats


def _noise(n=96):
    r = np.random.default_rng(3); f = np.fft.fftn(r.normal(size=(n,) * 3)); k = np.fft.fftfreq(n) * n; K = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None] ** 2); K[0, 0, 0] = 1; f *= K ** -2.55; f[0, 0, 0] = 0; x = np.fft.ifftn(f).real; return (x / x.std() * .5).astype(np.float32)


def when(r, n, a, b, rate=None):
    """n moments between a and b, more of them where rate(t) is high."""
    if rate is None: return r.uniform(a, b, n)
    g = np.linspace(a, b, 400); c = np.cumsum(rate(g)); return np.interp(r.random(n) * c[-1], c, g)


class Dust:
    def __init__(s, emit, lo, hi, cell=None, wind=(0, 0, 0), lap=None, eye=None, veil=None, glow=(1, .47, .19), light=.030, color=(.94, .80, .62), grain=(.42, .29, .18), shine=0., thick=.022, most=1.75, clump=1., scale=1., fade=((8, 3), (3, 5), (0, 7)), grains=3.0, seed=20):
        """clump: 1 for torn clouds, .4 for the smooth wall a car draws behind it. scale: how many times bigger than a car's dust it all is; 8 for what a building or a beast throws up. grains: 0 leaves only the soft cloud.
        eye(t): where the camera is, so that no clod hits the lens as a ball. veil(t): how much of the whole box is full, to bury a cut. fade: metres over which the cloud thins out at the sides of the box, so its edges never show.
        shine: drops of water instead of grit, lit through. glow, light: the light a low sun leaves in it; Desert.dust has them for its hour."""
        cell = cell or .26 * scale; s.clump, s.scale = clump, scale; s.lo, s.h, s.wind, s.lap, s.eye, s.veil, s.thick, s.most, s.fade = np.array(lo, float), cell, np.array(wind, float), lap, eye, veil, thick, most, fade; s.gritty = grains > 0; s.n = np.ceil((np.array(hi) - s.lo) / cell).astype(int); s.noise = _noise(); s.flying = None
        s.soft = s._parcels(emit, 1.0, np.random.default_rng(seed), False); r = np.random.default_rng(seed + 57); g = s._parcels(emit, max(grains, .01), r, True)
        size = np.minimum(np.random.default_rng(5).lognormal(math.log(.0085), .55, len(g)) * np.interp(g[:, 8], [1, 2, 5], [1, 1.5, 2.1]), .042); g[:, 11] = np.minimum(g[:, 11], 3.0); s.grains = np.column_stack([g, size])
        m = bpy.data.materials.new("Dust"); m.use_nodes = True; m.node_tree.nodes.clear(); q = Net(m); v = q.n("ShaderNodeVolumePrincipled"); den = q.n("ShaderNodeAttribute", attribute_name="density").outputs["Fac"]
        for k, x in (("Color", (*color, 1)), ("Emission Color", (*glow, 1)), ("Density", .85 / scale), ("Anisotropy", .58)): v.inputs[k].default_value = x
        q.link(q.math("MULTIPLY", den, light / scale), v.inputs["Emission Strength"]); q.link(v.outputs[0], q.n("ShaderNodeOutputMaterial").inputs["Volume"])      # Blender's own emission ignores the density: without the product the box glows
        s.cloud = bpy.data.volumes.new("Dust"); s.cloud.materials.append(m); s.cloud.render.space = "WORLD"; s.cloud.render.step_size = 0; put(bpy.data.objects.new("Dust", s.cloud)); s.grit = mats.principled("Grain", grain, .8 - .7 * (shine > 0), emit=grain, strength=shine, trans=.6 * (shine > 0), ior=1.33)

    @staticmethod
    def _parcels(emit, k, r, grains):
        rows = []
        def add(born, at, v, drag=.5, weight=1., size=.2, grow=.7, life=2.5): n = len(born); rows.append(np.column_stack([born, at, v, *(np.broadcast_to(q, n) for q in (drag, weight, size, grow, life))]))
        emit(add, lambda n: int(n * k), r); E = np.concatenate(rows); E[:, 11] *= r.uniform(.7, 1.45, len(E))
        if grains: E[:, 7] *= r.uniform(2.2, 5.5, len(E)); E[:, 4:7] *= r.uniform(.8, 1.35, len(E))[:, None]
        return E

    def fly(s, E, t, settle=.16, turb=1.):
        """Where everything is at time t. In a loop, what was born at the end of the lap before is still in the air."""
        got = []
        for lap in (0, s.lap) if s.lap else (0,):
            a = t + lap - E[:, 0]; k = (a > 0) & (a < E[:, 11])
            if s.lap: k &= (E[:, 0] > s.lap - 5) if lap else (E[:, 0] >= 0)
            got.append((E[k], a[k]))
        Q, a = (np.concatenate([g[i] for g in got]) for i in (0, 1)); drag = Q[:, 7]; u = s.wind + np.array([0, 0, -9.8 * settle]) * drag[:, None]; e = np.exp(-a / drag)[:, None]; x = Q[:, 1:4] + u * a[:, None] + drag[:, None] * (Q[:, 4:7] - u) * (1 - e); v = u + (Q[:, 4:7] - u) * e
        h = Q[:, 0] * 91.7; amp = (turb * .55 * np.minimum(a, 2.) ** 1.2)[:, None]; x += amp * np.stack([np.sin(h + x[:, 1] * .9 + a * 2.1), np.sin(h * 1.7 + x[:, 0] * .5 + a * 1.7), .55 * np.sin(h * 2.3 + x[:, 0] * .7 + a * 2.4) + .35], 1); return x, v, Q, a

    def density(s, t):
        x, v, Q, a = s.fly(s.soft, t); lo, h, n = s.lo, s.h, s.n; D = np.zeros(n, np.float32); size = Q[:, 9] + Q[:, 10] * a; w = Q[:, 8] * np.clip(a / (.06 * s.scale), 0, 1) * np.clip((Q[:, 11] - a) / (Q[:, 11] * .75), 0, 1) ** 2; x[:, 2] = np.maximum(x[:, 2], lo[2] + .08 + size * .25)
        for a0, a1 in ((0, .4), (.4, .7), (.7, 1.1), (1.1, 1.7), (1.7, 2.6), (2.6, 12)):      # parcels of about one size are laid into the grid together and blurred together
            k = (size >= a0 * s.scale) & (size < a1 * s.scale)
            if not k.any(): continue
            q = (x[k] - lo) / h - .5; i = np.floor(q).astype(int); f = q - i; G = np.zeros(n.prod(), np.float32); r = max(1, int(round(float(np.mean(size[k])) / h * .78)))
            for c in range(8): b = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); j = i + b; ok = ((j >= 0) & (j < n)).all(1); G += np.bincount(np.ravel_multi_index(j[ok].T, n), (np.prod(np.where(b, f, 1 - f), 1) * w[k])[ok], n.prod()).astype(np.float32)
            G = G.reshape(n)
            for ax in range(3):
                for _ in range(3): pad = [(0, 0)] * 3; pad[ax] = (r + 1, r); c = np.cumsum(np.pad(G, pad, mode="edge" if ax == 2 else "constant"), axis=ax, dtype=np.float64); m = 2 * r + 1; hi, low = [slice(None)] * 3, [slice(None)] * 3; hi[ax] = slice(m, None); low[ax] = slice(0, -m); G = ((c[tuple(hi)] - c[tuple(low)]) / m).astype(np.float32)
            D += G * (s.scale / h) ** 3
        X, Y, Z = (np.arange(n[i]) * h + o for i, o in enumerate((lo[0] - s.wind[0] * .80 * t, 0, -.5 * t))); L = s.noise.shape[0]; idx = lambda c, p: np.floor(c / (p * s.scale) * L).astype(int) % L; big = s.noise[np.ix_(idx(X, 9.6), idx(Y, 9.6), idx(Z, 9.6))]; tear = np.clip(.15 + 1.25 * big + .75 * s.noise[np.ix_(idx(X + 3, 3.7), idx(Y, 3.7), idx(Z, 3.7))], 0, 3) ** 1.3; D *= 1 + s.clump * (tear - 1); D = np.maximum(s.most * (1 - np.exp(-D * s.thick)) - .02 * s.clump, 0)
        for i in range(3): c = (np.arange(n[i]) + .5) * h; D *= np.clip(np.minimum(c / max(s.fade[i][0], 1e-3), (n[i] * h - c) / max(s.fade[i][1], 1e-3)), 0, 1).reshape([-1 if q == i else 1 for q in range(3)])
        if s.veil and s.veil(t) > .001: D += s.veil(t) * .42 * np.clip(.5 + .9 * big, .1, 3) * np.exp(-np.arange(n[2]) * h / 9)[None, None]
        return np.where(D < .004 * s.clump + .0005, 0, D).astype(np.float32)

    def at(s, t):
        """Puts up the cloud and the grains of time t."""
        import openvdb
        D = s.density(t); g = openvdb.FloatGrid(); g.copyFromArray(D, tolerance=1e-4); g.name = "density"; g.gridClass = openvdb.GridClass.FOG_VOLUME; g.transform = openvdb.createLinearTransform([[s.h, 0, 0, 0], [0, s.h, 0, 0], [0, 0, s.h, 0], [*(s.lo + s.h / 2), 1]]); os.makedirs(CACHE, exist_ok=True); old, s.file = getattr(s, "file", None), os.path.join(CACHE, f"dust-{os.getpid()}-{id(s)}-{round(t * FPS):05d}.vdb"); openvdb.write(s.file, grids=[g]); s.cloud.filepath = s.file
        if old and old != s.file:
            try: os.remove(old)
            except OSError: pass
        x, v, Q, a = s.fly(s.grains, t, 1., .35); k = x[:, 2] > s.lo[2]; x, v, size = x[k], v[k], Q[k, 12] * np.clip(a[k] / .05, .2, 1)
        if s.eye: size = size * np.clip(np.linalg.norm(x - np.asarray(s.eye(t)), axis=1) / 5.5, .18, 1)
        if s.flying: data = s.flying.data; bpy.data.objects.remove(s.flying); bpy.data.pointclouds.remove(data); s.flying = None
        if not len(x) or not s.gritty: return
        c = bpy.data.pointclouds.new("Grit"); c.resize(len(x)); c.attributes["position"].data.foreach_set("vector", x.astype(np.float32).ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", size.astype(np.float32)); c.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel()); c.materials.append(s.grit); s.flying = put(bpy.data.objects.new("Grit", c))
