"""Original giant sand worm: armoured rings, a round maw with rows of needle teeth that opens with shape keys.
Head at x=0 facing +X, 46 m of body running back along -X, 7.4 m thick. Bones have no parents, so each is put straight onto a path.

    w = Worm(); w.follow(spine, n); w.open(lambda t: smooth(t), n)          # spine(t, back) -> points of the body `back` metres behind the mouth
"""
import math, numpy as np
import bpy, mats
from surf import *
L, R = 46.0, 3.7
RAD = [(0, 1.10), (1.2, 1.04), (3.0, .93), (6, .90), (12, .98), (22, 1.04), (46, 1.0)]
BONES = [0.0] + [-1.0 - 1.5 * i for i in range(31)]
KEYS = (0., .25, .5, .75, 1.)
rng = np.random.default_rng(5)


def grid(nu, nv, closed=True, flip=False):
    f = [(i*nv + j, i*nv + (j + 1) % nv, (i + 1)*nv + (j + 1) % nv, (i + 1)*nv + j) for i in range(nu - 1) for j in range(nv if closed else nv - 1)]; return [q[::-1] for q in f] if flip else f


def body(nu=1500, nv=360):
    """Overlapping rings, each broken into scutes with their own height, tilt and chipped rear edge."""
    e = [0.]; r = np.random.default_rng(2)
    while e[-1] < L + 3: e.append(e[-1] + (1.0 + .5 * min(e[-1] / 14, 1)) * r.uniform(.86, 1.16))
    e = np.array(e); s = np.linspace(.15, L, nu)[:, None]; a = np.linspace(0, 2 * math.pi, nv, endpoint=False)[None]; base = np.stack([-s + 0 * a, R * np.cos(a) + 0 * s, R * np.sin(a) + 0 * s], -1); chip = .16 * fbm(base * [0, 1, 1] + [31, 0, 0], 2.2) + .07 * fbm(base * [0, 1, 1] + [7, 0, 0], .7); sj = s + chip
    k = np.clip(np.searchsorted(e, sj) - 1, 0, len(e) - 2); w = np.diff(e)[k]; u = np.clip((sj - e[k]) / w, 0, 1); n = 17; off = r.uniform(0, 1, len(e) + 1)[k]; ca = a / (2 * math.pi) * n + off + .05 * fbm(base, 1.1, 3.); cell = np.floor(ca) % n; v = ca - np.floor(ca); rnd = r.uniform(-1, 1, (len(e) + 1, n)); tilt = r.uniform(-1, 1, (len(e) + 1, n)); ci = cell.astype(int)
    hgt = .34 * np.minimum(u / .80, 1) ** .75 * (1 - np.clip((u - .86) / .10, 0, 1) ** 1.5) - .16 * np.clip((u - .90) / .07, 0, 1); edge = np.minimum(v, 1 - v) * 2 * math.pi * R / n; seam = np.exp(-(edge / .055) ** 2) * (1 - np.clip((u - .85) / .1, 0, 1)); plate = .085 * rnd[k, ci] * np.clip(edge / .12, 0, 1) + .05 * tilt[k, ci] * (v - .5) * 2 * np.clip(edge / .12, 0, 1); crown = .05 * np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1))
    rough = .11 * fbm(base, 2.6, 1.) + .055 * fbm(base * [1.6, 1, 1], .8, 2.) + .022 * fbm(base, .28, 4.); ridge = .035 * np.abs(fbm(base * [.35, 1, 1], .55, 6.)); h = hgt + (plate + crown) * np.clip((.9 - u) / .1, 0, 1) - .13 * seam + rough - ridge; rad = R * pchip([(q, m) for q, m in RAD], s) + h
    P = np.stack([-s + 0 * a, rad * np.cos(a), rad * np.sin(a)], -1); cav = np.clip((h + .12) / .5, 0, 1); return Mesh(P.reshape(-1, 3), grid(nu, nv)), cav.reshape(-1)


