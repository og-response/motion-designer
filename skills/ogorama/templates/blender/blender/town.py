"""What makes the bare blocks of city.py a street somebody lives in: ledges, pipes, balconies, shops with their signs, wires, parked cars, people; and the water that is not rain: splashes on the road, strings of drops under something that has come out of the wet.

    c = City(n, run=run); town(c); parked(c); passers(c, V, n); ripples(c.road, T, n)
    splashes(rain.m, eye, V, T); strings(rain.m, spine, size, V, T, eye)                  # eye(t): the camera; spine as in kit.follow
    town(c, words=(("АПТЕКА", (.05, 1, .3)), ...))                                        # the signs in the language of the place"""
from kit import *
from air import Graph
from city import BLOCK
FLOOR = (3.3, 3.0, 3.6, 3.2)                          # the height of a floor on each of City's four walls
WORDS = (("PHARMACY", (.05, 1, .30)), ("GROCERY", (1, .80, .55)), ("BAR", (1, .06, .05)), ("COFFEE", (1, .55, .22)), ("FLOWERS", (1, .30, .55)), ("24 HOURS", (.35, .62, 1)), ("REPAIR", (1, .72, .30)), ("BOOKS", (.85, .90, 1)))


def shop(name, color, power):
    """A lit window with things standing in it."""
    m = mat(name, (.01, .01, .01), .08); x = Graph(m.node_tree); b = m.node_tree.nodes["Principled BSDF"]; p = x.n("ShaderNodeTexCoord", out=None).outputs["Object"]; q = x.n("ShaderNodeTexVoronoi", x.v("MULTIPLY", p, (3.4, 3.4, 2.3)), None, 1., out=None, distance="CHEBYCHEV"); q.inputs["Randomness"].default_value = .35; high = x.n("ShaderNodeSeparateXYZ", p, out=None).outputs[2]; n = x.n("ShaderNodeTexNoise", x.v("MULTIPLY", p, (.8, .8, .5)), None, 1., 2.)
    v = x.m("MULTIPLY", x.n("ShaderNodeMapRange", x.n("ShaderNodeSeparateXYZ", q.outputs["Color"], out=None).outputs[0], 0., 1., .10, 1.), x.n("ShaderNodeMapRange", n, .35, .65, .45, 1.)); v = x.m("ADD", x.m("MULTIPLY", v, .75), x.n("ShaderNodeMapRange", high, 2.2, 3.0, 0., .8)); b.inputs["Emission Color"].default_value = (*color, 1); x.put(b.inputs["Emission Strength"], x.m("MULTIPLY", v, power)); m.cycles.emission_sampling = "NONE"; return name


