"""The house by the lake, its rooms, its ground and trees. blender -b -P place.py   builds cache/house.blend"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector
from surf import *
from mats import principled, node, glass
import nature as T
CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); TEX = os.path.join(CACHE, 'tex'); FIR = os.path.join(os.environ.get('PHOTOREAL_ASSETS') or os.path.join(HERE, '..', 'assets'), 'fir', 'fir_sapling_medium_2k.blend')
r = np.random.default_rng(8); M = {}


# ---------------------------------------------------------------- materials
def picture(m, file, size, data=True, way='flat', world=True):
    """A sheet laid on every face, size metres across. way 'up' stands the boards on end."""
    t = m.node_tree; k = t.links.new; i = node(m, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True); i.interpolation = 'Cubic'; i.projection = 'BOX'; i.projection_blend = 0.
    if data: i.image.colorspace_settings.name = 'Non-Color'
    g = node(m, 'ShaderNodeNewGeometry').outputs['Position'] if world else node(m, 'ShaderNodeTexCoord').outputs['Object']; v = node(m, 'ShaderNodeVectorMath', operation='SCALE'); k(g, v.inputs[0]); v.inputs['Scale'].default_value = 1 / size; o = v.outputs[0]
    if way == 'up': s = node(m, 'ShaderNodeSeparateXYZ'); k(o, s.inputs[0]); a = node(m, 'ShaderNodeMath', operation='ADD'); k(s.outputs[0], a.inputs[0]); k(s.outputs[1], a.inputs[1]); c = node(m, 'ShaderNodeCombineXYZ'); k(s.outputs[2], c.inputs[0]); k(s.outputs[2], c.inputs[1]); k(a.outputs[0], c.inputs[2]); o = c.outputs[0]
    if way == 'deep': s = node(m, 'ShaderNodeSeparateXYZ'); k(o, s.inputs[0]); c = node(m, 'ShaderNodeCombineXYZ'); k(s.outputs[1], c.inputs[0]); k(s.outputs[0], c.inputs[1]); k(s.outputs[2], c.inputs[2]); o = c.outputs[0]
    k(o, i.inputs[0]); return i.outputs[0]


def clad(name, sheet, size, depth, rough=None, way='flat', world=True, tint=(1, 1, 1), spec=.5, coat=0.):
    m = principled(name, (.5,) * 3, .5, coat=coat, coat_rough=.18); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = spec; a = dict(size=size, way=way, world=world); x = node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = 1.; x.inputs[7].default_value = (*tint, 1); t.links.new(picture(m, sheet + '_col.png', data=False, **a), x.inputs[6]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    if rough is None: t.links.new(picture(m, sheet + '_rough.png', **a), b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = rough
    p = node(m, 'ShaderNodeBump', Strength=1., Distance=depth); t.links.new(picture(m, sheet + '_height.png', **a), p.inputs['Height']); t.links.new(p.outputs[0], b.inputs['Normal']); return m


def cloth(name, color, scale=900., depth=.0006, rough=.9, vary=.10):
    m = principled(name, color, rough); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .25; tc = node(m, 'ShaderNodeTexCoord'); n = node(m, 'ShaderNodeTexNoise', Scale=scale, Detail=3.); w = node(m, 'ShaderNodeTexNoise', Scale=5., Detail=4.); [t.links.new(tc.outputs['Object'], q.inputs['Vector']) for q in (n, w)]
    p = node(m, 'ShaderNodeBump', Strength=.8, Distance=depth); t.links.new(n.outputs[0], p.inputs['Height']); p2 = node(m, 'ShaderNodeBump', Strength=.5, Distance=.02); t.links.new(w.outputs[0], p2.inputs['Height']); t.links.new(p.outputs[0], p2.inputs['Normal']); t.links.new(p2.outputs[0], b.inputs['Normal']); return m


def lampish(name, color, strength=0.):
    m = principled(name, (.8, .78, .74), .5, emit=color, strength=strength); return m


def water():
    m = principled('Lake', (.0025, .0062, .0062), .015, ior=1.33); t = m.node_tree; b = t.nodes['Principled BSDF']; g = node(m, 'ShaderNodeNewGeometry'); s = node(m, 'ShaderNodeMapping'); s.name = 'Drift'; s.inputs['Scale'].default_value = (1, .45, 1); t.links.new(g.outputs['Position'], s.inputs[0]); out = None
    for sc, d, det in ((.35, .010, 2.), (2.4, .0022, 3.), (11., .0005, 2.)):
        n = node(m, 'ShaderNodeTexNoise', noise_dimensions='4D', Scale=sc, Detail=det); n.name = 'Ripple %g' % sc; t.links.new(s.outputs[0], n.inputs['Vector']); p = node(m, 'ShaderNodeBump', Strength=1., Distance=d); t.links.new(n.outputs[0], p.inputs['Height'])
        if out: t.links.new(out, p.inputs['Normal'])
        out = p.outputs[0]
    t.links.new(out, b.inputs['Normal']); return m


def leafy(name, a, b_, trans=.45):
    """Blades: every tuft its own green, light comes through."""
    m = principled(name, a, .55); t = m.node_tree; b = t.nodes['Principled BSDF']; o = node(m, 'ShaderNodeObjectInfo'); x = node(m, 'ShaderNodeMix', data_type='RGBA'); x.inputs[6].default_value, x.inputs[7].default_value = (*a, 1), (*b_, 1); t.links.new(o.outputs['Random'], x.inputs[0]); t.links.new(x.outputs[2], b.inputs['Base Color']); tr = node(m, 'ShaderNodeBsdfTranslucent'); t.links.new(x.outputs[2], tr.inputs[0]); mx = node(m, 'ShaderNodeMixShader'); mx.inputs[0].default_value = trans; t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.nodes['Material Output'].inputs[0]); return m


def materials():
    M.update(wall=clad('Concrete', 'wall', 2.6, .010), cedar=clad('Cedar', 'cedar', 2.1, .007, way='up', spec=.3), soffit=clad('Soffit', 'cedar', 2.1, .005, spec=.3), oak=clad('Oak floor', 'oak', 2.5, .0012, way='deep', coat=.12), deck=clad('Deck', 'deck', 2.5, .008), pier=clad('Pier', 'deck', 2.5, .008, way='flat'), gravel=clad('Gravel', 'gravel', 2.2, .012, .9), ply=clad('Ply', 'oak', 1.6, .0008, .35, world=False, tint=(.62, .50, .42), coat=.25), table=clad('Table', 'oak', 3.4, .0008, .38, world=False, tint=(.55, .45, .38), coat=.2))
    p = principled('Plaster', (.74, .715, .675), .85); t = p.node_tree; q = node(p, 'ShaderNodeBump', Strength=.6, Distance=.004); t.links.new(picture(p, 'plaster_height.png', 1.7), q.inputs['Height']); t.links.new(q.outputs[0], t.nodes['Principled BSDF'].inputs['Normal']); M['plaster'] = p
    M.update(black=principled('Black steel', (.018, .018, .019), .42, .6), steel=principled('Steel', (.55, .55, .56), .3, 1.), glass=glass('Pane', (.955, .97, .965)), sofa=cloth('Sofa', (.36, .335, .30)), rug=cloth('Rug', (.50, .465, .41), 260., .006), linen=cloth('Linen', (.70, .67, .62), 700.), rust=cloth('Rust cloth', (.36, .115, .045)), ink=cloth('Ink cloth', (.045, .065, .085)), leather=cloth('Leather', (.115, .045, .020), 240., .0008, .42), stone=principled('Dark stone', (.05, .05, .052), .25, coat=.3), clay=cloth('Clay', (.42, .30, .21), 60., .001, .75), white=principled('Porcelain', (.8, .79, .77), .25, coat=.5), green=principled('Leaf green', (.035, .085, .025), .4, coat=.2), rock=cloth('Rock', (.14, .135, .125), 14., .02), hull=principled('Hull', (.62, .60, .55), .35, coat=.6), lake=water())
    s = bpy.data.materials.new('Sheer'); s.use_nodes = True; t = s.node_tree; t.nodes.clear(); o = node(s, 'ShaderNodeOutputMaterial'); a, b_, c, d, e = node(s, 'ShaderNodeBsdfTranslucent', Color=(.86, .84, .79, 1)), node(s, 'ShaderNodeBsdfDiffuse', Color=(.80, .78, .73, 1)), node(s, 'ShaderNodeBsdfTransparent'), node(s, 'ShaderNodeMixShader'), node(s, 'ShaderNodeMixShader'); d.inputs[0].default_value = .45; e.inputs[0].default_value = .30; t.links.new(a.outputs[0], d.inputs[1]); t.links.new(b_.outputs[0], d.inputs[2]); t.links.new(d.outputs[0], e.inputs[1]); t.links.new(c.outputs[0], e.inputs[2]); t.links.new(e.outputs[0], o.inputs[0]); M['sheer'] = s
    for n in ('tower', 'study', 'bed', 'living', 'dining', 'deck'): M['glow ' + n] = lampish('Glow ' + n, (1., .60, .28))


def haze(m, far=1300.):
    """Air between the lens and what is far away: it takes the colour of the sky, set by the clock."""
    t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); s = o.inputs['Surface'].links[0].from_socket; g = bpy.data.node_groups.get('Air')
    if not g: g = bpy.data.node_groups.new('Air', 'ShaderNodeTree'); g.use_fake_user = True; g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor'); c = g.nodes.new('ShaderNodeRGB'); c.name = 'Tone'; g.links.new(c.outputs[0], g.nodes.new('NodeGroupOutput').inputs[0])
    a = node(m, 'ShaderNodeGroup'); a.node_tree = g; e = node(m, 'ShaderNodeEmission'); t.links.new(a.outputs[0], e.inputs[0]); cam = node(m, 'ShaderNodeCameraData'); q = node(m, 'ShaderNodeMath', operation='DIVIDE'); t.links.new(cam.outputs['View Distance'], q.inputs[0]); q.inputs[1].default_value = -far; x = node(m, 'ShaderNodeMath', operation='EXPONENT'); t.links.new(q.outputs[0], x.inputs[0]); mx = node(m, 'ShaderNodeMixShader'); t.links.new(x.outputs[0], mx.inputs[0]); t.links.new(e.outputs[0], mx.inputs[1]); t.links.new(s, mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs['Surface']); m.cycles.emission_sampling = 'NONE'


# ---------------------------------------------------------------- pieces
def put(name, mesh, mat, at=(0, 0, 0), turn=0., parent=None, sharp=False):
    o = to_object(name, mesh, M[mat], parent, smooth=not sharp); o.location = at; o.rotation_euler = (0, 0, turn); return o


def box(name, lo, hi, mat, soft=.006, parent=None, seg=2):
    import bmesh
    lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); c, h = (lo + hi) / 2, (hi - lo) / 2; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.); [setattr(v, 'co', Vector(np.array(v.co) * h)) for v in bm.verts]
    if soft: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(soft, *(h * .9)), segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M[mat]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = c; o.parent = parent; return o


def group(name, at, turn=0.): e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = at; e.rotation_euler = (0, 0, turn); return e


def pillow(name, size, mat, at, turn=(0, 0, 0), parent=None, power=.42, puff=.10):
    """Upholstery: a soft box whose faces swell."""
    m = ellipsoid((0, 0, 0), np.array(size) / 2, 48, 30, power); q = np.clip(np.abs(m.v / (np.array(size) / 2)), 0, 1); g = 1 - q ** 2; swell = np.stack([g[:, 1] * g[:, 2], g[:, 0] * g[:, 2], g[:, 0] * g[:, 1]], 1); m.v = m.v + np.sign(m.v) * np.min(size) * puff * swell * np.clip(q * 2 - 1, 0, 1)
    o = put(name, m, mat, at, 0, parent); o.rotation_euler = turn; return o


def ribbon(profile, width, thick, bow=0.):
    """A bent sheet: a profile in x and z, width along y."""
    p = np.array(profile, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1); L = len(p); ys = np.linspace(-1, 1, 13); V = []
    for sg in (1, -1):
        for y in ys: q = p + n * (sg * thick / 2 * (1 - .5 * abs(y) ** 12) + bow * y * y); V.append(np.stack([q[:, 0], np.full(L, y * width / 2), q[:, 1]], 1))
    k = len(ys); a = np.arange(2 * k * L).reshape(2, k, L); F = []
    for s in (0, 1):
        for j in range(k - 1):
            for i in range(L - 1): f = (a[s, j, i], a[s, j, i + 1], a[s, j + 1, i + 1], a[s, j + 1, i]); F.append(f if s else f[::-1])
    for i in range(L - 1): F += [(a[0, 0, i], a[0, 0, i + 1], a[1, 0, i + 1], a[1, 0, i]), (a[0, -1, i + 1], a[0, -1, i], a[1, -1, i], a[1, -1, i + 1])]
    for j in range(k - 1): F += [(a[0, j + 1, 0], a[0, j, 0], a[1, j, 0], a[1, j + 1, 0]), (a[0, j, -1], a[0, j + 1, -1], a[1, j + 1, -1], a[1, j, -1])]
    return Mesh(np.concatenate(V), F)


def panes(a, b, z0, z1, n, skip=(), rail=.05, name='Frame'):
    """Glazing between two points: black posts and rails, one sheet of glass in each bay."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); along = abs(d[0]) > abs(d[1]); w = rail / 2; dp = .045
    def bar(p, q, lo, hi): e = np.array([w, dp]) if along else np.array([dp, w]); box(name, (*(np.minimum(p, q) - e), lo), (*(np.maximum(p, q) + e), hi), 'black', .003)
    for i in range(n + 1): p = a + d * i / n; bar(p, p, z0, z1)
    bar(a, b, z0, z0 + rail); bar(a, b, z1 - rail, z1)
    for i in range(n):
        if i in skip: continue
        p, q = a + d * i / n, a + d * (i + 1) / n; put('Glass', Mesh([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], [(0, 1, 2, 3)]), 'glass', sharp=True)


