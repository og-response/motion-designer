"""The espresso machine, its parts, the counter and the morning behind the window. Centimetres. blender -b -P kitchen.py   builds cache/coffee.blend"""
import sys, os, math, time, bpy, bmesh, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector, Matrix
from surf import lathe, tube, to_object, ellipsoid, poly
from mats import principled, node, glass
from look import lacquer
from bars import *
CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); TEX = os.path.join(CACHE, 'tex'); M = {}; r = np.random.default_rng(6); C = (float(CUP[0]), float(CUP[1]))


# ---------------------------------------------------------------- materials
def sheet(m, file, size, data=True, world=True, turn=(0, 0, 0), move=(0, 0, 0)):
    """A picture laid on every face, size centimetres across."""
    k = m.node_tree.links.new; i = node(m, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True); i.interpolation = 'Cubic'; i.projection = 'BOX'; i.projection_blend = .1
    if data: i.image.colorspace_settings.name = 'Non-Color'
    g = node(m, 'ShaderNodeNewGeometry').outputs['Position'] if world else node(m, 'ShaderNodeTexCoord').outputs['Object']; v = node(m, 'ShaderNodeMapping'); k(g, v.inputs[0]); v.inputs['Scale'].default_value = (1 / size,) * 3; v.inputs['Rotation'].default_value = turn; v.inputs['Location'].default_value = move; k(v.outputs[0], i.inputs[0]); return i.outputs[0]


