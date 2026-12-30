"""A street at night in the rain: wet asphalt, lit windows, neon, lamps that slide over the paint. It repeats every BLOCK metres, so a drive of a whole number of blocks is a loop.

    c = City(n, run=lambda t: 12 * t); Rain(n, run=lambda t: 12 * t, eye=..., loop=T)          # the hero drives along +x at y = 0; walls stand at y = +-11
    c.haze(m)                                                                                  # for every material you add: the wet air of the street
    town.town(c); town.parked(c); town.passers(c, 12, n)                                       # town.py: shops, signs with words, wires, cars, people. Without it the houses are bare: far away or out of focus"""
from air import *
import mats
BLOCK = 72.0
NEON = ((1, .10, .42), (.05, .62, 1), (1, .38, .06), (.45, .16, 1), (.10, 1, .62))


class City(World):
    def __init__(s, n, run=None, hour="rain", first=0, seed=5, blocks=(-3, 7), lamps=140, wet=.62, width=11., signs=0, thick=.0125):
        """wet: how much of the road is under water, 0 to 1. signs: bare neon tubes a block. lamps: watts of a street lamp. thick: how soon the wet air closes; hour "rain" is a town under low cloud, "night" has a moon and stars."""
        super().__init__(hour, power=.35); s.thick, s.houses = thick, []; r = random.Random(seed); s.road = s._road(wet); g = 700.; mesh("Road", [(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [(0, 1, 2, 3)], []).data.materials.append(s.road); s.street = put(bpy.data.objects.new("Street", None)); s.moving.append(s.street)
        mat("kerb", (.05, .05, .055), .35, bump=.2, grain=6); mat("pole", (.02, .02, .022), .35, .6); mat("lit", (0, 0, 0), emit=(1, .74, .42), power=15); walls = [s._wall(i, r) for i in range(4)]
        for i, c in enumerate(NEON): mat(f"neon{i}", (0, 0, 0), emit=c, power=26)
        one, glow = Boxes(), Boxes(); houses = [Boxes() for _ in walls]
        for side in (-1, 1):
            one.add(at(BLOCK / 2, side * (width - 2.0), .07), (BLOCK, 4.0, .14), 0); x = 0
            while x < BLOCK - .01:
                w = min(r.choice((9, 12, 15, 18)), BLOCK - x); w = BLOCK - x if BLOCK - x - w < 7 else w; h = r.uniform(12, 46); k = r.randrange(4); y = width + r.uniform(0, 1.2); houses[k].add(at(x + w / 2, side * (y + 7), h / 2), (w - .1, 14, h)); s.houses.append((side, x, w, h, k, y)); x += w
            for k in range(signs // 2):      # signs hang out over the pavement or run along the wall
                x, z, c = r.uniform(2, BLOCK - 2), r.uniform(3.0, 9.5), r.randrange(len(NEON)); y = side * (width - .25)
                if r.random() < .5:
                    w, h = r.uniform(.7, 1.1), r.uniform(1.8, 4.4)
                    for a, b in (((x - w / 2, z), (x + w / 2, z)), ((x - w / 2, z + h), (x + w / 2, z + h)), ((x - w / 2, z), (x - w / 2, z + h)), ((x + w / 2, z), (x + w / 2, z + h))): glow.rod((a[0], y, a[1]), (b[0], y, b[1]), .07, c)
                    for q in range(int(h / .6)): glow.rod((x - w * .28, y, z + .4 + q * .55), (x + w * r.uniform(-.1, .28), y, z + .4 + q * .55), .06, (c + 1) % len(NEON))
                else: glow.rod((x, y, z), (x + r.uniform(3, 8), y, z), .08, c)
            for k in range(3): x = 12 + 24 * k; y = side * (width - 3.6); one.rod((x, y, 0), (x, y, 7.4), .13, 1); one.rod((x, y, 7.4), (x, y - side * 2.2, 7.6), .10, 1); one.add(at(x, y - side * 2.0, 7.54), (.32, .95, .05), 2)
        parts = [one.make("Street", ["kerb", "pole", "lit"]), glow.make("Neon", [f"neon{i}" for i in range(len(NEON))]), *(h.make("Houses", m) for h, m in zip(houses, walls))]
        spots = [(x, sd * (width - 5.6), 7.4, (1, .70, .38), lamps, (.9, .4)) for sd in (-1, 1) for x in (12, 36, 60)]
        if signs: spots += [(r.uniform(4, BLOCK - 4), sd * (width - .6), r.uniform(3, 6), NEON[r.randrange(len(NEON))], lamps * .9, (2.4, 2.4)) for sd in (-1, 1) for _ in range(3)]
        for b in range(*blocks):
            for p in parts:
                if p: o = put(bpy.data.objects.new(p.name, p.data)); o.parent = s.street; o.location = (b * BLOCK, 0, 0)
            for x, y, z, c, w, size in spots:
                l = bpy.data.lights.new("Lamp", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy, l.color = w, c; o = put(bpy.data.objects.new("Lamp", l)); o.location = (b * BLOCK + x, y, z); o.rotation_euler = (Vector((0, -y * .7, -4)) if size[0] > 2 else Vector((0, 0, -1))).to_track_quat("-Z", "Y").to_euler(); o.parent = s.street; o.visible_camera = False
        for p in parts:
            if p: bpy.data.objects.remove(p)
        for name in ("kerb", "pole", "lit", *walls, *(f"neon{i}" for i in range(len(NEON)))): s.haze(M[name])
        s.haze(s.road); s.slide(run, n, first, [s.road])

    def haze(s, m): return s.fog(m, s.thick, 1.45)

    def _road(s, wet):
        m = mats.principled("Asphalt", (.020, .021, .024), .5); x, pos, off = s.under(m); b = m.node_tree.nodes["Principled BSDF"]; tex = lambda k, d=4., q=.55: x.n("ShaderNodeTexNoise", x.v("MULTIPLY", off, k), None, 1., d, q); sp = x.n("ShaderNodeSeparateXYZ", off, out=None)
        # the pattern has to close with the block: noise on a circle of its length instead of along a line
        turn = x.m("MULTIPLY", sp.outputs[0], 2 * pi / BLOCK); ring = lambda k: x.n("ShaderNodeCombineXYZ", x.m("MULTIPLY", x.m("COSINE", turn), BLOCK / 2 / pi * k), x.m("MULTIPLY", x.m("SINE", turn), BLOCK / 2 / pi * k), x.m("MULTIPLY", sp.outputs[1], k)); pools = x.n("ShaderNodeTexNoise", ring(.22), None, 1., 3., .55); grit = x.n("ShaderNodeTexNoise", ring(16.), None, 1., 3., .6)
        pool = x.n("ShaderNodeMapRange", pools, .66 - .30 * wet, .74 - .30 * wet); line = x.m("LESS_THAN", x.m("ABSOLUTE", x.m("SUBTRACT", x.m("ABSOLUTE", sp.outputs[1]), 2.1)), .075); dash = x.m("LESS_THAN", x.m("FLOORED_MODULO", sp.outputs[0], 9.), 4.2); paint = x.m("MULTIPLY", x.m("MULTIPLY", line, dash), x.n("ShaderNodeMapRange", grit, .35, .5))
        x.put(b.inputs["Base Color"], x.mix(paint, x.mix(pool, (.026, .027, .030, 1), (.010, .011, .013, 1)), (.55, .54, .50, 1))); x.put(b.inputs["Roughness"], x.n("ShaderNodeMapRange", pool, 0., 1., .34, .025)); bp = x.n("ShaderNodeBump", out=None); bp.inputs["Distance"].default_value = .012; x.put(bp.inputs["Strength"], x.n("ShaderNodeMapRange", pool, 0., 1., .55, .03)); x.put(bp.inputs["Height"], grit); x.put(b.inputs["Normal"], bp.outputs[0]); return m

    def _wall(s, i, r):
        """A front with windows; some of them are lit, no two alike."""
        name = f"wall{i}"; m = mat(name, ((.045, .040, .038), (.030, .034, .040), (.060, .046, .036), (.022, .022, .026))[i], .7); x = Graph(m.node_tree); b = m.node_tree.nodes["Principled BSDF"]; sp = x.n("ShaderNodeSeparateXYZ", x.n("ShaderNodeTexCoord", out=None).outputs["Object"], out=None); w, h = ((2.4, 3.3), (1.7, 3.0), (3.2, 3.6), (1.35, 3.2))[i]
        n = x.n("ShaderNodeSeparateXYZ", x.n("ShaderNodeNewGeometry", out=None).outputs["True Normal"], out=None); end = x.m("GREATER_THAN", x.m("ABSOLUTE", n.outputs[0]), .5); u, v = x.m("DIVIDE", x.m("ADD", sp.outputs[0], x.m("MULTIPLY", sp.outputs[1], end)), w), x.m("DIVIDE", sp.outputs[2], h); fu, fv = x.m("FRACT", u), x.m("FRACT", v); inside = x.m("MULTIPLY", x.m("LESS_THAN", x.m("ABSOLUTE", x.m("SUBTRACT", fu, .5)), .33), x.m("LESS_THAN", x.m("ABSOLUTE", x.m("SUBTRACT", fv, .52)), .30)); inside = x.m("MULTIPLY", inside, x.m("LESS_THAN", x.m("ABSOLUTE", n.outputs[2]), .5)); bar = x.m("GREATER_THAN", x.m("ABSOLUTE", x.m("SUBTRACT", fu, .5)), .018); inside = x.m("MULTIPLY", inside, bar); room = x.n("ShaderNodeTexWhiteNoise", x.n("ShaderNodeCombineXYZ", x.m("FLOOR", u), x.m("FLOOR", v), float(i)), out=None)
        on = x.m("MULTIPLY", inside, x.m("GREATER_THAN", room.outputs["Value"], .76)); x.put(b.inputs["Emission Color"], x.ramp(room.outputs["Color"], [(0, (1, .52, .20)), (.6, (1, .74, .42)), (1, (.55, .75, 1))])); x.put(b.inputs["Emission Strength"], x.m("MULTIPLY", on, x.m("ADD", .12, x.m("MULTIPLY", x.m("POWER", x.m("FRACT", x.m("MULTIPLY", room.outputs["Value"], 37.)), 2.), .95)))); x.put(b.inputs["Roughness"], x.n("ShaderNodeMapRange", inside, 0., 1., .75, .08)); m.cycles.emission_sampling = "NONE"; return name


class Rain:
    """Falling water round the camera; the shutter draws it out into streaks. eye(t): where the camera is. lean, drift: the wind along the street and across it, metres a second.
    loop: seconds after which it must fall exactly as at the start; the box then grows or shrinks a little until whole ones fit."""
    def __init__(s, n, eye, run=None, count=26000, box=(26., 18., 12.), speed=9., size=.0055, lean=.6, drift=.15, seed=4, loop=0):
        s.eye, s.run, s.box, s.v, s.p = eye, run or (lambda t: 0.), np.array(box), np.array([-lean, drift, -speed]), np.random.default_rng(seed).random((count, 3))
        if loop: way = s.v * loop - [s.run(loop) - s.run(0), 0, 0]; laps = np.round(np.abs(way) / s.box); s.v[1:] *= laps[1:] > 0; s.box = np.where(laps > 0, np.abs(way) / np.maximum(laps, 1), s.box)
        s.size, s.o = size * np.random.default_rng(seed + 1).uniform(.6, 1.5, count).astype(np.float32), None; m = s.m = bpy.data.materials.new("Rain"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        for k, v in (("Base Color", (.8, .85, .9, 1)), ("Roughness", .05), ("IOR", 1.33), ("Transmission Weight", .85), ("Emission Color", (.7, .8, 1, 1)), ("Emission Strength", .10)): b.inputs[k].default_value = v
        each_frame(s.at)

    def at(s, t):
        e = np.asarray(s.eye(t), float); back = np.array([(s.run(t + .01) - s.run(t - .01)) / .02, 0, 0]); x = s.p * s.box + s.v * t - np.array([s.run(t), 0, 0]); lo = e - s.box * (.5, .5, .35); x = lo + (x - lo) % s.box; k = (x[:, 2] > 0) & (np.linalg.norm(x - e, axis=1) > .5)
        if s.o: old = s.o.data; bpy.data.objects.remove(s.o); bpy.data.pointclouds.remove(old)
        c = bpy.data.pointclouds.new("Rain"); c.resize(int(k.sum())); c.attributes["position"].data.foreach_set("vector", x[k].astype(np.float32).ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", s.size[k]); c.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.broadcast_to(s.v - back, (int(k.sum()), 3)).astype(np.float32).ravel()); c.materials.append(s.m); s.o = put(bpy.data.objects.new("Rain", c))