def lampbulb(name, kind, at, watts, size=.06, spot=None):
    q = bpy.data.lights.new('Lamp ' + name, 'POINT' if spot is None else 'SPOT'); q.energy = 0; q.color = (1., .62, .32); q.shadow_soft_size = size; q['watts'] = watts; q['room'] = kind
    if spot: q.spot_size, q.spot_blend = spot, .7
    o = bpy.data.objects.new('Lamp ' + name, q); bpy.context.scene.collection.objects.link(o); o.location = at; o.visible_glossy = False; return o


def curtain(a, b, z0, z1, folds, mat='sheer', deep=.05, seed=0):
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); u = np.linspace(0, 1, folds * 14); n = np.array([-d[1], d[0]]) / L; q = np.random.default_rng(seed); ph = np.cumsum(q.uniform(.7, 1.3, len(u))); ph = ph / ph[-1] * folds * 2 * math.pi; v = np.linspace(0, 1, 10); am = deep * (.75 + .25 * np.sin(ph * .13))
    P = np.stack([np.concatenate([(a + d * u[:, None]) + n * (np.sin(ph) * am * (.7 + .5 * w) + .3 * am * np.sin(ph * 2.1 + w * 2))[:, None], np.full((len(u), 1), z1 + (z0 - z1) * w)], 1) for w in v]); k = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2]); put('Curtain', Mesh(P.reshape(-1, 3), np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)), mat)


