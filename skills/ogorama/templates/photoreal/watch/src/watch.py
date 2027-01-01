"""The movement, its case and its room. blender -b -P watch.py builds cache/watch.blend"""
import sys, os, math, time, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from mathutils import Vector
from surf import *
from mats import principled, node
from clock import *
CACHE = os.path.abspath(os.path.join(HERE, '..', 'cache')); TEX = CACHE + '/tex'; G = np.load(CACHE + '/shapes.npz'); M = {}; NAME = 'OGORAMA'
shape = lambda k: [G['%s#%d' % (k, i)] for i in range(int(G[k + '#']))]


# ---------------------------------------------------------------- metal
def metal(name, color, rough=.2, sheet=None, size=10., depth=.02, turn=0., radial=0., world=True, coat=0.):
    m = principled(name, color, rough, 1., coat); t = m.node_tree; b = t.nodes['Principled BSDF']
    if radial: b.inputs['Anisotropic'].default_value = radial; g = node(m, 'ShaderNodeTangent', direction_type='RADIAL', axis='Z'); t.links.new(g.outputs[0], b.inputs['Tangent'])
    if sheet:
        i = node(m, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(TEX + '/%s.png' % sheet, check_existing=True); i.image.colorspace_settings.name = 'Non-Color'; i.interpolation = 'Cubic'; c = node(m, 'ShaderNodeTexCoord'); p = node(m, 'ShaderNodeMapping'); p.inputs['Scale'].default_value = (1 / size,) * 3; p.inputs['Rotation'].default_value = (0, 0, turn); p.inputs['Location'].default_value = (.5, .5, 0) if sheet == 'sunburst' else (.1, .2, 0); t.links.new(c.outputs['Object'], p.inputs[0]); t.links.new(p.outputs[0], i.inputs[0]); q = node(m, 'ShaderNodeBump', Strength=1., Distance=depth); t.links.new(i.outputs[0], q.inputs['Height']); t.links.new(q.outputs[0], b.inputs['Normal'])
    # every surface has lived a little: faint cloud in the roughness
    n = node(m, 'ShaderNodeTexNoise', Scale=1.7, Detail=6.); r_ = node(m, 'ShaderNodeMapRange'); [setattr(r_.inputs[i], 'default_value', v) for i, v in ((1, .35), (2, .7), (3, rough * .85), (4, rough * 1.25))]; t.links.new(n.outputs[0], r_.inputs[0]); t.links.new(r_.outputs[0], b.inputs['Roughness']); return m


def materials():
    RH, GILT, STEEL = (.78, .77, .755), (.90, .60, .27), (.62, .62, .64)
    M.update(stripes=metal('Stripes', RH, .17, 'stripes', 19.2, .13, math.radians(38)), pearls=metal('Pearls', (.70, .69, .68), .20, 'pearls', 21., .075), under=metal('Underside', (.40, .395, .385), .36), polish=metal('Polished', (.86, .85, .835), .045), side=metal('Drawn side', (.55, .545, .54), .30, 'brushed', 3.2, .010), gilt=metal('Gilt wheel', GILT, .20, 'brushed', 2.6, .0014, radial=.55), giltp=metal('Gilt polished', GILT, .06), steel=metal('Steel', STEEL, .11, radial=.4), steelp=metal('Steel polished', STEEL, .035), sun=metal('Sunburst steel', (.70, .69, .68), .14, 'sunburst', 9., .035, radial=.5), blue=metal('Blued steel', (.018, .050, .30), .10, coat=.4), spring=metal('Hairspring', (.16, .22, .52), .16), main=metal('Mainspring', (.46, .47, .50), .16), gold=metal('Gold', (.95, .62, .25), .08), case=metal('Case', (.60, .595, .59), .055), caseb=metal('Case brushed', (.56, .555, .55), .22, 'brushed', 30., .03), balance=metal('Balance', (.93, .66, .32), .07))
    j = principled('Ruby', (.80, .010, .055), .02, 0., .6, trans=.75, ior=1.76); M['ruby'] = j; M['stone'] = principled('Pallet ruby', (.55, .0, .014), .06, emit=(.5, .0, .02), strength=.22); M['stone'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .22; M['sink'] = principled('Oil sink', (.35, .004, .02), .05, 0., 1.); M['dial'] = principled('Dial', (.0035, .0045, .009), .20, 0., .22, coat_rough=.02); t = M['dial'].node_tree; b = t.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = .85; b.inputs['Base Color'].default_value = (.014, .042, .155, 1); i = node(M['dial'], 'ShaderNodeTexImage'); i.image = bpy.data.images.load(TEX + '/dial.png', check_existing=True); i.image.colorspace_settings.name = 'Non-Color'; c = node(M['dial'], 'ShaderNodeTexCoord'); p = node(M['dial'], 'ShaderNodeMapping'); p.inputs['Scale'].default_value = (1 / 34,) * 3; p.inputs['Location'].default_value = (.5, .5, 0); q = node(M['dial'], 'ShaderNodeBump', Strength=1., Distance=.058); [t.links.new(*l) for l in ((c.outputs['Object'], p.inputs[0]), (p.outputs[0], i.inputs[0]), (i.outputs[0], q.inputs['Height']), (q.outputs[0], b.inputs['Normal']))]
    M['small'] = principled('Small dial', (.010, .030, .11), .24, .85, .15); M['red'] = principled('Red lacquer', (.66, .004, .010), .30, emit=(.6, .0, .01), strength=.10); M['red'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .18
    M['white'] = principled('Print', (.78, .77, .74), .5); M['strap'] = principled('Strap', (.012, .010, .009), .55, sss=0.); t = M['strap'].node_tree; c = node(M['strap'], 'ShaderNodeTexCoord'); v = node(M['strap'], 'ShaderNodeTexVoronoi', Scale=1.5); q = node(M['strap'], 'ShaderNodeBump', Strength=.7, Distance=.12); t.links.new(c.outputs['Object'], v.inputs['Vector']); t.links.new(v.outputs['Distance'], q.inputs['Height']); t.links.new(q.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
    g = bpy.data.materials.new('Crystal'); g.use_nodes = True; t = g.node_tree; t.nodes.clear(); o, a, b_, f, x = (node(g, k) for k in ('ShaderNodeOutputMaterial', 'ShaderNodeBsdfTransparent', 'ShaderNodeBsdfGlossy', 'ShaderNodeFresnel', 'ShaderNodeMixShader')); b_.inputs['Roughness'].default_value = 0.; b_.inputs['Color'].default_value = (.35, .42, .60, 1); f.inputs[0].default_value = 1.35; t.links.new(f.outputs[0], x.inputs[0]); t.links.new(a.outputs[0], x.inputs[1]); t.links.new(b_.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); M['crystal'] = g


# ---------------------------------------------------------------- solids
def link(o, parent=None): bpy.context.scene.collection.objects.link(o); o.parent = parent; return o
def group(name, at=(0, 0, 0), parent=None): e = link(bpy.data.objects.new(name, None), parent); e.location = at; return e


def solid(name, outlines, z0, z1, mats, parent=None, bevel=.09, at=(0, 0), seg=1, inset=True):
    """Outlines, the inner ones holes, raised from z0 to z1 with an even bevel. mats: top, bevel, side."""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; h = (z1 - z0) / 2; bevel = min(bevel, h * .95); c.extrude = h - bevel; c.bevel_depth = bevel; c.bevel_resolution = seg - 1; c.offset = -bevel * inset
    for p in outlines: s = c.splines.new('POLY'); s.points.add(len(p) - 1); s.points.foreach_set('co', np.column_stack([p, np.zeros(len(p)), np.ones(len(p))]).ravel()); s.use_cyclic_u = True
    t = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bpy.data.curves.remove(c); me.name = name
    me.materials.clear(); [me.materials.append(M[k]) for k in (*mats, 'under')]; n = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('normal', n); z = np.abs(n.reshape(-1, 3)[:, 2]); me.polygons.foreach_set('material_index', np.where(z > .985, np.where((n.reshape(-1, 3)[:, 2] < 0) & (mats[0] == 'stripes'), 3, 0), np.where(z > .12, 1, 2)).astype('i4')); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.45); o = link(bpy.data.objects.new(name, me), parent); o.location = (*at, (z0 + z1) / 2); return o


def turned(name, prof, mat, parent=None, at=(0, 0, 0), n=96): o = to_object(name, lathe(prof, n, 'z'), M[mat], parent); o.location = at; return o
circle = lambda r, n=96, c=(0, 0): np.stack([c[0] + r * np.cos(np.arange(n) * TAU / n), c[1] + r * np.sin(np.arange(n) * TAU / n)], 1)


def teeth(z, m, pinion=False):
    """The rounded teeth of clockwork: tooth 0 lies along x."""
    r = z * m / 2; p = TAU / z; k = .30 if pinion else .245; add, ded = (.75, 1.35) if pinion else (1.0, 1.25); P = [(r - ded * m, -.235 if not pinion else -.16), (r, -k if not pinion else -.19), (r + .45 * m, -.19 if not pinion else -.15), (r + .82 * m, -.095), (r + add * m, 0)]; P = P + [(a, -b) for a, b in P[-2::-1]]; return np.array([(a * math.cos((i + b) * p), a * math.sin((i + b) * p)) for i in range(z) for a, b in P])


def jewel(name, at, z, r=.62, parent=None, up=1, chaton=True):
    """A ruby with its oil sink and the end of the pivot in it."""
    e = group(name, (*at, z), parent); s = up
    if chaton: turned('Chaton', [(r * 1.02, 0), (r * 1.06, .045 * s), (r * 1.34, .045 * s), (r * 1.42, .0), (r * 1.42, -.1 * s)], 'gold', e)
    turned('Stone', [(r * .17, -.25 * s), (r * .17, -.10 * s), (r * .30, -.055 * s), (r * .52, .0), (r * .66, .030 * s), (r * .90, .030 * s), (r, -.02 * s), (r, -.25 * s)], 'ruby', e); turned('Sink', [(r * .18, -.12 * s), (r * .5, -.10 * s), (r * .98, -.10 * s), (r * .98, -.2 * s)], 'sink', e); turned('Pivot', [(0, .02 * s), (r * .09, .012 * s), (r * .14, -.03 * s), (r * .14, -.4 * s)], 'steelp', e, n=32); return e


def screw(name, at, z, r=.62, parent=None, turn=0., mat='blue', long=1.6):
    e = group(name, (*at, z), parent); w = r * .13; h = r * .52; a = math.asin(w / r); half = np.array([(r * math.cos(t), r * math.sin(t)) for t in np.linspace(a, math.pi - a, 40)]); [solid('Head', [half * [1, s]], h * .45, h, (mat, mat, mat), e, .05 * r / .62, seg=3) for s in (1, -1)]; turned('Neck', [(0, h * .46), (r, h * .46), (r, .02), (r * .96, 0), (r * .5, 0), (r * .5, -long), (0, -long)], mat, e, n=64); e.rotation_euler = (0, 0, turn); return e


def staff(parent, r, z0, z1, mat='steelp'): return turned('Staff', [(0, z0), (r * .35, z0), (r * .35, z0 + .25), (r, z0 + .28), (r, z1 - .28), (r * .35, z1 - .25), (r * .35, z1), (0, z1)], mat, parent, n=48)


def spiral(theta, k=1500, r0=.62, r1=2.15, turns_=11.5):
    """The hairspring: held outside, turned inside, it breathes and keeps its length."""
    s = np.linspace(0, 1, k); ph = TAU * turns_ * s; tot = TAU * turns_; f = 1 - (theta * (1 - s) * -1 + 0) * 0; a = ph + theta * (1 - s); grow = 1 / (1 - theta / tot) if theta < tot else 1.; r_ = r0 + (r1 - r0) * s; r_ = r_ * (1 + (grow - 1) * np.sin(math.pi * np.clip(s, 0, 1)) ** .7); end = math.radians(LINE + 95) - tot; return np.stack([r_ * np.cos(a + end), r_ * np.sin(a + end)], 1)


def ribbon_mesh(P, z0, z1, w):
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2; k = len(P); V = np.concatenate([np.column_stack([P + n * a, np.full(k, z)]) for a, z in ((1, z0), (1, z1), (-1, z1), (-1, z0))]); return V, [(j * k + i, j * k + i + 1, ((j + 1) % 4) * k + i + 1, ((j + 1) % 4) * k + i) for j in range(4) for i in range(k - 1)]


# ---------------------------------------------------------------- the movement
def movement():
    P = {k: group('Part ' + k) for k in LAND}; rim = lambda c, r: circle(r, 96, c)
    holes = [rim(BARREL, 1.2)] + [rim(c, .85) for c in (CENTRE, THIRD, FOURTH)] + [rim(c, .62) for c in (ESCAPE, PALLET)] + [rim(BALANCE, .95)]
    solid('Plate', [circle(R, 256)] + holes, -1.1, 0, ('pearls', 'polish', 'side'), P['plate'], .12, seg=2); solid('Under plate', [circle(R - .3, 128)], -1.3, -.85, ('side',) * 3, P['plate'], .05)
    [jewel('Stone ' + n, c, -.02, r, P['plate']) for n, c, r in (('centre', CENTRE, .56), ('third', THIRD, .56), ('fourth', FOURTH, .56), ('escape', ESCAPE, .40), ('pallet', PALLET, .40), ('balance', BALANCE, .62))]
    arb = lambda n, at, part: group('Arbor ' + n, (*at, 0), P[part])
    # barrel: a toothed drum with the mainspring in it
    e = arb('barrel', BARREL, 'barrel'); solid('Barrel teeth', [teeth(78, .17), circle(5.6, 128)], 1.35, 1.75, ('gilt', 'giltp', 'gilt'), e, .04); turned('Drum', [(5.95, 1.7), (5.95, 2.85), (5.85, 2.93), (5.55, 2.93), (5.5, 2.85), (5.5, 1.45), (.9, 1.45)], 'gilt', e, n=160); solid('Cover', [circle(5.6, 160), circle(.85)] + shape('barrel_win'), 2.72, 2.92, ('gilt', 'giltp', 'giltp'), e, .07); s = np.linspace(0, 1, 2600); a = TAU * 13 * s; r_ = 1.25 + 3.9 * s ** .82; V, F = ribbon_mesh(np.stack([r_ * np.cos(a), r_ * np.sin(a)], 1), 1.55, 2.62, .11); o = to_object('Mainspring', Mesh(V, F), M['main'], e); staff(e, 1.1, .1, 4.2, 'steel')
    for n, at, m, z, zw, pin, r0 in (('centre', CENTRE, .13, 80, .90, (12, .17, 1.25, 2.05), .26), ('third', THIRD, .11, 75, 2.20, (10, .13, .45, 1.45), .22), ('fourth', FOURTH, .095, 70, .42, (10, .11, 1.85, 2.65), .20)): e = arb(n, at, n); solid(n, [teeth(z, m), circle(.2)] + shape(n + '_win'), zw - .10, zw + .10, ('gilt', 'giltp', 'gilt'), e, .035); solid('Pinion', [teeth(pin[0], pin[1], True)], pin[2], pin[3], ('steelp',) * 3, e, .03); staff(e, r0 * 1.2, -.25, 3.2); turned('Hub', [(.2, zw + .10), (.62, zw + .10), (.60, zw + .24), (.3, zw + .30)], 'giltp', e, n=48)
    e = arb('escape', ESCAPE, 'escape'); solid('escape', [club(), circle(.14)] + shape('escape_win'), 1.24, 1.42, ('steel', 'steelp', 'steelp'), e, .010, inset=False); solid('Pinion', [teeth(7, .095, True)], .18, .78, ('steelp',) * 3, e, .02); staff(e, .16, -.25, 3.2)
    e = arb('pallet', PALLET, 'pallet'); f = group('Lever', (0, 0, 0), e); f.rotation_euler = (0, 0, math.radians(LINE - 90)); solid('lever', shape('lever'), 1.24, 1.44, ('steel', 'steelp', 'steelp'), f, .045, seg=2)
    for c, q in SEAT:                                               # the two stones, each square to the wheel
        w = group('Slot', (*c, 1.34), f); w.rotation_euler = (0, 0, q); solid('Pallet stone', [STONE], -.115, .115, ('stone',) * 3, w, .012)
    turned('Guard', [(0, 1.0), (.05, 1.0), (.05, 1.3), (0, 1.3)], 'gold', f, (0, 2.25, 0), n=16); staff(e, .15, -.25, 2.2)
    solid('Pallet bridge', shape('pallet_bridge'), 2.0, 2.42, ('stripes', 'polish', 'side'), P['pallet_bridge'], .08, seg=2); [turned('Foot', [(0, 0), (.52, 0), (.52, 2.02), (0, 2.02)], 'side', P['pallet_bridge'], (*c, 0), n=48) for c in [pt(PALLET, 2.6, LINE - 85), pt(PALLET, 2.6, LINE + 85)]]; jewel('Stone', PALLET, 2.42, .34, P['pallet_bridge'], chaton=False)
    solid('Train bridge', shape('train'), 3.1, 3.92, ('stripes', 'polish', 'side'), P['train'], .15, seg=2); solid('Train foot', shape('train_foot'), 0, 3.12, ('side',) * 3, P['train'], .03); [jewel('Stone', c, 3.92, r, P['train']) for c, r in ((THIRD, .54), (FOURTH, .54), (ESCAPE, .46))]
    solid('Barrel bridge', shape('barrel_bridge'), 3.3, 4.22, ('stripes', 'polish', 'side'), P['barrel_bridge'], .16, seg=2); solid('Barrel foot', shape('barrel_foot'), 0, 3.32, ('side',) * 3, P['barrel_bridge'], .03); jewel('Stone', CENTRE, 4.22, .58, P['barrel_bridge'])
    e = P['ratchet']; g = group('Ratchet', (*BARREL, 0), e); saw = np.array([(q * math.cos((i + b) * TAU / 48), q * math.sin((i + b) * TAU / 48)) for i in range(48) for q, b in ((2.42, 0), (2.76, .12), (2.76, .26), (2.42, .92))]); solid('Ratchet wheel', [saw, circle(.55)], 4.24, 4.58, ('sun', 'steelp', 'steelp'), g, .06, seg=2); screw('Ratchet screw', (0, 0), 4.58, .95, g, .5, long=.4)
    e = P['crown']; c = pt(BARREL, 4.35, 118); g = group('Crown wheel', (*c, 0), e); solid('Crown wheel', [np.array([(q * math.cos((i + b) * TAU / 30), q * math.sin((i + b) * TAU / 30)) for i in range(30) for q, b in ((1.36, 0), (1.62, .3), (1.62, .5), (1.36, .8))]), circle(.4)], 4.24, 4.52, ('sun', 'steelp', 'steelp'), g, .05, seg=2); screw('Crown screw', (0, 0), 4.52, .62, g, 1.9, long=.3)
    # the balance: rim, three arms, screws of gold, roller with its ruby pin, hairspring
    e = arb('balance', BALANCE, 'balance'); w = group('Balance wheel', (0, 0, 0), e); solid('balance', [circle(BR, 160), circle(.2)] + shape('balance_win'), 2.88, 3.28, ('balance', 'giltp', 'giltp'), w, .06, seg=2); staff(w, .20, .2, 4.35); turned('Roller', [(.2, 1.55), (.60, 1.55), (.62, 1.60), (.62, 1.76), (.2, 1.78)], 'steelp', w, n=64); turned('Collet', [(.2, 3.55), (.52, 3.55), (.52, 3.95), (.2, 3.97)], 'giltp', w, n=48); d = pt((0, 0), .50, LINE + 180); turned('Impulse pin', [(0, 1.18), (.075, 1.18), (.075, 1.56), (0, 1.56)], 'stone', w, (*d, 0), n=24)
    for i in range(14):
        an = (i + .5) * TAU / 14 + math.radians(LINE); h = group('Rim screw', (BR * math.cos(an), BR * math.sin(an), 3.08), w); h.rotation_euler = (0, math.pi / 2, an); turned('Rim screw head', [(0, .26), (.13, .26), (.155, .23), (.155, .02), (.06, 0), (.06, -.2)], 'gold', h, n=32)
    V, F = ribbon_mesh(spiral(0.), 3.62, 3.84, .034); o = to_object('Hairspring', Mesh(V, F), M['spring'], e, weld=0)
    e = P['cock']; solid('Cock', shape('cock'), 4.3, 5.1, ('stripes', 'polish', 'side'), e, .15, seg=2); solid('Cock foot', shape('cock_foot'), 0, 4.32, ('side',) * 3, e, .03); jewel('Stone', BALANCE, 5.12, .52, e); st = spiral(0.)[-1] + BALANCE; turned('Stud', [(0, 3.5), (.16, 3.5), (.16, 4.4), (0, 4.4)], 'steelp', e, (*st, 0), n=32); a0 = LINE + 95; solid('Index', [np.concatenate([circle(1.02, 60)[::1]]), circle(.80, 60)], 5.10, 5.24, ('steelp',) * 3, e, .04, at=BALANCE); tip = [pt((0, 0), .98, a0 - 9), pt((0, 0), 3.0, a0 - 2.2), pt((0, 0), 3.0, a0 + 2.2), pt((0, 0), .98, a0 + 9)]; solid('Index arm', [np.array(tip)], 5.10, 5.24, ('steelp',) * 3, e, .04, at=BALANCE)
    import shapes as H
    top = [(c, 3.92, 'train') for c in H.SCREW['train']] + [(c, 4.22, 'barrel_bridge') for c in H.SCREW['barrel']] + [(c, 2.42, 'pallet_bridge') for c in H.SCREW['pallet']] + [(c, 5.1, 'cock') for c in H.SCREW['cock']]
    order = [6, 5, 0, 1, 2, 3, 4, 7]; r = np.random.default_rng(4)
    for j, q in enumerate(order): c, z, _ = top[q]; small = q in (5, 6); s = screw('Screw %d' % j, c, z, .40 if small else .74 if q == 7 else .66, None, float(r.uniform(0, 3.1))); s['land'] = [4.25, 4.375, 5.25, 5.375, 5.5, 5.625, 5.75, 7.5][j]; s['z'] = z; s['turn'] = s.rotation_euler[2]


# ---------------------------------------------------------------- the face
def face():
    """The other side: dial, hands, case. It is seen from below, so x runs the other way."""
    e = group('Face'); e.rotation_euler = (0, math.pi, 0); B = 1.35; mir = lambda p: np.array([-p[0], p[1]]); sub = mir(FOURTH)                # in this group z points at the wearer
    solid('Dial', [circle(17.2, 256), circle(3.55, 128, sub)], B, B + .35, ('dial',) * 3, e, .04); solid('Small dial', [circle(3.62, 128)], B - .05, B + .14, ('small',) * 3, e, .02, at=sub); turned('Small ring', [(3.42, B + .15), (3.46, B + .40), (3.56, B + .42), (3.62, B + .34)], 'polish', e, (*sub, 0), n=160)
    def bar(name, a, r0, r1, w, z0, z1, mat, c=(0, 0), bevel=.08): u = np.array([math.sin(a), math.cos(a)]); v = np.array([u[1], -u[0]]); return solid(name, [np.array([u * r0 - v * w / 2, u * r1 - v * w / 2, u * r1 + v * w / 2, u * r0 + v * w / 2])[::-1]], z0, z1, mat if isinstance(mat, tuple) else (mat,) * 3, e, bevel, at=c)
    for i in range(60):
        if i % 5: bar('Minute', i * TAU / 60, 16.1, 16.7, .07, B + .345, B + .36, 'white', bevel=0)
        elif i != 30: [bar('Hour', i * TAU / 60 + o_, 13.2 if i else 12.6, 15.7, .62 if i else .5, B + .34, B + .74, ('case', 'polish', 'polish'), bevel=.20) for o_ in ((0,) if i else (-.030, .030))]
    for i in range(12): bar('Second', i * TAU / 12, 2.75, 3.15, .06, B + .135, B + .15, 'white', sub, 0)
    def words(t, size, y, font='segoeui.ttf', gap=1.25):
        c = bpy.data.curves.new(t, 'FONT'); c.body = t; c.size = size; c.align_x = c.align_y = 'CENTER'; c.space_character = gap; f = 'C:/Windows/Fonts/' + font
        if os.path.exists(f): c.font = bpy.data.fonts.load(f, check_existing=True)
        c.extrude = .02; c.materials.append(M['white']); o = link(bpy.data.objects.new(t, c), e); o.location = (0, y, B + .365)
    words(NAME, 1.75, 7.6, 'seguisb.ttf', 1.35); words('18 000', .92, 5.5)
    def hand(name, L, w, tail, z, thick=.16, c=(0, 0), mat='polish', hub=.75):
        o = group(name, (*c, 0), e); q = np.array([(-w * .35, -tail), (w * .35, -tail), (w / 2, L * .22), (w * .30, L * .93), (0, L), (-w * .30, L * .93), (-w / 2, L * .22)]); solid(name + ' blade', [q], z, z + thick, (mat, 'polish' if mat != 'red' else mat, mat), o, .07, seg=1); turned(name + ' hub', [(0, z + thick + .1), (hub * .8, z + thick + .1), (hub, z + thick + .02), (hub, z - .02), (0, z - .02)], mat, o, n=64); return o
    hand('Hour hand', 9.0, 1.05, 2.2, B + .75); hand('Minute hand', 14.2, .82, 2.6, B + 1.15, hub=.62); hand('Second hand', 2.95, .20, .9, B + .42, .07, sub, 'red', .26); turned('Cap', [(0, B + 1.62), (.36, B + 1.58), (.42, B + 1.5), (.42, B + 1.2)], 'polish', e, n=64)
    turned('Rehaut', [(17.05, B + .3), (17.7, B + 2.3)], 'caseb', e, n=256); turned('Bezel', [(17.7, B + 2.2), (17.75, B + 2.75), (17.95, B + 2.85), (19.1, B + 2.35), (19.7, B + 1.2), (19.9, B - .4), (19.9, B - 5.2), (19.4, B - 6.2), (17.5, B - 6.4)], 'case', e, n=256); t = np.linspace(0, 1, 24); turned('Crystal', [(17.75 * q, B + 2.95 + .55 * (1 - q * q)) for q in t], 'crystal', e, n=200)
    crown = group('Crown', (19.9, 0, B - 2.4), e); crown.rotation_euler = (0, math.pi / 2, 0); solid('Crown grip', [np.array([(q * math.cos((i + b) * TAU / 36), q * math.sin((i + b) * TAU / 36)) for i in range(36) for q, b in ((2.35, 0), (2.62, .2), (2.62, .5), (2.35, .7))])], .5, 3.3, ('case', 'polish', 'case'), crown, .2, seg=2); turned('Stem', [(1.3, -.5), (1.3, .6)], 'case', crown)
    for sy in (-1, 1):
        for sx in (-1, 1): L = tube([(sx * 11.6, sy * 14.6, B - 2.2), (sx * 11.7, sy * 18.4, B - 2.3), (sx * 11.7, sy * 21.6, B - 3.5), (sx * 11.6, sy * 23.8, B - 5.6)], [1.6, 1.55, 1.4, 1.1], 28, flat=1.5); to_object('Lug', L, M['case'], e)
        y = np.linspace(19.6, 64, 40) * sy; z = B - 3.6 - .0125 * (np.abs(y) - 19.6) ** 2; x = np.linspace(-1, 1, 15); w = 9.9 - .035 * (np.abs(y) - 19.6); X = np.outer(w, x); ZZ = z[:, None] + 1.25 * (1 - np.abs(x[None]) ** 6) ** .5; k = np.arange(X.size).reshape(X.shape); q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); o = to_object('Strap', Mesh(np.stack([X, np.repeat(y[:, None], 15, 1), ZZ], -1).reshape(-1, 3), q if sy > 0 else q[:, ::-1]), M['strap'], e)


def main():
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); materials(); movement(); print('%5.1f movement' % (time.time() - t0)); face(); bpy.ops.wm.save_as_mainfile(filepath=CACHE + '/watch.blend', compress=False); print('%5.1f saved' % (time.time() - t0), len(bpy.data.objects))


if __name__ == '__main__': main()
