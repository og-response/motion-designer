"""Shots modelled and moved in Blender 5, headless. scripts/blender.mjs runs this; you write shots.py next to it.

    from kit import *

    @shot(fstop=2.8)                       # also: exposure (stops), shutter (.5 of a frame), bloom, scale (percent of the full size)
    def dive(n):                           # n: how many frames the cut needs; t = frame / FPS, in seconds, starts at 0
        world()                            # your own functions: every shot builds its scene from nothing
        car = box("car", (2, 1, .6), "red")
        move(car, lambda t: Matrix.Translation((9 * t, 0, .3)), n)
        return lambda t: dict(at=(9 * t - 4, -3, 1.2), to=(9 * t, 0, .4), lens=35, shake=.4)      # the camera; also focus, roll, fstop

Metres, z up. Everything that moves is a function of t: say where it is, never "animate" it.
Ready to use beside this file: car.py, worm.py, shark.py (models), desert.py (a world), dust.py (sand in the air), people.py (figures), surf.py and mats.py (to model anything else), foley.py (its sound)."""
import bpy, glob, hashlib, importlib, json, math, os, random, subprocess, sys, time, traceback
import numpy as np
from math import sin, cos, pi, radians, sqrt, exp, atan2, asin, acos
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "cache")
FPS = 24
SHOTS, M, LIGHTS, EACH = {}, {}, [], []


def shot(**look):
    """fstop, exposure (stops), shutter, bloom, scale; also grade="dusk" (see graded), effort (share of the samples), keep (True: hold the scene in memory between frames, faster),
    scatter (how often light bounces inside smoke). exposure and effort may be functions of t."""
    def keep(fn): SHOTS[fn.__name__] = (fn, look); return fn
    return keep


def each_frame(fn, draft=False):
    """fn(t) runs before every frame is drawn: for what is computed anew each time, such as flying sand. Left out of drafts unless draft is True."""
    EACH.append((fn, draft)); return fn


# ---------- numbers
lerp = lambda a, b, t: a + (b - a) * t
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, x)))
at = lambda x=0, y=0, z=0, turn=0: Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(turn), 4, "Z")


def wob(t, seed=0, rate=1.0):
    """Smooth noise from -1 to 1: shake, sway, flicker."""
    t = t * rate + seed * 17.31; i = math.floor(t); f = t - i
    r = lambda k: (sin(k * 127.1 + seed * 311.7) * 43758.5453) % 1 * 2 - 1
    return lerp(r(i), r(i + 1), f * f * (3 - 2 * f))


# ---------- materials
def mat(name, color=(.5, .5, .5), rough=.5, metal=0, emit=None, power=0, coat=0, bump=0, grain=40):
    """A material, kept as M[name]. color: linear light, so .02 is a dark and .6 a pale one. bump and grain: a fine uneven surface; nothing real is perfectly smooth."""
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in (("Base Color", (*color, 1)), ("Roughness", rough), ("Metallic", metal), ("Coat Weight", coat)): b.inputs[k].default_value = v
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = power
    if bump:
        q = Net(m); u = q.n("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; f = q.noise(grain, 6); q.link(f, u.inputs["Height"]); q.link(u.outputs[0], b.inputs["Normal"])
        q.link(q.ramp(f, .3, .7, max(0, rough - .12), min(1, rough + .12)), b.inputs["Roughness"])
    M[name] = m
    return m


class Net:
    """Short hand for a node graph: q = Net(material); q.link(q.noise(3), q.b.inputs["Base Color"])."""
    def __init__(s, m): s.nt = getattr(m, "node_tree", None) or m; s.b = s.nt.nodes.get("Principled BSDF")
    def n(s, kind, **v):
        q = s.nt.nodes.new(kind)
        for k, x in v.items(): setattr(q, k, x)
        return q
    def link(s, a, b): s.nt.links.new(a, b)
    def math(s, op, *a, clamp=False):
        q = s.n("ShaderNodeMath", operation=op); q.use_clamp = clamp
        for i, v in enumerate(a):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: s.link(v, q.inputs[i])
        return q.outputs[0]
    def pos(s):
        if not hasattr(s, "_p"): s._p = s.n("ShaderNodeTexCoord").outputs["Object"]
        return s._p
    def noise(s, scale, detail=3, vec=None, rough=.5):
        q = s.n("ShaderNodeTexNoise")
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough)): q.inputs[k].default_value = v
        s.link(vec or s.pos(), q.inputs["Vector"]); return q.outputs[0]
    def ramp(s, f, lo, hi, a, b):
        q = s.n("ShaderNodeMapRange"); s.link(f, q.inputs[0])
        for i, v in zip((1, 2, 3, 4), (lo, hi, a, b)): q.inputs[i].default_value = v
        return q.outputs[0]
    def mix(s, f, a, b):
        q = s.n("ShaderNodeMix", data_type="RGBA"); c = [i for i in q.inputs if i.type == "RGBA"]
        if isinstance(f, (int, float)): q.inputs[0].default_value = f
        else: s.link(f, q.inputs[0])
        for k, v in zip(c, (a, b)):
            if isinstance(v, tuple): k.default_value = (*v[:3], 1)
            else: s.link(v, k)
        return [o for o in q.outputs if o.type == "RGBA"][0]