def clad(name, file, size, depth, world=True, tint=(1, 1, 1), coat=0., rough=None, spec=.5, **kw):
    m = principled(name, (.5,) * 3, .5, coat=coat, coat_rough=.12); t = m.node_tree; k = t.links.new; b = t.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = spec; a = dict(size=size, world=world, **kw); x = node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = 1.; x.inputs[7].default_value = (*tint, 1); k(sheet(m, file + '_col.png', data=False, **a), x.inputs[6]); k(x.outputs[2], b.inputs['Base Color'])
    if rough is None: k(sheet(m, file + '_rough.png', **a), b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = rough
    p = node(m, 'ShaderNodeBump', Strength=1., Distance=depth); k(sheet(m, file + '_height.png', **a), p.inputs['Height']); k(p.outputs[0], b.inputs['Normal']); return m


def brushed(name, color, rough, stretch=(1, 60, 60), depth=.0012, scale=6.):
    """Metal drawn through a belt: fine lines one way, a wider glint the other."""
    m = principled(name, color, rough, 1.); t = m.node_tree; k = t.links.new; b = t.nodes['Principled BSDF']; c = node(m, 'ShaderNodeTexCoord'); v = node(m, 'ShaderNodeMapping'); v.inputs['Scale'].default_value = stretch; n = node(m, 'ShaderNodeTexNoise', Scale=scale, Detail=3.); k(c.outputs['Object'], v.inputs[0]); k(v.outputs[0], n.inputs['Vector']); p = node(m, 'ShaderNodeBump', Strength=.6, Distance=depth); k(n.outputs[0], p.inputs['Height']); k(p.outputs[0], b.inputs['Normal'])
    f = node(m, 'ShaderNodeTexNoise', Scale=.35, Detail=4.); k(c.outputs['Object'], f.inputs['Vector']); q = node(m, 'ShaderNodeMapRange'); k(f.outputs[0], q.inputs[0]); [setattr(q.inputs[i], 'default_value', w) for i, w in ((1, .35), (2, .7), (3, rough * .8), (4, rough * 1.35))]; k(q.outputs[0], b.inputs['Roughness']); return m


def clear(name, tint=(.985, .99, .985), ior=1.5, rough=0.):
    """Thick glass that bends light, but lets the sun through to what stands behind it."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = node(m, 'ShaderNodeOutputMaterial'); g = node(m, 'ShaderNodeBsdfGlass', Roughness=rough, IOR=ior); g.inputs['Color'].default_value = (*tint, 1); s = node(m, 'ShaderNodeBsdfTransparent'); s.inputs[0].default_value = (*(.93 * v for v in tint), 1); l = node(m, 'ShaderNodeLightPath'); x = node(m, 'ShaderNodeMixShader'); k = t.links.new; k(l.outputs['Is Shadow Ray'], x.inputs[0]); k(g.outputs[0], x.inputs[1]); k(s.outputs[0], x.inputs[2]); k(x.outputs[0], o.inputs['Surface']); return m


def bean():
    m = principled('Bean', (.10, .042, .018), .33, coat=.35, coat_rough=.22); t = m.node_tree; k = t.links.new; b = t.nodes['Principled BSDF']; c = node(m, 'ShaderNodeTexCoord'); o = node(m, 'ShaderNodeObjectInfo'); a = node(m, 'ShaderNodeAttribute', attribute_name='crease'); v = node(m, 'ShaderNodeVectorMath', operation='ADD'); k(c.outputs['Object'], v.inputs[0]); k(o.outputs['Location'], v.inputs[1]) if 0 else None
    n = node(m, 'ShaderNodeTexNoise', Scale=7., Detail=5.); w = node(m, 'ShaderNodeTexNoise', Scale=26., Detail=3.); k(c.outputs['Object'], n.inputs['Vector']); k(c.outputs['Object'], w.inputs['Vector']); x = node(m, 'ShaderNodeMix', data_type='RGBA'); x.inputs[6].default_value, x.inputs[7].default_value = (.060, .023, .010, 1), (.165, .072, .030, 1); q = node(m, 'ShaderNodeMath', operation='ADD'); q.inputs[1].default_value = -.25; h = node(m, 'ShaderNodeMath', operation='MULTIPLY_ADD'); h.inputs[1].default_value = .5; k(o.outputs['Random'], h.inputs[0]); k(n.outputs[0], h.inputs[2]); k(h.outputs[0], q.inputs[0]); k(q.outputs[0], x.inputs[0]); y = node(m, 'ShaderNodeMix', data_type='RGBA'); y.inputs[7].default_value = (.20, .105, .050, 1); k(a.outputs['Fac'], y.inputs[0]); k(x.outputs[2], y.inputs[6]); k(y.outputs[2], b.inputs['Base Color'])
    p = node(m, 'ShaderNodeBump', Strength=.5, Distance=.010); k(w.outputs[0], p.inputs['Height']); p2 = node(m, 'ShaderNodeBump', Strength=.6, Distance=.05); k(n.outputs[0], p2.inputs['Height']); k(p.outputs[0], p2.inputs['Normal']); k(p2.outputs[0], b.inputs['Normal']); return m


def materials():
    M.update(enamel=lacquer('Enamel', (.006, .028, .020), .30, 0., .05), steel=brushed('Brushed steel', (.62, .61, .59), .24), chrome=principled('Chrome', (.80, .79, .775), .045, 1.), satin=principled('Satin steel', (.60, .59, .57), .22, 1.), brass=brushed('Brass', (.78, .53, .24), .20, (40, 1, 40)), dark=principled('Dark steel', (.05, .05, .052), .38, .9), rubber=principled('Rubber', (.012, .012, .012), .6), grip=clad('Walnut grip', 'grip', 6., .006, world=False, tint=(1.1, .95, .85), coat=.55, turn=(0, math.pi / 2, 0)), counter=clad('Walnut counter', 'walnut', 62., .035, coat=.22, tint=(1.15, 1., .92)), shelf=clad('Shelf', 'walnut', 48., .02, tint=(1.3, 1.1, .95), coat=.15),
             tiles=clad('Tiles', 'tiles', 92., .55, coat=0., turn=(0, 0, 0), move=(0, 0, .02)), linen=clad('Linen', 'linen', 9., .020, world=False, tint=(.95, .92, .86), rough=.9, spec=.2), plaster=principled('Plaster', (.72, .68, .61), .9), frame=principled('Window paint', (.70, .67, .60), .35, coat=.3), glass=clear('Cup glass'), lens=glass('Gauge glass', (.97, .975, .97)), pane=glass('Pane', (.97, .98, .975)), white=principled('Porcelain', (.80, .775, .73), .16, coat=.6), inside=principled('Green porcelain', (.018, .070, .050), .16, coat=.7), dial=principled('Dial', (.93, .90, .82), .5), ink=principled('Ink', (.012, .014, .014), .5), red=principled('Needle', (.62, .030, .012), .30, coat=.6), bean=bean(), clay=principled('Clay', (.33, .155, .085), .8), lampon=principled('Lamp', (.9, .25, .05), .3, emit=(1., .32, .06), strength=0.), puck=principled('Puck', (.030, .013, .007), .75), floor=principled('Floor', (.32, .24, .17), .6))
    m = principled('Leaf', (.045, .11, .020), .42); t = m.node_tree; tr = node(m, 'ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.24, .38, .045, 1); x = node(m, 'ShaderNodeMixShader'); x.inputs[0].default_value = .45; t.links.new(t.nodes['Principled BSDF'].outputs[0], x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], t.nodes['Material Output'].inputs[0]); M['leaf'] = m
    m = bpy.data.materials.new('Garden'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); i = node(m, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(TEX, 'garden.hdr')); e = node(m, 'ShaderNodeEmission', Strength=1.); e.name = 'Morning'; u = node(m, 'ShaderNodeTexCoord'); t.links.new(u.outputs['UV'], i.inputs[0]); t.links.new(i.outputs[0], e.inputs[0]); o = node(m, 'ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); M['garden'] = m


# ---------------------------------------------------------------- pieces
def link(o, parent=None): bpy.context.scene.collection.objects.link(o); o.parent = parent; return o
def group(name, at=(0, 0, 0), parent=None): e = link(bpy.data.objects.new(name, None), parent); e.location = at; return e
def put(name, m, mat, at=(0, 0, 0), parent=None, turn=(0, 0, 0)): o = to_object(name, m, M[mat], parent); o.location = at; o.rotation_euler = turn; return o
def turned(name, prof, mat, at=(0, 0, 0), parent=None, turn=(0, 0, 0), n=128):
    if mat == 'grip' and len(prof) > 8: prof = [prof[0], *[(max(a, 0), b) for a, b, _ in smooth_path([(*q, 0) for q in prof[1:]], 70)]]      # turned wood has no flats
    o = put(name, lathe(prof, n, 'z'), mat, at, parent, turn)
    if mat in ('glass', 'lens'): outward(o.data)
    return o
def outward(me): bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
def circle(rad, n=96, c=(0, 0)): a = np.arange(n) * TAU / n; return np.stack([c[0] + rad * np.cos(a), c[1] + rad * np.sin(a)], 1)


def box(name, lo, hi, mat, soft=.1, parent=None, seg=4):
    lo, hi = np.array(lo, float), np.array(hi, float); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.)
    for v in bm.verts: v.co = Vector(np.array(v.co) * (hi - lo))
    if soft: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=soft, segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M[mat]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.7); o = link(bpy.data.objects.new(name, me), parent); o.location = (lo + hi) / 2; return o


def loaf(name, outline, x0, x1, mat, soft=1.2, parent=None):
    """A side view (y, z) drawn across from x0 to x1, its edges rolled over like pressed sheet."""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; h = (x1 - x0) / 2; c.extrude = h - soft; c.bevel_depth = soft; c.bevel_resolution = 7; c.offset = -soft; s = c.splines.new('POLY'); s.points.add(len(outline) - 1); s.points.foreach_set('co', np.column_stack([outline, np.zeros(len(outline)), np.ones(len(outline))]).ravel()); s.use_cyclic_u = True
    t = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bpy.data.curves.remove(c); me.name = name; me.materials.clear(); me.materials.append(M[mat]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.5); me.transform(Matrix(((0, 0, 1, (x0 + x1) / 2), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); return link(bpy.data.objects.new(name, me), parent)


def rounded(pts, rad, n=10):
    """A polygon with every corner an arc; rad one number or one each."""
    P = np.array(pts, float); out = []; R = np.broadcast_to(rad, len(P))
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; h = math.acos(np.clip(a @ b, -1, 1)) / 2; d = min(R[i] / math.tan(h), la * .49, lb * .49); q = d * math.tan(h); m = (a + b) / np.linalg.norm(a + b); o = p + m * q / math.sin(h); u, v = p + a * d - o, p + b * d - o; w = math.acos(np.clip(u @ v / q / q, -1, 1))
        out += [o + (u * math.sin((1 - s) * w) + v * math.sin(s * w)) / math.sin(w) for s in np.linspace(0, 1, n)]
    return np.array(out)


def text(name, body, size, mat, at, turn, parent=None, font=None):
    c = bpy.data.curves.new(name, 'FONT'); c.body = body; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .006; c.materials.append(M[mat]); f = font or 'C:/Windows/Fonts/segoeuib.ttf'; c.font = bpy.data.fonts.load(f) if os.path.exists(f) else c.font; c.space_character = 1.15; o = link(bpy.data.objects.new(name, c), parent); o.location = at; o.rotation_euler = turn; return o


# ---------------------------------------------------------------- the open filter holder
def sieve(name, parent, holes):
    """The bottom of the basket with every hole in it, dished, as thick as it is."""
    V, Fc = [], []; z = lambda p: FLOOR + DISH * (p ** 2).sum(-1); a = np.arange(12) * TAU / 12 + TAU / 12; pitch = .155; hexr = pitch / 2 / np.cos(((a + TAU / 12 + TAU / 12) % (TAU / 6)) - TAU / 12); ring = np.stack([np.cos(a), np.sin(a)], 1)
    for c in holes:
        o, i = c + ring * hexr[:, None], c + ring * .036; l = c + ring * .044; k = len(V) * 1; rows = [np.column_stack([o, z(o)]), np.column_stack([l, z(l)]), np.column_stack([i, z(i) + .006]), np.column_stack([i, z(i) + .06])]; V += [v for q in rows for v in q]; Fc += [(k + j * 12 + q, k + j * 12 + (q + 1) % 12, k + (j + 1) * 12 + (q + 1) % 12, k + (j + 1) * 12 + q) for j in range(3) for q in range(12)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], Fc); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.5); me.materials.append(M['satin']); return link(bpy.data.objects.new(name, me), parent)


def holder(name, holes, at=(0, 0, 0)):
    """Ring, basket and walnut handle; its own middle at the axis, heights as they hang in the machine."""
    g = group(name, at); f = FLOOR; zr = lambda q: f + DISH * q * q
    sieve(name + ' sieve', g, holes); rr = [(q, zr(q) - .0015) for q in np.linspace(BASKET - .40, BASKET - .12, 5)]; turned(name + ' basket', rr + [(BASKET - .04, zr(BASKET) + .03), (BASKET, zr(BASKET) + .12), (BASKET + .02, 21.5), (BASKET - .03, 21.5), (BASKET - .05, zr(BASKET) + .15), (BASKET - .15, zr(BASKET) + .08)], 'satin', parent=g); turned(name + ' coffee', [(0, zr(0) + .055)] + [(q, zr(q) + .055) for q in np.linspace(.3, BASKET - .06, 10)], 'puck', parent=g)
    turned(name + ' ring', [(3.02, 19.05), (3.10, 18.97), (3.42, 18.97), (3.52, 19.06), (3.56, 19.3), (3.56, 21.0), (3.62, 21.1), (3.62, 21.5), (3.54, 21.58), (3.06, 21.58), (3.0, 21.5), (3.0, 19.2)], 'chrome', parent=g, n=160)
    for s in (0, math.pi): box(name + ' ear', (3.5, -.9, 21.05), (4.15, .9, 21.45), 'chrome', .08, g).rotation_euler.z = s; 
    for o in [q for q in g.children if 'ear' in q.name]: o.location = (3.82 * math.cos(o.rotation_euler.z), 3.82 * math.sin(o.rotation_euler.z), 21.25)
    h = group(name + ' handle', (0, -3.4, 20.2), g); h.rotation_euler = (math.radians(90 + 7), 0, 0)      # its length along local z, pointing at the cook
    turned(name + ' neck', [(0, -.3), (.95, -.3), (.95, .1), (.78, .5), (.66, 1.2), (.66, 2.4), (.80, 2.7), (.98, 2.8), (1.02, 2.9), (1.02, 3.25), (.96, 3.35), (0, 3.35)], 'chrome', parent=h); turned(name + ' grip', [(0, 3.35), (.98, 3.35), (1.06, 3.5), (1.10, 4.0), (1.22, 5.4), (1.42, 7.4), (1.56, 9.4), (1.60, 11.), (1.52, 12.2), (1.30, 12.9), (.9, 13.25), (.5, 13.32), (0, 13.34)], 'grip', parent=h); turned(name + ' cap', [(0, 13.3), (.42, 13.3), (.44, 13.36), (.40, 13.42), (0, 13.44)], 'brass', parent=h); return g


# ---------------------------------------------------------------- the machine
def gauge(parent):
    g = group('Gauge', (6.2, -11.25, 28.9), parent); g.rotation_euler = (math.radians(90), 0, 0); turned('Gauge rim', [(2.62, -.3), (3.05, -.3), (3.10, -.1), (3.10, .55), (3.02, .72), (2.86, .78), (2.70, .72), (2.62, .55), (2.60, .30)], 'brass', parent=g, n=160); turned('Gauge face', [(0, .02), (2.64, .02)], 'dial', parent=g); turned('Gauge glass', [(0, .60), (1.6, .585), (2.66, .55)], 'lens', parent=g)
    ang = lambda p: math.radians(225 - 270 * p / 16); V, Fc = [], []
    for i in range(0, 161):
        p = i / 10; l, w = (.42, .030) if i % 20 == 0 else (.28, .018) if i % 10 == 0 else (.14, .009) if i % 2 == 0 else (0, 0)
        if not l: continue
        c, s = math.cos(ang(p)), math.sin(ang(p)); k = len(V); V += [(c * q - s * e, s * q + c * e, .032) for q, e in ((2.38, -w), (2.38, w), (2.38 - l, w), (2.38 - l, -w))]; Fc.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new('Gauge marks'); me.from_pydata(V, [], Fc); me.materials.append(M['ink']); link(bpy.data.objects.new('Gauge marks', me), g)
    V, Fc = [], []; P = np.linspace(8.5, 9.5, 24)                              # where good coffee lives
    for j, p in enumerate(P): V += [(math.cos(ang(p)) * q, math.sin(ang(p)) * q, .030) for q in (2.44, 2.54)]
    me = bpy.data.meshes.new('Gauge zone'); me.from_pydata(V, [], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(P) - 1)]); me.materials.append(M['red']); link(bpy.data.objects.new('Gauge zone', me), g)
    for p in range(0, 17, 2): text('Gauge %d' % p, str(p), .46, 'ink', (math.cos(ang(p)) * 1.62, math.sin(ang(p)) * 1.62, .030), (0, 0, 0), g)
    text('Gauge unit', 'BAR', .30, 'ink', (0, -.92, .030), (0, 0, 0), g); q = group('Needle', (0, 0, .30), g); o = [(-.62, -.055), (-.62, .055), (0, .10), (1.9, .035), (2.18, .012), (2.18, -.012), (1.9, -.035), (0, -.10)]; me = bpy.data.meshes.new('Needle'); k = len(o); me.from_pydata([(x, y, z) for z in (-.02, .02) for x, y in o], [], [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]); me.materials.append(M['red']); link(bpy.data.objects.new('Needle blade', me), q); turned('Needle hub', [(0, .12), (.20, .11), (.24, .06), (.24, -.2), (0, -.2)], 'brass', parent=q, n=48)


def switch(x, name, parent):
    g = group(name, (x, -11.02, 28.9), parent); g.rotation_euler = (math.radians(90), 0, 0); turned(name + ' nut', [(0, 0), (.78, 0), (.80, .05), (.80, .22), (.74, .28), (.42, .28), (.40, .5), (.30, .55), (0, .55)], 'chrome', parent=g, n=48); l = group(name + ' lever', (0, 0, .45), g); turned(name + ' stick', [(0, 0), (.13, 0), (.15, .6), (.24, 1.35), (.27, 1.6), (.22, 1.78), (.1, 1.86), (0, 1.87)], 'chrome', parent=l, n=48); l.rotation_euler.x = math.radians(-24); return l


def machine(holes):
    g = group('Machine')
    for x in (-10.5, 10.5):
        for y in (-9, 21): turned('Foot', [(0, 0), (1.5, 0), (1.6, .1), (1.45, .8), (1.1, 1.3), (1.1, 1.9), (0, 1.9)], 'rubber', (x, y, 0), g, n=48)
    side = rounded([(-13.5, 1.6), (25.5, 1.6), (25.5, 34.4), (-11., 34.4), (-11., 23.6), (1.5, 23.6), (1.5, 6.0), (-13.5, 6.0)], [1.0, 1.4, 3.2, 3.2, 1.0, 1.2, .5, .9], 14); loaf('Shell', side, -13.5, 13.5, 'enamel', .9, g)
    for z in (24.55, 33.1): box('Trim', (-12.9, -11.10, z), (12.9, -10.9, z + .22), 'chrome', .05, g)
    box('Splash plate', (-11.8, 1.12, 6.6), (11.8, 1.52, 22.6), 'steel', .12, g)
    for x in (-11., 11.):
        for z in (7.5, 21.7): turned('Plate screw', [(0, .17), (.20, .16), (.30, .08), (.32, 0), (0, 0)], 'chrome', (x, 1.12, z), g, (math.radians(90), 0, 0), 32)
    # the tray: a frame, slats, darkness under them
    box('Tray rim', (-12.2, -13.2, 5.9), (12.2, -12.4, 6.28), 'chrome', .1, g); box('Tray rim', (-12.2, .2, 5.9), (12.2, 1.1, 6.28), 'chrome', .1, g); [box('Tray rim', (s * 11.8 - .45, -13.2, 5.9), (s * 11.8 + .45, 1.1, 6.28), 'chrome', .1, g) for s in (-1, 1)]; box('Tray dark', (-11.8, -12.8, 5.86), (11.8, .6, 6.02), 'ink', 0, g)
    for x in np.arange(-10.9, 11, .78): box('Slat', (x - .17, -12.6, 6.0), (x + .17, .5, 6.26), 'satin', .05, g, 2)
    # the group: neck, bell, collar
    turned('Bell', [(0, 21.3), (2.6, 21.3), (2.7, 21.5), (3.7, 21.62), (4.30, 21.5), (4.42, 21.3), (4.42, 20.95), (4.52, 20.85), (4.66, 20.95), (4.70, 21.3), (4.70, 22.5), (4.6, 22.75), (4.35, 22.9), (4.2, 23.1), (4.2, 23.7), (0, 23.7)], 'chrome', (*C, 0), g, n=192)
    for k in range(6): a = k * TAU / 6 + .3; turned('Bell bolt', [(0, .30), (.18, .30), (.24, .24), (.24, 0), (0, 0)], 'satin', (C[0] + 4.62 * math.cos(a), C[1] + 4.62 * math.sin(a), 22.2), g, (0, math.pi / 2, a), 6)
    gauge(g); [switch(x, 'Switch %d' % i, g) for i, x in enumerate((-9.4, -6.6))]; turned('Lamp rim', [(.36, 0), (.56, 0), (.58, .1), (.52, .22), (.38, .24), (.36, .1)], 'brass', (-3.9, -11.02, 28.9), g, (math.radians(90), 0, 0), 48); turned('Lamp', [(0, .30), (.18, .28), (.33, .18), (.37, .02), (0, .02)], 'lampon', (-3.9, -11.02, 28.9), g, (math.radians(90), 0, 0), 48)
    text('Name', 'OGORAMA', .62, 'brass', (-6.6, -11.03, 31.6), (math.radians(90), 0, 0), g)
    # rail for the cups, cups on it
    R = rounded([(-12, -9.4), (12, -9.4), (12, 23.6), (-12, 23.6)], 2.6, 12); put('Rail', tube(np.column_stack([R, np.full(len(R), 36.9)]), .28, 14, True), 'chrome', parent=g)
    for x, y in ((-12, -5), (12, -5), (-12, 20), (12, 20), (0, -9.4), (0, 23.6), (-12, 7), (12, 7)): turned('Rail post', [(0, 34.2), (.42, 34.2), (.42, 34.4), (.22, 34.6), (.22, 36.9), (0, 36.9)], 'chrome', (x, y, 0), g, n=32)
    for x, y, s, m in ((-7.2, -3.0, 1., 'white'), (.3, -2.4, 1., 'white'), (7.4, -2.8, 1., 'inside'), (-3.6, 4.8, 1., 'inside'), (4.0, 5.4, 1., 'white'), (-8., 12., 1., 'white'), (7.5, 13, 1., 'white')): cup('Rail cup', (x, y, 34.45), g, m, True, r.uniform(0, 6))
    # steam wand
    W = [(10.6, -2.6, 23.9), (10.6, -2.6, 22.6), (10.7, -2.7, 21.4), (11.1, -2.9, 19.6), (11.7, -3.1, 16.4), (12.1, -3.2, 13.2), (12.0, -3.2, 11.0), (11.8, -3.1, 9.9)]; put('Wand', tube(smooth_path(W, 60), .36, 20), 'chrome', parent=g); put('Wand ball', ellipsoid((10.6, -2.6, 23.3), (.95, .95, .95), 40, 24), 'chrome', parent=g); turned('Wand tip', [(0, -.9), (.16, -.88), (.34, -.6), (.42, -.2), (.42, .5), (.36, .6), (0, .6)], 'chrome', (11.78, -3.1, 9.7), g, (0, math.radians(12), 0), 48)
    k = group('Steam knob', (13.4, -5.2, 28.9), g); k.rotation_euler = (0, math.radians(90), 0); turned('Knob neck', [(0, -.2), (.9, -.2), (.9, .15), (.5, .3), (.5, 1.1), (0, 1.1)], 'chrome', parent=k, n=48); turned('Knob', [(0, 1.0), (1.5, 1.0), (1.72, 1.15), (1.80, 1.5), (1.78, 2.4), (1.62, 2.75), (1.3, 2.9), (0, 2.95)], 'grip', parent=k, n=96); return g


def smooth_path(P, n):
    P = np.array(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, len(P) - 3 - 1e-9, n); i = t.astype(int); f = (t - i)[:, None]; a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]; return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


def cup(name, at, parent=None, mat='white', over=False, turn=0.):
    """A small thick porcelain cup with an ear; over: standing on its rim."""
    g = group(name, at, parent); p = [(0, .25), (1.35, .25), (1.45, 0), (1.75, 0), (1.85, .25), (2.3, 1.0), (2.85, 2.4), (3.10, 4.0), (3.18, 5.2), (3.10, 5.34), (2.98, 5.26), (2.86, 4.0), (2.55, 2.4), (1.95, 1.05), (1.2, .68), (0, .62)]; turned(name + ' body', p, mat, parent=g, n=96); E = smooth_path([(2.75, 0, 4.5), (3.5, 0, 4.75), (4.35, 0, 4.2), (4.35, 0, 3.0), (3.6, 0, 2.2), (2.6, 0, 1.9)], 40); put(name + ' ear', tube(E, .27, 14, False), mat, parent=g)
    g.rotation_euler = (math.pi if over else 0, 0, turn); g.location.z += 5.34 * over; return g


GLASS = [(0, 0), (1.95, 0), (2.10, .06), (2.18, .22), (2.24, .9), (2.60, 5.5), (2.59, 5.62), (2.52, 5.66), (2.44, 5.60), (2.08, 1.05), (1.98, .85), (1.75, .74), (1., .70), (0, .69)]


def tumbler(): return turned('Glass', GLASS, 'glass', (*C, 6.27), n=192)


def tamper():
    """Stands on its base; local zero is the face that presses."""
    g = group('Tamper'); turned('Tamper base', [(0, 0), (2.78, 0), (2.845, .05), (2.85, .12), (2.85, .85), (2.78, .95), (2.2, 1.1), (1.2, 1.35), (.85, 1.7), (.80, 2.1), (.95, 2.3), (1.0, 2.4), (.95, 2.5), (0, 2.5)], 'chrome', parent=g, n=192); turned('Tamper grip', [(0, 2.5), (.92, 2.5), (1.05, 2.65), (1.25, 3.4), (1.62, 4.6), (1.95, 5.8), (2.02, 6.7), (1.85, 7.5), (1.4, 8.05), (.8, 8.3), (0, 8.35)], 'grip', parent=g, n=128); return g


# ---------------------------------------------------------------- the room
def bean_mesh():
    """Flat below with its crease, round above."""
    nu, nv = 40, 28; u = np.linspace(0, TAU, nu, endpoint=False); v = np.linspace(-np.pi / 2, np.pi / 2, nv); U, V_ = np.meshgrid(u, v); x, y, z = np.cos(V_) * np.cos(U), np.cos(V_) * np.sin(U), np.sin(V_); flat = np.where(z < 0, .50, 1.); w = 1 - .10 * x * x; cr = np.exp(-((y + .05 * np.sin(x * 2.4)) / .085) ** 2) * (z < 0) * np.clip(1.08 - np.abs(x), 0, 1) ** .4; Z = z * flat * .34 + cr * .10; P = np.stack([x * .56, y * .41 * w, Z], -1).reshape(-1, 3); f = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu)]
    me = bpy.data.meshes.new('Bean'); me.from_pydata(P.tolist(), [], f); me.polygons.foreach_set('use_smooth', [True] * len(f)); a = me.attributes.new('crease', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.clip(cr * 1.2, 0, 1).ravel().astype('f4')); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free(); me.materials.append(M['bean']); return me


def leaf_mesh(name, L, W, bend=.25, fold=.18):
    s = np.linspace(0, 1, 9); w = W * np.sin(np.pi * s ** .8) ** .9; V, Fc = [], []
    for i, q in enumerate(s): z = -bend * L * q * q; V += [(q * L, -w[i], z + fold * w[i]), (q * L, 0, z), (q * L, w[i], z + fold * w[i])]
    for i in range(8): k = 3 * i; Fc += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], Fc); me.polygons.foreach_set('use_smooth', [True] * len(Fc)); me.materials.append(M['leaf']); return me


def plant(at, count, tall, leaf, seed, pot=5.5):
    g = group('Plant', at); q = np.random.default_rng(seed); turned('Pot', [(0, 0), (pot * .68, 0), (pot * .72, .2), (pot * .95, pot * 1.5), (pot * 1.02, pot * 1.5), (pot * 1.02, pot * 1.85), (pot * .93, pot * 1.85), (pot * .90, pot * 1.6), (0, pot * 1.6)], 'clay', parent=g)
    for i in range(count):
        a, l = q.uniform(0, TAU), q.uniform(.5, 1.) * tall; lean = q.uniform(.15, .75); top = np.array([math.cos(a) * l * lean, math.sin(a) * l * lean, pot * 1.6 + l]); P = smooth_path([(0, 0, pot * 1.55), (top[0] * .25, top[1] * .25, pot * 1.6 + l * .55), tuple(top)], 14); put('Stem', tube(P, .11, 6), 'leaf', parent=g)
        for s in np.linspace(.45, 1, 5): p = P[int(s * 13)]; o = link(bpy.data.objects.new('Leaf', leaf), g); o.location = p; o.rotation_euler = (q.uniform(-.4, .4), q.uniform(-.5, .25), q.uniform(0, TAU)); o.scale = (q.uniform(.65, 1.1),) * 3
    return g


def room():
    box('Counter', (-84.5, -36, -4.2), (190, 34, 0), 'counter', .5); box('Cabinet', (-84, -33, -88), (190, 33, -4.2), 'enamel', .3); box('Floor', (-90, -330, -92), (330, 40, -90), 'floor', 0); box('Ceiling', (-90, -330, 172), (330, 40, 176), 'plaster', 0); box('Tiled wall', (-90, 34, -4), (330, 40, 172), 'tiles', 0); box('Right wall', (326, -330, -92), (332, 40, 176), 'plaster', 0); box('Front wall', (-90, -336, -92), (332, -330, 176), 'plaster', 0)
    y0, y1, z0, z1 = -118., 21., 11., 128.; X = -85.                           # the window, in the wall at the left
    for lo, hi in (((X - 12, -330, -92), (X, y0, 176)), ((X - 12, y1, -92), (X, 40, 176)), ((X - 12, y0, -92), (X, y1, z0)), ((X - 12, y0, z1), (X, y1, 176))): box('Left wall', lo, hi, 'plaster', 0)
    box('Sill', (X - 11, y0 - 2, z0 - 2.4), (X + 5.5, y1 + 2, z0), 'frame', .35)
    for y in (y0, y0 + (y1 - y0) / 3, y0 + (y1 - y0) * 2 / 3, y1): box('Post', (X - 8, y - 2.0, z0), (X - 3.5, y + 2.0, z1), 'frame', .35)
    for z in (z0 + 1.6, z0 + 62, z1 - 1.6): box('Bar', (X - 7.6, y0, z - 1.4), (X - 3.9, y1, z + 1.4), 'frame', .3)
    o = put_plane('Garden', [(-330, 330, -150), (-330, -560, -150), (-330, -560, 360), (-330, 330, 360)], 'garden'); o.visible_shadow = False
    # shelf with what a kitchen has
    box('Shelf', (-62, 15, 58), (118, 33.9, 60.4), 'shelf', .25)
    for x in (-40, 28, 92): put('Bracket', tube(np.array([(x, 33.5, 47), (x, 33.5, 57.6), (x, 17, 57.6)], float), .5, 10), 'brass')
    for i, (x, m, t) in enumerate(((-18, 'white', .4), (-9.5, 'white', 2.), (-1, 'inside', .9), (8, 'white', 3.), (34, 'inside', 5.), (42.5, 'white', 1.))): cup('Shelf cup', (x, 24, 60.4), None, m, False, t)
    for x, h, rr in ((20, 15, 4.6), (56, 19, 5.4), (70, 13, 5.)): turned('Jar', [(0, 0), (rr * .93, 0), (rr, .3), (rr, h * .82), (rr * .86, h * .9), (rr * .86, h), (rr * .80, h), (rr * .80, h * .9), (rr * .94, h * .8), (rr * .94, .6), (0, .5)], 'glass', (x, 25, 60.4)); turned('Jar lid', [(0, h + 1.4), (rr * .86, h + 1.3), (rr * .92, h + 1.1), (rr * .92, h - .2), (0, h - .2)], 'grip', (x, 25, 60.4)); turned('Jar beans', [(0, .55), (rr * .935, .6), (rr * .935, h * .6), (rr * .5, h * .66), (0, h * .63)], 'puck', (x, 25, 60.4))
    small, big = leaf_mesh('Leaf small', 3.6, .95), leaf_mesh('Leaf big', 9., 2.6, .35); plant((-72, 15.5, 0), 16, 21, big, 3, 6.); plant((88, 24, 60.4), 20, 11, small, 5, 4.2)
    # twigs outside, between the sun and the glass: their shade moves over everything
    g = group('Twigs', (-190, -20, 60)); q = np.random.default_rng(12); far = leaf_mesh('Leaf far', 9., 3.2)
    for i in range(150): o = link(bpy.data.objects.new('Shade leaf', far), g); o.location = (q.normal(0, 14), q.uniform(-95, 110), q.normal(8, 34) + 18); o.rotation_euler = q.uniform(0, TAU, 3); o.visible_camera = False; o.scale = (q.uniform(.7, 1.6),) * 3
    # linen, bowl
    nx, ny = 90, 60; a, b = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); w = lambda p, s: np.sin(a * p + b * s); z = .25 + .22 * w(9, 4) * (.3 + .7 * a) + .14 * w(17, -9) + .55 * np.exp(-((a - .42 - .1 * b) / .05) ** 2) + .32 * np.exp(-((a - .72 + .12 * b) / .035) ** 2); P = np.stack([26 * a + 1.2 * np.sin(b * 5), 21 * b + .9 * np.sin(a * 7), z], -1).reshape(-1, 3); me = bpy.data.meshes.new('Cloth'); me.from_pydata(P.tolist(), [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(M['linen']); o = link(bpy.data.objects.new('Cloth', me)); o.location = (20, -31, .12); o.rotation_euler.z = .22; s = o.modifiers.new('T', 'SOLIDIFY'); s.thickness = .14


def put_plane(name, P, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(P, [], [(0, 1, 2, 3)]); u = me.uv_layers.new(); [setattr(u.data[i], 'uv', v) for i, v in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(M[mat]); return link(bpy.data.objects.new(name, me))


def main():
    t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); materials(); H = np.load(CACHE + '/film60.npz')['holes']; machine(H); holder('Holder', H, (*C, 0)); tumbler(); room(); p = holder('Second holder', H, (-34, -14, -FLOOR + 3.2)); tamper(); bean_mesh().use_fake_user = True
    box('Stand', (-41, -19.5, 0), (-27, -8.5, 3.35), 'shelf', .5); bpy.ops.wm.save_as_mainfile(filepath=CACHE + '/coffee.blend', compress=False); print('%.1f s saved %d' % (time.time() - t, len(bpy.data.objects)))


if __name__ == '__main__': main()
