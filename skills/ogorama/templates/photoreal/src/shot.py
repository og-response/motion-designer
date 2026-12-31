"""The film in numbers: the light before sunrise, five shots, and what moves in each of them. pose(sc, f) sets up any frame by itself."""
import bpy, os, math, numpy as np
from mathutils import Vector, Euler
from timing import *
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, '..', 'cache')
TURN, SKY = 150., .26
SUN = (1.5, 3.5, 200., 13.)         # strength, softness, where it stands (degrees), how high
CRUST, GRAINS, DEEP = -.06, 420000, 1.
WALKS = [dict(path=[(8.6, 4.6), (5.2, 3.4), (3.0, 2.7), (1.2, 2.15), (.3, 1.75)], seed=1), dict(path=[(.1, 1.9), (-1.6, 2.7), (-3.4, 3.3), (-6., 4.4), (-8, 6)], seed=2, depth=.042), dict(path=[(-7, 3.6), (-5.2, 2.2), (-4.6, -.4), (-5.0, -4)], seed=4, depth=.05)]
BARE = [(1.55, 2.95, .20), (3.2, -2.3, .20)]
TREES = [(-6.2, -2.9, 0, 1., .3), (-7.4, 3.3, 1, 1., 1.9), (-10.6, -1.9, 2, 1., 4.), (-5.2, -5.6, 3, 1., 2.2), (-1.2, -5.2, 2, 1.05, 5.1), (1.9, -6.6, 0, .95, 3.3), (-3.0, -8.6, 1, 1., .8), (4.6, -5.4, 4, 1., 1.2), (7.6, -4.6, 3, 1., 2.9), (10.6, -4.2, 0, 1.05, .1), (12.5, 5.2, 1, .95, 3.9), (8.2, 6.6, 2, 1., 5.5), (-11.8, 3.8, 3, 1., 1.1), (-10.8, 7.2, 0, 1., 2.0), (-12.8, -4.6, 1, 1., 3.0), (0.4, -11., 3, 1., 4.4), (6.0, -9.6, 1, 1., 5.9), (-7.9, -9.6, 2, 1.1, .5), (13.8, -5.6, 2, 1., 1.6), (17., 2.8, 3, 1., 2.6), (-14.6, .8, 0, 1., 3.4), (-8.6, -5.4, 4, 1.1, 4.6), (3.4, -4.3, 4, .8, .4), (-3.9, -4.4, 4, .9, 2.7), (15., 7.4, 4, 1., 3.7), (3.6, 6.8, 0, 1., 1.2), (-2.4, 6.4, 3, 1., 4.9), (6.2, 9.4, 2, 1.1, 2.2)]
FIRS = [(-12.5, -2.9, 0, 1., .4), (-14.5, 2.6, 1, 1.2, 1.4), (-10.6, -7.6, 2, 1.1, 2.4), (-6.4, -12.2, 0, 1.1, 3.9), (-1.9, -14.0, 1, 1.2, .9), (3.8, -13.2, 0, .95, 5.0), (8.8, -8.8, 2, 1.1, 1.8), (16.6, -4.4, 1, 1.1, 2.8), (18.6, 4.6, 0, 1., 4.2), (-17., -7.5, 0, 1.2, 2.), (12.5, -11, 1, 1.2, .2), (-16.5, 7.5, 2, 1.3, 5.2), (1.2, 10.5, 1, 1.2, 2.2), (9.5, 11., 0, 1.2, .7)]
# one entry a shot: lens, stop, exposure, how much the hand shakes, then (second, where the lens is, what it looks at)
SHOTS = [dict(lens=35., stop=2.8, ev=.75, hand=.6, path=[(0., (6.75, -2.05, .60), (.55, .06, .74)), (2.2, (6.20, -1.80, .56), (.70, .14, .72))]),
         dict(lens=27., stop=5.0, ev=.75, hand=1., path=[(2.0, (-3.92, 2.06, .27), (-2.56, .34, .62)), (5.0, (-4.34, 2.06, .33), (-2.82, .28, .74))]),
         dict(lens=44., stop=2.4, ev=.80, hand=.9, path=[(4.8, (4.55, 1.30, .92), (1.80, .30, .72)), (7.5, (3.75, 1.36, .78), (1.86, .52, .70))]),
         dict(lens=29., stop=4.0, ev=.62, hand=1.5, path=[(7.3, (-3.10, 2.72, .30), (-1.98, .90, .50)), (9.3, (-3.55, 2.62, .27), (-2.22, .90, .55))]),
         dict(lens=33., stop=3.2, ev=1.0, hand=1.8, path=[(9.1, (8.10, 1.86, .42), (1.6, .05, .66)), (12.2, (8.10, 1.86, .42), (1.6, .05, .66))])]