def throat(nu=170, nv=240):
    s = np.linspace(0, 1, nu)[:, None] ** 1.25 * 15.5 + .5; a = np.linspace(0, 2 * math.pi, nv, endpoint=False)[None]; r = pchip([(0, .98 * R), (.5, .97 * R), (2, .82 * R), (4.5, .60 * R), (8, .40 * R), (12, .27 * R), (16, .12 * R)], s); p = np.stack([-s + 0 * a, 3 * np.cos(a) + 0 * s, 3 * np.sin(a) + 0 * s], -1); f = .10 * np.abs(np.sin(a * 13 + 1.2 * fbm(p, 3.))) ** .6 + .10 * np.sin(s * 5.2 + 1.5 * fbm(p, 2., 1.)) + .07 * fbm(p, .7, 2.)
    r = r - f * np.clip((s - .5) / .6, 0, 1) * (r / R + .25); return Mesh(np.stack([-s + 0 * a, r * np.cos(a), r * np.sin(a)], -1).reshape(-1, 3), grid(nu, nv, flip=True) + [tuple(range((nu - 1) * nv, nu * nv))])


ROWS = [(.35, .99, 74, 2.15), (.62, .95, 70, 2.35), (1.15, .90, 62, 2.05), (1.9, .82, 54, 1.75), (2.8, .74, 46, 1.55), (3.9, .65, 38, 1.35), (5.2, .55, 30, 1.15), (6.7, .46, 24, .95)]
TEETH = [(s, r, 2 * math.pi * (i + (.5 if k % 2 else 0) + rng.uniform(-.18, .18)) / n, ln * rng.uniform(.72, 1.15), rng.uniform(-.10, .10), rng.uniform(-.12, .12), rng.uniform(.8, 1.25)) for k, (s, r, n, ln) in enumerate(ROWS) for i in range(n)]
def teeth(o):
    """Needles hinge at the root: folded over the hole when shut, standing up like a crown when open."""
    m, n = 9, 7; t = np.linspace(0, 1, m); a = np.linspace(0, 2 * math.pi, n, endpoint=False); V, F, tip = [], [], []
    for s, r, th, ln, da, tw, fat in TEETH:
        lean = math.radians(84 - 62 * o * (1 - .30 * min(s / 6, 1))) + da; bend = .62 * (1.15 - .4 * o); ang = lean + bend * (t - .15) ** 2 * np.sign(t - .15) * 1.2; st = np.concatenate([[0], (t[1:] - t[:-1]) * ln]); x = -s - .12 + np.cumsum(np.cos(ang) * st); q = r * R + .10 - np.cumsum(np.sin(ang) * st); w = .115 * fat * (1 - t) ** .72 * (1 - .15 * t) + .004; w[0] *= 1.25; side = tw * ln * t ** 2
        er = np.array([0, math.cos(th), math.sin(th)]); et = np.array([0, -math.sin(th), math.cos(th)]); ex = np.array([1., 0, 0]); c = x[:, None] * ex + q[:, None] * er + side[:, None] * et; nx = np.sin(ang)[:, None] * ex + np.cos(ang)[:, None] * er; k = sum(map(len, V)); V.append((c[:, None] + w[:, None, None] * (np.cos(a)[None, :, None] * nx[:, None] * .8 + np.sin(a)[None, :, None] * et)).reshape(-1, 3)); F += [tuple(i + k for i in f) for f in grid(m, n)]; tip.append(np.repeat(t, n))
    return Mesh(np.concatenate(V), F), np.concatenate(tip)