# ---------------------------------------------------------------- furniture
def lounge(at, turn, cover='leather'):
    e = group('Lounge', at, turn); s = np.linspace(0, 1, 40); seat = np.stack([-.30 + .62 * s, .36 + .10 * s + .05 * np.sin(s * 2.6) - .10 * np.clip(s - .86, 0, 1) ** 1. * 2], 1); u = np.linspace(0, 1, 40); back = np.stack([-.27 - .34 * u ** 1.15, .44 + .62 * u - .02 * np.sin(u * 3)], 1)
    put('Shell', ribbon(seat, .66, .016, .02), 'ply', parent=e); put('Shell', ribbon(back, .62, .016, -.05), 'ply', parent=e); g = seat.copy(); g[:, 1] += .060 + .018 * np.sin(s * math.pi); c = ribbon(g, .60, .10, -.012); put('Seat', c, cover, parent=e); g = back.copy(); g += np.array([.058, .024]); put('Back', ribbon(g[:-2], .56, .085, -.05), cover, parent=e); pillow('Roll', (.12, .44, .17), cover, (-.50, 0, 1.0), (0, .45, 0), e)
    for y in (-.30, .30): put('Leg', tube([(.26, y, .0), (.23, y, .42), (.10, y, .47), (-.30, y, .40), (-.42, y, .0)], .011, 12), 'black', parent=e); put('Arm', tube([(.22, y * 1.13, .44), (.20, y * 1.13, .62), (-.30, y * 1.13, .64), (-.42, y * 1.1, .78)], [.012, .016, .018, .012], 12, flat=.5), 'ply', parent=e)
    return e


def sofa(at, turn, length=2.6):
    e = group('Sofa', at, turn); L = length / 2; box('Base', (-L, -.46, .12), (L, .46, .28), 'sofa', .04, e, 4); [box('Foot', (x - .02, y - .02, 0), (x + .02, y + .02, .13), 'black', .003, e) for x in (-L + .12, L - .12) for y in (-.36, .36)]; n = 3 if length > 2.2 else 2; w = (length - .36) / n
    for i in range(n): x = -L + .18 + w * (i + .5); pillow('Seat', (w - .01, .74, .21), 'sofa', (x, -.09, .37), parent=e, power=.30, puff=.07); pillow('Back', (w - .02, .24, .46), 'sofa', (x, .29, .62), (-.20, 0, 0), e, .38, .12)
    for s in (-1, 1): pillow('Arm', (.19, .92, .44), 'sofa', (s * (L - .09), 0, .38), parent=e, power=.28, puff=.04)
    pillow('Cushion', (.48, .17, .46), 'rust', (-L + .42, .06, .70), (-.35, 0, .25), e, .55, .2); pillow('Cushion', (.44, .16, .42), 'linen', (L - .44, .08, .68), (-.38, 0, -.3), e, .55, .2); return e