def sun(sc):
    """The first light, low and warm behind the trees: it is what makes steam glow."""
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy, l.angle, l.color = SUN[0], math.radians(SUN[1]), (1., .66, .42); o = bpy.data.objects.new('Sun', l); sc.collection.objects.link(o); a, e = math.radians(SUN[2]), math.radians(SUN[3]); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).to_track_quat('Z', 'Y')


def lamps(sc, body):
    """What the emitting strips cannot do alone: two beams on the snow ahead, a red wash behind."""
    def put(n, k, at, to, **kw):
        l = bpy.data.lights.new(n, k); [setattr(l, a, b) for a, b in kw.items()]; o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.parent = body; o.location = at; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(at) - Vector(to)).to_track_quat('Z', 'Y'); o.visible_camera = False; return o
    for s in (1, -1): put('Beam', 'SPOT', (2.33, s * .72, .650), (8.0, s * .90, .10), color=(.88, .94, 1.), shadow_soft_size=.035, spot_size=math.radians(52), spot_blend=.75)
    for s in (1, -1): put('Red', 'AREA', (-2.40, s * .56, .855), (-4.4, s * .60, .50), color=(1., .030, .016), shape='RECTANGLE', size=.62, size_y=.05)
    put('Gap', 'AREA', (-7.4, -1.5, 2.9), (-2.4, .2, .5), color=(1., .70, .46), shape='DISK', size=1.3, energy=30., spread=math.radians(70)).parent = None     # the sun finds a gap between the trunks
    put('Side', 'AREA', (-6.4, 5.4, 2.3), (-2.4, 1.0, .4), color=(1., .74, .50), shape='DISK', size=1.2, energy=0., spread=math.radians(70)).parent = None
    for s in (1, -1): put('Pop', 'POINT', (-2.36, s * .52, .325), (-4., s * .52, .3), color=(1., .36, .08), shadow_soft_size=.06)


STEAM = (1., 1., 1., .07, .09)                       # under load the gas leaves hotter: it turns white later and thinner
POPS = (4.00, 4.10, 4.20, 6.93, 7.03, 7.10, 10.74)            # the throttle snaps shut and the pipes spit fire
def pop(t): return max(math.exp(-((t - q) / .022) ** 2) * (1. if i % 3 == 0 else .6) for i, q in enumerate(POPS))
def on(t): return float(np.interp(t, [STARTER - .02, STARTER + .10, STARTER + .16, STARTER + .24, FIRE, FIRE + .3], [0, 1., .25, .8, .75, 1.]))
def noise(t, seed, fast=1.):
    r = np.random.default_rng(seed); o = 0
    for f, a in ((.23, 1.), (.47, .8), (.83, .55), (1.7, .42), (2.9, .20), (5.3, .09), (8.1, .05)): o += a * math.sin(2 * math.pi * f * fast * r.uniform(.9, 1.1) * t + r.uniform(0, 6.28))
    return o


def body_at(t):
    """The engine twists the shell on its springs; the launch lifts the nose. -> height, roll, pitch"""
    k = np.arange(24) / 60.; w = np.exp(-k * 9) * np.cos(k * 21); lag = float((w * (rev(t - k) - rev(t - k - .05))).sum() * 1.0); shake = float(rev(t)) * (t > FIRE) + .8 * float(np.interp(t, [STARTER, STARTER + .05, FIRE, FIRE + .1], [0, 1, 1, 0])); go = float(np.interp(t, [7.45, 7.8, 9.2, 9.6, 11.6, 12.], [0, .35, .4, 1., .8, .75]))
    return .0011 * shake * noise(t, 71, 5) + .010 * go, math.radians(1.5 * lag + .05 * shake * noise(t, 72, 5)), math.radians(-1.25 * go + .03 * shake * noise(t, 73, 5))


