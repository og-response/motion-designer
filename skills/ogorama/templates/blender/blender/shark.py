"""An original great shark, 9 m long, nose at x=0 facing +X, rigged so every bone is put on a path.

    s = Shark(gape=.46); s.follow(spine, n)          # spine(t, back) -> points `back` metres behind the nose; swing the rear part sideways to swim. s.follow(spine, n, size=3.4): 31 m long
    for m in s.materials: world.fog(m)              # what is far must fade; Shark(wet=True) for rain and sea
"""
import math, numpy as np, bpy
from surf import *; import mats
L = 8.0                                   # snout tip x=0, tail root x=-8; the caudal fin reaches further back
T = [0,.012,.035,.06,.09,.13,.18,.24,.31,.39,.48,.57,.66,.75,.83,.90,.955,1.0]
ZT = [(0,.004),(.012,.10),(.035,.19),(.06,.265),(.09,.345),(.13,.44),(.18,.55),(.24,.66),(.31,.76),(.39,.81),(.48,.78),(.57,.68),(.66,.54),(.75,.40),(.83,.29),(.90,.21),(.955,.18),(1,.19)]
ZB = [(0,-.012),(.012,-.075),(.035,-.125),(.06,-.19),(.09,-.31),(.13,-.44),(.18,-.57),(.24,-.70),(.31,-.82),(.39,-.89),(.48,-.86),(.57,-.73),(.66,-.55),(.75,-.38),(.83,-.26),(.90,-.18),(.955,-.15),(1,-.15)]
W = [(0,.004),(.012,.12),(.035,.215),(.06,.295),(.09,.38),(.13,.475),(.18,.58),(.24,.68),(.31,.77),(.39,.81),(.48,.76),(.57,.64),(.66,.485),(.75,.34),(.83,.235),(.90,.175),(.955,.165),(1,.13)]


def body(nu=1000, nv=280):
    t = np.array(T); zt, zb, w = pchip(ZT, t), pchip(ZB, t), pchip(W, t); mid = .10 * zt + .10 * zb + .02; C = np.zeros((len(t), 9, 3)); C[..., 0] = -L * t[:, None]
    ang = np.linspace(-math.pi / 2, math.pi / 2, 9); pw = .86
    for j, a in enumerate(ang):
        s, c = math.sin(a), math.cos(a); C[:, j, 1] = w * 1.04 * (abs(c) ** pw if c > 1e-9 else 0); C[:, j, 2] = mid + np.where(s > 0, (zt - mid), (mid - zb)) * np.sign(s) * abs(s) ** .95 * 1.03
    P = loft(C, nu, nv); return P, normals(P, np.array([-3.5, 0, 0]))


def mouth_line(x): return pchip([(-1.60, -.045), (-1.45, -.085), (-1.2, -.165), (-.95, -.225), (-.72, -.262), (-.5, -.272), (0, -.272)], x)


HX, HZ, CORNER = -1.62, -.075, -1.55


def gape(v, a, side=None):
    """Drop the lower jaw and lift the snout about the jaw hinge, fading into the body.
    side: 1 jaw, 0 snout, None decides by the mouth line and blends the two behind the mouth corner."""
    v = v.copy(); x, z = v[:, 0], v[:, 2]; sm = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
    b = np.full(len(v), float(side)) if side is not None else sm((mouth_line(x) - z) / (.002 + 1.1 * np.clip((CORNER - x) / .55, 0, 1)) + .5)
    th = a * sm((x + 2.45) / 1.0) * b - a * .22 * sm((x + 2.3) / 1.3) * (1 - b); c, s = np.cos(th), np.sin(th); dx, dz = x - HX, z - HZ; f = np.maximum(dx, 0)
    v[:, 0] = x + (c - 1) * f + s * dz; v[:, 2] = HZ - s * f + c * dz; return v