# ---------- shapes and light
def put(o, where=None):
    bpy.context.scene.collection.objects.link(o)
    if where is not None: o.matrix_world = where if isinstance(where, Matrix) else Matrix.Translation(where)
    return o


def mesh(name, verts, faces, mats, idx=None, soft=False, where=None):
    """mats: a name in M or a list of them; idx: the material of each face."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(M[m])
    if idx: me.polygons.foreach_set("material_index", idx)
    if soft: me.polygons.foreach_set("use_smooth", [True] * len(faces))
    return put(bpy.data.objects.new(name, me), where)


def bevel(o, width=.01, steps=3):
    """Every real edge catches light: give one to anything seen from near."""
    b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments, b.limit_method = width, steps, "ANGLE"; b.harden_normals = True; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); return o


class Boxes:
    """Thousands of boxes and rods in one mesh: b.add(matrix, size, which material); b.rod(a, b, thick); b.make(name, [materials])."""
    def __init__(s): s.v, s.f, s.i = [], [], []
    def add(s, where, size, k=0):
        n = len(s.v); a, b, c = (q / 2 for q in size); s.v += [where @ Vector((x, y, z)) for x in (-a, a) for y in (-b, b) for z in (-c, c)]
        s.f += [tuple(n + q for q in t) for t in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; s.i += [k] * 6
    def rod(s, a, b, thick, k=0): a, b = Vector(a), Vector(b); d = b - a; s.add(Matrix.Translation((a + b) / 2) @ d.to_track_quat("X", "Z").to_matrix().to_4x4(), (d.length, thick, thick), k)
    def make(s, name, mats): return mesh(name, s.v, s.f, mats, s.i) if s.v else None


def box(name, size, m, where=None, edge=.01): b = Boxes(); b.add(Matrix(), size); return bevel(mesh(name, b.v, b.f, m, where=where), edge) if edge else mesh(name, b.v, b.f, m, where=where)


def ball(name, r, m, where=None, n=32):
    r = r if hasattr(r, "__len__") else (r, r, r)
    v = [(r[0] * sin(pi * i / n) * cos(pi * j / n), r[1] * sin(pi * i / n) * sin(pi * j / n), r[2] * cos(pi * i / n)) for i in range(n + 1) for j in range(2 * n)]
    return mesh(name, v, [(2 * n * i + j, 2 * n * (i + 1) + j, 2 * n * (i + 1) + (j + 1) % (2 * n), 2 * n * i + (j + 1) % (2 * n)) for i in range(n) for j in range(2 * n)], m, soft=True, where=where)


def lathe(name, profile, m, where=None, n=64):
    """A turned body: profile is [(radius, z), ...] from the bottom up."""
    v = [(r * cos(2 * pi * j / n), r * sin(2 * pi * j / n), z) for r, z in profile for j in range(n)]; k = len(profile)
    return mesh(name, v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)], m, soft=True, where=where)


def word_mesh(text, wide, high, m, font=None, slant=0):
    """A word as a flat mesh around the origin, at most wide x high metres."""
    c = bpy.data.curves.new("word", "FONT"); c.body = text; c.shear = slant; c.resolution_u = 3
    font = font or next((f for f in ("/System/Library/Fonts/Supplemental/Arial Black.ttf", "C:/Windows/Fonts/ariblk.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if os.path.exists(f)), None)
    if font: c.font = bpy.data.fonts.load(font, check_existing=True)
    o = put(bpy.data.objects.new("word", c)); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    lo, hi = (Vector(f(v.co[i] for v in me.vertices) for i in range(2)) for f in (min, max)); k = min(wide / (hi.x - lo.x), high / (hi.y - lo.y))
    for v in me.vertices: v.co = ((v.co.x - (lo.x + hi.x) / 2) * k, (v.co.y - (lo.y + hi.y) / 2) * k, 0)
    me.materials.clear(); me.materials.append(M[m]); return me


def lamp(where, to, size, watts, color=(1, .93, .84), only=None, shine=False):
    """A soft light at `where`, turned to `to`. Large and near is soft, small is hard. Light the picture from behind and the side; the camera's side stays darker.
    only: objects it shines on, and nothing else: lifts a dark hero out of a low sun without a second shadow on the ground; shine=True: wet skin and paint mirror it too."""
    l = bpy.data.lights.new("lamp", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size if hasattr(size, "__len__") else (size, size); l.energy, l.color = watts, color
    o = put(bpy.data.objects.new("lamp", l)); w = Vector(where); o.matrix_world = Matrix.Translation(w) @ (Vector(to) - w).to_track_quat("-Z", "Y").to_matrix().to_4x4(); o.visible_camera = False; LIGHTS.append(o)
    if only:
        c = bpy.data.collections.new("only"); o.light_linking.receiver_collection = c; o.visible_glossy, o.visible_volume_scatter = shine, False
        for q in only: c.objects.link(q)
    return o


def sky(low=(.06, .045, .085), high=(.0025, .004, .012), power=1.0):
    """The light from everywhere: one colour at the horizon, another overhead."""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; q = Net(w); g = q.n("ShaderNodeSeparateXYZ"); q.link(q.n("ShaderNodeTexCoord").outputs["Generated"], g.inputs[0])
    b = w.node_tree.nodes["Background"]; q.link(q.mix(q.ramp(g.outputs[2], 0, .55, 0, 1), low, high), b.inputs[0]); b.inputs[1].default_value = power


# ---------- motion
def keys(o): return [k for layer in o.animation_data.action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves for k in c.keyframe_points]
def linear(o):
    for k in keys(o): k.interpolation = "LINEAR"
def step(o):
    """Values that jump: a lamp that switches on, an object that appears."""
    for k in keys(o): k.interpolation = "CONSTANT"


def move(o, fn, n, first=0, fine=1):
    """fn(t) -> Matrix: where the object is. fine: keys a frame; take 4 for anything that turns fast or changes direction inside a frame, or its blur is a straight line."""
    o.rotation_mode = "QUATERNION"; last = None; o.cycles.use_motion_blur = True; o.cycles.motion_steps = 3 if fine > 1 else 2
    for i in range((first - 1) * fine, (n + 1) * fine + 1):
        f = i / fine; p, q, s = fn(f / FPS).decompose()
        if last and q.dot(last) < 0: q.negate()      # or it spins the long way round
        last = q; o.location, o.rotation_quaternion, o.scale = p, q, s
        for c in ("location", "rotation_quaternion", "scale"): o.keyframe_insert(c, frame=f)
    linear(o); return o


def follow(rig, spine, bones, n, first=0, size=1.):
    """Lays a long body along a path. spine(t, back) -> points (numpy) of the body `back` metres behind its nose; bones: the x of each bone at rest, nose at 0, tail negative. size: how many times bigger than its model it is; back stays in the model's metres."""
    rig.scale = (size,) * 3
    back = -np.asarray(bones, float); rest = [b.bone.matrix_local.copy() for b in rig.pose.bones]; last = [None] * len(back)
    for b in rig.pose.bones: b.rotation_mode = "QUATERNION"
    for f in range(first - 1, n + 2):
        p, turn = frames(spine, f / FPS, back)
        for i, b in enumerate(rig.pose.bones):
            q, r, _ = (rest[i].inverted() @ (Matrix.Translation(p[i] / size) @ Matrix(turn[i].tolist()).to_4x4() @ Matrix.Translation((back[i], 0, 0))) @ rest[i]).decompose()
            if last[i] and last[i].dot(r) < 0: r.negate()
            last[i] = r; b.location, b.rotation_quaternion = q, r; b.keyframe_insert("location", frame=f); b.keyframe_insert("rotation_quaternion", frame=f)
    linear(rig); return rig