def lens_at(s, t):
    d = SHOTS[s]; T = [k[0] for k in d['path']]; u = float(np.clip((t - T[0]) / (T[-1] - T[0]), 0, 1)); A, B = d['path'][0], d['path'][-1]; p = Vector(A[1]).lerp(Vector(B[1]), u); look = Vector(A[2]).lerp(Vector(B[2]), u); h = d['hand']; j = h * (.35 + .8 * float(rev(t)) ** 2 * (s in (1, 3)))
    if s == 4: x = float(way(t)); near = float(np.clip((x - 2.2) / 4.4, 0, 1)); look = Vector((min(x + 1.7, 7.2), .10 - .15 * near, .62 + .06 * near)); j = h * (.4 + 1.6 * near)
    p = p + Vector((noise(t, 1) * .006, noise(t, 2) * .006, noise(t, 3) * .006)) * h + Vector((0, noise(t, 7, 4) * .0016, noise(t, 8, 4) * .0022)) * j
    return p, (look - p).to_track_quat('-Z', 'Y') @ Euler((math.radians(.16 * h * noise(t, 4) + .045 * j * noise(t, 9, 4)), math.radians(.16 * h * noise(t, 5) + .045 * j * noise(t, 10, 4)), math.radians(.30 * h * noise(t, 6)))).to_quaternion(), (look - p).length


def shot_of(f): return int(np.clip(np.searchsorted(CUTS, f, 'right') - 1, 0, len(SHOTS) - 1))
def turned(t): g = np.linspace(6.8, 12.4, 1300); return float(np.interp(t, g, np.cumsum(slip(g)) * (g[1] - g[0])))


def points(name, x, v, size, mat):
    old = bpy.data.objects.get(name)
    if old: d = old.data; bpy.data.objects.remove(old); bpy.data.pointclouds.remove(d)
    if not len(x): return
    c = bpy.data.pointclouds.new(name); c.resize(len(x)); c.attributes['position'].data.foreach_set('vector', x.astype('f4').ravel()); (c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', size.astype('f4')); c.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype('f4').ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)


def flakes(t, eye, n=5200):
    """A few flakes on their way down: always the same ones, so any frame can be drawn alone."""
    r = np.random.default_rng(55); p = r.uniform(0, 1, (n, 3)) * [22, 14, 5]; v = np.column_stack([r.normal(-.12, .10, n), r.normal(.20, .10, n), -r.uniform(.35, .75, n)]); h = r.uniform(0, 6.28, n); x = p + v * t + np.column_stack([np.sin(h + t * 1.7), np.cos(h * 2 + t * 1.3), 0 * h]) * .05; x = np.mod(x, [22, 14, 5]) + [-8, -7, 0]; k = np.linalg.norm(x - np.array(eye), axis=1) > .55; return x[k], v[k], (.0009 + .0014 * r.random(n) ** 2)[k]


def track(front):
    """The strip under the car: driven over up to the front wheels, untouched ahead of them."""
    o = bpy.data.objects['Track']; d = track.d = getattr(track, 'd', None) or dict(np.load(os.path.join(CACHE, 'track.npz'))); X, Y, A, B = (d[k] for k in ('X', 'Y', 'clean', 'rut')); sm = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1)); w = 1 - sm(front + .10, front + .22, X); under = 1 - sm(front + .94, front + 1.06, X); H = A * (1 - w) + B * w
    for k in (1, -1): H += .042 * np.exp(-(((X - front - .36) / .15) ** 2 + ((Y - k * .815) / .20) ** 2))
    H += .018 * np.exp(-((np.clip(np.abs(Y) - .55, 0, None) / .35) ** 2 + ((X - front - 1.11) / .10) ** 2)); H = np.where((np.abs(Y) < .92) & (H > .105), .105 * under + H * (1 - under), H); o.data.vertices.foreach_set('co', np.stack([X, Y, H], -1).astype('f4').ravel()); o.data.update()