LIPS = [(j, i, 2 * math.pi * (i + (.5 if j % 2 else 0)) / 22 + rng.uniform(-.03, .03), rng.uniform(.82, 1.18), rng.uniform(-.09, .09), rng.uniform(0, 50)) for j in range(3) for i in range(22)]
def lips(o):
    """Three staggered layers of pointed plates round the rim; they lean over the teeth when shut and flare when open."""
    nu, nv = 26, 17; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; V, F, C = [], [], []
    for j, i, th, ln, da, sd_ in LIPS:
        ln = ln * (1.55, 1.95, 1.75)[j]; root = (.25, .95, 1.75)[j]; ang = math.radians((-46 + 60 * o, -34 + 52 * o, -18 + 34 * o)[j]) + da * .8; curl = (-.75 + .35 * o) * u ** 1.6; hw = (.72, .80, .82)[j] * np.sqrt(np.clip(1 - u ** 2.6, 0, 1)) * (.86 + .14 * np.cos(u * 3)) + .01
        A = ang + curl; ds = np.concatenate([[0], np.full(nu - 1, ln / (nu - 1))])[:, None]; x = -root + np.cumsum(np.cos(A) * ds, 0); q = R * (1.02 + .035 * j) + np.cumsum(np.sin(A) * ds, 0); tw = v * hw; dome = .16 * (1 - v ** 2) * (1 - u ** 3); p0 = np.stack([u * ln + sd_ + 0 * v, tw, 0 * tw + j], -1); rgh = .05 * fbm(p0, .7) + .02 * fbm(p0, .2, 1.) + .03 * np.abs(fbm(p0 * [.3, 1, 1], .5, 3.)); th2 = th + tw / np.maximum(q, 1.5)
        k = sum(map(len, V))
        for sgn in (1, -1): h = (dome + rgh) * .75 if sgn > 0 else -.05 * (1 - v ** 2) - .02; xx = x - np.sin(A) * h; qq = q + np.cos(A) * h; V.append(np.stack([xx + 0 * v, qq * np.cos(th2), qq * np.sin(th2)], -1).reshape(-1, 3)); C.append(np.clip(.45 + 6 * rgh + .3 * u + 0 * v, 0, 1).reshape(-1) if sgn > 0 else np.full(nu * nv, .25))
        g = grid(nu, nv, closed=False); M = nu * nv; F += [tuple(q + k for q in f) for f in g] + [tuple(q + k + M for q in f[::-1]) for f in g]; rim = [r_ * nv for r_ in range(nu)] + [(nu - 1) * nv + c for c in range(1, nv)] + [r_ * nv + nv - 1 for r_ in range(nu - 2, -1, -1)]; F += [(a + k, b + k, b + k + M, a + k + M) for a, b in zip(rim, rim[1:])]
    return Mesh(np.concatenate(V), F), np.concatenate(C)