def frames(spine, t, back, step=.6):
    """Points on a body and the axes there: forward, left, up."""
    b = np.asarray(back, float); x = spine(t, b - step) - spine(t, b + step); x /= np.linalg.norm(x, axis=-1, keepdims=True); y = np.array([0, 1., 0]) - x * x[..., 1:2]; y /= np.linalg.norm(y, axis=-1, keepdims=True)
    return spine(t, b), np.stack([x, y, np.cross(x, y)], -1)


def vary(o, path, fn, n, first=0, i=-1):
    """Any other value as a function of time: vary(lamp.data, "energy", lambda t: 900 * t, n); i picks x, y or z of a vector."""
    for f in range(first - 1, n + 2):
        v = fn(f / FPS)
        if i >= 0: getattr(o, path)[i] = v
        else: setattr(o, path, v)
        o.keyframe_insert(path, index=i, frame=f)
    linear(o.id_data); return o


# ---------- models that take a while to build
def model(module, **options):
    """The objects of module.build(**options), built once and kept in cache/ until the code or the options change: model("car", text="OG")."""
    source = "".join(open(os.path.join(HERE, f + ".py"), encoding="utf-8").read() for f in (module, "surf", "mats")); path = os.path.join(CACHE, f"{module}-{hashlib.md5((source + repr(sorted(options.items())) + bpy.app.version_string).encode()).hexdigest()[:10]}.blend")
    if not os.path.exists(path):
        a, before, part = time.time(), set(bpy.data.objects), f"{path}.{os.getpid()}"; importlib.import_module(module).build(**options); made = set(bpy.data.objects) - before; os.makedirs(CACHE, exist_ok=True)
        bpy.data.libraries.write(part, made, fake_user=True); os.replace(part, path); print(f"model {module}: built in {time.time() - a:.0f}s", flush=True)
        for o in made: bpy.data.objects.remove(o)
    with bpy.data.libraries.load(path) as (src, got): got.objects = list(src.objects)
    for o in got.objects: put(o)
    return got.objects