def pose(sc, f):
    t, s = f / FPS, shot_of(f); d = SHOTS[s]; O = bpy.data.objects; root, body, cam = O['Coupe'], O['Sprung'], sc.camera; wheels = [o for o in O if o.name.startswith('Spin')]; now = [root, body, cam, *wheels]; prev = getattr(pose, 'q', None)
    for o in now: o.animation_data_clear()
    for g in (f - 1, f, f + 1):
        u = g / FPS; root.location = (float(way(u)), 0, 0); z, roll, pitch = body_at(u); body.location, body.rotation_euler = (0, 0, z), (roll, pitch, 0); p, q, far = lens_at(s, u); cam.location, cam.rotation_quaternion = p, q
        for w in wheels: x = w.parent.location.x; side = 1 if w.parent.location.y > 0 else -1; w.rotation_euler = (0, side * (float(way(u)) / .348 if x > 0 else (turned(u)) / .356), 0); w.keyframe_insert('rotation_euler', frame=g)
        root.keyframe_insert('location', frame=g); body.keyframe_insert('location', frame=g); body.keyframe_insert('rotation_euler', frame=g); cam.keyframe_insert('location', frame=g); cam.keyframe_insert('rotation_quaternion', frame=g)
    p, q, far = lens_at(s, t); c = cam.data; c.lens, c.dof.aperture_fstop, c.dof.focus_distance = d['lens'], d['stop'], far; sc.view_settings.exposure = d['ev']; k = on(t); hot = k * (1 + .5 * float(np.interp(t, [7.4, 7.6, 9.2, 9.35], [0, 1, 1, 0])))
    for n, e in (('Lamp line', 9. * k), ('Tail line', 2.6 * hot), ('Tail core', 8. * hot), ('Dash light', 2.2 * k)): bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = e
    for o in O:
        if o.type == 'LIGHT' and o.name.startswith('Beam'): o.data.energy = 210. * k
        if o.type == 'LIGHT' and o.name.startswith('Red'): o.data.energy = .65 * hot
        if o.type == 'LIGHT' and o.name.startswith('Side'): o.data.energy = 42. * (s == 3)
        if o.type == 'LIGHT' and o.name.startswith('Pop'): o.data.energy = 60. * pop(t)
    track(1.45 + float(way(t))); fl = flakes(t, p); points('Flakes', *fl, bpy.data.materials['Lump']); 
    for k, only in (('rear', (0, 1, 3)), ('over', (2,)), ('run', (4,))):
        v = O['Steam ' + k]; n = os.path.abspath(os.path.join(CACHE, 'steam', '%s-%04d.vdb' % (k, f))); have = s in only and os.path.exists(n); v.hide_render = not have
        if have: v.data.filepath = n
    n = os.path.join(CACHE, 'lumps', '%04d.npy' % f)
    if os.path.exists(n):
        L = np.load(n); k = np.linalg.norm(L[:, :3] - np.array(p), axis=1) > .35 if len(L) else slice(0); L = L[k]; points('Lumps', L[:, :3], L[:, 3:6], L[:, 6], bpy.data.materials['Lump'])
    n = os.path.join(CACHE, 'spray', '%04d.npz' % f)
    if os.path.exists(n): z = np.load(n); q = z['p']; far = np.linalg.norm(q - np.array(p), axis=1); k = far > .30; points('Spray', q[k], z['v'][k].astype('f4'), z['r'][k].astype('f4') / 1000, bpy.data.materials['Lump'])
    bpy.data.materials['Steam'].node_tree.nodes['Principled Volume'].inputs['Density'].default_value = STEAM[s]
    sc.frame_set(f)


def setup(sc):
    """What the saved scene lacks: the lens, the steam and the stuff it is made of."""
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name != 'Sun']: bpy.data.objects.remove(o)
    lamps(sc, bpy.data.objects['Sprung'])
    c = bpy.data.objects.new('Lens', bpy.data.cameras.new('Lens')); sc.collection.objects.link(c); sc.camera = c; d = c.data; d.sensor_fit = 'VERTICAL'; d.sensor_height = 34.6; d.clip_start = .03; d.clip_end = 200; d.dof.use_dof = True; c.rotation_mode = 'QUATERNION'; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, N - 1
    m = bpy.data.materials.new('Steam'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); v = t.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (.97, .975, .98, 1); v.inputs['Density'].default_value = 1.; v.inputs['Anisotropy'].default_value = .45; t.links.new(v.outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs['Volume']); 
    for k in ('rear', 'over', 'run'): q = bpy.data.volumes.new('Steam ' + k); q.materials.append(m); o = bpy.data.objects.new('Steam ' + k, q); sc.collection.objects.link(o)
    m = bpy.data.materials.new('Lump'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.88, .89, .91, 1); b['Roughness'].default_value = .6; b['Subsurface Weight'].default_value = .0; t = m.node_tree; d = t.nodes.new('ShaderNodeBsdfTranslucent'); d.inputs[0].default_value = (.90, .91, .93, 1); x = t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = .45; t.links.new(m.node_tree.nodes['Principled BSDF'].outputs[0], x.inputs[1]); t.links.new(d.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL').inputs[0])     # light comes through a grain of snow


def finish(sc, scale):
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, int(scale * 100); r.use_motion_blur = True; r.motion_blur_shutter = .32; r.film_transparent = False; r.image_settings.file_format = 'PNG'; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = 6500, 10; sc.cycles.volume_bounces = 3
