"""Sky, lamps, lenses and exposure for every frame of the day. blender -b cache/house.blend -P shoot.py -- meter [shot] | frames 0,90 [scale] [samples] [dir]"""
import sys, os, math, time, json, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector, Quaternion, Matrix
import day, look as L
from day import *
CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); a = sys.argv[sys.argv.index('--') + 1:]
WATT = dict(tower=7., study=6., bed=7., living=4.2, dining=9., deck=7.)                          # how bright each lampshade is
KEY = dict(wide=.150, study=.125, above=.15, living=.29, gold=.27)                             # how light each shot is: the middle grey it aims for
SUN = np.array([-6, -4, -1, 2, 6, 12, 25, 50.]); LIT = np.array([[0, 0, .002], [.03, .010, .018], [.75, .20, .16], [4.2, 1.45, .75], [9.5, 5.2, 2.9], [15, 11, 8], [21, 18.5, 16], [25, 24, 23.]]); SHADE = np.array([[.0025, .004, .009], [.008, .010, .022], [.10, .09, .13], [.55, .50, .62], [1.8, 1.9, 2.3], [3.6, 4.2, 5.2], [6.5, 7.6, 9.2], [9, 10.5, 12.5]])


def smooth(u): return u * u * (3 - 2 * u)


def lens(b):
    """Place, target (None: level and square to the house), focal length, shift, f-number, roll."""
    k, n, u = shot(b)
    if n == 'wide': q = ((b % BEATS) - 13) % BEATS / 11; return (-.75 + .35 * q, -27.5 + 3.6 * q, 1.75), None, 37., .115, 11., 0.
    if n == 'study': return (2.12 - .20 * u, .42 + .10 * u, 4.98 - .06 * u), (-.35, 3.6, 4.14), 21.5, 0., 5.6, 0.
    if n == 'above': return (-.5, -2.6, 29.5 - 2.0 * u), 'down', 36., 0., 8., 8. - 11 * u
    if n == 'living': return (-.05 - .30 * u, 1.72 + .10 * u, 1.72 - .06 * u), (-3.75, 5.2, 1.30), 21., 0., 5.6, 0.
    return (-2.05 - .16 * u, 1.62 + .12 * u, 1.02), (-4.35, 5.05, 1.42), 29., 0., 2.8, 0.


