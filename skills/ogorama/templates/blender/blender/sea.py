"""The open sea, at any hour of air.py.

    s = Sea(n, run=lambda t: 14 * t, waves=1.1)          # run(t): metres the water has slid back under a hero who stays at the origin
    s.height(x, y, t)                                    # roughly how high the water stands there, for what floats or breaks through it
    s.spray(add, many, r, at=1.2, where=(0, 0), force=1) # inside an emit() for dust.Dust: the crown of water something throws up as it goes through
    Dust(emit, lo, hi, **s.dust)                         # what the air gives back is water here, not sand"""
from air import *
import mats
from dust import when
SPRAY = dict(color=(.92, .95, .97), grain=(.85, .90, .92), shine=.35)


class Sea(World):
    def __init__(s, n, run=None, hour="dusk", first=0, waves=1.0, pace=1.0, color=(.006, .055, .072), seed=2, size=64.):
        """waves: height in metres. pace: how fast they move; 1 is real for waves of this size."""
        super().__init__(hour); m = mats.principled("Water", color, .11, ior=1.33, emit=color, strength=HOURS[hour]["water"]); s.dust = {**s.dust, **SPRAY}; x = Graph(m.node_tree); b = m.node_tree.nodes["Principled BSDF"]; foam = x.n("ShaderNodeAttribute", out=None, attribute_name="foam").outputs["Fac"]
        x, pos, off = s.under(m); fine = x.n("ShaderNodeTexNoise", x.v("MULTIPLY", off, (1.3, 2.6, 1.)), None, 1., 5., .60); lace = x.n("ShaderNodeTexNoise", x.v("MULTIPLY", off, (1.6, 1.6, 1.)), None, 1., 5., .7); white = x.m("MULTIPLY", x.n("ShaderNodeMapRange", foam, 1.1, 2.2), x.n("ShaderNodeMapRange", lace, .44, .60))
        x.put(b.inputs["Base Color"], x.mix(white, (*color, 1), (.62, .68, .70, 1))); x.put(b.inputs["Roughness"], x.n("ShaderNodeMapRange", white, 0., 1., .11, .7)); bp = x.n("ShaderNodeBump", out=None); bp.inputs["Strength"].default_value = .40; bp.inputs["Distance"].default_value = .12; x.put(bp.inputs["Height"], fine); x.put(b.inputs["Normal"], bp.outputs[0]); s.water = s.fog(m, .0026, 1.2)
        o = mesh("Sea", [(0, 0, 0)], [], []); o.data.materials.append(m); q = o.modifiers.new("waves", "OCEAN"); q.geometry_mode = "GENERATE"; q.repeat_x, q.repeat_y = 6 + math.ceil((run(n / FPS) if run else 0) / size), 7; q.resolution = q.viewport_resolution = 14; q.spatial_size = int(size); q.wave_scale = waves; q.wave_scale_min = .01; q.choppiness = 1.15; q.wind_velocity = 11; q.wave_alignment = .35; q.damping = .3; q.random_seed = seed; q.use_foam = True; q.foam_layer_name = "foam"; q.foam_coverage = .12; q.use_normals = False
        vary(q, "time", lambda t: 3 + pace * t, n, first); o.location = (-2 * size, -3 * size, 0); o.cycles.use_motion_blur = True; s.sheet = o; g = 5000.; far = mesh("Far sea", [(-g, -g, -waves * .9), (g, -g, -waves * .9), (g, g, -waves * .9), (-g, g, -waves * .9)], [(0, 1, 2, 3)], []); far.data.materials.append(m)
        s.waves, s.run = waves, run or (lambda t: 0.)
        if run: s.slide(run, n, first, [m]); vary(o, "location", lambda t: -2 * size - run(t), n, first, 0)

    def height(s, x, y, t): return s.waves * .35 * np.sin(.35 * (np.asarray(x) + s.run(t)) + .9 * t) * np.cos(.22 * np.asarray(y) + .4 * t)

    def spray(s, add, many, r, at, where=(0., 0.), force=1., size=2.2, count=16000):
        n = many(count); a = r.uniform(0, 2 * pi, n); d = size * np.sqrt(r.uniform(.5, 1, n)); q = r.random(n); born = at + r.exponential(.10, n); u = np.column_stack
        add(born, u([where[0] + d * np.cos(a), where[1] + d * np.sin(a), r.uniform(-.2, .3, n)]), u([np.cos(a) * (1 + 5 * q), np.sin(a) * (1 + 5 * q), 2 + 11 * r.random(n) ** 1.8]) * force, r.uniform(.8, 2.2, n), .55, .10, .30, 2.0)