def camera(fn, n, fstop=2.8, fine=4):
    """fn(t) -> dict(at, to, lens, and if you like focus (metres, or a point), roll (degrees), fstop, shake (0: on a rail, .4: held, 1: next to an explosion))."""
    cd = bpy.data.cameras.new("cam"); o = put(bpy.data.objects.new("cam", cd)); bpy.context.scene.camera = o; cd.sensor_width = 36; cd.clip_start, cd.clip_end = .01, 5000
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; o.rotation_mode = "QUATERNION"; o.cycles.use_motion_blur = True; o.cycles.motion_steps = 3; last = None
    for i in range(-fine, (n + 1) * fine + 1):
        f = i / fine; t = f / FPS; r = fn(t); loc, look, k = Vector(r["at"]), Vector(r["to"]), r.get("shake", 0); far = (look - loc).length
        look += Vector([wob(t, 40 + j, 2.1) * .014 + wob(t, 50 + j, 7.5) * .006 for j in range(3)]) * k * far; loc += Vector([wob(t, 60 + j, 1.3) for j in range(3)]) * .012 * k * min(4, far)
        q = (look - loc).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), radians(r.get("roll", 0) + wob(t, 70, 1.7) * .7 * k))
        if last and q.dot(last) < 0: q.negate()
        last = q; o.location, o.rotation_quaternion, cd.lens = loc, q, r.get("lens", 35); z = r.get("focus", far); cd.dof.focus_distance = max(.05, z if isinstance(z, (int, float)) else (Vector(z) - loc).length)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f); cd.keyframe_insert("lens", frame=f); cd.dof.keyframe_insert("focus_distance", frame=f)
        if "fstop" in r: cd.dof.aperture_fstop = r["fstop"]; cd.dof.keyframe_insert("aperture_fstop", frame=f)
    linear(o); linear(cd); return o


# ---------- sparks, smoke, cloth
def sparks(name, source, bursts, count, n, size=.006, life=(.2, .7), floor=0.0, seed=1, colors=((1, .66, .28), (1, .42, .10), (1, .24, .03)), power=600):
    """Glowing bits that fly, fall and bounce; the shutter draws their streaks. source(t, random) -> (point, velocity); bursts: [(from, to), ...] in seconds. Thicker when far away."""
    rnd = random.Random(seed); kinds = []
    for i, c in enumerate(colors):
        m = mat(f"{name}{i}", (0, 0, 0), emit=c, power=power * (1 - .3 * i)); m.cycles.emission_sampling = "NONE"
        kinds.append(ball(name, 1, m.name, n=3)); kinds[-1].hide_render = True
    for i in range(count):
        a, b = rnd.choice(bursts); born = rnd.uniform(a, b); p, v = (Vector(q) for q in source(born, rnd)); end = rnd.uniform(*life); r = size * rnd.uniform(.5, 1.6)
        if born * FPS > n + 1 or (born + end) * FPS < -1: continue
        o = put(bpy.data.objects.new(name, rnd.choice(kinds).data)); o.visible_shadow = False; u, d = 0, .02
        while u <= end + d: o.location = p; o.keyframe_insert("location", frame=(born + u) * FPS); p = p + v * d; v = v * (1 - 1.2 * d) + Vector((0, 0, -9.81 * d)); v, p = (Vector((v.x * .7, v.y * .7, -v.z * .4)), Vector((p.x, p.y, 2 * floor - p.z))) if p.z < floor else (v, p); u += d
        for u, k in ((-.002, 0), (0, r), (end * .6, r * .8), (end, 0)): o.scale = (k, k, k); o.keyframe_insert("scale", frame=(born + u) * FPS)
        linear(o)


