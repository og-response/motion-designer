"""Parts that come down, wheels that turn, lens and lamps for every frame. blender -b cache/watch.blend -P shoot.py -- frames 0,90 | 0:480 [scale] [samples] [dir]"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector, Quaternion, Matrix, Euler
import look as L
from clock import *
from watch import spiral, ribbon_mesh
a = sys.argv[sys.argv.index('--') + 1:]; SHUT = .25                                              # half the open shutter, in frames
HIGH = dict(plate=0, barrel=4., centre=9., third=12., fourth=15., escape=17.5, pallet=19.5, pallet_bridge=22., train=25.5, barrel_bridge=30., crown=34., ratchet=35.5, balance=38.5, cock=43.)
ease = lambda u: float(np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1)))
O = bpy.data.objects; EXPOSE = dict(build=0., wheel=.0, lever=.0, train=.0, face=.0)


def height(part, b):
    """How far above its place a part still hangs: it waits in the stack, comes down, and is home on its beat."""
    u = (LAND[part] - b) / 2.6; return HIGH[part] * (ease(u) if u > 0 else 0.)


def screwed(o, b):
    """Down over its hole, then in along its thread: a quarter of a millimetre a turn."""
    u = (o['land'] - b) / .55; part = 'pallet_bridge' if o['z'] < 3 else 'cock' if o['z'] > 5 else 'train' if o['z'] < 4 else 'barrel_bridge'; long = .9
    if u <= 0: return 0., o['turn']
    q = min(u, 1.) ** 1.3 * long; up = height(part, b) + 4.6 * ease((o['land'] - .55 - b) / 1.6); return q + up, o['turn'] + q / .25 * TAU


def lens(b, n, u):
    """Middle of the picture, bearing, elevation, how many millimetres the picture is high, focal length, half the opening in mm, roll, focus beyond the middle."""
    q = u * u * (3 - 2 * u); mix = lambda a, c, t=q: a + (c - a) * t; bal, pal, esc = (np.array([*p, 3.]) for p in (BALANCE, PALLET, ESCAPE))
    if n == 'build': v = ease((b - 5.4) / 2.6); c = np.array([0, 0, mix(20.5, 2.2, ease(b / 6.6))]) * (1 - v) + (bal + (1.6, .5, 0)) * v; return c, mix(-118, -78, u), mix(17, 36, ease(b / 7.5)) + 6 * v, mix(73, 60, ease(b / 6)) * (1 - v) + 25 * v, 85., mix(.55, .42, v), 0., 0.
    if n == 'wheel': return bal + (.2, .1, 1.5), mix(-64, -46), mix(33, 27), mix(15.5, 13.), 100., .50, 0., 0.
    if n == 'lever': return np.array([*(PALLET * .66 + ESCAPE * .22 + BALANCE * .12), 1.3]), None, mix(-83, -80), mix(9.6, 8.6), 100., .16, 0., 0.
    if n == 'train': return np.array([mix(-4.4, -1.2), mix(-6.2, -2.0), 1.3]), mix(-118, -96), mix(-66, -57), mix(21, 38), 90., mix(.32, .42), 0., 0.
    w = ease(u / .80); return np.array([mix(.6, 0, w), mix(-7.2, 0, w), -2.2]), mix(-62, -90, w), mix(-40, -76, w), mix(17, 72, w), 85., mix(.40, .55, w), 0., 0.


def aim(b, n, u):
    c, az, el, size, mm, r, roll, far = lens(b, n, u); d = size * mm / 36; e = math.radians(el)
    if az is None: up = Vector((math.cos(math.radians(LINE)), math.sin(math.radians(LINE)), 0)); s = Vector((up.y, -up.x, 0)); t = math.radians(90 + el); v = (Vector((0, 0, -1)) * math.cos(t) - up * math.sin(t)); z = v; y = (up - z * up.dot(z)).normalized()
    else: g = math.radians(az); z = Vector((math.cos(g) * math.cos(e), math.sin(g) * math.cos(e), math.sin(e))); y = Vector((0, 0, 1)); y = (y - z * y.dot(z)).normalized(); y = Vector((-math.cos(g), -math.sin(g), 0)) if el < 0 else y; y = (y - z * y.dot(z)).normalized()
    x = y.cross(z); return Vector(c) + z * d, Matrix((x, y, z)).transposed().to_quaternion(), mm, r, d + far


# ---------------------------------------------------------------- light: a black room with a few large soft boxes
def setup(sc, scale, spp):
    L.gpu(sc, spp, .015); c = sc.cycles; c.use_light_tree = True; c.max_bounces = 10; c.glossy_bounces = 8; c.diffuse_bounces = 3; c.transmission_bounces = 8; c.sample_clamp_indirect = 12.; c.sample_clamp_direct = 0.; c.blur_glossy = .3
    w = bpy.data.worlds.new('Room'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.0055, .0065, .0095, 1)
    m = bpy.data.materials.new('Bench'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.006, .0065, .008, 1); p.inputs['Roughness'].default_value = .42; p.inputs['Specular IOR Level'].default_value = .22; me = bpy.data.meshes.new('Bench'); me.from_pydata([(-900, -900, -1.32), (900, -900, -1.32), (900, 900, -1.32), (-900, 900, -1.32)], [], [(0, 1, 2, 3)]); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('Bench', me))
    for k in range(6):
        q = bpy.data.lights.new('Box %d' % k, 'AREA'); q.shape = 'RECTANGLE'; o = bpy.data.objects.new('Box %d' % k, q); sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
        q.use_nodes = True; t = q.node_tree; em = t.nodes['Emission']; g = t.nodes.new('ShaderNodeNewGeometry'); s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Parametric'], s.inputs[0])      # brighter in the middle, soft to its edges: metal shows it
        def F(op, x, y):
            n = t.nodes.new('ShaderNodeMath'); n.operation = op
            for i, v in enumerate((x, y)): (setattr(n.inputs[i], 'default_value', v) if isinstance(v, (int, float)) else t.links.new(v, n.inputs[i]))
            return n.outputs[0]
        f = [F('POWER', F('MULTIPLY', F('MULTIPLY', s.outputs[i], F('SUBTRACT', 1., s.outputs[i])), 4.), .8) for i in (0, 1)]; t.links.new(F('MULTIPLY', F('MULTIPLY', *f), 1.8), em.inputs['Strength'])
    o = bpy.data.objects.new('Lens', bpy.data.cameras.new('Lens')); sc.collection.objects.link(o); sc.camera = o; d = o.data; d.sensor_fit = 'VERTICAL'; d.sensor_height = 36.; d.sensor_width = 20.25; d.clip_start = .5; d.clip_end = 4000; d.dof.use_dof = True; d.dof.aperture_blades = 0; o.rotation_mode = 'QUATERNION'; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, int(scale * 100); r.fps = FPS; r.use_motion_blur = True; r.motion_blur_shutter = 2 * SHUT; r.motion_blur_position = 'CENTER'; sc.frame_start, sc.frame_end = 0, N - 1; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'


# where a box hangs (bearing, elevation, distance in mm), width, height, radiance, colour: per shot
WARM, COOL, WHITE = (1., .80, .60), (.62, .78, 1.), (1., .965, .92)
def boxes(b, n, u):
    s = ease(u)
    if n == 'build': return [(60, 58, 150, 150, 90, 5.2, WHITE), (175, 22, 150, 40, 150, 7., COOL), (-25, 18, 150, 30, 140, 6., WARM), (110 - 30 * u, 20, 170, 200, 26, 9., WHITE), (-100, 74, 160, 60, 60, 1.4, WHITE)]
    if n == 'wheel': return [(110 + 20 * u, 50, 120, 120, 60, 3.6, WHITE), (190, 20, 120, 40, 110, 8., COOL), (10, 24, 120, 26, 100, 9., WARM), (-60, 80, 130, 50, 50, 1.2, WHITE)]
    if n == 'lever': return [(LINE + 25 - 40 * u, -74, 90, 60, 44, 1.25, WHITE), (LINE + 115, -30, 90, 24, 80, 9., COOL), (LINE - 105, -28, 90, 24, 80, 8., WARM), (LINE + 180, -40, 90, 80, 16, 4., WHITE), (60, 40, 120, 120, 80, 3., WHITE)]
    if n == 'train': return [(84 - 20 * u, -58, 130, 110, 70, 4., WHITE), (0, -24, 130, 30, 120, 8., COOL), (178, -22, 130, 30, 120, 8., WARM), (-90, -20, 130, 140, 16, 5., WHITE), (60, 40, 140, 120, 80, 3., WHITE)]
    return [(100 - 60 * u, -50 - 16 * u, 170, 130, 60, 4.6, WHITE), (185, -14, 170, 50, 220, 9., COOL), (-8, -12, 170, 40, 220, 9., WARM), (95, -62, 190, 160, 90, 1.6, WHITE), (-90, -14, 190, 220, 34, 6., WHITE)]


def light_up(b, n, u, c):
    g = light(b); B = boxes(b, n, u)
    for k in range(6):
        o = O['Box %d' % k]; o.hide_render = k >= len(B)
        if k >= len(B): continue
        az, el, d, w, h, p, col = B[k]; az, el = math.radians(az), math.radians(el); v = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); o.location = Vector(c) + v * d; o.rotation_quaternion = v.to_track_quat('Z', 'Y'); q = o.data; q.size, q.size_y = w, h; q.color = col; on = g if n != 'build' else g * max(ease(b * 1.3 - .22 * k), .5 if k == 3 else 0.); q.energy = p * w * h * math.pi * max(on, 1e-4) * (1 if k else 1)


# ---------------------------------------------------------------- movement, baked at fine steps around every frame, so the shutter smears it truly
def bake(which):
    T = {}; tick = lambda b: watch(b)
    def put(name, path, i, f, v): T.setdefault((name, path, i), []).append((f, v))
    arb = {k: 'Arbor ' + k for k in ('barrel', 'centre', 'third', 'fourth', 'escape')}; screws = [o.name for o in O if o.name.startswith('Screw ')]; rng = np.random.default_rng(3)
    for f in which:
        n = shot(f / BEAT)[1]; k = 65 if n == 'train' else 17 if n == 'wheel' else 9; X = np.linspace(-SHUT, SHUT, k) if f else np.linspace(0, SHUT, k)
        for x in X:
            b = min((f + x) / BEAT, BEATS - 1e-6); t = watch(b, n); q = turns(t)
            for w, o in arb.items(): put(o, 'rotation_euler', 2, f + x, q[w])
            put('Balance wheel', 'rotation_euler', 2, f + x, swing(t)); put('Lever', 'rotation_euler', 2, f + x, math.radians(LINE - 90) + lever(t))
            if n == 'face': s = (31.8 + math.floor(t / .2 + .5) * .2) ; m = 9 + s / 60; put('Second hand', 'rotation_euler', 2, f + x, -s / 60 * TAU); put('Minute hand', 'rotation_euler', 2, f + x, -m / 60 * TAU); put('Hour hand', 'rotation_euler', 2, f + x, -(10 + m / 60) / 12 * TAU)
        for x in (-SHUT, 0, SHUT):
            b = np.clip((f + x) / BEAT, 0, BEATS - 1e-6)
            for p in LAND: put('Part ' + p, 'location', 2, f + x, height(p, b))
            for o in screws: z, r = screwed(O[o], b); put(o, 'location', 2, f + x, O[o]['z'] + z); put(o, 'rotation_euler', 2, f + x, r)
            _, a0, a1 = next(s for s in SHOTS if s[0] == n); at, qn, _, _, _ = aim(b, n, (b - a0) / (a1 - a0)); [put('Lens', 'location', i, f + x, at[i]) for i in range(3)]; [put('Lens', 'rotation_quaternion', i, f + x, qn[i]) for i in range(4)]
        for i, v in ((1, (1, 0, 0)), (2, (0, 0, 1))): [put('KEYS', 'k%d' % i, 0, f + x, w) for x, w in zip((-SHUT, 0, SHUT), v)]
    def curves(idb, name, items):
        ac = bpy.data.actions.new(name); sl = ac.slots.new(id_type=idb.id_type, name=name); bag = ac.layers.new('L').strips.new(type='KEYFRAME').channelbag(sl, ensure=True); ad = idb.animation_data_create(); ad.action = ac; ad.action_slot = sl
        for path, i, V in items: c = bag.fcurves.new(path, index=i); c.keyframe_points.add(len(V)); c.keyframe_points.foreach_set('co', np.array(V, float).ravel()); c.keyframe_points.foreach_set('interpolation', np.full(len(V), 1, 'i4')); c.update()
    by = {}; [by.setdefault(k[0], []).append((k[1], k[2], V)) for k, V in T.items() if k[0] != 'KEYS']
    for nm, items in by.items(): curves(O[nm], nm, items); O[nm].cycles.use_motion_blur = True
    h = O['Hairspring']; h.shape_key_add(name='Basis'); K = [h.shape_key_add(name='k%d' % i) for i in (1, 2)]; curves(h.data.shape_keys, 'Hairspring', [('key_blocks["k%d"].value' % i, 0, T[('KEYS', 'k%d' % i, 0)]) for i in (1, 2)])
    for o in O:
        if o.type == 'MESH':
            p = o; names = []
            while p: names.append(p.name); p = p.parent
            o.cycles.use_motion_blur = True; o.cycles.motion_steps = 5 if any(q in ('Balance wheel', 'Arbor escape', 'Lever') for q in names) else 1; o.cycles.use_deform_motion = o.name == 'Hairspring'


def dress(sc, f):
    """What is in the picture, and the breathing spring."""
    b = f / BEAT; k, n, u = shot(b); sc.frame_set(f)
    if f == 0 or getattr(dress, 'last', None) != n:
        dress.last = n; face = [O['Face'], *O['Face'].children_recursive]; below = [O['Part plate'], *O['Part plate'].children_recursive]
        for o in O:
            if o.type in ('MESH', 'FONT', 'CURVE'): o.hide_render = False
        for o in face: o.hide_render = n != 'face'
        for o in below: o.hide_render = n in ('lever', 'train')
        O['Bench'].hide_render = n in ('lever', 'train', 'face')
    h = O['Hairspring']; kb = h.data.shape_keys.key_blocks
    for key, x in (('Basis', 0), ('k1', -SHUT), ('k2', SHUT)): t = watch(np.clip((f + x) / BEAT, 0, BEATS - 1e-6), n); V, _ = ribbon_mesh(spiral(swing(t)), 3.62, 3.84, .034); kb[key].data.foreach_set('co', V.astype('f4').ravel())
    V, _ = ribbon_mesh(spiral(swing(watch(b, n))), 3.62, 3.84, .034); h.data.vertices.foreach_set('co', V.astype('f4').ravel()); h.data.update()
    at, q, mm, r, d = aim(b, n, u); c = sc.camera.data; c.lens = mm; c.dof.focus_distance = d; c.dof.aperture_fstop = mm * 1e-3 / (2 * r); light_up(b, n, u, lens(b, n, u)[0]); sc.view_settings.exposure = EXPOSE[n]; return n


def frames(which, scale=1., spp=128, out='frames'):
    sc = bpy.context.scene; t0 = time.time(); setup(sc, scale, spp); bake(which); print('READY %.1f s' % (time.time() - t0), flush=True); r = sc.render.image_settings; r.file_format = 'PNG'; r.color_depth = '16'; d = os.path.abspath(os.path.join(HERE, '..', out)); os.makedirs(d, exist_ok=True)
    for f in which:
        t = time.time(); p = os.path.join(d, '%04d.png' % f)
        if out.startswith('frames') and os.path.exists(p): continue
        n = dress(sc, f); sc.render.filepath = p + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.png', p); print('frame %d %s %.1f s' % (f, n, time.time() - t), flush=True)
    print('DONE', len(which), flush=True)


if a[0] == 'frames': w = a[1]; w = [int(q) for q in w.split(',') if q] if ',' in w or w.isdigit() else list(range(*[int(q) for q in w.split(':')])); frames(w, float(a[2]) if len(a) > 2 else 1., int(a[3]) if len(a) > 3 else 128, a[4] if len(a) > 4 else 'frames')