def shelf(x0, x1, y, z0, rows, deep=.28, seed=1, step=.40, cols=3):
    q = np.random.default_rng(seed); box('Shelf back', (x0, y - .02, z0), (x1, y, z0 + rows * step), 'ply', .002); cw = (x1 - x0) / cols; kinds = [cloth('Book %d' % i, c, 1500., .0002, .7) for i, c in enumerate([(.55, .50, .42), (.30, .08, .04), (.05, .09, .12), (.09, .12, .07), (.62, .58, .52), (.40, .24, .08), (.03, .03, .035), (.33, .30, .27)])]
    for i, k in enumerate(kinds): M['book%d' % i] = k
    for j in range(rows + 1): box('Shelf', (x0, y - deep, z0 + j * step - .013), (x1, y, z0 + j * step + .013), 'ply', .002)
    for i in range(cols + 1): box('Side', (x0 + i * cw - .012, y - deep, z0), (x0 + i * cw + .012, y, z0 + rows * step), 'ply', .002)
    for j in range(rows):
        for i in range(cols):
            x = x0 + i * cw + .03; end = x0 + (i + 1) * cw - .03; stop = x + (end - x) * q.uniform(.35, .98); z = z0 + j * step + .014
            while x < stop - .05: w = q.uniform(.014, .046); h = q.uniform(.19, .31); d = q.uniform(.15, .21); box('Book', (x, y - .04 - d, z), (x + w - .001, y - .04, z + h), 'book%d' % q.integers(8), .0015, seg=1); x += w
            if end - x > .22:
                c = ((x + end) / 2, y - .15, z)
                if q.uniform() < .55: hh = q.uniform(.12, .24); put('Vase', lathe([(0, 0), (.035, 0), (.055, hh * .3), (.050, hh * .6), (.018, hh * .86), (.024, hh), (.018, hh * .99), (.012, hh * .8)], 40, 'z'), ['white', 'clay', 'stone'][q.integers(3)], c)
                else: [box('Lying', (c[0] - .10, y - .22, z + k * .028), (c[0] + .10 - .01 * k, y - .06, z + k * .028 + .027), 'book%d' % q.integers(8), .0015, seg=1) for k in range(q.integers(2, 5))]


def pendant(name, room, at, drop, size=.24):
    x, y, z = at; put('Shade', lathe([(size * .16, size * .62), (size * .30, size * .60), (size * .70, size * .36), (size, .0), (size * .985, 0), (size * .68, size * .33), (size * .28, size * .56), (size * .16, size * .58)], 72, 'z'), 'black', (x, y, z)); put('Flex', tube([(x, y, z + size * .6), (x, y, z + drop)], .003, 8), 'black'); put('Bulb', ellipsoid((0, 0, 0), (.045,) * 3), 'glow ' + room, (x, y, z + size * .22)); lampbulb(name, room, (x, y, z + size * .02), 26., .07)


def standard(at, room='living'):
    x, y, z = at; put('Foot', lathe([(0, .02), (.13, .018), (.14, .006), (.14, 0)], 48, 'z'), 'black', at); put('Pole', tube([(x, y, z), (x, y, z + 1.35), (x + .02, y, z + 1.45)], .009, 10), 'black'); put('Drum', lathe([(.17, 0), (.215, 0), (.17, .27), (.16, .27), (.16, .27)], 64, 'z'), 'glow ' + room, (x, y, z + 1.36)); lampbulb('standard', room, (x, y, z + 1.62), 24., .10); lampbulb('standard low', room, (x, y, z + 1.32), 14., .10)


def plant(at, h=1.3, seed=0):
    q = np.random.default_rng(seed); put('Pot', lathe([(0, 0), (.13, 0), (.17, .30), (.155, .30), (.15, .26), (0, .26)], 48, 'z'), 'clay', at); L = Mesh()
    for i in range(15):
        a = i * 2.4 + q.uniform(-.3, .3); hh = h * q.uniform(.45, 1.); rr = q.uniform(.14, .40) * h; u = np.linspace(0, 1, 9); st = np.stack([np.cos(a) * rr * u ** 1.7, np.sin(a) * rr * u ** 1.7, .26 + hh * u * (1 - .18 * u)], 1); L.add(tube(st, .0045, 6)); c = st[-1]; d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); w = q.uniform(.09, .16) * h ** .5; ln = w * 2.5; g = []
        for p in np.linspace(0, 1, 11): m = c + d * ln * p * .9 + np.array([0, 0, .10 * p - .30 * p * p]) * ln * 1.6; ww = w * math.sin(math.pi * min(1, p * .92 + .06)) ** .75; g += [m - s * ww + np.array([0, 0, ww * .35]), m, m + s * ww + np.array([0, 0, ww * .35])]
        L.add(Mesh(np.array(g), [(3 * k + j, 3 * k + j + 1, 3 * k + j + 4, 3 * k + j + 3) for k in range(10) for j in range(2)]))
    put('Plant', L, 'green', at)


def chair(at, turn):
    e = group('Chair', at, turn); box('Seat', (-.22, -.21, .43), (.22, .21, .455), 'ply', .02, e, 3); s = np.linspace(-1, 1, 20); [put('Leg', tube([(x, y, 0), (x * .92, y * .92, .44)], [.011, .016], 10), 'ply', parent=e) for x in (-.21, .21) for y in (-.19, .19)]; put('Back', tube(np.stack([.24 * s, .20 + .05 * (1 - s * s), np.full(20, .76)], 1), .017, 10, flat=2.2), 'ply', parent=e); [put('Post', tube([(x, .19, .44), (x * 1.08, .21, .76)], .011, 8), 'ply', parent=e) for x in (-.21, .21)]; return e