def smoke(name, lo, hi, sources, n, first=0, res=128, density=6.0, color=(.82, .83, .86), vorticity=.25, fade=0, rise=0.0, speed=1.0, solids=()):
    """Smoke or dust that really flows, inside the world box lo..hi, from frame `first` (negative: it is already there when the shot starts).
    sources: dicts with at(t) -> point, or None while it gives none; r, radius; amount; inherit, how much of its own speed the smoke takes (0..1); push, a velocity (x, y, z)
    solids: dicts with at(t) -> Matrix and size (x, y, z): an ellipsoid that pushes it aside, such as a car driving through
    res: cells along the longest side, 96 to test, 128-192 for the film; keep the box tight. fade: seconds until it has thinned out; rise: 0 dust, .3 to 1 hot smoke; speed: .2 is slow motion.
    Baked once into cache/ and used again until something about it changes."""
    lo, hi = Vector(lo), Vector(hi); N = n - first + 1; T = [(first + i) / FPS for i in range(N)]; row = lambda v: None if v is None else tuple(round(q, 3) for q in v)
    key = json.dumps([row(lo), row(hi), N, res, vorticity, fade, rise, speed, FPS, [[[row(s["at"](t)) for t in T], s.get("r", .25), s.get("amount", 1), s.get("inherit", .3), row(s.get("push", (0, 0, 0)))] for s in sources], [[[row([q for c in s["at"](t) for q in c]) for t in T], row(s["size"])] for s in solids]])
    path = os.path.join(CACHE, f"{name}-{hashlib.md5(key.encode()).hexdigest()[:10]}")
    if not os.path.exists(os.path.join(path, "done")):
        sc = bpy.data.scenes.new("sim"); sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N; made = []; M.setdefault("_sim", bpy.data.materials.new("_sim")); film = bpy.context.scene
        def own(o): film.collection.objects.unlink(o); sc.collection.objects.link(o); made.append(o); return o
        c, z = (lo + hi) / 2, hi - lo; b = Boxes(); b.add(Matrix.Translation(c), z); dom = own(mesh("domain", b.v, b.f, "_sim"))
        md = dom.modifiers.new("fluid", "FLUID"); md.fluid_type = "DOMAIN"; d = md.domain_settings; d.domain_type = "GAS"; d.resolution_max = res; d.cache_directory = path; d.cache_type = "ALL"; d.cache_frame_start, d.cache_frame_end = 1, N; d.cache_data_format = "OPENVDB"
        d.vorticity, d.time_scale, d.alpha, d.beta = vorticity, speed, 0, rise; d.use_collision_border_bottom = True
        for side in ("front", "back", "left", "right", "top"): setattr(d, f"use_collision_border_{side}", False)
        if fade: d.use_dissolve_smoke = True; d.dissolve_speed = max(1, int(fade * FPS))
        for i, s in enumerate(sources):
            o = own(ball(f"src{i}", s.get("r", .25), "_sim", n=8)); m = o.modifiers.new("fluid", "FLUID"); m.fluid_type = "FLOW"; f = m.flow_settings; f.flow_type, f.flow_behavior = "SMOKE", "INFLOW"; f.density = s.get("amount", 1); f.temperature = 1 if rise else 0; f.subframes = 4
            f.use_initial_velocity = True; f.velocity_factor = s.get("inherit", .3); f.velocity_coord = s.get("push", (0, 0, 0)); keep = next((s["at"](t) for t in T if s["at"](t) is not None), lo)
            for k, t in enumerate(T): p = s["at"](t); f.use_inflow = p is not None; f.keyframe_insert("use_inflow", frame=k + 1); keep = p if p is not None else keep; o.location = keep; o.keyframe_insert("location", frame=k + 1)
            linear(o)
        for i, s in enumerate(solids):
            o = own(ball(f"solid{i}", tuple(q / 2 for q in s["size"]), "_sim", n=10)); m = o.modifiers.new("fluid", "FLUID"); m.fluid_type = "EFFECTOR"; m.effector_settings.effector_type = "COLLISION"; m.effector_settings.subframes = 2; o.rotation_mode = "QUATERNION"; last = None
            for k, t in enumerate(T):
                p, q, _ = s["at"](t).decompose()
                if last and q.dot(last) < 0: q.negate()
                last = q; o.location, o.rotation_quaternion = p, q; o.keyframe_insert("location", frame=k + 1); o.keyframe_insert("rotation_quaternion", frame=k + 1)
            linear(o)
        a = time.time(); vl = sc.view_layers[0]; vl.objects.active = dom; dom.select_set(True, view_layer=vl)
        with bpy.context.temp_override(scene=sc, view_layer=vl, object=dom, active_object=dom, selected_objects=[dom]): bpy.ops.fluid.bake_all()
        if not glob.glob(os.path.join(path, "data", "fluid_data_*.vdb")): raise RuntimeError(f"the smoke {name} did not bake")
        open(os.path.join(path, "done"), "w").close()
        for o in made: bpy.data.objects.remove(o)
        bpy.data.scenes.remove(sc); print(f"smoke {name}: {N} frames baked in {time.time() - a:.0f}s", flush=True)
    vo = bpy.data.volumes.new(name); vo.filepath = os.path.join(path, "data", "fluid_data_0001.vdb"); vo.is_sequence = True; vo.frame_start, vo.frame_duration, vo.frame_offset = first, N, 0; vo.sequence_mode = "CLIP"; vo.velocity_scale = 0      # its own blur shows as shells in the smoke
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); q = Net(m); v = q.n("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = (*color, 1); v.inputs["Anisotropy"].default_value = .35; v.inputs["Density Attribute"].default_value = ""
    thick = q.n("ShaderNodeAttribute", attribute_name="density").outputs["Fac"]; torn = q.ramp(q.noise(3.2, 4, q.n("ShaderNodeNewGeometry").outputs["Position"]), .32, .68, .3, 1.7)      # finer than the cells of the simulation
    q.link(q.math("MULTIPLY", q.math("MULTIPLY", thick, torn), density), v.inputs["Density"]); q.link(v.outputs[0], q.n("ShaderNodeOutputMaterial").inputs["Volume"]); vo.materials.append(m)
    o = put(bpy.data.objects.new(name, vo)); o.location = lo; return o


def flag(name, w, h, colors=((.7, .01, .03),), chequer=False, beat=2.4, amp=1.0, phase=0.0, droop=.10):
    """A waving cloth. Its left edge (x = 0) is the pole side, x runs outwards, z upwards. Several colours become stripes, or squares. Parent it to a pole, or to the palm of a figure."""
    nx, ny = 40, 24; v = [(w * i / nx, 0, h * j / ny) for j in range(ny + 1) for i in range(nx + 1)]; f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    idx = [(i // 5 + j // 4) % len(colors) if chequer else min(len(colors) - 1, (ny - 1 - j) * len(colors) // ny) for j in range(ny) for i in range(nx)]; names = []
    for i, c in enumerate(colors):
        m = mat(f"{name}{i}", c, .75); q = Net(m); tr = q.n("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (*c, 1); mx = q.n("ShaderNodeMixShader"); mx.inputs[0].default_value = .35; q.link(q.b.outputs[0], mx.inputs[1]); q.link(tr.outputs[0], mx.inputs[2]); q.link(mx.outputs[0], m.node_tree.nodes["Material Output"].inputs[0]); names.append(m.name)
    o = mesh(name, v, f, names, idx, soft=True); ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); [ng.interface.new_socket("Geometry", in_out=k, socket_type="NodeSocketGeometry") for k in ("INPUT", "OUTPUT")]; q = Net(ng)
    gi, go, sp, xyz = q.n("NodeGroupInput"), q.n("NodeGroupOutput"), q.n("GeometryNodeSetPosition"), q.n("ShaderNodeSeparateXYZ"); q.link(q.n("GeometryNodeInputPosition").outputs[0], xyz.inputs[0]); tm = q.n("GeometryNodeInputSceneTime").outputs["Seconds"]
    u, z = q.math("DIVIDE", xyz.outputs[0], w), q.math("DIVIDE", xyz.outputs[2], h); uu = q.math("MULTIPLY", u, u)
    ph = lambda k, s, zz, p: q.math("SINE", q.math("ADD", q.math("SUBTRACT", q.math("ADD", q.math("MULTIPLY", u, k), q.math("MULTIPLY", z, zz)), q.math("MULTIPLY", tm, s * beat * 2 * pi)), p + phase))
    wave = q.math("MULTIPLY", q.math("POWER", u, .75), q.math("ADD", q.math("MULTIPLY", ph(7.0, 1.0, .9, 0), .085 * w * amp), q.math("MULTIPLY", ph(12.5, 1.63, -1.7, 1.3), .034 * w * amp))); off = q.n("ShaderNodeCombineXYZ")
    q.link(q.math("MULTIPLY", uu, -.10 * w * amp), off.inputs[0]); q.link(wave, off.inputs[1]); q.link(q.math("ADD", q.math("MULTIPLY", uu, -droop * w), q.math("MULTIPLY", q.math("MULTIPLY", u, ph(5.0, .8, 0, 2.1)), .035 * w * amp)), off.inputs[2])
    q.link(gi.outputs[0], sp.inputs["Geometry"]); q.link(off.outputs[0], sp.inputs["Offset"]); q.link(sp.outputs[0], go.inputs[0]); o.modifiers.new("wave", "NODES").node_group = ng; o.cycles.motion_steps = 3; return o


# ---------- the picture
def flat(sc):
    """Plain shading, a fraction of a second a frame: for movement and framing, never for light."""
    sc.render.engine = "BLENDER_WORKBENCH"; sc.compositing_node_group = None; sc.render.use_motion_blur = False; s = sc.display.shading; s.light, s.color_type, s.show_shadows, s.show_cavity = "STUDIO", "MATERIAL", False, True; sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    for m in bpy.data.materials:
        b = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
        if b: c, e, k = b.inputs["Base Color"].default_value, b.inputs["Emission Color"].default_value, min(1, b.inputs["Emission Strength"].default_value); m.diffuse_color = [min(1, (c[i] * (1 - k) + e[i] * k) ** .6 + .02) for i in range(3)] + [1]


def graded(x):
    """grade="dusk": linear light (h, w, 3) to a picture. Light spills from what is bright, not from what is merely red; a film curve; cool shadows, warm lights. The page's post(t) adds grain and dark corners."""
    h, w = x.shape[:2]; f = lambda *q: np.array(q, np.float32); luma = f(.2126, .7152, .0722); l = (x @ luma)[..., None]; hot = np.minimum(x * np.maximum(l - 1, 0) / np.maximum(l, 1e-4), 14); k = max(1, round(h / 240)); H, W = h // k, w // k
    small = hot[:H * k, :W * k].reshape(H, k, W, k, 3).mean((1, 3)); spill = 0
    for size, share in ((.013, .30), (.0105, .20), (.0255, .13), (.066, .07)):
        s = max(.5, size * H); r = int(3 * s) + 1; g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); g = (g / g.sum()).astype(np.float32); y = np.pad(small, ((r, r), (0, 0), (0, 0)), "edge"); y = sum(y[i:i + H] * v for i, v in enumerate(g)); y = np.pad(y, ((0, 0), (r, r), (0, 0)), "edge"); spill = spill + share * sum(y[:, i:i + W] * v for i, v in enumerate(g))
    def grow(a, n, axis): c = np.clip((np.arange(n) + .5) / k - .5, 0, a.shape[axis] - 1); i = np.minimum(c.astype(int), a.shape[axis] - 2); u = (c - i).astype(np.float32).reshape([-1 if d == axis else 1 for d in range(3)]); return np.take(a, i, axis) * (1 - u) + np.take(a, i + 1, axis) * u
    x = (x + grow(grow(spill, h, 0), w, 1) + f(.0100, .0066, .0052)) * .90; l = (x @ luma)[..., None]; x = np.maximum(l + (x - l) * 1.04, 0); y = np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
    y = y + (y * y * (3 - 2 * y) - y) * .30; m = y.mean(-1, keepdims=True); return y + (f(-.010, .004, .016) * (1 - m) + f(.014, .004, -.012) * m) * 3.2 * m * (1 - m)


def develop(linear_file, path, stops, seed):
    im = bpy.data.images.load(linear_file); w, h = im.size; x = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(x); bpy.data.images.remove(im); x = np.nan_to_num(x.reshape(h, w, 4))
    y = graded(np.maximum(x[..., :3], 0) * np.float32(2 ** stops)); x[..., :3] = np.clip(y + (np.random.default_rng(seed).random((h, w, 1), np.float32) - .5) / 255, 0, 1); x[..., 3] = 1
    im = bpy.data.images.new("picture", w, h); im.pixels.foreach_set(x.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)


def finish(sc, look, spp):
    c, p = sc.cycles, bpy.context.preferences.addons["cycles"].preferences; sc.render.engine = "CYCLES"; c.device = "CPU"
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try: p.compute_device_type = kind; p.get_devices()
        except TypeError: continue
        if any(d.type == kind for d in p.devices):
            for d in p.devices: d.use = d.type == kind
            c.device = "GPU"; c.denoising_use_gpu = True; break
    for k, v in dict(samples=spp, use_adaptive_sampling=True, adaptive_threshold=.02, use_denoising=True, denoiser="OPENIMAGEDENOISE", max_bounces=5, diffuse_bounces=2, glossy_bounces=4, transmission_bounces=4, transparent_max_bounces=24, volume_bounces=look.get("scatter", 1), volume_step_rate=2.5, volume_max_steps=160,
                     sample_clamp_indirect=6, caustics_reflective=False, caustics_refractive=False, use_light_tree=True, seed=3, use_animated_seed=True).items(): setattr(c, k, v)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = look.get("shutter", .5); v = sc.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; sc.render.use_persistent_data = bool(look.get("keep"))
    if look.get("grade"): return
    ng = bpy.data.node_groups.new("finish", "CompositorNodeTree"); sc.compositing_node_group = ng; ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); r, o, g = (ng.nodes.new(k) for k in ("CompositorNodeRLayers", "NodeGroupOutput", "CompositorNodeGlare"))
    for k, x in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.6), ("Strength", look.get("bloom", .3)), ("Size", .6)): g.inputs[k].default_value = x
    ng.links.new(r.outputs["Image"], g.inputs["Image"]); ng.links.new(g.outputs["Image"], o.inputs[0])


