"""A filling station at night and a black coupe under its roof. blender -b -P station.py -- save | blender -b cache/station.blend -P station.py -- frames 0,30 [scale] [spp] [dir]"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector, Matrix
from beat import *
from surf import *
import look as L, coupe, fly
from racer import face, honeycomb
from mats import principled, node
CACHE = os.path.join(HERE, '..', 'cache'); TEX = os.path.abspath(CACHE + '/tex'); a = sys.argv[sys.argv.index('--') + 1:]
BRAND, SHOP, NAME, PLATE = 'OGO', 'OGO 24', 'OGORAMA', 'OGO  24'            # the pumps, the shop, the name on the tail, the plate: invent your own
LAMP = 82.                                                          # strength of the small lamps under the roof: the exposure of the film
PINK, RED, LAMPS = (1., .012, .21), (1., .030, .008), (1., .965, .90)


def tex(m, file, scale, plain=True, offset=(0, 0, 0), box=0.):
    t = m.node_tree; i = node(m, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True); i.interpolation = 'Cubic'
    if plain: i.image.colorspace_settings.name = 'Non-Color'
    if box: i.projection = 'BOX'; i.projection_blend = box
    c = node(m, 'ShaderNodeTexCoord'); p = node(m, 'ShaderNodeMapping'); p.inputs['Scale'].default_value = (1 / scale,) * 3; p.inputs['Location'].default_value = tuple(q / scale for q in offset); t.links.new(c.outputs['Object'], p.inputs[0]); t.links.new(p.outputs[0], i.inputs[0]); return i.outputs[0]


def concrete():
    m = principled('Concrete', (.3,) * 3, .6); t = m.node_tree; b = t.nodes['Principled BSDF']; k = dict(scale=12., offset=(4.2, 6., 0)); d = node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); d.inputs[0].default_value = 1.; d.inputs[7].default_value = (.50, .50, .52, 1); t.links.new(tex(m, 'concrete_col.png', plain=False, **k), d.inputs[6]); t.links.new(d.outputs[2], b.inputs['Base Color']); t.links.new(tex(m, 'concrete_rough.png', **k), b.inputs['Roughness'])
    p = node(m, 'ShaderNodeBump', Strength=.9, Distance=.010); t.links.new(tex(m, 'concrete_height.png', **k), p.inputs['Height']); t.links.new(p.outputs[0], b.inputs['Normal']); return m


def carbon(name='Weave', tow=.0052):
    """Every tow is a small arch under a flat lacquer, so a lamp draws a herringbone of glints. From afar the weave melts into satin."""
    m = principled(name, (.0065, .0065, .007), .30, .35, 1., coat_rough=.012); t = m.node_tree; b = t.nodes['Principled BSDF']; h = tex(m, 'twill_height.png', tow * 4, box=.02); cam = node(m, 'ShaderNodeCameraData'); r = node(m, 'ShaderNodeMapRange'); [setattr(r.inputs[i], 'default_value', v) for i, v in ((1, 1.2), (2, 5.), (3, 1.), (4, .30))]; t.links.new(cam.outputs['View Distance'], r.inputs[0])
    w = node(m, 'ShaderNodeMix', data_type='RGBA'); t.links.new(tex(m, 'twill_way.png', tow * 4, box=.02), w.inputs[0]); w.inputs[6].default_value, w.inputs[7].default_value = (.0035, .0035, .004, 1), (.021, .021, .023, 1); t.links.new(w.outputs[2], b.inputs['Base Color']); p = node(m, 'ShaderNodeBump', Distance=tow * .20); t.links.new(r.outputs[0], p.inputs['Strength']); t.links.new(h, p.inputs['Height']); t.links.new(p.outputs[0], b.inputs['Normal']); return m


def glow(name, color, strength, sample=True):
    m = principled(name, (0, 0, 0), .4, emit=color, strength=strength)
    if not sample: m.cycles.emission_sampling = 'NONE'
    return m


def put(name, mesh, mat, at=(0, 0, 0), turn=0., parent=None, sharp=False):
    o = to_object(name, mesh, mat, parent, smooth=not sharp); o.location = at; o.rotation_euler = (0, 0, turn); return o


def box(name, lo, hi, mat, r=.006, parent=None):
    """A box with soft edges."""
    lo, hi = np.array(lo, float), np.array(hi, float); c, h = (lo + hi) / 2, (hi - lo) / 2; r = min(r, *(h * .9)); s = [(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.); [setattr(v, 'co', Vector(np.array(v.co) * h)) for v in bm.verts]; bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=3, profile=.5, affect='EDGES'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = c; o.parent = parent; return o


def word(name, text, size, mat, at, rot, deep=.0, font='ariblk.ttf', parent=None):
    c = bpy.data.curves.new(name, 'FONT'); c.body = text; c.size = size; c.align_x = c.align_y = 'CENTER'; c.extrude = deep; c.font = face(font); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = rot; o.parent = parent; return o


def pump(M, at, turn):
    e = bpy.data.objects.new('Pump', None); bpy.context.scene.collection.objects.link(e); e.location = at; e.rotation_euler = (0, 0, turn); B = lambda n, lo, hi, m, r=.006: box(n, lo, hi, M[m], r, e)
    B('Plinth', (-.50, -.29, 0), (.50, .29, .10), 'black'); B('Case', (-.46, -.25, .10), (.46, .25, 1.30), 'case', .035); B('Head', (-.52, -.28, 1.30), (.52, .28, 1.98), 'case', .045); B('Crown', (-.50, -.10, 1.98), (.50, .10, 2.26), 'case', .02)
    for s in (-1, 1):
        r = (math.pi / 2, 0, 0 if s < 0 else math.pi); word('Pump sign', BRAND, .20, M['sign'], (0, s * .102, 2.115), r, .002, parent=e); y = s * .283
        B('Screen frame', (-.36, min(y, y + s * .012), 1.46), (.36, max(y, y + s * .012), 1.90), 'gloss', .005); m = bpy.data.meshes.new('Screen'); y1 = y + s * .0125; q = [(-.33, y1, 1.49), (.33, y1, 1.49), (.33, y1, 1.87), (-.33, y1, 1.87)]; m.from_pydata(q if s < 0 else [(-x, y_, z) for x, y_, z in q], [], [(0, 1, 2, 3)]); uv = m.uv_layers.new(); [setattr(uv.data[i], 'uv', w) for i, w in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; m.materials.append(M['screen']); o = bpy.data.objects.new('Screen', m); bpy.context.scene.collection.objects.link(o); o.parent = e
        for x0 in (-.488, .488): B('Edge light', (x0 - .007, min(y - s * .006, y + s * .006), .16), (x0 + .007, max(y - s * .006, y + s * .006), 1.94), 'strip', .002)
        B('Keypad', (-.34, min(y, y + s * .02), 1.335), (-.16, max(y, y + s * .02), 1.44), 'steel', .004); B('Card', (.10, min(y, y + s * .026), 1.335), (.32, max(y, y + s * .026), 1.43), 'gloss', .006)
        for i, c in enumerate(('green', 'dark', 'blue')):
            x0 = -.27 + i * .27; y0 = s * .252; B('Boot', (x0 - .075, min(y0, y0 + s * .02), .74), (x0 + .075, max(y0, y0 + s * .02), 1.16), 'black', .01); put('Nozzle', tube([(x0, y0 + s * .035, 1.13), (x0, y0 + s * .075, 1.07), (x0, y0 + s * .085, .95), (x0, y0 + s * .070, .84)], [.020, .026, .024, .020], 14, flat=1.2), M[c], parent=e); put('Spout', tube([(x0, y0 + s * .038, 1.13), (x0, y0 + s * .025, 1.19), (x0, y0 - s * .02, 1.22)], .0115, 12), M['steel'], parent=e)
            x1 = x0 * 1.45; u = np.linspace(0, 1, 40); hang = .60 + .05 * i; z = (1 - u) * .84 + u * 1.32 - np.sin(u * math.pi) ** .8 * hang; put('Hose', tube(np.stack([x0 + (x1 - x0) * u, y0 + s * (.07 + .13 * np.sin(u * math.pi) - .04 * u), z], 1), .0135, 12), M['hose'], parent=e); word('Grade', ('95', '98', 'D')[i], .07, M['white'], (x0, y0 + s * .0015, .66), r, .0005, parent=e)
    return e


def emblem(M, body, at, n):
    """Our own mark: an O with the pupil of a cat in it, chrome on black enamel."""
    q = Vector(n).to_track_quat('Z', 'Y'); e = bpy.data.objects.new('Emblem', None); bpy.context.scene.collection.objects.link(e); e.parent = body; e.location = Vector(at); e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = q; z = lambda p, mat, nm: put(nm, lathe(p, 128, 'z'), M[mat], parent=e)
    z([(0, .0062), (.015, .0060), (.030, .0050), (.0372, .0036)], 'enamel', 'Enamel'); z([(.0365, .0020), (.0368, .0052), (.0378, .0064), (.0394, .0066), (.0408, .0056), (.0415, .0030), (.0415, -.004)], 'chrome', 'Ring')
    A = []; gap = .16
    for k in (0, 1):
        t = np.linspace(k * math.pi + gap, (k + 1) * math.pi - gap, 60) + math.radians(62); rx, ry = .0222, .0252; m = np.stack([rx * np.cos(t), ry * np.sin(t)], 1); d = m / np.linalg.norm(m, axis=1, keepdims=True); L_, H = len(t), .0092; w = .0042; prof = [(-w, .0045), (-w, H - .0012), (-w + .0014, H), (w - .0014, H), (w, H - .0012), (w, .0045)]
        v = np.concatenate([np.column_stack([m + d * a_, np.full(L_, h)]) for a_, h in prof]); f = [(j * L_ + i, j * L_ + i + 1, (j + 1) * L_ + i + 1, (j + 1) * L_ + i) for j in range(5) for i in range(L_ - 1)] + [tuple(j * L_ for j in range(6)), tuple(j * L_ + L_ - 1 for j in range(6))[::-1]]; put('Mark', Mesh(v, f), M['chrome'], parent=e)
    y = np.linspace(-1, 1, 41); w = .0047 * (1 - np.abs(y) ** 1.9); y = y * .0145; put('Pupil', Mesh(np.concatenate([np.column_stack([-w, y, np.full(41, .0078)]), np.column_stack([w, y, np.full(41, .0078)])]), [(i, 41 + i, 42 + i, i + 1) for i in range(40)]), M['lampmark'], parent=e, sharp=True); q = np.concatenate([np.stack([-w * 1.25 - .0008, y * 1.10], 1), np.stack([w * 1.25 + .0008, y * 1.10], 1)[::-1]]); put('Lid', tube(np.column_stack([q, np.full(82, .0070)]), .0009, 8, closed=True), M['chrome'], parent=e)


def mirror(M, weave, body):
    """A cap with a flat back and a pointed front, on its arm."""
    for o in [o for o in bpy.data.objects if o.name.startswith('Mirror') and 'arm' not in o.name]: bpy.data.objects.remove(o)
    n, k = 72, 40; s = np.linspace(0, 1, k); end = (1 - np.abs(2 * s - 1) ** 5.) ** .42; th = np.linspace(0, 2 * math.pi, n, endpoint=False); c, z = np.cos(th), np.sin(th); sh = lambda v, q: np.sign(v) * np.abs(v) ** q; V = []
    for i, q in enumerate(s): a_, h = (.082 - .020 * q) * (.35 + .65 * end[i]), (.060 - .010 * q) * end[i]; V.append(np.stack([.545 - .045 * q ** 1.6 + a_ * np.where(c > 0, sh(c, .95), .34 * sh(c, .45)), np.full(n, .800 + .235 * q), 1.000 + .012 * q + h * sh(z, .82) * (1 - .10 * (c > 0) * c)], 1))
    V = np.concatenate(V); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]; put('Mirror cap', Mesh(V, f).both(), weave, parent=body)
    y = .922 + .098 * sh(np.cos(th), .7); g = np.stack([.545 - .0315 - .030 * ((y - .80) / .235) ** 1.6, y, 1.006 + .044 * sh(np.sin(th), .7)], 1); put('Mirror face', Mesh(g, [tuple(range(n))]).both(), M['chrome'], parent=body, sharp=True)


def gill(M, car, body):
    """The slot behind the front wheel: a bright lip and a thread of light."""
    P, N, f = car['P'], car['N'], car['f']['gill']; add = lambda nm, m, k: put(nm, m, M[k] if k in M else car['M'][k], parent=body)
    add('Gill lip', panel(P + N * .0022, N, np.maximum(f - .0065, -f - .001), 0, .012), 'smokechrome')
    L_ = []                                                          # a thread of light down the rear edge of the slot
    for j in range(f.shape[1]):
        g = f[:, j] + .0095; k = np.nonzero(g < 0)[0]
        if not len(k) or k[0] == 0 or k[-1] == len(g) - 1: continue
        a_, b_ = (k[0] - 1, k[0]) if P[k[0], j, 0] < P[k[-1], j, 0] else (k[-1] + 1, k[-1]); u = g[a_] / (g[a_] - g[b_]); L_.append(P[a_, j] + (P[b_, j] - P[a_, j]) * u + N[b_, j] * .0008)
    L_ = np.array(sorted(L_, key=lambda p: p[2])); add('Gill light', tube(L_, .0016, 10).both(), 'lampmark')


def make():
    t0 = time.time(); say = lambda s: print('%5.1f %s' % (time.time() - t0, s), flush=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = np.random.default_rng(4); P = principled
    car = coupe.build(NAME, res=1., paint=(.0022, .0022, .0026), plate=PLATE); say('car'); body = car['body']; C = car['M']; weave = carbon()
    M = dict(case=P('Case', (.030, .032, .036), .34, .2, .3), black=P('Matt black', (.010,) * 3, .55), gloss=C['gloss'], steel=P('Brushed', (.42, .43, .44), .28, 1.), green=P('Green grip', (.02, .16, .07), .45), dark=P('Dark grip', (.02,) * 3, .45), blue=P('Blue grip', (.02, .07, .22), .45), hose=P('Hose', (.012,) * 3, .42), white=P('White paint', (.72, .72, .70), .38), chrome=P('Chrome', (.80, .81, .83), .05, 1.), smokechrome=P('Dark chrome', (.32, .32, .34), .12, 1.), enamel=P('Enamel', (.002, .002, .0025), .3, 0, 1.),
        sign=glow('Sign', (.92, .97, 1.), 2.), strip=glow('Strip', (.90, .96, 1.), 2.6), screen=glow('Screen', (1, 1, 1), .75), lampmark=glow('Mark light', PINK, 2.5, False), sodium=glow('Street lamp', (1., .62, .28), 170.))
    t = M['screen'].node_tree; i = node(M['screen'], 'ShaderNodeTexImage'); i.image = bpy.data.images.load(TEX + '/screen.png'); t.links.new(i.outputs[0], t.nodes['Principled BSDF'].inputs['Emission Color'])
    # the car: which parts are carbon, which lamps are pink
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.split('.')[0] in ('Bonnet', 'Boot', 'Lip', 'Mirror', 'Splitter', 'Valance', 'Sill', 'Side blade', 'Diffuser', 'Diffuser fin'): o.data.materials[0] = weave
        if o.type == 'MESH' and o.name.split('.')[0] == 'Body':        # the roof too: everything above the glass
            v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); c = np.array([v[list(p.vertices)].mean(0) for p in o.data.polygons]); o.data.materials.append(weave); o.data.polygons.foreach_set('material_index', ((c[:, 2] > 1.10) & (np.abs(c[:, 1]) < .52) & (c[:, 0] > -1.2)).astype('i4'))
    E = lambda k, col, s: (setattr(C[k].node_tree.nodes['Principled BSDF'].inputs['Emission Color'], 'default_value', (*col, 1)), setattr(C[k].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', s)); E('lampline', PINK, 30.); E('tail', RED, 7.); E('tailcore', (1., .060, .012), 12.); E('dash', (.3, .7, 1.), .12)
    for k, col, met, ro in (('rim', (.20, .20, .21), 1., .24), ('caliper', (.55, .012, .16), 0., .3), ('pipe', (.74, .75, .78), 1., .10)): b = C[k].node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (*col, 1); b['Metallic'].default_value = met; b['Roughness'].default_value = ro
    G, N_ = car['P'], car['N']; row = G[:, -1]; i = int(np.argmin(np.abs(row[:, 0] - 2.262))); n = N_[i, -1] * [1, 0, 1]; emblem(M, body, row[i], n / np.linalg.norm(n)); print('emblem at', row[i].round(3), n.round(2)); mirror(M, weave, body); gill(M, car, body); say('dressed')
    # ground, islands
    put('Ground', Mesh([(-30, -26, 0), (13, -26, 0), (13, 26, 0), (-30, 26, 0)], [(0, 1, 2, 3)]), concrete()); kerb = P('Kerb', (.42, .41, .39), .7); yellow = P('Yellow', (.62, .36, .02), .45, 0, .3)
    for y0 in (-9.2, -3.25, 3.25, 9.2):
        w = np.linspace(-math.pi / 2, math.pi / 2, 17); out = np.concatenate([np.stack([3.9 + .55 * np.cos(w), .55 * np.sin(w)], 1), np.stack([-3.9 - .55 * np.cos(w), -.55 * np.sin(w)], 1)]); k = len(out); v = np.concatenate([np.column_stack([out * [1, 1], np.full(k, z)]) if j == 0 else np.column_stack([out * (1 - .012 / 4), np.full(k, z)]) for j, z in enumerate((0, .150))]); f = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k, 2 * k))]; put('Island', Mesh(v, f), kerb, (0, y0, 0), sharp=True); put('Island top', Mesh(np.column_stack([out * .93, np.full(k, .152)]), [tuple(range(k))]), bpy.data.materials['Concrete'], (0, y0, 0), sharp=True)
        for x0 in (-1.05, 1.75): pump(M, (x0, y0, .15), 0.)
        box('Column', (-2.90, y0 - .19, .15), (-2.52, y0 + .19, 4.75), M['white'], .03); box('Column foot', (-2.93, y0 - .22, .15), (-2.49, y0 + .22, .95), M['black'], .01); word('Number', str({-9.2: 1, -3.25: 2, 3.25: 3, 9.2: 4}[y0]), .30, M['white'], (-2.71 + .222, y0, .60), (math.pi / 2, 0, math.pi / 2), .001); word('Number', str({-9.2: 1, -3.25: 2, 3.25: 3, 9.2: 4}[y0]), .30, M['white'], (-2.71 - .222, y0, .60), (math.pi / 2, 0, -math.pi / 2), .001)
        for x0 in (-4.05, 4.05): w = np.linspace(0, math.pi, 21); p = np.concatenate([[(-.24, 0)], np.stack([-.24 + .12 - .12 * np.cos(w[:11]), .66 + .12 * np.sin(w[:11])], 1), np.stack([.12 - .12 * np.cos(w[10:]), .66 + .12 * np.sin(w[10:])], 1), [(.24, 0)]]); put('Hoop', tube(np.column_stack([0 * p[:, 0], p]), .038, 16), yellow, (x0, y0, .15))
        box('Bin', (2.72, y0 - .21, .15), (3.12, y0 + .21, 1.05), M['case'], .03); box('Bin mouth', (2.705, y0 - .13, .80), (3.135, y0 + .13, .95), M['black'], .01); put('Bucket', lathe([(0, .0), (.10, .0), (.125, .26), (.118, .26), (.10, .03)], 40, 'z'), M['blue'], (-1.95, y0 - .30, .15)); put('Squeegee', tube([(-1.95, y0 - .30, .25), (-1.90, y0 - .22, .85)], .009, 8), M['steel'])
    say('islands')
    # the roof: long steel trays, square lamps in three rows, a lit edge
    m = M['tray'] = P('Tray', (.42, .42, .41), .36); t = m.node_tree; g = node(m, 'ShaderNodeNewGeometry'); s = node(m, 'ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Position'], s.inputs[0]); u = L._m(m, 'ABSOLUTE', L._m(m, 'SUBTRACT', L._m(m, 'FLOORED_MODULO', s.outputs[1], .30), .15)); h = L._m(m, 'SMOOTH_MIN', L._m(m, 'MULTIPLY', L._m(m, 'SUBTRACT', .15, u), 1.), .012, .004); p = node(m, 'ShaderNodeBump', Strength=1., Distance=1.); t.links.new(h, p.inputs['Height']); t.links.new(p.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
    put('Roof', Mesh([(-8.2, -11.2, 4.75), (-8.2, 11.2, 4.75), (8.2, 11.2, 4.75), (8.2, -11.2, 4.75)], [(0, 1, 2, 3)]), m); box('Roof body', (-8.2, -11.2, 4.76), (8.2, 11.2, 5.5), M['black'], .01)
    for lo, hi in (((-8.3, -11.3, 4.62), (-8.2, 11.3, 5.6)), ((8.2, -11.3, 4.62), (8.3, 11.3, 5.6)), ((-8.3, -11.3, 4.62), (8.3, -11.2, 5.6)), ((-8.3, 11.2, 4.62), (8.3, 11.3, 5.6))): box('Fascia', lo, hi, M['case'], .01)
    for lo, hi in (((-8.34, -11.34, 4.70), (-8.30, 11.34, 4.76)), ((8.30, -11.34, 4.70), (8.34, 11.34, 4.76)), ((-8.34, -11.34, 4.70), (8.34, -11.30, 4.76)), ((-8.34, 11.30, 4.70), (8.34, 11.34, 4.76))): box('Roof line', lo, hi, M['strip'], .004)
    bank = [glow('Lamp row %d' % i, LAMPS, LAMP) for i in range(3)]
    for i, x0 in enumerate((-6.3, -3.9, -1.3, 1.3, 3.9, 6.3)):
        for y0 in (-9.6, -7.2, -4.9, -1.35, 1.35, 4.9, 7.2, 9.6): box('Lamp frame', (x0 - .18, y0 - .18, 4.70), (x0 + .18, y0 + .18, 4.76), M['white'], .008); put('Roof lamp', Mesh([(x0 - .13, y0 - .13, 4.697), (x0 - .13, y0 + .13, 4.697), (x0 + .13, y0 + .13, 4.697), (x0 + .13, y0 - .13, 4.697)], [(0, 1, 2, 3)]), bank[i // 2], sharp=True)
    say('roof')
    # the shop behind: a glass box, shelves, fridges
    X = -17.; shelf = P('Shelf', (.5, .5, .5), .5); inner = glow('Shop lamp', (1., .93, .82), 3.6); wall = P('Shop wall', (.45, .44, .42), .7); box('Shop floor', (X - 6, -9, 0), (X, 9, .06), wall); box('Shop back', (X - 6.1, -9, 0), (X - 6, 9, 3.4), wall); box('Shop roof', (X - 6.4, -9.4, 3.2), (X + .5, 9.4, 4.1), M['case'], .01); box('Shop line', (X + .50, -9.4, 3.26), (X + .54, 9.4, 3.32), M['strip'], .004); [box('Shop side', (X - 6, y0 - .1, 0), (X, y0 + .1, 3.3), M['case']) for y0 in (-9.1, 9.1)]
    for y0 in np.linspace(-9, 9, 11): box('Mullion', (X - .05, y0 - .035, 0), (X + .03, y0 + .035, 3.25), M['black'], .004)
    word('Shop sign', SHOP, .72, glow('Shop sign', (.95, .98, 1.), 3.), (X + .56, 0, 3.68), (math.pi / 2, 0, math.pi / 2), .02)
    for x0 in (-1.6, -3.6): [box('Shop lamp', (X + x0 - .08, y0 - 1.1, 3.14), (X + x0 + .08, y0 + 1.1, 3.18), inner, .004) for y0 in (-6.6, -3.3, 0, 3.3, 6.6)]
    goods = [P('Goods %d' % i, tuple(np.array(c) * .8), .4) for i, c in enumerate([(.7, .05, .04), (.05, .25, .6), (.8, .55, .05), (.06, .42, .14), (.75, .72, .66), (.5, .08, .35), (.9, .3, .05), (.12, .12, .14)])]
    for x0, ys in ((X - 1.6, (-7, -4.6, -2.2, 2.4, 4.8, 7.2)), (X - 3.4, (-6.2, -3.4, 3.4, 6.4))):
        for y0 in ys:
            for z0 in (.15, .55, .95, 1.35):
                box('Shelf', (x0 - .22, y0 - .95, z0 - .02), (x0 + .22, y0 + .95, z0), shelf, .003); y = y0 - .92
                while y < y0 + .84: w = r.uniform(.06, .17); h = r.uniform(.14, .33); g_ = goods[r.integers(8)]; box('Goods', (x0 - .15, y, z0), (x0 + .18, y + w, z0 + h), g_, .004); y += w + r.uniform(.004, .03)
    cold = glow('Fridge', (.80, .93, 1.), .9)
    for y0 in np.linspace(-8, 8, 9): box('Fridge light', (X - 5.98, y0 - .82, .3), (X - 5.90, y0 + .82, 2.25), cold, .004); [box('Bottles', (X - 5.7, y0 - .80 + .10 * i, z0), (X - 5.62, y0 - .73 + .10 * i, z0 + .27), goods[(i // 3 + int(z0 * 7) + int(y0)) % 8], .01) for z0 in (.4, .85, 1.3, 1.75) for i in range(16)]
    glass = put('Shop glass', Mesh([(X, -9, .06), (X, 9, .06), (X, 9, 3.25), (X, -9, 3.25)], [(0, 1, 2, 3)]), L.glass('Shop glass', (.92, .94, .94)), sharp=True); say('shop')
    # the road ahead, its lamps, the town far away
    road = P('Asphalt', (.045, .045, .047), .62); t = road.node_tree; nz = node(road, 'ShaderNodeTexNoise', Scale=90., Detail=4.); tc = node(road, 'ShaderNodeTexCoord'); t.links.new(tc.outputs['Object'], nz.inputs[0]); p = node(road, 'ShaderNodeBump', Strength=.6, Distance=.01); t.links.new(nz.outputs[0], p.inputs['Height']); t.links.new(p.outputs[0], t.nodes['Principled BSDF'].inputs['Normal']); grass = P('Grass', (.014, .020, .010), .9)
    put('Road', Mesh([(15, -300, -.02), (24, -300, -.02), (24, 300, -.02), (15, 300, -.02)], [(0, 1, 2, 3)]), road); put('Verge', Mesh([(13, -300, -.03), (15, -300, -.03), (15, 300, -.03), (13, 300, -.03)], [(0, 1, 2, 3)]), grass); put('Field', Mesh([(-300, -300, -.06), (300, -300, -.06), (300, 300, -.06), (-300, 300, -.06)], [(0, 1, 2, 3)]), grass)
    for x0 in (14.95, 24.05): box('Road kerb', (x0 - .08, -300, -.05), (x0 + .08, 300, .10), kerb, .01)
    for x0 in (19.40, 19.62): box('Road line', (x0 - .05, -300, -.021), (x0 + .05, 300, -.0165), yellow, .001)
    for x0 in (15.5, 23.5): box('Road edge', (x0 - .06, -300, -.021), (x0 + .06, 300, -.0165), M['white'], .001)
    pole = P('Pole', (.12, .12, .12), .5, .6)
    for y0 in range(-130, 140, 26): put('Pole', tube([(25.2, y0, 0), (25.2, y0, 6.5), (24.6, y0, 8.0), (22.6, y0, 8.4)], [.08, .06, .05, .04], 10), pole); box('Street lamp', (22.0, y0 - .14, 8.33), (22.9, y0 + .14, 8.37), M['sodium'], .004); box('Street head', (21.9, y0 - .18, 8.37), (23.0, y0 + .18, 8.48), pole, .02)
    k = 520; th = r.uniform(0, 2 * math.pi, k); d = r.uniform(90, 260, k); q = np.stack([d * np.cos(th), d * np.sin(th), 1 + np.abs(r.normal(0, 5.5, k))], 1); q = q[(q[:, 0] > 40) | (q[:, 0] < -45) | (np.abs(q[:, 1]) > 60)]
    for i, (col, st) in enumerate((((1., .60, .28), 34.), ((1., .85, .65), 28.), ((.7, .85, 1.), 24.), ((1., .12, .05), 22.))): w = q[i::4] if i < 3 else q[3::12]; c = bpy.data.pointclouds.new('Town'); c.resize(len(w)); c.attributes['position'].data.foreach_set('vector', w.astype('f4').ravel()); (c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', r.uniform(.10, .34, len(w)).astype('f4')); c.materials.append(glow('Town %d' % i, col, st, False)); sc.collection.objects.link(bpy.data.objects.new('Town', c))
    # two cars that pass on the road
    head, back = glow('Traffic head', (1., .93, .80), 160., False), glow('Traffic tail', (1., .02, .01), 40., False)
    for nm, k in (('Traffic 0', 1), ('Traffic 1', -1)):
        e = bpy.data.objects.new(nm, None); sc.collection.objects.link(e); put('Shell', ellipsoid((0, 0, .55), (.88, 2.2, .42), 40, 20, .55), M['gloss'], parent=e); put('Cabin', ellipsoid((0, -.2 * k, .98), (.74, 1.25, .46), 40, 20, .6), M['gloss'], parent=e)
        for x0 in (-.62, .62): put('Head', ellipsoid((x0, 2.12 * k, .64), (.13, .05, .06)), head, parent=e); put('Back', ellipsoid((x0, -2.14 * k, .74), (.17, .05, .05)), back, parent=e)
        q = bpy.data.lights.new('Beam', 'SPOT'); q.energy = 900.; q.spot_size = .9; q.color = (1., .93, .80); q.shadow_soft_size = .1; o = bpy.data.objects.new('Beam', q); sc.collection.objects.link(o); o.parent = e; o.location = (0, 2.3 * k, .66); o.rotation_euler = (math.radians(84), 0, 0 if k > 0 else math.pi)
    w = bpy.data.worlds.new('Night'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; tc = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], s.inputs[0]); cr = t.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position, e[0].color = .0, (.030, .017, .012, 1); e[1].position, e[1].color = .45, (.0012, .0016, .0032, 1); x = e.new(.10); x.color = (.0095, .0068, .0080, 1); t.links.new(s.outputs[2], cr.inputs[0]); t.links.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.
    say('road'); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(CACHE + '/station.blend'), compress=False); say('saved')


def setup(sc, scale):
    c = bpy.data.objects.new('Lens', bpy.data.cameras.new('Lens')); sc.collection.objects.link(c); sc.camera = c; d = c.data; d.type = 'PANO'; d.panorama_type = 'FISHEYE_EQUISOLID'; d.fisheye_fov = math.radians(170); d.sensor_fit = 'VERTICAL'; d.sensor_height = 34.6; d.sensor_width = 34.6 * 9 / 16; d.clip_start = .02; d.clip_end = 700; d.dof.use_dof = True; d.dof.aperture_fstop = 5.6; c.rotation_mode = 'QUATERNION'; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, N - 1
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, int(scale * 100); r.use_motion_blur = True; r.motion_blur_shutter = .5; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = .25; v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = 6000, 6
    body = bpy.data.objects['Sprung']
    for y0 in (.72, -.72):                                          # what the eyes and the tail throw on the ground
        for nm, x0, z0, col, e, tilt in (('Eye', 2.30, .60, PINK, 9., -1.15), ('Rear', -2.42, .80, RED, 3.0, 1.25)): q = bpy.data.lights.new(nm, 'AREA'); q.shape = 'RECTANGLE'; q.size, q.size_y = .05, .34; q.color = col; q.energy = e; q.spread = 2.6; o = bpy.data.objects.new(nm, q); sc.collection.objects.link(o); o.parent = body; o.location = (x0, y0, z0); o.rotation_euler = (0, tilt, 0)


def pose(sc, f):
    from mathutils import Vector
    cam = sc.camera; cam.animation_data_clear(); d = cam.data; last = None
    for g in (f - 1, f, f + 1):
        v = fly.lens(g / BEAT); cam.location = v[:3]; q = fly.turn(v); q = -q if last and last.dot(q) < 0 else q; last = q; cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=g); cam.keyframe_insert('rotation_quaternion', frame=g)
    v = fly.lens(f / BEAT); d.fisheye_lens = float(v[7]); d.dof.focus_distance = max(.12, float(np.linalg.norm(v[3:6] - v[:3])) * .96); beat = f / BEAT; E = lambda n, s: setattr(bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', s)
    for i in range(3): E('Lamp row %d' % i, LAMP * lamp(beat + .04, i))
    for n, x0, q0, sp in (('Traffic 0', 17.4, 13.4, 20.), ('Traffic 1', 21.6, 14.5, -17.)):
        o = bpy.data.objects[n]; o.animation_data_clear(); [(setattr(o, 'location', (x0, (g / BEAT - q0) * S * sp, 0)), o.keyframe_insert('location', frame=g)) for g in (f - 1, f, f + 1)]
        for c in o.children_recursive: c.hide_render = not 9.5 < beat < 17.5
    body = bpy.data.objects['Sprung']; body.animation_data_clear()                      # the engine twists the shell on its springs, and shakes it a little at idle
    for g in (f - 1, f, f + 1): u = g / BEAT; p_ = float(rev(u - .10)); body.rotation_euler = (.0062 * p_ + .0004 * math.sin(g / FPS * 71), -.0016 * p_, 0); body.location = (0, 0, .0004 * math.sin(g / FPS * 83)); body.keyframe_insert('rotation_euler', frame=g); body.keyframe_insert('location', frame=g)
    k = eyes(beat); h = k * tail(beat); E('Lamp line', 4.2 * k); E('Mark light', 3.5 * k); E('Tail line', 3.2 * h); E('Tail core', 7. * h)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith(('Eye', 'Rear')): o.data.energy = 9. * k if o.name.startswith('Eye') else 3.0 * h
    sc.frame_set(f)


def frames(which, scale=1., spp=96, out='frames', noise=.015):
    sc = bpy.context.scene; L.gpu(sc, spp, noise); setup(sc, scale); sc.cycles.use_light_tree = True; d = os.path.abspath(os.path.join(HERE, '..', out)); os.makedirs(d, exist_ok=True); p = bpy.context.preferences.addons['cycles'].preferences; print('CARD', p.compute_device_type, [q.name for q in p.devices if q.use], flush=True)
    for f in which:
        t = time.time(); p = os.path.join(d, '%04d.png' % f)
        if out.startswith('frames') and os.path.exists(p): continue
        pose(sc, f); sc.render.filepath = p + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.png', p); print('frame %d %.1f s' % (f, time.time() - t), flush=True)
    print('DONE', len(which), flush=True)


if a[0] == 'save': make()
elif a[0] == 'frames': w = a[1]; w = [int(q) for q in w.split(',') if q] if ',' in w or w.isdigit() else list(range(*[int(q) for q in w.split(':')])); frames(w, float(a[2]) if len(a) > 2 else 1., int(a[3]) if len(a) > 3 else 96, a[4] if len(a) > 4 else 'frames')
