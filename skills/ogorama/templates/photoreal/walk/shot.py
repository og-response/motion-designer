"""Everything about the shot that is a number: where the sky turns, where trees stand, where people walked, how the lens moves."""
import bpy, os, math, numpy as np
from mathutils import Vector, Euler
from timing import FPS, N, CUT, STEP
TURN, SKY = 150., .80
SUN = (1.1, 9., 205., 24.)          # strength, softness, where it stands (degrees), how high
CRUST, GRAINS = -.30, 420000
LENS, STOP = 27., 2.8
FILL = 200.
WALKS = [dict(path=[(8.6, 3.0), (5.2, 2.7), (3.0, 2.5), (1.2, 2.05), (.2, 1.75)], seed=1), dict(path=[(.1, 1.9), (-1.6, 2.5), (-3.4, 2.7), (-6., 4.4), (-8, 6)], seed=2, depth=.042), dict(path=[(4.6, -4), (4.0, -1.6), (3.7, .6), (4.4, 3.2), (4.2, 6)], seed=3, depth=.060), dict(path=[(-7, 3.2), (-4.2, 1.6), (-3.6, -.4), (-4.4, -4)], seed=4, depth=.05)]
BARE = [(2.35, 1.75, .34), (.35, 1.95, .26), (1.55, 2.75, .30), (-1.9, 2.25, .24), (4.3, .4, .20), (3.2, -1.7, .28), (-3.1, 1.15, .22), (5.2, 1.9, .25)]
TREES = [(-6.2, -2.7, 0, 1., .3), (-7.4, 2.9, 1, 1., 1.9), (-9.6, -.9, 2, 1., 4.), (-5.2, -5.6, 3, 1., 2.2), (-1.2, -5.2, 2, 1.05, 5.1), (1.9, -6.6, 0, .95, 3.3), (-3.0, -8.6, 1, 1., .8), (4.6, -5.4, 4, 1., 1.2), (7.6, -4.2, 3, 1., 2.9), (9.6, -1.6, 0, 1.05, .1), (10.5, 2.6, 1, .95, 3.9), (8.2, 5.6, 2, 1., 5.5), (-11.8, 3.8, 3, 1., 1.1), (-10.8, 7.2, 0, 1., 2.0), (-12.8, -4.6, 1, 1., 3.0), (0.4, -11., 3, 1., 4.4), (6.0, -9.6, 1, 1., 5.9), (-7.9, -9.6, 2, 1.1, .5), (12.8, -5.6, 2, 1., 1.6), (13.6, .8, 3, 1., 2.6), (-14.6, .8, 0, 1., 3.4), (-8.6, -5.4, 4, 1.1, 4.6), (3.4, -4.3, 4, .8, .4), (-3.9, -4.4, 4, .9, 2.7), (12., 6.4, 4, 1., 3.7)]
FIRS = [(-12.5, -2.6, 0, 1., .4), (-14.5, 2.6, 1, 1.2, 1.4), (-10.6, -7.6, 2, 1.1, 2.4), (-6.4, -12.2, 0, 1.1, 3.9), (-1.9, -14.0, 1, 1.2, .9), (3.8, -13.2, 0, .95, 5.0), (8.8, -8.8, 2, 1.1, 1.8), (14.6, -3.4, 1, 1.1, 2.8), (15.6, 3.6, 0, 1., 4.2), (-17., -7.5, 0, 1.2, 2.), (12.5, -11, 1, 1.2, .2), (-16.5, 7.5, 2, 1.3, 5.2)]
#         second, where the lens is, what it looks at, focal length
PATH = [(0.0, (6.60, -1.05, 1.42), (.60, .00, .72)),       # the whole car, still far
        (2.2, (5.50, -.62, 1.30), (.90, .06, .70)),        # here the grey model turns real
        (4.2, (4.05, .38, 1.10), (1.55, .36, .68)),        # towards the lamp
        (5.8, (3.08, 1.20, .98), (1.74, .60, .70)),        # the lamp and the snow on the bonnet
        (7.4, (2.42, 1.86, .84), (1.42, .72, .56)),        # over the arch down to the wheel
        (9.0, (1.58, 2.16, .62), (1.20, .88, .42)),        # the wheel: tyre, brake, snow it pushed up
        (10.8, (.42, 2.18, .82), (.10, .88, .66)),         # along the door
        (12.6, (-.86, 2.20, .86), (-1.04, .86, .60)),      # the intake and the rear wheel
        (14.2, (-2.30, 2.02, .98), (-1.72, .72, .74)),     # round the corner
        (15.7, (-3.55, 1.38, 1.08), (-2.02, .32, .80)),    # the lit line from close by
        (17.8, (-5.30, .55, 1.28), (-1.95, .03, .84))]     # and back, to see it whole

def sun(sc):
    """A veiled sun low behind the trees: it rakes over the snow towards the lens, so every print gets a lit and a dark side."""
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy, l.angle, l.color = SUN[0], math.radians(SUN[1]), (1., .955, .90); o = bpy.data.objects.new('Sun', l); sc.collection.objects.link(o); a, e = math.radians(SUN[2]), math.radians(SUN[3]); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).to_track_quat('Z', 'Y')