def town(c, seed=5, blocks=(-4, 3), words=WORDS):
    """Dresses the houses of a City: ledges, pipes, balconies, shops with their light, signs with words, wires across the street."""
    r = random.Random(seed + 100); B = Boxes(); face = []; lights = []; names = ["stone", "dark", "shopw", "shopc", "steel"]
    mat("stone", (.050, .046, .043), .55, bump=.25, grain=5); mat("dark", (.008, .008, .009), .4); mat("steel", (.05, .05, .055), .35, .7); shop("shopw", (1, .62, .32), 2.6); shop("shopc", (.72, .86, 1), 2.0); words = list(words); r.shuffle(words); used = 0
    for side, x, w, h, k, y in c.houses:
        f = FLOOR[k]; out = lambda d: side * (y - d); mid = x + w / 2
        for u in (x + .18, x + w - .18): B.add(at(u, out(.10), h / 2 + 2), (.30, .28, h - 4), 0)
        B.add(at(mid, out(.28), h - .3), (w - .1, .7, .6), 0); B.add(at(mid, out(.20), 4.15), (w - .1, .55, .35), 0)
        for q in range(2, int(h / f)):
            if (q + k) % 3 == 0: B.add(at(mid, out(.10), q * f), (w - .5, .30, .16), 0)
        B.rod((x + .55, out(.12), 0), (x + .55, out(.12), h - .6), .11, 4)
        for q in range(int(w / 2.6)):      # boxes of air conditioners, and balconies on two of the walls
            z = f * r.randrange(2, max(3, int(h / f))) + .10; u = x + 1.4 + r.random() * (w - 2.8)
            if k in (1, 2) and r.random() < .55:
                B.add(at(u, out(.50), z), (2.7, 1.1, .14), 0); B.add(at(u, out(1.02), z + 1.0), (2.7, .05, .06), 4)
                for e in range(10): B.rod((u - 1.33 + e * .295, out(1.02), z), (u - 1.33 + e * .295, out(1.02), z + 1.0), .025, 4)
            else: B.add(at(u, out(.24), z + .32), (.85, .38, .58), 4); B.add(at(u + .12, out(.44), z + .32), (.46, .02, .46), 1)
        u = x + .9; B.add(at(mid, out(.06), 1.95), (w - .5, .10, 3.9), 1)      # the ground floor: panes, doors, dark shutters
        while u < x + w - 2.2:
            p = min(r.uniform(2.2, 3.6), x + w - .7 - u); lit = r.random()
            if lit < .62: B.add(at(u + p / 2, out(.13), 1.85), (p - .22, .04, 2.5), 2 if lit < .42 else 3); lights.append((u + p / 2, side * (y - .5), 2.0, (1, .66, .38) if lit < .42 else (.74, .87, 1), 45, side)); B.rod((u + p * .5, out(.17), .6), (u + p * .5, out(.17), 3.1), .05, 1)
            if lit < .5: B.add(at(u + p / 2, out(.62), 3.25) @ Matrix.Rotation(radians(side * 24), 4, "X"), (p, 1.15, .05), 1)
            u += p + .35
        if used < len(words) and (side > 0 or r.random() < .6):      # a sign that stands out over the pavement, and its light
            word, color = words[used]; used += 1; high = .62; long = min(2.0, .52 * len(word) * high + .3); u, z = x + w * r.uniform(.25, .75), r.uniform(4.9, 6.3); yy = side * (y - .55 - long / 2); B.add(at(u, yy, z), (.22, long + .15, high + .30), 1); B.rod((u, side * y, z + .55), (u, side * (y - .55 - long), z + .55), .05, 4); face.append((word, color, u + .125, yy, z, long, high)); lights.append((u + .9, yy, z - .1, color, 34, 0))
    for x, z in ((6, 7.9), (21, 8.1), (30, 7.7), (47, 8.0), (66, 7.8)):      # wires across, under whatever swims there
        y0 = 11.6; pts = [(x + 1.6 * q / 12, -y0 + 2 * y0 * q / 12, z - .55 * (1 - (q / 6 - 1) ** 2)) for q in range(13)]
        for a, b in zip(pts, pts[1:]): B.rod(a, b, .026, 1)
    base = B.make("Town", names); signs = []
    for i, (word, color, *_) in enumerate(face): mat(f"sign{i}", (0, 0, 0), emit=color, power=9); signs.append(word_mesh(word, face[i][5], face[i][6], f"sign{i}"))
    for b in range(*blocks):
        o = put(bpy.data.objects.new("Town", base.data)); o.parent = c.street; o.location = (b * BLOCK, 0, 0)
        for me, (_, _, x, y, z, _, _) in zip(signs, face): o = put(bpy.data.objects.new("Sign", me)); o.parent = c.street; o.matrix_local = Matrix.Translation((b * BLOCK + x, y, z)) @ Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4()
        for x, y, z, color, watts, side in lights: l = bpy.data.lights.new("Shop", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = 2.4 if side else .3, 1.8 if side else .5; l.energy, l.color = watts, color; o = put(bpy.data.objects.new("Shop", l)); o.parent = c.street; o.location = (b * BLOCK + x, y, z); o.rotation_euler = Vector((0, -side, -.25) if side else (1, 0, -.35)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = o.visible_glossy = False
    bpy.data.objects.remove(base)
    for k in (*names, *(f"sign{i}" for i in range(len(face)))): c.haze(M[k])


def parked(c, blocks=(-4, 3), seed=8, per=5):
    """Dark cars along both kerbs: the hero's own body, joined into one mesh, lamps off, in other heights and colours."""
    import mats; r = random.Random(seed); src = [o for o in model("car", text="", wing=False, driver=False, paint=(.02, .02, .02)) if o.type == "MESH"]; roots = {o for o in bpy.data.objects if o.name.startswith("Car")}; bpy.context.view_layer.update()
    V, F, I, S_, ms, n = [], [], [], [], [], 0
    for o in src:
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); w = np.array(o.matrix_world); V.append(v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); name = me.materials[0].name.split(".")[0]
        if name not in ms: ms.append(name)
        F += [tuple(n + q for q in p.vertices) for p in me.polygons]; I += [ms.index(name)] * len(me.polygons); n += len(V[-1])
    keep = {o.data.materials[0].name.split(".")[0]: o.data.materials[0] for o in src}; top = src[0]
    while top.parent: top = top.parent
    for o in [top, *top.children_recursive]: bpy.data.objects.remove(o)
    V = np.concatenate(V); off = mats.principled("Lamp off", (.10, .10, .11), .12, 0, 1.); red = mats.principled("Tail off", (.10, .004, .004), .15, 0, 1.); looks = []
    for i, (color, high) in enumerate((((.012, .013, .016), 1.0), ((.10, .10, .105), 1.20), ((.035, .006, .006), 1.13))):
        me = bpy.data.meshes.new("Parked"); me.from_pydata((V * [1, 1, high]).tolist(), [], F); p = mats.paint(f"Parked paint{i}", color)
        for k in ms: me.materials.append({"Car paint": p, "Headlamp": off, "Taillamp": red}.get(k, keep[k]))
        me.polygons.foreach_set("material_index", I); me.polygons.foreach_set("use_smooth", [True] * len(F)); looks.append(me)
    spots = [(side, 4 + k * BLOCK / per + r.uniform(-1.5, 3), r.randrange(3), r.uniform(-2.5, 2.5)) for side in (-1, 1) for k in range(per) if r.random() < .85]
    for b in range(*blocks):
        for side, x, k, a in spots: o = put(bpy.data.objects.new("Parked", looks[k])); o.parent = c.street; o.matrix_local = at(b * BLOCK + x, side * 5.85, 0, (0 if side < 0 else 180) + a)
    for m in {m for me in looks for m in me.materials}: c.haze(m)


def drops(name, m, at_):
    """at_(t) -> points, velocities, radii: a cloud of round drops made anew for each frame."""
    held = {}
    def put_up(t):
        x, v, size = at_(t); old = held.get("o")
        if old: data = old.data; bpy.data.objects.remove(old); bpy.data.pointclouds.remove(data); held["o"] = None
        if not len(x): return
        c = bpy.data.pointclouds.new(name); c.resize(len(x)); c.attributes["position"].data.foreach_set("vector", x.astype(np.float32).ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", size.astype(np.float32)); c.attributes.new("velocity", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel()); c.materials.append(m); held["o"] = put(bpy.data.objects.new(name, c))
    each_frame(put_up)


def splashes(m, eye, V, T, n=3000, life=.2, box=(19., 14.), seed=6):
    """Rain hitting the road round the camera: every drop throws up a little crown."""
    r = np.random.default_rng(seed); laps = round(T / life); P = r.random((laps, n, 2)); phase = r.random(n); a = r.uniform(0, 2 * pi, (n, 5)); out, up = r.uniform(.15, .55, (n, 5)), r.uniform(.5, 1.25, (n, 5)); size = r.uniform(.0025, .0060, (n, 5))
    def where(t):
        q = t / life + phase; k = np.floor(q).astype(int) % laps; age = (q % 1) * life; p = P[k, np.arange(n)] * box - [box[0] - 2.5, box[1] / 2]; vz = up - 9.8 * age[:, None]; v = np.stack([out * np.cos(a) - V, out * np.sin(a), vz], -1); z = up * age[:, None] - 4.9 * age[:, None] ** 2
        x = np.stack([eye(t)[0] + p[:, :1] - V * (age[:, None] - life / 2) + out * np.cos(a) * age[:, None], p[:, 1:] + out * np.sin(a) * age[:, None], z + .004], -1); k = z > 0; return x[k], v[k], size[k]
    drops("Splash", m, where)


def strings(m, spine, big, V, T, eye, n=9000, seed=7, fins=((3.6, 1.95, -1.05), (3.9, 2.1, -1.1), (3.2, 1.2, -.72))):
    """Water running off a swimming body in strings: from its belly and from the ends of its fins (metres behind the nose, to the side, up, in the model's metres)."""
    r = np.random.default_rng(seed); src = np.array([(b, s * .28 * np.sin(b * 5), -.86 * np.sin(np.clip(b / 7.5, .05, 1) * pi) ** .7) for b in np.linspace(.8, 7.6, 34) for s in (-1, 1)] + [(b, s * y, z) for b, y, z in fins for s in (-1, 1) for _ in range(5)]); i = r.integers(0, len(src), n); born = np.sort(r.uniform(0, T, n)); p = src[i] + r.normal(0, .035, (n, 3)); tail = .7; e = 1e-2
    x0 = spine(born, p[:, 0]); u = (spine(born + e, p[:, 0]) - spine(born - e, p[:, 0])) / (2 * e); x0 = x0 + big * np.column_stack([np.zeros(n), p[:, 1], p[:, 2]]); end = np.array([-V, .4, -9.]); size = r.lognormal(np.log(.014), .45, n)
    def where(t): a = ((t - born) % T)[:, None]; f = np.exp(-a / tail); x = x0 + end * a + (u - end) * tail * (1 - f); k = (x[:, 2] > 0) & (a[:, 0] < 2.6) & (np.linalg.norm(x - eye(t), axis=1) > 5); return x[k], (end + (u - end) * f)[k], size[k]
    drops("Strings", m, where)


def ripples(road, T, n):
    """The skin of the puddles trembles under the rain."""
    x = Graph(road.node_tree); b = road.node_tree.nodes["Principled BSDF"]; old = b.inputs["Normal"].links[0].from_socket; off = x.n("ShaderNodeNewGeometry", out=None).outputs["Position"]; f = x.n("ShaderNodeTexNoise", off, None, 13., 2., .5, out=None, noise_dimensions="4D"); f.inputs["Scale"].default_value = 13.; f.inputs["Detail"].default_value = 2.; w = f.inputs["W"]
    for i in range(-1, n + 2): w.default_value = i / FPS * 9.; w.keyframe_insert("default_value", frame=i)
    q = x.n("ShaderNodeBump", out=None); q.inputs["Strength"].default_value = .22; q.inputs["Distance"].default_value = .006; x.put(q.inputs["Height"], f.outputs[0]); x.put(q.inputs["Normal"], old); x.put(b.inputs["Normal"], q.outputs[0])


def passers(c, V, n, blocks=(-2, 1)):
    """Two people on the pavement who have seen it: one under an umbrella, one holding up a phone."""
    from people import Man
    mat("cloth", (.012, .012, .016), .5); mat("screen", (0, 0, 0), emit=(.75, .85, 1), power=5)
    for b in range(blocks[0], blocks[1] + 1):
        for x0, y, face, kind in ((9., 8.3, 25, "umbrella"), (40.5, 8.0, 10, "phone"), (57., -8.4, -20, "umbrella")):
            if b % 2 and kind == "phone": continue
            m = Man(f"{kind}{b}{x0}", "fan", at=lambda t, x=b * BLOCK + x0, y=y, face=face: at(x - V * t, y, .14, face), seed=int(x0), head="hood", suit=(.02, .022, .03), trim=(.03, .02, .02)); hand = dict(rhand=(.26, -.16, 1.18), lhand=(.08, .24, .92)) if kind == "umbrella" else dict(rhand=(.36, -.05, 1.66), lhand=(.34, .08, 1.62)); m.key(0., hip=(0, 0, .95), look=(7, 1.5, 7.), lean=(-7, 0, 0), **hand); m.bake(0, n)
            w = at(b * BLOCK + x0, y, .14, face)
            if kind == "umbrella":
                cover = lathe("Umbrella", [(.62 * sin(q / 8 * 1.25) / sin(1.25), .30 * (cos(q / 8 * 1.25) - cos(1.25)) / (1 - cos(1.25))) for q in range(8, -1, -1)], "cloth", n=24); rod = Boxes(); rod.rod((0, 0, -.85), (0, 0, .30), .018, 0); rod = rod.make("Rod", ["steel"])
                for o in (cover, rod): o.parent = c.street; o.matrix_local = w @ Matrix.Translation((.20, -.14, 2.02)) @ Matrix.Rotation(.12, 4, "Y")
            else: o = box("Phone", (.012, .16, .078), "screen", edge=0); o.parent = c.street; o.matrix_local = w @ Matrix.Translation((.44, .015, 1.72)) @ Matrix.Rotation(-.5, 4, "Y")