# ---------------------------------------------------------------- the house
def house():
    G, F1, B = .60, 3.60, (-6.2, 2.4)                               # the floors, and the ends of the timber box
    box('Floor slab', (-4.7, 1.1, .05), (5.2, 8.1, G - .02), 'wall', .01); box('Oak', (-4.56, 1.24, G - .02), (2.4, 7.9, G), 'oak', 0); box('Deck', (-6.2, -3.2, .42), (5.2, 1.1, .54), 'deck', .01); box('Step', (-1.6, .86, .54), (2.2, 1.14, .57), 'wall', .01)
    for x in np.arange(-6, 5.3, 1.4): box('Pile', (x - .07, -3.0, -1.2), (x + .07, -2.86, .42), 'black', .01)
    panes((-4.62, 1.2), (2.4, 1.2), G, 3.30, 5, skip=(3,)); panes((-4.62, 1.2), (-4.62, 7.95), G, 3.30, 4); panes((-4.62, 7.95), (-.8, 7.95), G, 3.30, 3); box('Slid pane', (.98, 1.27, G), (1.03, 1.33, 3.30), 'black', .003); box('Back wall', (-.8, 7.8, G), (2.6, 8.1, 3.3), 'wall', .008)
    box('Ceiling', (-4.7, 1.1, 3.28), (2.4, 8.0, 3.32), 'plaster', 0); box('Slab', (B[0], -.3, 3.32), (B[1], 8.0, F1 - .02), 'black', .01); box('Soffit', (B[0], -.3, 3.27), (B[1], 1.1, 3.33), 'soffit', .004); box('Soffit', (B[0], 1.1, 3.27), (-4.7, 8.0, 3.33), 'soffit', .004)
    # the timber box
    box('Band', (B[0], -.36, 3.25), (B[1], -.28, 3.74), 'cedar', .004); box('Band', (B[0], -.36, 6.28), (B[1], -.28, 6.92), 'cedar', .004); box('Side', (B[0] - .06, -.36, 3.25), (B[0] + .16, 8.06, 6.92), 'cedar', .004); box('End', (B[0], 7.9, 3.25), (B[1], 8.06, 6.92), 'cedar', .004); box('Study floor', (-1.5, -.26, F1 - .02), (2.4, 7.9, F1), 'oak', 0); box('Bed floor', (B[0] + .1, -.26, F1 - .02), (-1.5, 7.9, F1), 'oak', 0); box('Upper ceiling', (B[0] + .1, -.26, 6.26), (B[1], 7.9, 6.30), 'plaster', 0)
    box('Roof', (B[0], -.3, 6.46), (B[1], 8.0, 6.74), 'gravel', .01); [box('Coping', lo, hi, 'black', .004) for lo, hi in (((B[0] - .09, -.40, 6.92), (B[1], -.18, 6.95)), ((B[0] - .09, 7.88, 6.92), (B[1], 8.10, 6.95)), ((B[0] - .09, -.40, 6.92), (B[0] + .20, 8.10, 6.95)))]; box('Skylight', (-.2, 3.2, 6.74), (1.2, 4.6, 6.98), 'black', .01); put('Glass', Mesh([(-.12, 3.28, 6.99), (1.12, 3.28, 6.99), (1.12, 4.52, 6.99), (-.12, 4.52, 6.99)], [(0, 1, 2, 3)]), 'glass', sharp=True); box('Vent', (-3.6, 5.4, 6.74), (-2.9, 6.1, 7.25), 'black', .01)
    box('Partition', (-1.56, .3, F1), (-1.44, 7.9, 6.28), 'plaster', .002); box('Bed back', (B[0] + .16, 4.6, F1), (-1.5, 4.72, 6.28), 'plaster', .002); box('Study back', (-1.44, 4.9, F1), (2.4, 5.02, 6.28), 'plaster', .002); box('Study side', (2.33, -.26, F1), (2.41, 5.0, 6.28), 'wall', .002)
    panes((B[0] + .16, -.12), (-1.5, -.12), F1, 6.28, 3); panes((-1.5, .0), (2.36, .0), F1, 6.28, 3)
    for x in np.arange(-1.46, 2.36, .118): box('Slat', (x - .019, -.36, 3.74), (x + .019, -.25, 6.28), 'cedar', .003)
    # the tower
    X0, X1, Y0, Y1, Z1 = 2.4, 5.2, .9, 6.6, 8.9; s0, s1 = 3.45, 4.05
    box('Tower', (X0, Y0, .05), (s0, Y0 + .25, Z1), 'wall', .012); box('Tower', (s1, Y0, .05), (X1, Y0 + .25, Z1), 'wall', .012); box('Tower', (s0 - .01, Y0 + .001, .05), (s1 + .01, Y0 + .249, 1.0), 'wall', 0); box('Tower', (s0 - .01, Y0 + .001, 8.0), (s1 + .01, Y0 + .249, Z1 - .001), 'wall', 0); box('Tower', (X0 + .001, Y0 + .25, .05), (X0 + .2, Y1, Z1 - .001), 'wall', .01); box('Tower', (X1 - .22, Y0 + .25, .05), (X1 - .001, Y1, Z1 - .001), 'wall', .01); box('Tower', (X0, Y1 - .22, .05), (X1, Y1, Z1), 'wall', .01); box('Tower roof', (X0 + .1, Y0 + .1, Z1 - .5), (X1 - .1, Y1 - .1, Z1 - .28), 'gravel', .01); panes((s0, Y0 + .14), (s1, Y0 + .14), 1.0, 8.0, 1, rail=.035); [box('Bar', (s0, Y0 + .10, z), (s1, Y0 + .18, z + .035), 'black', .002) for z in (3.3, 5.65)]
    for i in range(34): z = .75 + i * .19; y = 1.75 + (i if i < 17 else 33 - i) * .24; box('Tread', ((X0 + .25, X0 + 1.35)[i > 16], y, z), ((X0 + 1.3, X1 - .25)[i > 16], y + .27, z + .045), 'oak', .004)
    for z in (2.4, 4.6, 6.9): put('Globe', ellipsoid((0, 0, 0), (.10,) * 3), 'glow tower', (3.75, 2.2, z)); lampbulb('tower %g' % z, 'tower', (3.75, 2.2, z), 26., .10)
    # the pier and the boat
    box('Pier', (.55, -13.2, .36), (2.05, -3.2, .43), 'pier', .008); [box('Beam', (x - .05, -13.1, .20), (x + .05, -3.2, .36), 'black', .01) for x in (.75, 1.85)]; [put('Post', lathe([(0, -1.6), (.075, -1.6), (.075, z), (.06, z + .02), (0, z + .02)], 24, 'z'), 'black', (x, y, 0)) for y in (-13, -10, -7, -4.2) for x, z in ((.48, .34), (2.12, .34))]; [put('Mooring', lathe([(0, .3), (.075, .3), (.075, .95), (.06, .98), (0, .985)], 24, 'z'), 'black', (2.12, y, 0)) for y in (-13, -10)]
    for i, (x, y) in enumerate(((.70, -12.2), (.70, -8.6), (.70, -5.0), (-5.9, -2.9), (4.9, -2.9))): z = .43 if x > 0 and y < -3.2 else .54; box('Bollard', (x - .05, y - .05, z), (x + .05, y + .05, z + .42), 'black', .004); box('Bollard light', (x - .052, y - .052, z + .33), (x + .052, y + .052, z + .385), 'glow deck', .002); lampbulb('deck %d' % i, 'deck', (x, y, z + .55), 3.2, .05)
    s = np.linspace(0, 1, 40); half = .62 * np.clip(np.sin(math.pi * (.07 + .85 * s)), 0, 1) ** .62 * np.where(s > .8, 1 - ((s - .8) / .2) ** 2 * .95, 1); keel = -.16 + .30 * np.clip((s - .72) / .28, 0, 1) ** 2; gun = .30 + .16 * s ** 3 + .05 * (1 - s) ** 2; th = np.linspace(-math.pi / 2, math.pi / 2, 21); P = []
    for sg in (0, .022): P.append(np.stack([np.stack([(half[i] - sg) * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .7, np.full(21, -1.75 + 3.5 * s[i]), keel[i] + sg + (gun[i] - keel[i] - sg) * (1 - np.cos(th) ** .8)], 1) for i in range(40)]))
    e = group('Boat', (3.05, -8.7, 0), -.06); k = np.arange(840).reshape(40, 21); q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); put('Hull', Mesh(P[0].reshape(-1, 3), q), 'hull', parent=e); put('Inside', Mesh(P[1].reshape(-1, 3), q[:, ::-1]), 'ply', parent=e); [put('Gunwale', tube(P[0][:, j] + np.array([0, 0, .008]), .020, 10), 'ply', parent=e) for j in (0, 20)]; [box('Thwart', (-w, y - .11, .16), (w, y + .11, .185), 'ply', .006, e) for y, w in ((-1.1, .47), (-.1, .56), (.85, .47))]; put('Oar', tube([(-.12, -1.5, .22), (-.18, .9, .24)], .018, 10), 'ply', parent=e); put('Rope', tube([(-.05, 1.62, .44), (-.45, 1.5, .28), (-.9, 1.4, .62)], .008, 8), 'linen', parent=e)