def view(module, views=((1, .75, .35), (.05, 1, .12), (-1, .8, .35), (.35, .5, 1))):
    """The shot blender.mjs model draws: what module.build() makes, on a grey floor, from four sides."""
    def look(n):
        made = model(module); bpy.context.view_layer.update(); at_ = [o.matrix_world @ Vector(c) for o in made if o.type == "MESH" for c in o.bound_box]; lo, hi = (Vector(f(p[i] for p in at_) for i in range(3)) for f in (min, max)); mid, r = (lo + hi) / 2, (hi - lo).length / 2
        mat("floor", (.10, .10, .105), .45); mesh("floor", [(mid.x + x * 60 * r, mid.y + y * 60 * r, lo.z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "floor"); sky((.30, .32, .35), (.10, .11, .13), .8)
        for d, size, k in (((0, 0, 1.8), (2.4, .5), 60), ((.4, 2, 1), (2, .4), 40), ((.4, -2, 1), (2, .4), 40)): lamp(mid + Vector(d) * r, mid, (size[0] * r, size[1] * r), k * r * r)
        return lambda t: dict(at=mid + Vector(views[min(len(views) - 1, max(0, round(t * FPS)))]).normalized() * r * 4.4, to=mid, lens=70, fstop=22)
    return look


def hold(lane):
    """Waits until no other film renders on this computer."""
    try: import fcntl
    except ImportError:
        import msvcrt
        while True:
            try: lane.seek(0); return msvcrt.locking(lane.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError: time.sleep(.05)
    fcntl.flock(lane, fcntl.LOCK_EX)


def step_aside():
    """OGORAMA_QUIET="cs2.exe,obs64.exe": while one of these programs runs, the computer is left to it."""
    names = [q.strip().lower() for q in os.environ.get("OGORAMA_QUIET", "").split(",") if q.strip()]; told = False
    while names:
        out = subprocess.run(["tasklist", "/fo", "csv", "/nh"] if os.name == "nt" else ["ps", "-Aco", "comm"], capture_output=True, text=True).stdout.lower().replace('"', "").replace(",", "\n").split("\n"); busy = [q for q in names if q in out]
        if not busy: return
        if not told: print(f"waiting while {busy[0]} runs", flush=True); told = True
        time.sleep(20)


def main():
    """Called by blender.mjs with one JSON argument: shot (or model), n, frames, out, fps, size, scale, spp, flat, lock."""
    global FPS
    o = json.loads(sys.argv[-1]); FPS = o["fps"]; began = time.time()
    try:
        if o.get("model"): SHOTS[o["shot"]] = (view(o["model"]), {})
        else: importlib.import_module("shots")
        if o["shot"] not in SHOTS: raise SystemExit(f"shots.py has no shot called {o['shot']}; it has {', '.join(SHOTS) or 'none'}")
        fn, look = SHOTS[o["shot"]]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
        camera(fn(o["n"]), o["n"], look.get("fstop", 2.8)); finish(sc, look, o["spp"])
        if o["flat"]: flat(sc)
    except Exception: traceback.print_exc(); print("SHOT FAILED", flush=True); os._exit(1)
    r = sc.render; r.resolution_x, r.resolution_y = o["size"]; r.resolution_percentage = round(o["scale"] * look.get("scale", 100) / 100); own = look.get("grade") and not o["flat"]; r.image_settings.file_format = "HDR" if own else "PNG"; r.image_settings.color_mode = "RGB"
    if not own: r.image_settings.compression = 15
    now = lambda name, t, plain: look[name](t) if callable(look.get(name)) else look.get(name, plain)
    os.makedirs(o["out"], exist_ok=True); print(f"built in {time.time() - began:.1f}s", flush=True)
    for f in o["frames"]:
        # one frame at a time on this computer, and a rest after it: somebody works here. Written under another name first, so a frame cut short never passes for a finished one.
        path = os.path.join(o["out"], f"{o['shot']}_{f:04d}.png"); part = os.path.join(o["out"], f".part{os.getpid()}.png"); raw = part[:-3] + "hdr"; step_aside(); t = f / FPS
        with open(o["lock"], "w") as lane:
            if not o["flat"]: hold(lane)
            a = time.time(); sc.frame_set(f); sc.view_settings.exposure = now("exposure", t, 0)
            if not o["flat"]: sc.cycles.samples = max(4, round(o["spp"] * now("effort", t, 1)))
            for fn, draft in EACH:
                if draft or not o["flat"]: fn(t)
            r.filepath = raw if own else part; bpy.ops.render.render(write_still=True)
            if own: develop(raw, part, now("exposure", t, 0), f); os.remove(raw)
            a = time.time() - a; os.replace(part, path)
        if not o["flat"]: time.sleep(min(3, max(.2, .12 * a)))      # outside the lock: here another film gets its turn
        print(f"frame {f} {a:.2f}s", flush=True)
