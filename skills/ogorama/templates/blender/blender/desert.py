"""A desert that goes on for ever, at any hour of air.py. One world for all shots:

    d = Desert(n, run=lambda t: 22 * t)          # run(t): metres the ground has slid back under a hero who stays at the origin; leave it out when the hero really drives
    d.fog(material)                              # far things fade into the sky behind them: give it to every large thing you add
    d.heap("ridge", X, Y, H)                     # thrown-up sand in the same material: numpy grids of x, y and height
"""
from air import *
import mats
from surf import Mesh, ellipsoid, to_object

class Desert(World):
    low = True

    def __init__(s, n, run=None, hour="dusk", first=0, seed=4, dunes=True, stones=330, ruts=.30):
        """hour: "afterglow", "dusk", "day" or "night" (air.py). ruts: how clear the tyre tracks are."""
        super().__init__(hour)
        s.sand = s._sand(ruts); g = 2600.; to_object("Ground", Mesh([(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [(0, 1, 2, 3)]), s.sand, smooth=False)
        if dunes: s.moving.append(s._dunes(s.fog(mats.principled("Dune", (.20, .13, .085), .95), .0030, 1.1, .97), seed))
        if stones: s.moving.append(s._stones(s.fog(mats.principled("Rock", (.09, .065, .05), .9)), stones, seed + 4))
        s.slide(run, n, first, [s.sand])

    def heap(s, name, X, Y, H):
        a, b = X.shape; return to_object(name, Mesh(np.stack([X, Y, H - .015], -1).reshape(-1, 3), [(i*b + j, (i+1)*b + j, (i+1)*b + j + 1, i*b + j + 1) for i in range(a - 1) for j in range(b - 1)]), s.sand)

    def _sand(s, ruts):
        m = mats.principled("Sand", (.3, .2, .13), .9); x, pos, off = s.under(m); b = m.node_tree.nodes["Principled BSDF"]
        tex = lambda scale, detail=4., rough=.55: x.n("ShaderNodeTexNoise", x.v("MULTIPLY", off, scale), None, 1., detail, rough)
        big, mid, fine, grit = tex((.022, .055, .1)), tex((.30, .62, .3), 5., .6), tex((1.35, 5.2, 1.), 5., .68), tex((3.4, 21., 1.), 3., .7); c = x.ramp(big, [(.32, (.150, .098, .066)), (.68, (.265, .175, .112))]); c = x.mix(x.m("MULTIPLY", x.n("ShaderNodeMapRange", mid, .40, .66), .55), c, (.105, .072, .052, 1)); c = x.mix(x.m("MULTIPLY", x.n("ShaderNodeMapRange", fine, .45, .75), .22), c, (.36, .25, .165, 1))
        sp = x.n("ShaderNodeSeparateXYZ", pos, out=None); wander = x.m("MULTIPLY", x.m("SUBTRACT", tex((.010, 0., 0.), 1.), .5), 5.); lane = x.m("PINGPONG", x.m("ADD", sp.outputs[1], wander), 2.4); rut = x.n("ShaderNodeMapRange", x.m("ABSOLUTE", x.m("SUBTRACT", lane, .85)), .10, .24); c = x.mix(x.m("MULTIPLY", x.m("SUBTRACT", 1., rut), ruts), c, (.075, .052, .040, 1)); x.put(b.inputs["Base Color"], x.n("ShaderNodeHueSaturation", None, 1 - s.hour.get("grey", 0), None, None, c))
        bp = x.n("ShaderNodeBump", out=None); bp.inputs["Strength"].default_value = .34; bp.inputs["Distance"].default_value = .09; x.put(bp.inputs["Height"], x.m("ADD", x.m("MULTIPLY", mid, .55), x.m("ADD", x.m("MULTIPLY", fine, .30), x.m("ADD", x.m("MULTIPLY", grit, .10), x.m("MULTIPLY", rut, .35 if ruts else 0))))); x.put(b.inputs["Normal"], bp.outputs[0]); return s.fog(m)

    def _dunes(s, m, seed):
        r = np.random.default_rng(seed); xs = np.linspace(-1500, 1900, 900); o = Mesh(); L = len(xs)
        for d, top, _ in ((230, 9, 0), (420, 26, 0), (760, 62, 0)):
            ph = r.uniform(0, 6.28, 40); fr = 2 ** r.uniform(-1.2, 3.2, 40) / 420; y = sum(np.sin(xs * f + p) / (1 + f * 420) for f, p in zip(fr, ph)); y = (y - y.min()) / (y.max() - y.min()); z = top * (.18 + .82 * y ** 1.5)
            for side in (1, -1): rows = [(d - top * 4, -.5), (d - top * .9, z * .62), (d, z), (d + top * 3, -.5)]; o.add(Mesh(np.concatenate([np.stack([xs, np.full(L, side * a), np.broadcast_to(b, L)], 1) for a, b in rows]), [(a*L + i, a*L + i + 1, (a+1)*L + i + 1, (a+1)*L + i) for a in range(3) for i in range(L - 1)]))
        return to_object("Dunes", o, m)

    def _stones(s, m, count, seed):
        r = np.random.default_rng(seed); o = Mesh()
        for _ in range(count): k = r.uniform(.08, .5) * (1 if r.random() < .9 else 2.2); y = r.choice([1, 1, -1]) * (13 + r.exponential(26)); e = ellipsoid((0, 0, 0), (k * r.uniform(.8, 1.7), k * r.uniform(.8, 1.5), k * r.uniform(.45, .9)), 14, 9); q = e.v / k; e.v *= (1 + .22 * np.sin(q[:, :1] * 3.1 + r.uniform(0, 6)) * np.cos(q[:, 1:2] * 2.7 + r.uniform(0, 6)) + .10 * np.sin(q[:, 2:] * 6 + r.uniform(0, 6))); o.add(e.moved((r.uniform(-90, 420), y, k * .1)))
        return to_object("Rocks", o, m)
