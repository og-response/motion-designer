"""Light, lens and everything that moves, for every frame. blender -b cache/coffee.blend -P shoot.py -- frames 0,90 | 0:540 [scale] [samples] [dir]"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector, Matrix
import look as L
from bars import *
import liquid as Q
CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); a = sys.argv[sys.argv.index('--') + 1:]; O = bpy.data.objects; mix = lambda p, q, u: p + (q - p) * u
# the sun of every shot: how far behind the scene it stands (degrees), its height, its strength, its colour; the garden; exposure
SUN = dict(dawn=(4, 15, 30, (1., .60, .30)), beans=(12, 15, 24, (1., .66, .36)), press=(14, 17, 34, (1., .68, .38)), gauge=(-34, 17, 24, (1., .70, .42)), beads=(20, 15, 34, (1., .66, .36)), stream=(20, 15, 36, (1., .66, .36)), glass=(22, 15, 36, (1., .66, .36)), drop=(10, 22, 34, (1., .70, .42)), morning=(26, 19, 36, (1., .70, .42)))
EXPOSE = dict(dawn=-.2, beans=.1, press=.1, gauge=.4, beads=.35, stream=.2, glass=.3, drop=.1, morning=-.3)


def lens(n, u):
    """Place, target, focal length, half the opening in centimetres, how far beyond the target it is sharp."""
    q = ease(u); v = lambda p, s, t=q: np.array(p, float) * (1 - t) + np.array(s, float) * t
    if n == 'dawn': return v((74, -104, 36), (60, -88, 31)), v((-3, 0, 21), (0, -3, 20)), 52., .35, -8.
    if n == 'beans': return v((-13, -35, 11.5), (-15, -33.5, 10.3)), v((-37.5, -13.5, 3.4), (-37.5, -13.5, 2.5)), 64., .50, -1.
    if n == 'press': return v((-10, -36, 13.5), (-15, -33.5, 21.5)), v((-34, -14, 7.8), (-34, -14, 6.4)), 60., .42, -1.5
    if n == 'gauge': return v((-2.5, -32, 31.5), (1.0, -29, 30.2)), v((5.6, -11, 28.6), (6.2, -11, 28.8)), 70., .40, 0.
    if n == 'beads': return v((19, -12.5, 14.6), (17.5, -10.5, 15.4)), v((0, -6, 18.7), (0, -6, 18.1)), 75., .32, -1.5
    if n == 'stream': return v((23, -12, 17.5), (24, -11, 12.5)), v((0, -6, 17.0), (0, -6, 11.6)), 62., .32, 0.
    if n == 'glass': return v((22, -13, 11.5), (21, -14.5, 12.6)), v((0, -6, 9.4), (0, -6, 9.7)), 70., .30, -2.5
    if n == 'drop': return v((5.9, -11.2, 18.9), (5.3, -11.6, 18.3)), v((.1, -6.2, 9.9), (.1, -6.2, 9.8)), 62., .16, 0.
    return v((-9, -57, 13.5), (-13, -55, 12.5)), v((-31, -21, 7.0), (-31, -21, 7.6)), 70., .42, -2.


def setup(sc, scale, spp):
    L.gpu(sc, spp, .015); c = sc.cycles; c.use_light_tree = True; c.max_bounces = 14; c.diffuse_bounces = 4; c.glossy_bounces = 6; c.transmission_bounces = 12; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 14.; c.sample_clamp_direct = 0.; c.blur_glossy = .4; c.volume_bounces = 1; c.volume_biased = True
    w = bpy.data.worlds.new('Room'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.02, .02, .02, 1)
    def lamp(name, kind, **k):
        q = bpy.data.lights.new(name, kind); [setattr(q, a_, v) for a_, v in k.items()]; o = bpy.data.objects.new(name, q); sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.visible_camera = False; return o
    lamp('Sun', 'SUN', angle=math.radians(.9)); o = lamp('Sky', 'AREA', shape='RECTANGLE', size=136., size_y=114., energy=1.5e5, color=(1., .93, .84)); o.location = (-86, -48.5, 69.5); o.rotation_quaternion = Vector((1, 0, 0)).to_track_quat('-Z', 'Y'); o.visible_glossy = False
    o = lamp('Fill', 'AREA', shape='RECTANGLE', size=90., size_y=150., energy=6e4, color=(.80, .90, 1.)); o.location = (130, -190, 80); o.rotation_quaternion = (Vector((0, 0, 18)) - o.location).to_track_quat('-Z', 'Y')
    o = lamp('Strip', 'AREA', shape='RECTANGLE', size=26., size_y=130., energy=4e4, color=(1., .97, .92)); o.location = (-60, -170, 70); o.rotation_quaternion = (Vector((0, 0, 20)) - o.location).to_track_quat('-Z', 'Y')
    o = lamp('Kick', 'AREA', shape='DISK', size=7., energy=900., color=(1., .72, .42)); o.location = (-13, -17, 9); o.rotation_quaternion = (Vector((0, -6, 18)) - o.location).to_track_quat('-Z', 'Y')
    o = bpy.data.objects.new('Lens', bpy.data.cameras.new('Lens')); sc.collection.objects.link(o); sc.camera = o; d = o.data; d.sensor_fit = 'VERTICAL'; d.sensor_height = 36.; d.sensor_width = 20.25; d.clip_start = .5; d.clip_end = 3000; d.dof.use_dof = True; o.rotation_mode = 'QUATERNION'; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, int(scale * 100); r.fps = FPS; r.motion_blur_shutter = .5; r.motion_blur_position = 'CENTER'; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'


FILM = dict(beads=(.74, 2.05), stream=(2.12, 2.72))                          # seconds of the solved film that each shot shows
TRAY = 6.27
def coffee(sc, n, u, f):
    """The liquid of this frame."""
    at = Vector((*CUP, TRAY)) if n != 'morning' else Vector((-31, -21, 0)); O['Glass'].location = at
    for o in O:
        if o.name.startswith(('Skin', 'Strand', 'Cupful', 'Falling')): o.hide_render = True
    if n in FILM:
        t = mix(*FILM[n], u); P, t3, q4, tone, S_, drops = Q.hang(t); o = Q.build('Skin', P, (t3, q4), dict(tone=tone, skin=0 * tone), 'Coffee'); o.location = (*CUP, FLOOR); o.hide_render = False; vol = .25 + 1.5 * max(0, t - 1.9); L_ = Q.level(vol); low = FLOOR - TRAY - L_; s = Q.strands(S_, t, low + .02, 0)
        if s: o = Q.build('Strand', s[0], (Q.NONE[0], s[1]), dict(tone=s[2], skin=0 * s[2]), 'Coffee'); o.location = (*CUP, FLOOR); o.hide_render = False
        for i, (x, y, z, v, r) in enumerate(d for d in drops if d[2] < low):
            o = O.get('Falling %d' % i) or ball('Falling %d' % i); o.hide_render = False; o.scale = (r, r, r * 1.06); dt = mix(0, FILM[n][1] - FILM[n][0], .25 / BAR); o.animation_data_clear()
            for k in (-1, 1): o.location = (CUP[0] + x, CUP[1] + y, FLOOR - z - k * v * dt); o.keyframe_insert('location', frame=f + k * .25)
        if n == 'stream' or t > 1.9: cupful(vol, t, at, lambda X, Y: .03 * np.sin(np.hypot(X, Y) * 11 - t * 70) * np.exp(-np.hypot(X, Y) * 1.6), .12)
    elif n == 'glass':
        t = u * BAR / FPS * SPEED[n]; vol = mix(9., 37., u); tr = 2.62 + u * .06; S_, _ = Q.falls(tr, 14.); L_ = cupful(vol, t * .32, at, lambda X, Y: (lambda R: .05 * np.sin(R * 12 - t * 2.9) * np.exp(-R * 1.5) - .10 * np.exp(-(R / .2) ** 2))(np.hypot(X - .05, Y)), .30 + .35 * u); s = Q.strands(S_, tr, FLOOR - TRAY - L_ + .08, 0)
        if s: o = Q.build('Strand', s[0], (Q.NONE[0], s[1]), dict(tone=s[2], skin=0 * s[2]), 'Coffee'); o.location = (*CUP, FLOOR); o.hide_render = False
    elif n == 'drop':
        L_ = Q.level(37.5); t = (u - .25) * 2 * SPEED[n]; v = math.sqrt(2 * G * (FLOOR - TRAY - L_)); z = -v * t - .5 * G * t * t if t < 0 else -v * t; cupful(37.5, 7., at, lambda X, Y: Q.waves(np.hypot(X - .12, Y + .10), t), .65, True)
        if z > -.3: o = O.get('Falling 0') or ball('Falling 0'); o.hide_render = False; o.animation_data_clear(); w = .06 * math.sin(t * 420); o.scale = (.20 * (1 - w / 2), .20 * (1 - w / 2), .20 * (1 + w)); o.location = (at.x + .12, at.y - .10, at.z + L_ + .2 + z)
    elif n == 'morning': cupful(37.5, 7., at, None, .65)


def steam(n, f):
    o = O.get('Steam')
    if n != 'morning':
        if o: o.hide_render = True
        return
    if o is None:
        v = bpy.data.volumes.new('Steam'); o = O_new('Steam', v); m = bpy.data.materials.new('Steam'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); p = t.nodes.new('ShaderNodeVolumePrincipled'); p.inputs['Color'].default_value = (.96, .97, 1, 1); p.inputs['Density'].default_value = STEAM; p.inputs['Anisotropy'].default_value = .45; q = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(p.outputs[0], q.inputs['Volume']); v.materials.append(m)
    o.hide_render = False; o.location = (-31, -21, 0); o.data.filepath = CACHE + '/vdb/cup-%04d.vdb' % (f % BAR); o.data.grids.load()
STEAM = .28
def O_new(name, data): o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o); return o


BD = {}
def beans(n, u):
    """Each bean where the fall has brought it."""
    if not BD:
        d = np.load(CACHE + '/beans.npz'); BD.update({k: d[k] for k in d.files}); BD['o'] = [O_new('Bean %d' % i, bpy.data.meshes['Bean']) for i in range(len(BD['s']))]
        for o, k in zip(BD['o'], BD['s']): o.scale = (float(k),) * 3; o.rotation_mode = 'QUATERNION'
    on = n == 'beans'; x = u * BAR / FPS * SPEED['beans'] * float(BD['rate']); i = min(int(x), len(BD['p']) - 2); w = x - i
    for k, o in enumerate(BD['o']):
        p = BD['p'][i, k] * (1 - w) + BD['p'][i + 1, k] * w; o.hide_render = bool(not on or abs(p[0]) > 60 or p[2] < -1)
        if on and not o.hide_render: a_, b_ = BD['r'][i, k], BD['r'][i + 1, k]; b_ = b_ if a_ @ b_ > 0 else -b_; o.location = p + np.array([-38, -13, 0.]); o.rotation_quaternion = (a_ * (1 - w) + b_ * w)


PR = {}; AT = np.array([-34., -14.])
def press(n, u):
    """A loose heap of ground coffee, and the tamper that makes it a puck."""
    for nm in ('Grounds', 'Grains'):
        if nm in O: O[nm].hide_render = n != 'press'
    if n != 'press': O['Tamper'].location = (-54, -3, 0); O['Tamper'].rotation_euler.z = 0; return
    b = u * 4; low = 5.42; top = 7.35; z = top + .2 + 5.5 * (1 - ease(b / 1.0)) ** 1.6 if b < 1 else mix(top + .2, low, ease((b - 1) / .85)) if b < 1.85 else low - .03 * math.sin(math.pi * np.clip((b - 2) / .9, 0, 1)) if b < 3.05 else low + 7.5 * ease((b - 3.05) / 1.15) ** 1.15
    O['Tamper'].location = (*AT, z); O['Tamper'].rotation_euler.z = math.radians(110) * ease((b - 2) / .9); reach = min(z, PR.get('reach', 99)) if b > .9 else 99; PR['reach'] = reach = low if b > 1.85 else z if b > .9 else 99
    if 'g' not in PR:
        q = np.random.default_rng(5); k = 46000; rr = 2.83 * np.sqrt(q.random(k)); th = q.uniform(0, TAU, k); PR['g'] = rr * np.cos(th), rr * np.sin(th), q.uniform(-.05, .035, k), np.clip(q.lognormal(-3.55, .42, k), .012, .075); d = q.normal(size=(k, 6, 3)) * .32 + np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]); PR['d'] = d; PR['c'] = q.random(k)
    heap = lambda X, Y: (lambda R: 5.55 + 1.75 * np.exp(-(R / 1.75) ** 2) + .16 * Q.noise(X * 1.3, Y * 1.3, 3.) + .06 * Q.noise(X * 4, Y * 4, 1.))(np.hypot(X, Y))
    def ground(X, Y): h = heap(X, Y); s_ = np.clip((top - reach) / (top - low), 0, 1) if reach < 50 else 0; return np.minimum(h + .0 * s_, reach - .01) if s_ < 1 else np.full_like(h, low - .005)
    n_ = 120; th = np.arange(160) * TAU / 160; rr = np.linspace(0.02, 2.86, n_); X, Y = rr[:, None] * np.cos(th), rr[:, None] * np.sin(th); P = np.stack([X, Y, ground(X, Y) - .02], -1).reshape(-1, 3); o = Q.build('Grounds', P, (Q.NONE[0], Q.ring_faces(n_, 160)), {}, 'Puck'); o.location = (*AT, 0); o.hide_render = False
    x, y, dz, s = PR['g']; flat = float(np.clip((top - reach) / (top - low), 0, 1)) if reach < 50 else 0.; z_ = ground(x, y) + np.where(ground(x, y) < heap(x, y) - .02, -s * .75, dz * .6 + s * .3); V = np.stack([x, y, z_], -1)[:, None] + PR['d'] * s[:, None, None] * np.array([1, 1, 1 - .45 * flat]); k = len(x); f6 = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); o = Q.build('Grains', V.reshape(-1, 3), ((f6[None] + np.arange(k)[:, None, None] * 6).reshape(-1, 3), Q.NONE[1]), dict(tone=np.repeat(PR['c'], 6)), 'Grounds'); o.location = (*AT, 0); o.hide_render = False; o.data.polygons.foreach_set('use_smooth', np.zeros(len(o.data.polygons), bool))


def grounds():
    from mats import principled, node
    m = principled('Grounds', (.05, .02, .01), .62); t = m.node_tree; a_ = node(m, 'ShaderNodeAttribute', attribute_name='tone'); r = node(m, 'ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].color = (.022, .0085, .004, 1); e[1].color = (.085, .036, .016, 1); q = e.new(.8); q.color = (.038, .0155, .007, 1); t.links.new(a_.outputs['Fac'], r.inputs[0]); t.links.new(r.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color'])


def needle(n, u):
    """Wetting the puck first, then the pump finds its nine bars."""
    b = u * 4; p = 1.9 * ease(b / .7) + 7.25 * ease((b - 1.0) / 1.25) - .17 * ease((b - 2.3) / .5) + (.05 * math.sin(b * 41) + .03 * math.sin(b * 67 + 1)) * ease((b - .2) / .6) if n == 'gauge' else 9. if n in ('beads', 'stream', 'glass') else 0.; O['Needle'].rotation_euler.z = math.radians(225 - 270 * p / 16); return p


def ball(name): m = L.bpy.data.meshes; from_ = Q.__dict__; from surf import ellipsoid, to_object; o = to_object(name, ellipsoid((0, 0, 0), (1, 1, 1), 48, 32), bpy.data.materials['Coffee']); q = o.data.attributes.new('tone', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.full(len(o.data.vertices), .55, 'f4')); return o
def cupful(vol, t, at, top, crema, fine=False): P, F, A, L_ = Q.in_glass(vol, t, top, crema, fine); o = Q.build('Cupful', P, F, A, 'Coffee'); o.location = at; o.hide_render = False; return L_


def pose(sc, f):
    k, n, u = shot(f); sc.frame_set(f); at, to, mm, rad, far = lens(n, u); c = sc.camera; c.location = at; v = Vector(to) - Vector(at); c.rotation_quaternion = v.to_track_quat('-Z', 'Y'); d = c.data; d.lens = mm; d.dof.focus_distance = v.length + far; d.dof.aperture_fstop = mm * 1e-3 / (2 * rad)
    back, el, power, col = SUN[n]; q = ease(u / .8); back, el, power, col = (back + 14 * (1 - q), el - 8.5 * (1 - q), power * (.35 + .65 * q), (1., col[1] - .16 * (1 - q), col[2] - .12 * (1 - q))) if n == 'dawn' else (back, el, power, col); g, e = math.radians(back), math.radians(el); s = Vector((-math.cos(g) * math.cos(e), math.sin(g) * math.cos(e), math.sin(e))); O['Sun'].rotation_quaternion = s.to_track_quat('Z', 'Y'); O['Sun'].data.energy = power; O['Sun'].data.color = col; sc.view_settings.exposure = EXPOSE[n]
    for nm in ('Second holder', 'Tamper', 'Stand'):
        for o in [O[nm], *O[nm].children_recursive]: o.hide_render = n not in ('press', 'dawn')
    w = f / FPS; O['Twigs'].location = (-190 + 2 * math.sin(w * .9), -20 + 3.2 * math.sin(w * 1.3 + 1), 60 + 1.6 * math.sin(w * 1.9)); O['Twigs'].rotation_euler.x = .035 * math.sin(w * 1.1 + 2); beans(n, u); press(n, u); needle(n, u); steam(n, f); on = f >= 30; O['Switch 0 lever'].rotation_euler.x = math.radians(mix(24, -24, ease((f - 27) / 3))); bpy.data.materials['Lamp'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 9. * ease((f - 30) / 3); k_ = O['Kick']; k_.hide_render = n not in ('beads', 'stream', 'glass'); at_, to_, e_ = ((-13, -17, 9), (0, -6, 18), 900.) if n != 'glass' else ((9, -27, 15), (0, -6, 9.5), 2600.); k_.location = at_; k_.rotation_quaternion = (Vector(to_) - Vector(at_)).to_track_quat('-Z', 'Y'); k_.data.energy = e_; k_.data.size = 7. if n != 'glass' else 12.
    sc.render.use_motion_blur = n in FILM; coffee(sc, n, u, f); return n


def frames(which, scale=1., spp=128, out='frames'):
    sc = bpy.context.scene; setup(sc, scale, spp); Q.material(); grounds(); Q.load(); r = sc.render.image_settings; r.file_format = 'PNG'; r.color_depth = '16'; d = os.path.abspath(os.path.join(HERE, '..', out)); os.makedirs(d, exist_ok=True)
    for f in which:
        t = time.time(); p = os.path.join(d, '%04d.png' % f)
        if out.startswith('frames') and os.path.exists(p): continue
        n = pose(sc, f); sc.render.filepath = p + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.png', p); print('frame %d %s %.1f s' % (f, n, time.time() - t), flush=True)
    print('DONE', len(which), flush=True)


if a[0] == 'frames': w = a[1]; w = [int(q) for q in w.split(',') if q] if ',' in w or w.isdigit() else list(range(*[int(q) for q in w.split(':')])); frames(w, float(a[2]) if len(a) > 2 else 1., int(a[3]) if len(a) > 3 else 128, a[4] if len(a) > 4 else 'frames')