def rooms():
    G, F1 = .60, 3.60
    box('Rug', (-4.0, 3.0, G), (-.7, 6.0, G + .016), 'rug', .006); sofa((-2.3, 6.1, G), 0.); lounge((-3.65, 3.5, G + .015), math.radians(28)); put('Low table', lathe([(0, .30), (.44, .30), (.455, .29), (.455, .275), (.43, .262), (.16, .235), (.12, .05), (.26, .0), (0, 0)], 96, 'z'), 'stone', (-2.35, 4.55, G + .015)); box('Book', (-2.52, 4.46, G + .316), (-2.24, 4.66, G + .345), 'ink', .002); put('Cup', lathe([(0, .004), (.028, .004), (.040, .06), (.043, .085), (.040, .085), (.036, .06), (.024, .012), (0, .012)], 40, 'z'), 'white', (-2.12, 4.38, G + .316)); put('Bowl', lathe([(0, 0), (.06, 0), (.13, .055), (.125, .055), (.055, .008), (0, .008)], 64, 'z'), 'clay', (-2.55, 4.78, G + .316)); standard((-.55, 6.6, G)); plant((-4.15, 6.9, G), 1.25, 2)
    shelf(-.5, 2.1, 7.78, G + .1, 6, seed=5); box('Table top', (.35, 3.1, G + .72), (1.25, 5.3, G + .755), 'table', .012, seg=3); [box('Trestle', (x - .02, y - .02, G), (x + .02, y + .02, G + .72), 'black', .003) for x in (.45, 1.15) for y in (3.35, 5.05)]; [chair((x, y, G), t) for x, y, t in ((.12, 3.7, math.pi / 2 + .08), (.10, 4.65, math.pi / 2 - .05), (1.50, 3.65, -math.pi / 2), (1.52, 4.7, -math.pi / 2 + .12))]; put('Vase', lathe([(0, 0), (.05, 0), (.085, .09), (.07, .20), (.028, .27), (.035, .30), (.028, .295), (.02, .25)], 64, 'z'), 'white', (.80, 4.0, G + .756)); [put('Twig', tube(np.array([(0, 0, .2), (.03 * a, .02, .5), (.16 * a, .06 * b, .85)]) + np.array([.80, 4.0, G + .756]), [.004, .003, .0015], 6), 'ply') for a, b in ((1, 1), (-1, 2), (.4, -2.5))]
    pendant('dining a', 'dining', (.80, 3.7, G + 1.55), 1.15); pendant('dining b', 'dining', (.80, 4.75, G + 1.55), 1.15); box('Picture frame', (2.33, 3.6, G + 1.0), (2.37, 5.0, G + 2.0), 'black', .003); box('Picture', (2.325, 3.63, G + 1.03), (2.335, 4.97, G + 1.97), 'linen', 0); [put('Paint', ellipsoid((2.324, 4.3 + y, G + 1.5 + z), (.003, a, b), 60, 20, 1.), c) for y, z, a, b, c in ((-.22, .05, .30, .30, 'rust'), (.28, -.12, .24, .24, 'ink'))]; curtain((-4.45, 1.36), (-3.5, 1.36), G + .02, 3.24, 9, seed=1); curtain((-4.48, 7.7), (-4.48, 6.9), G + .02, 3.24, 8, seed=2)
    # upstairs: the bed, and the desk behind the slats
    box('Bed base', (-4.9, 2.5, F1 + .12), (-3.1, 4.6, F1 + .30), 'ply', .02); pillow('Mattress', (1.76, 2.04, .26), 'linen', (-4.0, 3.55, F1 + .42), power=.22, puff=.03); pillow('Cover', (1.92, 1.30, .22), 'ink', (-4.0, 3.12, F1 + .50), power=.26, puff=.05); [pillow('Pillow', (.66, .20, .44), 'linen', (x, 4.38, F1 + .74), (-.35, 0, 0), power=.5, puff=.15) for x in (-4.42, -3.58)]; pendant('bed a', 'bed', (-5.2, 4.2, F1 + 1.25), 1.4, .16); pendant('bed b', 'bed', (-2.8, 4.2, F1 + 1.25), 1.4, .16); lampbulb('bed fill', 'bed', (-3.0, 1.6, F1 + 2.3), 20., .3); curtain((-6.0, .08), (-5.0, .08), F1 + .02, 6.24, 9, seed=3); curtain((-2.4, .08), (-1.6, .08), F1 + .02, 6.24, 8, seed=4)
    box('Desk', (-1.2, 2.6, F1 + .72), (-.45, 4.5, F1 + .75), 'table', .008); [box('Desk leg', (x - .018, y - .018, F1), (x + .018, y + .018, F1 + .72), 'black', .003) for x in (-1.12, -.53) for y in (2.7, 4.4)]; lounge((.95, 2.35, F1), math.radians(-52), 'ink'); put('Stool', lathe([(0, .44), (.17, .44), (.185, .425), (.17, .41), (.05, .39), (.045, .03), (.15, 0), (0, 0)], 64, 'z'), 'ply', (1.55, 1.55, F1)); box('Book', (1.46, 1.46, F1 + .442), (1.64, 1.68, F1 + .468), 'rust', .002); put('Cup', lathe([(0, .004), (.028, .004), (.040, .06), (.043, .085), (.040, .085), (.036, .06), (.024, .012), (0, .012)], 40, 'z'), 'white', (1.55, 1.40, F1 + .442)); shelf(-.2, 2.2, 4.88, F1 + .75, 3, seed=9, cols=3); plant((2.0, 3.9, F1), 1.0, 7); pendant('study', 'study', (.2, 3.0, F1 + 1.9), .75, .20); lampbulb('study low', 'study', (-.8, 1.4, F1 + 2.2), 22., .15); box('Study rug', (-.1, 1.2, F1), (2.1, 3.3, F1 + .014), 'rug', .006)
    # outside: two low chairs and a table on the deck
    for x, t in ((-4.5, -1.25), (-3.0, -1.85)): lounge((x, -1.5, .54), t, 'linen')
    put('Low table', lathe([(0, .30), (.30, .30), (.31, .28), (.05, .26), (.05, .02), (.18, 0), (0, 0)], 64, 'z'), 'black', (-3.75, -1.75, .54))