def fin(le, te, thick, n=46, m=26):
    """Aerofoil fin between a leading and a trailing edge given as 3D key points from root to tip."""
    a = poly(le, False, 12); b = poly(te, False, 12); s = np.linspace(0, 1, n); f = lambda q: np.stack([np.interp(s, np.linspace(0, 1, len(q)), q[:, k]) for k in range(3)], 1); a, b = f(a), f(b); u = (1 - np.cos(np.linspace(0, math.pi, m))) / 2; prof = 5 * (.2969 * np.sqrt(u) - .126 * u - .3516 * u**2 + .2843 * u**3 - .1036 * u**4)
    c = b - a; span = np.gradient((a + b) / 2, axis=0); nr = np.cross(c, span); nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-9; nr = nr[n // 2] * np.ones_like(nr); th = thick * np.linalg.norm(c, axis=1) * (1 - .45 * s)
    top = a[:, None] + c[:, None] * u[None, :, None] + nr[:, None] * (prof * th[:, None])[..., None]; bot = a[:, None] + c[:, None] * u[None, :, None] - nr[:, None] * (prof * th[:, None])[..., None]; V = np.concatenate([top, bot[:, ::-1][:, 1:-1]], 1); k = V.shape[1]
    return Mesh(V.reshape(-1, 3), [(i*k + j, i*k + (j+1) % k, (i+1)*k + (j+1) % k, (i+1)*k + j) for i in range(n-1) for j in range(k)] + [tuple(range((n-1)*k, n*k))])


def skin():
    m = mats.principled('Shark skin', (.1, .1, .1), .38, 0, .35, coat_rough=.22); t = m.node_tree; b = t.nodes['Principled BSDF']; l = t.links.new; nd = lambda k, **q: mats.node(m, k, **q)
    rest = nd('ShaderNodeAttribute', attribute_name='rest'); top = nd('ShaderNodeAttribute', attribute_name='top'); n1 = nd('ShaderNodeTexNoise', Scale=2.2, Detail=6., Roughness=.62); n2 = nd('ShaderNodeTexNoise', Scale=26., Detail=4.); n3 = nd('ShaderNodeTexNoise', Scale=150., Detail=2.)
    for n in (n1, n2, n3): l(rest.outputs['Vector'], n.inputs['Vector'])
    a = nd('ShaderNodeMath', operation='MULTIPLY_ADD'); a.inputs[1].default_value = .30; l(n1.outputs[0], a.inputs[0]); l(top.outputs['Fac'], a.inputs[2]); r = nd('ShaderNodeValToRGB'); l(a.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = .44; e[0].color = (.50, .485, .45, 1); e[1].position = .53; e[1].color = (.115, .120, .125, 1); q = e.new(.80); q.color = (.030, .036, .043, 1)
    mx = nd('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = .55; l(r.outputs[0], mx.inputs[6]); g = nd('ShaderNodeValToRGB'); l(n2.outputs[0], g.inputs[0]); g.color_ramp.elements[0].position = .3; g.color_ramp.elements[0].color = (.55, .55, .55, 1); g.color_ramp.elements[1].position = .7; l(g.outputs[0], mx.inputs[7]); l(mx.outputs[2], b.inputs['Base Color'])
    bp = nd('ShaderNodeBump', Strength=.16, Distance=.010); bq = nd('ShaderNodeBump', Strength=.12, Distance=.002); l(n2.outputs[0], bp.inputs['Height']); l(n3.outputs[0], bq.inputs['Height']); l(bp.outputs[0], bq.inputs['Normal']); l(bq.outputs[0], b.inputs['Normal']); return m


BONES = [0.0] + [-.55 - i * (L + .15) / 13 for i in range(14)]


def build(gape_angle=.46, collection=None):
    P, N = body(); x, y, z = P[..., 0], P[..., 1], P[..., 2]; ml = mouth_line(x); col = collection or bpy.context.scene.collection
    ahead = CORNER - x; gs = []
    for i in range(5):
        c = -1.96 - .115 * i; gs.append(np.maximum(np.abs(x - c + .10 * np.sin(np.clip((z + .42) / .62, 0, 1) * math.pi) - .03) - .013, np.abs(z + .13) - (.30 - .012 * i)))
    gill = np.maximum(np.minimum.reduce(gs), .2 - y); M = dict(skin=skin(), flesh=mats.principled('Gum', (.17, .045, .040), .30, 0, .6, sss=.1), throat=mats.principled('Throat', (.10, .010, .010), .5), tooth=mats.principled('Tooth', (.80, .76, .66), .18, 0, .6), eye=mats.principled('Eye', (.002,) * 3, .04, 0, 1.), dark=mats.principled('Gill', (.035, .008, .008), .6))
    parts = [('Body', panel(P, N, np.maximum(-ahead, -gill), 0, .03, .006), 'skin'), ('Snout', panel(P, N, np.maximum(ahead, ml - z), 0, .03, .006), 'skin'), ('Jaw', panel(P, N, np.maximum(ahead, z - ml), 0, .03, .006), 'skin'), ('Gill backing', panel(P - N * .045, N, np.maximum(np.minimum.reduce(gs) - .05, .2 - y), 0, 0), 'dark')]
    # mouth curves on the surface, then teeth and gums along them
    cur = []
    for i in range(P.shape[0]):
        if -1.55 < x[i, 0] < -.50:
            d = z[i] - ml[i]; k = np.where((d[:-1] < 0) & (d[1:] >= 0))[0]
            if len(k): j = k[0]; f = d[j] / (d[j] - d[j + 1]); cur.append(np.concatenate([P[i, j] + f * (P[i, j + 1] - P[i, j]), N[i, j]]))
    cur = np.array(cur); cur = cur[np.argsort(-cur[:, 0])]; full = np.concatenate([(cur * [1, -1, 1, 1, -1, 1])[::-1], cur]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(full[:, :3], axis=0), axis=1))]); at = lambda q: np.stack([np.interp(q, s, full[:, k]) for k in range(6)], 1)
    q = np.linspace(.02, s[-1] - .02, 160); e = at(q); inn = e[:, 3:] / np.linalg.norm(e[:, 3:], axis=1, keepdims=True); base = e[:, :3] - inn * .035
    for up in (1, -1): parts.append(('Gum', tube(base + np.array([0, 0, .012 * up]), .026, 10), 'flesh'))
    for up, cnt, row in ((1, 30, 0), (1, 26, 1), (-1, 28, 0), (-1, 24, 1)):
        qs = np.linspace(.10 + row * .03, s[-1] - .10 - row * .03, cnt); e = at(qs); tg = np.gradient(e[:, :3], axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); teeth = Mesh()
        for k in range(cnt):
            h = (.150 if up > 0 else .120) * (1 - .55 * abs(2 * k / (cnt - 1) - 1) ** 2.2) * (1 - .25 * row); w = h * (.38 if up > 0 else .33); nn = e[k, 3:] / np.linalg.norm(e[k, 3:]); d = np.array([0, 0, -up]) - nn * .22; d /= np.linalg.norm(d); o = e[k, :3] - nn * (.030 + .045 * row); a = tg[k]; b = np.cross(a, d); sec = [(0, 1), (.35, .82), (.7, .42), (1, .02)]; v = []
            for u, r in sec: c = o + d * h * u - np.array([.035 * h * 4 * u * u, 0, 0]); v += [c + a * w * r, c + b * w * .30 * r, c - a * w * r, c - b * w * .30 * r]
            teeth.add(Mesh(v, [(i*4 + j, i*4 + (j+1) % 4, (i+1)*4 + (j+1) % 4, (i+1)*4 + j) for i in range(3) for j in range(4)]))
        parts.append(('Teeth', teeth, 'tooth'))
    parts += [('Tip', ellipsoid((-.040, 0, .004), (.062, .072, .060)), 'skin'), ('Palate', ellipsoid((-1.22, 0, -.02), (.62, .40, .13)), 'throat'), ('Jaw floor', ellipsoid((-1.28, 0, -.27), (.48, .30, .06)), 'throat'), ('Throat', ellipsoid((-1.75, 0, -.12), (.50, .44, .30)), 'throat'), ('Tongue', ellipsoid((-1.18, 0, -.285), (.34, .17, .065)), 'flesh')]
    i = np.argmin(np.abs(x[:, 0] + .84)); j = np.argmin(np.abs(z[i] - .035)); c, n = P[i, j], N[i, j]; parts.append(('Eye', ellipsoid(c - n * .036, (.072, .060, .072)).both(), 'eye'))
    i = np.argmin(np.abs(x[:, 0] + .30)); j = np.argmin(np.abs(z[i] + .085)); parts.append(('Nostril', ellipsoid(P[i, j] - N[i, j] * .004, (.045, .016, .012)).both(), 'dark'))
    F = [('Dorsal', fin([(-2.85, 0, .60), (-3.22, 0, 1.12), (-3.62, 0, 1.62), (-3.98, 0, 1.92)], [(-4.12, 0, .60), (-3.98, 0, .98), (-3.94, 0, 1.45), (-4.02, 0, 1.92)], .115), 0), ('Second dorsal', fin([(-6.05, 0, .30), (-6.22, 0, .50), (-6.36, 0, .60)], [(-6.42, 0, .27), (-6.40, 0, .44), (-6.46, 0, .60)], .10), 0), ('Anal', fin([(-6.2, 0, -.26), (-6.37, 0, -.47), (-6.52, 0, -.57)], [(-6.56, 0, -.22), (-6.54, 0, -.42), (-6.62, 0, -.57)], .10), 0),
         ('Pectoral', fin([(-2.45, .55, -.42), (-2.95, 1.18, -.70), (-3.52, 1.78, -.98), (-4.02, 2.12, -1.14)], [(-3.50, .52, -.46), (-3.62, 1.15, -.71), (-3.86, 1.74, -.97), (-4.12, 2.14, -1.15)], .105), 1), ('Pelvic', fin([(-4.95, .30, -.52), (-5.20, .50, -.70), (-5.42, .62, -.80)], [(-5.42, .24, -.48), (-5.44, .44, -.66), (-5.52, .62, -.80)], .10), 1),
         ('Caudal upper', fin([(-7.55, 0, .02), (-8.02, 0, .52), (-8.52, 0, 1.12), (-9.02, 0, 1.60)], [(-8.18, 0, -.02), (-8.36, 0, .42), (-8.72, 0, 1.02), (-9.05, 0, 1.60)], .10), 0), ('Caudal lower', fin([(-7.55, 0, .02), (-7.95, 0, -.42), (-8.30, 0, -.86), (-8.62, 0, -1.18)], [(-8.18, 0, .06), (-8.28, 0, -.32), (-8.46, 0, -.78), (-8.65, 0, -1.18)], .10), 0)]
    parts += [(n, m.both() if two else m, 'skin') for n, m, two in F]
    arm = bpy.data.armatures.new('Spine'); rig = bpy.data.objects.new('Shark', arm); col.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for i, bx in enumerate(BONES): b = arm.edit_bones.new(f'b{i:02d}'); b.head = (bx, 0, 0); b.tail = (bx + .3, 0, 0); b.roll = 0
    bpy.ops.object.mode_set(mode='OBJECT'); bx = np.array(BONES); cnt = {}
    for name, m, mat in parts:
        rest = m.v.copy(); sides = dict(Tip=0, Snout=0, Jaw=1, Palate=0, Nostril=0, Eye=0, Tongue=1); sides['Jaw floor'] = 1; cnt[name] = cnt.get(name, -1) + 1; side = sides.get(name) if name not in ('Gum', 'Teeth') else (cnt[name] % 2 if name == 'Gum' else int(cnt[name] >= 2))
        if name in ('Body', 'Gill backing', 'Throat') or side is not None: m.v = gape(m.v, gape_angle, side)
        if name not in ('Body', 'Snout', 'Jaw'): m.n = None
        o = to_object(name, m, M[mat], rig, collection=col); me = o.data; a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', rest.astype(np.float32).ravel()); t = np.clip(-rest[:, 0] / L, 0, 1); zt, zb = pchip(ZT, t), pchip(ZB, t); h = np.clip((rest[:, 2] - zb) / (zt - zb), 0, 1) * .80 + (.10 if name not in ('Pectoral', 'Pelvic') else 0)
        if name in ('Pectoral', 'Pelvic'): h = np.where(me_up(m), .62, .14)
        elif 'Caudal' in name or name in ('Dorsal', 'Second dorsal', 'Anal'): h = np.full(len(rest), .66)
        a = me.attributes.new('top', 'FLOAT', 'POINT'); a.data.foreach_set('value', h.astype(np.float32)); k = np.clip(np.interp(rest[:, 0], bx[::-1], np.arange(len(bx))[::-1]), 0, len(bx) - 1); lo = np.minimum(k.astype(int), len(bx) - 2); fr = k - lo; fr = fr * fr * (3 - 2 * fr) * .35 + fr * .65
        if name == 'Eye': lo[:] = 1; fr[:] = 0
        for i in range(len(bx)):
            g = o.vertex_groups.new(name=f'b{i:02d}'); w = np.where(lo == i, 1 - fr, 0) + np.where(lo + 1 == i, fr, 0); 
            for val in np.unique(np.round(w[w > .002], 2)): g.add(np.where(np.round(w, 2) == val)[0].tolist(), float(val), 'REPLACE')
        md = o.modifiers.new('Rig', 'ARMATURE'); md.object = rig; md.use_deform_preserve_volume = True
    return rig, M


def me_up(m):
    n = np.zeros_like(m.v)
    for q in m.f: c = np.cross(m.v[q[1]] - m.v[q[0]], m.v[q[2]] - m.v[q[0]]); n[list(q)] += c
    return n[:, 2] > 0


class Shark:
    def __init__(s, gape=.46, wet=False):
        import kit
        s.kit, s.objects = kit, kit.model('shark', gape_angle=gape); s.rig = next(o for o in s.objects if o.type == 'ARMATURE'); s.body = [o for o in s.objects if o.type == 'MESH']; s.materials = list({m for o in s.body for m in o.data.materials}); s.hide = next(m for m in s.materials if m.name.startswith('Shark'))
        if wet:
            for k, v in (('Coat Weight', .7), ('Coat Roughness', .20), ('Roughness', .36)): s.hide.node_tree.nodes['Principled BSDF'].inputs[k].default_value = v

    def follow(s, spine, n, first=0, size=1.): s.kit.follow(s.rig, spine, BONES, n, first, size); return s