def exposure(t):
    """A phone opens up when a black car fills the picture."""
    return float(np.interp(t, [0, 3.6, 7.2, 13.8, 16.2, 18], [-.35, -.32, .22, .22, -.05, -.12]))

def water():
    m = bpy.data.materials.new('Water'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.012, .013, .014, 1); b['Roughness'].default_value = .015; b['IOR'].default_value = 1.33; b['Specular IOR Level'].default_value = .9; return m

def fill(sc):
    """A clearing beside the car: a broad pale glow that draws one soft line along its flank. The lens never sees it."""
    l = bpy.data.lights.new('Clearing', 'AREA'); l.shape = 'ELLIPSE'; l.size, l.size_y = 9., 3.; l.energy = FILL; l.color = (.93, .97, 1.); o = bpy.data.objects.new('Clearing', l); sc.collection.objects.link(o); o.location = (-.3, 8.5, 5.4); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (o.location - Vector((-.3, .8, .4))).to_track_quat('Z', 'X'); o.visible_camera = o.visible_glossy = o.visible_transmission = False

def spline(keys, t):
    T = np.array([k[0] for k in keys]); P = np.array([[*k[1], *k[2]] for k in keys], float); m = np.gradient(P, T, axis=0); i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2)); h = T[i + 1] - T[i]; s = (t - T[i]) / h; return (2*s**3 - 3*s*s + 1) * P[i] + (s**3 - 2*s*s + s) * h * m[i] + (-2*s**3 + 3*s*s) * P[i + 1] + (s**3 - s*s) * h * m[i + 1]

def hand(t, seed):
    """A hand: slow sway of a body, steps, and a small fast tremor."""
    r = np.random.default_rng(seed); o = 0
    for f, a in ((.23, 1.), (.47, .8), (.83, .55), (1.7, .42), (2.9, .20), (5.3, .09), (8.1, .05)): o += a * math.sin(2 * math.pi * f * r.uniform(.9, 1.1) * t + r.uniform(0, 6.28))
    return o

def smooth(v, seconds):
    """Rounds off every change of speed, as a careful hand does."""
    r = int(seconds * FPS * 3); k = np.exp(-.5 * (np.arange(-r, r + 1) / (seconds * FPS)) ** 2); k /= k.sum(); return np.stack([np.convolve(np.pad(c, r, mode='reflect', reflect_type='odd'), k, 'valid') for c in np.atleast_2d(v.T)], 1)

def shell():
    """A light copy of the car's outside for finding the focus: asking the whole scene takes minutes."""
    from mathutils.bvhtree import BVHTree
    P = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'body.npz'))['P'][::5, ::5]; n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); v = P.reshape(-1, 3); return BVHTree.FromPolygons(np.concatenate([v, v * [1, -1, 1]]).tolist(), np.concatenate([q, q + n * m]).tolist())

def camera(sc):
    c = bpy.data.objects.new('Lens', bpy.data.cameras.new('Lens')); sc.collection.objects.link(c); sc.camera = c; d = c.data; d.sensor_fit = 'VERTICAL'; d.sensor_height = 34.6; d.lens = LENS; d.clip_start = .03; d.clip_end = 200; d.dof.use_dof = True; d.dof.aperture_fstop = STOP; c.rotation_mode = 'QUATERNION'; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, N - 1
    F = np.arange(-1, N + 1); K = smooth(np.array([spline(PATH, min(max(f / FPS, 0), PATH[-1][0])) for f in F]), .45); solid = shell(); far = []; Q = []
    for f, k in zip(F, K):
        t = f / FPS; p = Vector(k[:3]) + Vector((hand(t, 1) * .007, hand(t, 2) * .007, hand(t, 3) * .006 + .006 * abs(math.sin(math.pi * STEP * t)))); look = Vector(k[3:]); q = (look - p).to_track_quat('-Z', 'Y') @ Euler((math.radians(.20 * hand(t, 4)), math.radians(.20 * hand(t, 5)), math.radians(.30 * hand(t, 6)))).to_quaternion()
        if Q and q.dot(Q[-1][1]) < 0: q.negate()
        Q.append((p, q)); hits = []
        for u, v in ((0, 0), (.05, 0), (-.05, 0), (0, .06), (0, -.06)):
            at = solid.ray_cast(p, (q @ Vector((u, v, -1))).normalized())[0]; hits.append((at - p).length if at else 9.)
        far.append(np.median(hits))
    far = smooth(np.minimum(np.array(far), 7.), .35)[:, 0]
    for f, (p, q), z in zip(F, Q, far): c.location, c.rotation_quaternion = p, q; c.keyframe_insert('location', frame=int(f)); c.keyframe_insert('rotation_quaternion', frame=int(f)); d.dof.focus_distance = float(z); d.dof.keyframe_insert('focus_distance', frame=int(f))

def finish(sc, scale):
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, int(scale * 100); r.use_motion_blur = True; r.motion_blur_shutter = .28; r.film_transparent = False; r.image_settings.file_format = 'PNG'; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = -.35; v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = 7900, 10