def hide():
    m = mats.principled('Hide', (.1, .08, .06), .82); t = m.node_tree; b = t.nodes['Principled BSDF']; l = t.links.new; nd = lambda k, **q: mats.node(m, k, **q); rest = nd('ShaderNodeAttribute', attribute_name='rest'); cav = nd('ShaderNodeAttribute', attribute_name='cav'); n1, n2, n3 = (nd('ShaderNodeTexNoise', Scale=s, Detail=d, Roughness=.62) for s, d in ((.55, 5.), (3.2, 6.), (17., 4.)))
    for n in (n1, n2, n3): l(rest.outputs['Vector'], n.inputs['Vector'])
    r = nd('ShaderNodeValToRGB'); a = nd('ShaderNodeMath', operation='MULTIPLY_ADD'); a.inputs[1].default_value = .35; l(n2.outputs[0], a.inputs[0]); l(cav.outputs['Fac'], a.inputs[2]); l(a.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = .28; e[0].color = (.012, .009, .007, 1); e[1].position = .95; e[1].color = (.20, .148, .104, 1); q = e.new(.55); q.color = (.062, .046, .034, 1); q = e.new(.75); q.color = (.110, .080, .057, 1)
    dust = nd('ShaderNodeMapRange'); dust.inputs[1].default_value = .50; dust.inputs[2].default_value = .72; l(n1.outputs[0], dust.inputs[0]); dm = nd('ShaderNodeMath', operation='MULTIPLY'); dm.inputs[1].default_value = .55; l(dust.outputs[0], dm.inputs[0]); mx = nd('ShaderNodeMix', data_type='RGBA'); l(dm.outputs[0], mx.inputs[0]); l(r.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.27, .185, .115, 1); mu = nd('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = .6; l(mx.outputs[2], mu.inputs[6]); g = nd('ShaderNodeValToRGB'); l(n3.outputs[0], g.inputs[0]); g.color_ramp.elements[0].position = .32; g.color_ramp.elements[0].color = (.45, .45, .45, 1); g.color_ramp.elements[1].position = .62; l(g.outputs[0], mu.inputs[7]); l(mu.outputs[2], b.inputs['Base Color'])
    bp = nd('ShaderNodeBump', Strength=.55, Distance=.09); bq = nd('ShaderNodeBump', Strength=.45, Distance=.02); l(n2.outputs[0], bp.inputs['Height']); l(n3.outputs[0], bq.inputs['Height']); l(bp.outputs[0], bq.inputs['Normal']); l(bq.outputs[0], b.inputs['Normal']); return m


def by_attr(m, attr, stops):
    t = m.node_tree; a = mats.node(m, 'ShaderNodeAttribute', attribute_name=attr); r = mats.node(m, 'ShaderNodeValToRGB'); t.links.new(a.outputs['Fac'], r.inputs[0]); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
    t.links.new(r.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color']); return m


def build(collection=None):
    col = collection or bpy.context.scene.collection; M = dict(hide=hide(), tooth=by_attr(mats.principled('Tooth', (.7, .6, .45), .34, 0, .25, sss=.08), 'cav', [(0, (.045, .024, .014)), (.22, (.16, .095, .050)), (.6, (.52, .41, .27)), (1, (.74, .65, .50))]), flesh=mats.principled('Throat', (.085, .022, .014), .36, 0, .4, coat_rough=.3)); nz = mats.node(M['flesh'], 'ShaderNodeTexNoise', Scale=2.5, Detail=5.); rr = mats.node(M['flesh'], 'ShaderNodeValToRGB'); ft = M['flesh'].node_tree; ft.links.new(nz.outputs[0], rr.inputs[0]); rr.color_ramp.elements[0].color = (.018, .006, .005, 1); rr.color_ramp.elements[1].color = (.17, .050, .030, 1); ft.links.new(rr.outputs[0], ft.nodes['Principled BSDF'].inputs['Base Color'])
    arm = bpy.data.armatures.new('Spine'); rig = bpy.data.objects.new('Worm', arm); col.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for i, bx in enumerate(BONES): b = arm.edit_bones.new(f'b{i:02d}'); b.head = (bx, 0, 0); b.tail = (bx + .5, 0, 0); b.roll = 0
    bpy.ops.object.mode_set(mode='OBJECT'); bx = np.array(BONES)
    def add(name, m, cav, mat, keys=None):
        o = to_object(name, m, M[mat], rig, collection=col); me = o.data; me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', m.v.astype(np.float32).ravel()); me.attributes.new('cav', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(cav, np.float32))
        if keys:
            o.shape_key_add(name='Basis')
            for w, v in keys: sk = o.shape_key_add(name=f'open{w:.2f}'); sk.data.foreach_set('co', v.astype(np.float32).ravel())
        k = np.clip(np.interp(m.v[:, 0], bx[::-1], np.arange(len(bx))[::-1]), 0, len(bx) - 1); lo = np.minimum(k.astype(int), len(bx) - 2); fr = k - lo
        for i in range(len(bx)):
            g = o.vertex_groups.new(name=f'b{i:02d}'); w = np.round((np.where(lo == i, 1 - fr, 0) + np.where(lo + 1 == i, fr, 0)) * 32).astype(int)
            for q in range(1, 33):
                ix = np.where(w == q)[0]
                if len(ix): g.add(ix.tolist(), q / 32, 'REPLACE')
        md = o.modifiers.new('Rig', 'ARMATURE'); md.object = rig; return o
    m, c = body(); add('Body', m, c, 'hide'); m = throat(); add('Throat', m, np.zeros(len(m.v)), 'flesh')
    for name, fn, mat in (('Teeth', teeth, 'tooth'), ('Lips', lips, 'hide')): m, c = fn(0.); add(name, m, c, mat, [(w, fn(w)[0].v) for w in KEYS[1:]])
    return rig, M



class Worm:
    def __init__(s, **options):
        import kit
        s.kit, s.objects = kit, kit.model('worm', **options); s.rig = next(o for o in s.objects if o.type == 'ARMATURE'); s.body = [o for o in s.objects if o.type == 'MESH']; s.jaws = [o for o in s.body if o.data.shape_keys]; s.materials = list({m.name: m for o in s.body for m in o.data.materials}.values()); s.hide = next(m for m in s.materials if m.name.startswith('Hide'))

    def follow(s, spine, n, first=0, size=1.): s.kit.follow(s.rig, spine, BONES, n, first, size); return s

    def open(s, fn, n, first=0):
        """fn(t): 0 shut, 1 wide open. Walks through the in-between shapes, so the plates turn on their hinges instead of sliding."""
        for o in s.jaws:
            for w in KEYS[1:]: s.kit.vary(o.data.shape_keys.key_blocks[f'open{w:.2f}'], 'value', lambda t: max(0., 1 - abs(float(fn(t)) - w) / .25), n, first)
        return s