# ---------------------------------------------------------------- the ground
def axis(lo, hi, a, b, fine, grow=1.09):
    out = [a]; h = fine
    while out[-1] > lo: h *= grow; out.append(out[-1] - h)
    p = out[::-1] + list(np.arange(a + fine, b, fine)); h = fine
    while p[-1] < hi: h *= grow; p.append(p[-1] + h)
    return np.array(p)


def height(x, y):
    """A tongue of land with water in front and on the left, a wooded rise on the right behind, hills on the far shore."""
    n = T.noise(x, y, 9., 3) * .9 + T.noise(x, y, 2.2, 5) * .16; front = y + 3.4 + np.where(np.abs(x) < 6.5, 0, n * np.clip((np.abs(x) - 6.5) / 3, 0, 1)) + np.clip(x - 9, 0, 30) * .16; left = x + 11.5 + n - np.clip(y - 14, 0, 60) * .10; d = np.minimum(front, left); k = np.clip(d, 0, None); up = T.sm(9, 60, y) * T.sm(-9, 24, x + .1 * y) * 11 + T.sm(9, 60, x) * 6
    h = np.where(d < 0, np.maximum(d * .55, -2.), .36 * (1 - np.exp(-k * 1.3)) + .035 * T.noise(x, y, 1.6, 8) * np.clip(k, 0, 1) + up * (1 + .10 * T.noise(x, y, 14., 9))); R = np.hypot(x, y - 5); far = (R - 175 - 14 * T.noise(x, y, 60., 4)); return np.maximum(h, np.where(far > 0, np.minimum(far * .10, 3) + 20 * T.sm(20, 300, far) * (1 + .30 * T.noise(x, y, 260., 6)), -3)), d, far