def world(sc):
    w = bpy.data.worlds.new('Sky'); sc.world = w; w.use_nodes = True; t = w.node_tree; k = t.links.new; bg = t.nodes['Background']
    def N(kind, name=None, **kw):
        n = t.nodes.new(kind); n.name = name or n.name
        for q, v in kw.items(): setattr(n, q, v)
        return n
    def F(op, x, y=None, z=None, clamp=False):
        n = N('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: k(v, n.inputs[i])
        return n.outputs[0]
    def V(op, x, y, i=0):
        n = N('ShaderNodeVectorMath', operation=op)
        for j, v in enumerate((x, y)):
            if isinstance(v, (tuple, list)): n.inputs[j].default_value = v
            elif v is not None: k(v, n.inputs[j])
        return n
    mix = lambda f, x, y, mode='MIX': (lambda n: ([k(v, n.inputs[i]) if not isinstance(v, (tuple, float)) else setattr(n.inputs[i], 'default_value', v) for i, v in ((0, f), (6, x), (7, y))], n.outputs[2])[1])(N('ShaderNodeMix', data_type='RGBA', blend_type=mode))
    s = N('ShaderNodeTexSky', 'Air', sky_type='MULTIPLE_SCATTERING', sun_disc=True, sun_size=math.radians(1.1), aerosol_density=.8); d = N('ShaderNodeTexCoord').outputs['Generated']; z = N('ShaderNodeSeparateXYZ'); k(d, z.inputs[0]); up = F('MAXIMUM', z.outputs[2], 0.)
    # high cloud on a flat ceiling, drifting and changing
    q = F('ADD', up, .13); c = N('ShaderNodeCombineXYZ'); k(F('DIVIDE', z.outputs[0], q), c.inputs[0]); k(F('DIVIDE', z.outputs[1], q), c.inputs[1]); mv = N('ShaderNodeMapping', 'Wind'); k(c.outputs[0], mv.inputs[0]); mv.inputs['Rotation'].default_value = (0, 0, .5); mv.inputs['Scale'].default_value = (.62, 1.35, 1)
    def fog(name, scale, detail, dist): n = N('ShaderNodeTexNoise', name, noise_dimensions='4D'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .56; n.inputs['Distortion'].default_value = dist; k(mv.outputs[0], n.inputs['Vector']); return n.outputs[0]
    big, fine = fog('Big', .75, 3., .3), fog('Fine', 2.1, 9., .55); dens = F('ADD', F('MULTIPLY', big, .62), F('MULTIPLY', fine, .50)); r_ = N('ShaderNodeMapRange', 'Cover', interpolation_type='SMOOTHSTEP'); k(dens, r_.inputs[0]); r_.inputs[1].default_value, r_.inputs[2].default_value = .565, .74
    fade = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); k(up, fade.inputs[0]); fade.inputs[1].default_value, fade.inputs[2].default_value = .0, .13; cover = F('MULTIPLY', r_.outputs[0], fade.outputs[0]); cover = F('MULTIPLY', cover, .90)
    dot = N('ShaderNodeVectorMath', 'Sunward', operation='DOT_PRODUCT'); k(d, dot.inputs[0]); fwd = F('POWER', F('MAXIMUM', dot.outputs['Value'], 0.), 9.); lit, shade = N('ShaderNodeRGB', 'Lit'), N('ShaderNodeRGB', 'Shade'); thick = N('ShaderNodeMapRange'); k(dens, thick.inputs[0]); [setattr(thick.inputs[i], 'default_value', v) for i, v in ((1, .60), (2, .84), (3, 1.), (4, .22))]
    cover = F('MULTIPLY', cover, F('SUBTRACT', 1., F('MULTIPLY', F('POWER', F('MAXIMUM', dot.outputs['Value'], 0.), 90.), .88)))      # thin in front of the sun: at this speed every cloud across it is a flash
    glow = F('MULTIPLY', thick.outputs[0], F('ADD', .55, F('MULTIPLY', fwd, 1.9))); body = mix(1., mix(1., lit.outputs[0], (0., 0., 0., 1.), 'ADD'), (1., 1., 1., 1.), 'MULTIPLY'); sc_ = N('ShaderNodeVectorMath', operation='SCALE'); k(body, sc_.inputs[0]); k(glow, sc_.inputs['Scale']); cloud = V('ADD', sc_.outputs[0], shade.outputs[0]).outputs[0]
    # stars turn about the pole and draw arcs, as in a long exposure
    alt, az = math.radians(LAT), math.radians(NORTH); p = Vector((math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt))); e1 = p.orthogonal().normalized(); e2 = p.cross(e1); dec = F('ARCSINE', V('DOT_PRODUCT', d, tuple(p)).outputs['Value']); ra = F('ADD', F('ARCTAN2', V('DOT_PRODUCT', d, tuple(e2)).outputs['Value'], V('DOT_PRODUCT', d, tuple(e1)).outputs['Value']), 0.); turn = ra.node; turn.name = 'Turn'
    cc = N('ShaderNodeCombineXYZ'); k(F('MULTIPLY', dec, 105.), cc.inputs[0]); k(F('MULTIPLY', F('MODULO', F('ADD', ra, 40.), 2 * math.pi), 52 / (2 * math.pi)), cc.inputs[1]); vo = N('ShaderNodeTexVoronoi', voronoi_dimensions='2D'); vo.inputs['Scale'].default_value = 1.; k(cc.outputs[0], vo.inputs['Vector']); df = N('ShaderNodeSeparateXYZ'); k(V('SUBTRACT', cc.outputs[0], vo.outputs['Position']).outputs[0], df.inputs[0]); cs = N('ShaderNodeSeparateColor'); k(vo.outputs['Color'], cs.inputs[0])
    line = F('SUBTRACT', 1., F('DIVIDE', F('ABSOLUTE', df.outputs[0]), .055), clamp=True); tail = F('SUBTRACT', 1., F('MULTIPLY', F('ABSOLUTE', df.outputs[1]), 3.2), clamp=True); star = F('MULTIPLY', F('MULTIPLY', line, tail), F('POWER', cs.outputs[0], 9.)); tint = mix(cs.outputs[1], (1., .80, .62, 1.), (.68, .82, 1., 1.)); st = N('ShaderNodeVectorMath', 'Stars', operation='SCALE'); k(tint, st.inputs[0]); lvl = F('MULTIPLY', star, 1.); lvl.node.name = 'Star level'; k(lvl, st.inputs['Scale'])
    floor = N('ShaderNodeRGB', 'Night'); sky = V('ADD', V('ADD', s.outputs[0], floor.outputs[0]).outputs[0], st.outputs[0]).outputs[0]; k(mix(cover, sky, cloud), bg.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; return w


def mist(sc):
    """Cold air over warm water before the sun is up: a low sheet with holes in it."""
    import bmesh
    lo, hi = np.array([-46, -23., .02]), np.array([40, -3.5, 1.9]); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); [setattr(v, 'co', Vector(np.array(v.co) * (hi - lo))) for v in bm.verts]; me = bpy.data.meshes.new('Mist'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('Mist', me); sc.collection.objects.link(o); o.location = (lo + hi) / 2
    m = bpy.data.materials.new('Mist'); m.use_nodes = True; t = m.node_tree; k = t.links.new; t.nodes.clear(); out, v, g, s = (t.nodes.new(q) for q in ('ShaderNodeOutputMaterial', 'ShaderNodeVolumeScatter', 'ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ')); v.inputs['Color'].default_value = (.92, .95, 1, 1); v.inputs['Anisotropy'].default_value = .35; k(g.outputs['Position'], s.inputs[0]); mp = t.nodes.new('ShaderNodeMapping'); mp.name = 'Drift'; mp.inputs['Scale'].default_value = (.16, .30, .9); k(g.outputs['Position'], mp.inputs[0]); n = t.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.name = 'Shape'; n.inputs['Scale'].default_value = 1.; n.inputs['Detail'].default_value = 4.; k(mp.outputs[0], n.inputs['Vector'])
    def F(op, x, y):
        q = t.nodes.new('ShaderNodeMath'); q.operation = op
        for i, w in enumerate((x, y)): (setattr(q.inputs[i], 'default_value', w) if isinstance(w, (int, float)) else k(w, q.inputs[i]))
        return q
    low = F('EXPONENT', F('MULTIPLY', s.outputs[2], -2.6).outputs[0], 0.); lump = t.nodes.new('ShaderNodeMapRange'); lump.interpolation_type = 'SMOOTHSTEP'; k(n.outputs[0], lump.inputs[0]); lump.inputs[1].default_value, lump.inputs[2].default_value = .42, .68; d = F('MULTIPLY', F('MULTIPLY', low.outputs[0], lump.outputs[0]).outputs[0], 0.); d.name = 'Amount'; k(d.outputs[0], v.inputs['Density']); k(v.outputs[0], out.inputs['Volume']); me.materials.append(m); o.visible_shadow = False


def portals(sc):
    """Windows of the rooms: the daylight is looked for where it comes in."""
    for room, at, face, sx, sy in (('living', (-1.1, 1.3, 1.95), (0, 1, 0), 7.0, 2.7), ('living', (-4.5, 4.6, 1.95), (1, 0, 0), 6.6, 2.7), ('living', (-2.7, 7.85, 1.95), (0, -1, 0), 3.8, 2.7), ('study', (.45, .1, 4.95), (0, 1, 0), 3.8, 2.7)):
        q = bpy.data.lights.new('Portal', 'AREA'); q.shape = 'RECTANGLE'; q.size, q.size_y = sx, sy; q.cycles.is_portal = True; o = bpy.data.objects.new('Portal ' + room, q); sc.collection.objects.link(o); o.location = at; o.rotation_euler = Vector(face).to_track_quat('-Z', 'Z').to_euler()


def setup(sc, scale, spp, noise=.02):
    L.gpu(sc, spp, noise); c = sc.cycles; c.use_light_tree = True; c.max_bounces = 9; c.diffuse_bounces = 5; c.glossy_bounces = 5; c.transmission_bounces = 6; c.sample_clamp_indirect = 60.; c.sample_clamp_direct = 0.; world(sc); portals(sc); mist(sc); c.volume_bounces = 1; c.volume_biased = True; c.volume_step_rate = 1.; o = bpy.data.objects.new('Lens', bpy.data.cameras.new('Lens')); sc.collection.objects.link(o); sc.camera = o; d = o.data; d.sensor_fit = 'VERTICAL'; d.sensor_height = 36.; d.sensor_width = 20.25; d.clip_start = .05; d.clip_end = 2000; d.dof.use_dof = True; o.rotation_mode = 'QUATERNION'; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, int(scale * 100); r.use_motion_blur = False; r.fps = FPS; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.use_white_balance = True


def pose(sc, b):
    """Everything that changes with the clock."""
    k, n, u = shot(b); h = hour(b); az, el = sun(h); t = sc.world.node_tree.nodes; T = t['Air']; T.sun_elevation = math.radians(el); T.sun_rotation = math.radians(az); T.sun_disc = el > -1; H = h + 24 if k == 0 else h
    for nm, tab in (('Lit', LIT), ('Shade', SHADE)): t[nm].outputs[0].default_value = (*[float(np.interp(el, SUN, tab[:, i])) for i in range(3)], 1)
    t['Sunward'].inputs[1].default_value = tuple(sun_dir(h)); t['Wind'].inputs['Location'].default_value = (H * .50, H * .16, 0); t['Big'].inputs['W'].default_value = H * .10; t['Fine'].inputs['W'].default_value = H * .22; t['Turn'].inputs[1].default_value = -h / 24 * 2 * math.pi; dark = float(np.clip((-el - 7) / 6, 0, 1)); t['Star level'].inputs[1].default_value = .20 * dark; t['Night'].outputs[0].default_value = (.0016 * dark, .0030 * dark, .0075 * dark, 1)
    bpy.data.node_groups['Air'].nodes['Tone'].outputs[0].default_value = (*[float(np.interp(el, SUN, SHADE[:, i] * (1.25, 1.35, 1.5)[i])) for i in range(3)], 1)
    thick = float(np.interp(h % 24, [2, 4.4, 5.4, 6.7], [0, .42, .42, 0])) if n == 'wide' else 0.; mt = bpy.data.materials['Mist'].node_tree.nodes; mt['Amount'].inputs[1].default_value = thick; mt['Shape'].inputs['W'].default_value = H * .9; mt['Drift'].inputs['Location'].default_value = (H * .5, H * .12, 0); bpy.data.objects['Mist'].hide_render = thick <= 0
    nodes = bpy.data.materials['Lake'].node_tree.nodes
    for q in nodes:
        if q.name.startswith('Ripple'): q.inputs['W'].default_value = (b + BEATS * (k == 0)) * .55
    for room in ON:
        g = lamp(room, b); bpy.data.materials['Glow ' + room].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = WATT[room] * g
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.get('room') == room: o.data.energy = o.data['watts'] * g; o.hide_render = g <= 0
    for o in bpy.data.objects:
        if o.name.startswith('Portal'): o.hide_render = not (o.name.startswith('Portal study') and n == 'study' or o.name.startswith('Portal living') and n in ('living', 'gold'))
    at, to, mm, shift, stop, roll = lens(b); c = sc.camera; d = c.data; c.location = at; d.lens = mm; d.shift_y = shift; d.dof.aperture_fstop = stop
    if to is None: q = Vector((0, 1, 0)).to_track_quat('-Z', 'Y'); d.dof.focus_distance = 27.
    elif to == 'down': q = Quaternion((0, 0, 1), math.radians(roll)); d.dof.focus_distance = at[2] - 1
    else: v = Vector(to) - Vector(at); q = v.to_track_quat('-Z', 'Y'); d.dof.focus_distance = v.length * .8
    c.rotation_quaternion = q; return n, u, h


def meter(which):
    """Measures the light of every shot through its hours and keeps the exposure it needs."""
    file = CACHE + '/meter.json'; J = json.load(open(file)) if os.path.exists(file) else {}; sc = bpy.context.scene; setup(sc, .1, 24, .1); sc.cycles.use_denoising = False; sc.render.image_settings.file_format = 'OPEN_EXR'
    for k, (n, b0, b1, _, _) in enumerate(SHOTS):
        if which and str(k) not in which: continue
        B = np.linspace(b0, b1 - .02, 12 if b1 - b0 > 5 else 7 if b1 - b0 > 3 else 4); E = []
        for b in B:
            pose(sc, b); sc.render.filepath = CACHE + '/meter.exr'; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(sc.render.filepath); p = np.array(i.pixels[:]).reshape(-1, i.channels)[:, :3]; bpy.data.images.remove(i); l = p @ [.2126, .7152, .0722]; l = np.sort(l); lo = np.exp(np.log(l + l.mean() * .02 + 1e-5).mean()); hi = l[int(len(l) * .93)]; E.append(math.log2(KEY[n] * float(np.interp(sun(hour(b))[1], [-13, -7, -2], [.42, .62, 1.])) / (lo ** .62 * (hi * .22) ** .38))); print('METER %s beat %.2f log mean %.4f high %.4f exposure %.2f' % (n, b, lo, hi, E[-1]), flush=True)
        J[str(k)] = [list(map(float, B)), E]
    json.dump(J, open(file, 'w'))


def expose(b, J):
    k = shot(b)[0]; x, y = J[str(k)]; b = b % BEATS
    if k in (0, len(SHOTS) - 1): (x0, y0), (x1, y1) = J['0'], J[str(len(SHOTS) - 1)]; x, y = x1 + [q + BEATS for q in x0], y1 + y0; b += BEATS * (k == 0)      # the first and the last shot are one
    g = np.linspace(-.5, .5, 9); w = np.exp(-(g * 3) ** 2); return float((np.minimum(np.interp(b + g, x, y), 5.) * w).sum() / w.sum())


def frames(which, scale=1., spp=96, out='frames'):
    sc = bpy.context.scene; setup(sc, scale, spp); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'; J = json.load(open(CACHE + '/meter.json')); d = os.path.abspath(os.path.join(HERE, '..', out)); os.makedirs(d, exist_ok=True)
    for f in which:
        t = time.time(); p = os.path.join(d, '%04d.png' % f)
        if out.startswith('frames') and os.path.exists(p): continue
        b = f / BEAT; n, u, h = pose(sc, b); v = sc.view_settings; v.exposure = expose(b, J); el = sun(h)[1]; v.white_balance_temperature = float(np.interp(el, [-8, 0, 6, 25], [6100, 6300, 6500, 6100])) + (700 if n == 'gold' else 0); v.white_balance_tint = 8; sc.render.filepath = p + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.png', p); print('frame %d %s hour %.2f sun %.1f exposure %.2f  %.1f s' % (f, n, h, el, v.exposure, time.time() - t), flush=True)
    print('DONE', len(which), flush=True)


if a[0] == 'meter': meter(a[1].split(',') if len(a) > 1 else None)
elif a[0] == 'frames': w = a[1]; w = [int(q) for q in w.split(',') if q] if ',' in w or w.isdigit() else list(range(*[int(q) for q in w.split(':')])); frames(w, float(a[2]) if len(a) > 2 else 1., int(a[3]) if len(a) > 3 else 96, a[4] if len(a) > 4 else 'frames')