def ground():
    X, Y = axis(-560, 560, -14, 14, .22, 1.035), axis(-560, 560, -6, 24, .22, 1.035); x, y = np.meshgrid(X, Y, indexing='ij'); h, d, far = height(x, y); k = np.arange(x.size).reshape(x.shape); m = principled('Earth', (.05, .045, .03), .95); t = m.node_tree; b = t.nodes['Principled BSDF']; g = node(m, 'ShaderNodeNewGeometry'); a, c = node(m, 'ShaderNodeTexNoise', Scale=.8, Detail=8.), node(m, 'ShaderNodeTexNoise', Scale=26., Detail=6.); [t.links.new(g.outputs['Position'], q.inputs['Vector']) for q in (a, c)]; cr = node(m, 'ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .36, (.022, .026, .010, 1), .66, (.070, .058, .034, 1); t.links.new(a.outputs[0], cr.inputs[0]); t.links.new(cr.outputs[0], b.inputs['Base Color']); p = node(m, 'ShaderNodeBump', Strength=1., Distance=.05); t.links.new(c.outputs[0], p.inputs['Height']); t.links.new(p.outputs[0], b.inputs['Normal'])
    haze(m); T.fast_mesh('Land', np.stack([x, y, h], -1).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4), [m]); put('Lake', Mesh([(-600, -600, 0), (600, -600, 0), (600, 600, 0), (-600, 600, 0)], [(0, 1, 2, 3)]), 'lake', sharp=True)
    inside = lambda x, y, e=0.: ((x > -6.4 - e) & (x < 5.3 + e) & (y > -3.4 - e) & (y < 8.2 + e))
    # grass and reeds
    q = np.random.default_rng(3); col = bpy.data.collections.new('Tufts'); G = leafy('Grass', (.060, .085, .020), (.150, .135, .050)); reed = leafy('Reed', (.115, .110, .045), (.22, .175, .085), .35)
    def tuft(blades, tall, lean, wide, mat):
        V, Q, k0 = [], [], 0
        for _ in range(blades):
            a = q.uniform(0, 6.3); u = np.linspace(0, 1, 6); h_ = tall * q.uniform(.45, 1.); l = lean * q.uniform(.3, 1.3) * h_; o_ = q.normal(0, .055, 2) * (tall / .3) ** .5; cx, cy = o_[0] + np.cos(a) * l * u ** 2, o_[1] + np.sin(a) * l * u ** 2; z = h_ * (u - .25 * lean * u ** 3); w = wide * (1 - u ** 1.6) + .0003; sx, sy = -np.sin(a) * w, np.cos(a) * w; V += [np.stack([cx - sx, cy - sy, z], 1), np.stack([cx + sx, cy + sy, z], 1)]; Q += [(k0 + i, k0 + i + 1, k0 + 7 + i, k0 + 6 + i) for i in range(5)]; k0 += 12
        return T.fast_mesh('Tuft', np.concatenate(V), Q, [mat], col=col)
    P = q.uniform((-15, -5.5), (30, 34), (150000, 2)); hh, dd, _ = height(P[:, 0], P[:, 1]); thick = np.clip(.75 + .5 * T.noise(P[:, 0], P[:, 1], 5., 11), .12, 1); keep = (dd > .25) & ~inside(P[:, 0], P[:, 1], .12) & (q.uniform(size=len(P)) < thick * np.clip(1.25 - np.hypot(P[:, 0], P[:, 1]) / 44, .15, 1)); P = np.column_stack([P, hh - .01])[keep]; T.scatter('Grass', P, q.uniform(.6, 1.5, len(P)), [tuft(26, .24, .9, .0026, G) for _ in range(6)], np.column_stack([np.zeros((len(P), 2)), q.uniform(0, 6.3, len(P))]), 1)
    P = q.uniform((-15, -7), (32, 26), (60000, 2)); hh, dd, _ = height(P[:, 0], P[:, 1]); keep = (dd > -1.0) & (dd < .55) & ~inside(P[:, 0], P[:, 1], .5) & (T.noise(P[:, 0], P[:, 1], 3.5, 21) > .15) & (q.uniform(size=len(P)) < .55); P = np.column_stack([P, hh])[keep]; T.scatter('Reeds', P, q.uniform(.5, 1.15, len(P)), [tuft(11, 1.25, .28, .0045, reed) for _ in range(5)], np.column_stack([np.zeros((len(P), 2)), q.uniform(0, 6.3, len(P))]), 2)
    P = q.uniform((-15, -7), (32, 26), (9000, 2)); hh, dd, _ = height(P[:, 0], P[:, 1]); keep = (dd > -.7) & (dd < .8) & ~inside(P[:, 0], P[:, 1], .2); P = np.column_stack([P, hh])[keep]; c2 = bpy.data.collections.new('Stones'); T.scatter('Stones', P, .08 + .55 * q.uniform(size=len(P)) ** 5, T.lumps(c2, M['rock'], 7, 5, 3), None, 3); P = np.array([(-7.2, -3.6, .05), (-6.9, -2.2, .15), (6.4, -3.7, .05), (6.9, -2.6, .15), (7.9, -4.2, .0), (-8.3, -3.9, 0)]); T.scatter('Boulders', P, [.9, .7, 1.1, .8, .7, .6], T.lumps(c2, M['rock'], 5, 50, 4), None, 5)
    # the wood
    with bpy.data.libraries.load(FIR) as (src, dst): dst.objects = [n for n in src.objects if n.startswith('fir_sapling_medium_') and n[-7:] in ('_a_LOD0', '_b_LOD0', '_c_LOD0') and 'twigs' not in n]
    firs = [o for o in dst.objects]; names = [o.name for o in firs]; print('firs', names, flush=True); [bpy.context.scene.collection.objects.link(o) for o in firs]
    for o in firs: o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
    [haze(m) for m in {s.material for o in firs for s in o.material_slots if s.material}]
    near = np.array([(-10.3, 1.9, 1.55), (8.6, 3.2, 1.9), (10.8, 7.5, 1.7), (7.4, 9.8, 2.0), (12.5, 1.6, 1.35), (3.4, 12.2, 1.85), (.2, 14.8, 2.05), (5.8, 14.6, 1.7), (9.5, 13.5, 2.1), (13.8, 11, 1.8), (-2.6, 18, 1.7), (15.5, 5, 1.9)]); P = [near]; got = [tuple(p[:2]) for p in near]; c = q.uniform((-9, 9), (75, 90), (5200, 2)); hh, dd, _ = height(c[:, 0], c[:, 1])
    for (x_, y_), d_ in zip(c, dd):
        if d_ < 2 or inside(x_, y_, 3.) or (y_ < 24 and x_ < 9): continue
        an = math.degrees(math.atan2(x_ + 1, y_ - 5))
        if -52 < an < -8: continue                                  # the evening sun keeps its lane
        if min((x_ - a) ** 2 + (y_ - b_) ** 2 for a, b_ in got[-260:] + got[:13]) < 7: continue
        got.append((x_, y_)); P.append(np.array([[x_, y_, q.uniform(1.2, 2.2)]]))
    P = np.concatenate(P); f = q.uniform((-400, -400), (400, 400), (90000, 2)); hh, _, far = height(f[:, 0], f[:, 1]); f = f[(far > 3) & (far < 190)][:30000]; P = np.concatenate([P, np.column_stack([f, q.uniform(1.1, 2.3, len(f))])]); z = height(P[:, 0], P[:, 1])[0]; n = len(P); T.scatter('Wood', np.column_stack([P[:, :2], z - .15]), P[:, 2], firs, np.column_stack([q.normal(0, .025, (n, 2)), q.uniform(0, 6.3, n)]), 6); print('trees', n, flush=True)


def main():
    t0 = time.time(); say = lambda s: print('%5.1f %s' % (time.time() - t0, s), flush=True); bpy.ops.wm.read_factory_settings(use_empty=True); materials(); house(); say('house'); rooms(); say('rooms'); ground(); say('ground'); bpy.ops.wm.save_as_mainfile(filepath=CACHE + '/house.blend', compress=False); say('saved')


main()
