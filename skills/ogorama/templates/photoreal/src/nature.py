"""A winter wood from numbers: trodden snow with ruts and footprints, bare trees with snow on their branches, crumbs, leaves."""
import bpy, math, numpy as np
import look as L
from mats import node, principled
rng = np.random.default_rng(7); TAU = 2 * math.pi
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_N = {}
def field(beta):
    if beta not in _N:
        n = 1024; r = np.random.default_rng(int(beta * 100)); k = np.fft.fftfreq(n) * n; K = np.hypot(k[:, None], k[None]); K[0, 0] = 1; f = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * np.where(K < 16, 0, K ** -beta)).real; _N[beta] = (f / f.std()).astype('f4')
    return _N[beta]
def noise(x, y, size, seed=0, beta=1.9):
    """About -2..2; size: metres across the largest lumps. Smooth (bicubic-like), wraps after size * 16."""
    F = field(beta); n = len(F); u = np.asarray(x) / size * n / 16 + seed * 131.7; v = np.asarray(y) / size * n / 16 + seed * 71.3; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i0, i1, j0, j1 = i % n, (i + 1) % n, j % n, (j + 1) % n
    return (F[i0, j0] * (1 - a) + F[i1, j0] * a) * (1 - b) + (F[i0, j1] * (1 - a) + F[i1, j1] * a) * b


def fast_mesh(name, v, quads, mats, attrs={}, smooth=True, col=None, uv=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, 'f4'); q = np.asarray(quads, 'i4'); k = q.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k, dtype='i4')); me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    for n, a in attrs.items():
        a = np.asarray(a, 'f4'); t = me.attributes.new(n, 'FLOAT' if a.ndim == 1 else 'FLOAT_VECTOR', 'POINT'); t.data.foreach_set('value' if a.ndim == 1 else 'vector', a.ravel())
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o


# ---------------------------------------------------------------- materials
def image(m, folder, kind, data=True):
    n = node(m, 'ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{L.ASSETS}/{folder}/{folder}_{kind}_4k.jpg', check_existing=True)
    if data: n.image.colorspace_settings.name = 'Non-Color'
    return n

def attr(m, name, vector=False): n = node(m, 'ShaderNodeAttribute', attribute_name=name); return n.outputs['Vector' if vector else 'Fac']

def snow_bsdf(m, bump=None, scale=.0045, tone=(.80, .82, .85)):
    t = m.node_tree; b = node(m, 'ShaderNodeBsdfPrincipled'); I = b.inputs; I['Base Color'].default_value = (*tone, 1); I['Roughness'].default_value = .55; I['Specular IOR Level'].default_value = .28; I['Subsurface Weight'].default_value = 1.; I['Subsurface Radius'].default_value = (.72, .86, 1.); I['Subsurface Scale'].default_value = scale
    if bump: t.links.new(bump, I['Normal'])
    return b

def snow_material(name='Snow', grain=1.):
    """Loose snow: grains two sizes deep, light that goes in and comes out bluer."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = node(m, 'ShaderNodeOutputMaterial'); g = node(m, 'ShaderNodeNewGeometry')
    n1 = node(m, 'ShaderNodeTexNoise', Scale=170., Detail=3., Roughness=.7); n2 = node(m, 'ShaderNodeTexNoise', Scale=38., Detail=4.)
    for n in (n1, n2): t.links.new(g.outputs['Position'], n.inputs['Vector'])
    b1 = node(m, 'ShaderNodeBump', Strength=.85 * grain, Distance=.005); b2 = node(m, 'ShaderNodeBump', Strength=.55 * grain, Distance=.014); t.links.new(n1.outputs[0], b1.inputs['Height']); t.links.new(n2.outputs[0], b2.inputs['Height']); t.links.new(b2.outputs[0], b1.inputs['Normal']); n3 = node(m, 'ShaderNodeTexNoise', Scale=520., Detail=2., Roughness=.6); t.links.new(g.outputs['Position'], n3.inputs['Vector']); b3 = node(m, 'ShaderNodeBump', Strength=.55 * grain, Distance=.0022); t.links.new(n3.outputs[0], b3.inputs['Height']); t.links.new(b1.outputs[0], b3.inputs['Normal']); b = snow_bsdf(m, b3.outputs[0]); t.links.new(b.outputs[0], o.inputs[0]); m['bsdf'] = b.name; m['normal'] = b1.name; return m

def ground_material():
    m = snow_material('Ground'); t = m.node_tree; b = t.nodes[m['bsdf']]; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); g = node(m, 'ShaderNodeNewGeometry')
    def tile(folder, kind, size, data=True):
        mp = node(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; t.links.new(g.outputs['Position'], mp.inputs[0]); i = image(m, folder, kind, data); t.links.new(mp.outputs[0], i.inputs[0]); return i.outputs[0]
    # photographed snow on top of the grains
    nm = node(m, 'ShaderNodeNormalMap', Strength=.55); nm.inputs['Strength'].default_value = 1.1; nm.space = 'WORLD'; t.links.new(tile('snow_02', 'nor_gl', 1.7), nm.inputs['Color']); first = [n for n in t.nodes if n.type == 'BUMP' and not n.inputs['Normal'].is_linked][0]; t.links.new(nm.outputs[0], first.inputs['Normal'])
    # bare earth and old leaves where the snow has gone
    e = node(m, 'ShaderNodeBsdfPrincipled'); hsv = node(m, 'ShaderNodeHueSaturation'); hsv.inputs['Value'].default_value = .50; hsv.inputs['Saturation'].default_value = .85; t.links.new(tile('brown_mud_leaves_01', 'diff', 1.5, False), hsv.inputs['Color']); t.links.new(hsv.outputs[0], e.inputs['Base Color']); r = L._m(m, 'MULTIPLY', tile('brown_mud_leaves_01', 'rough', 1.5), .82); t.links.new(r, e.inputs['Roughness']); en = node(m, 'ShaderNodeNormalMap'); en.space = 'WORLD'; en.inputs['Strength'].default_value = 1.; t.links.new(tile('brown_mud_leaves_01', 'nor_gl', 1.5), en.inputs['Color']); t.links.new(en.outputs[0], e.inputs['Normal'])
    n = node(m, 'ShaderNodeTexNoise', Scale=55., Detail=6., Roughness=.65); t.links.new(g.outputs['Position'], n.inputs['Vector']); k = L._m(m, 'ADD', attr(m, 'mud'), L._m(m, 'MULTIPLY', L._m(m, 'SUBTRACT', n.outputs[0], .5), 1.5)); k = L._m(m, 'SMOOTHSTEP', k, None) if False else k; mr = node(m, 'ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value, mr.inputs[2].default_value = .42, .60; t.links.new(k, mr.inputs[0]); x = node(m, 'ShaderNodeMixShader'); t.links.new(mr.outputs[0], x.inputs[0]); t.links.new(b.outputs[0], x.inputs[1]); t.links.new(e.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); return m

def bark_material():
    m = snow_material('Bark', .8); t = m.node_tree; b = t.nodes[m['bsdf']]; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); w = node(m, 'ShaderNodeBsdfPrincipled'); uv = attr(m, 'bark', True); tex = {}
    for k in ('diff', 'rough', 'nor_gl'): i = image(m, 'bark_brown_02', k, k != 'diff'); t.links.new(uv, i.inputs[0]); tex[k] = i.outputs[0]
    h = node(m, 'ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .55; h.inputs['Value'].default_value = .62; t.links.new(tex['diff'], h.inputs['Color']); t.links.new(h.outputs[0], w.inputs['Base Color']); t.links.new(tex['rough'], w.inputs['Roughness']); bp = node(m, 'ShaderNodeBump', Strength=.8, Distance=.012); d = image(m, 'bark_brown_02', 'disp'); t.links.new(uv, d.inputs[0]); t.links.new(d.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], w.inputs['Normal'])
    x = node(m, 'ShaderNodeMixShader'); t.links.new(attr(m, 'snow'), x.inputs[0]); t.links.new(w.outputs[0], x.inputs[1]); t.links.new(b.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); return m


# ---------------------------------------------------------------- the ground
def spaced(a, b, c, d, h, grow=1.045):
    mid = np.arange(b, c + h / 2, h); r = [];  s, x = h, c
    while x < d: s = min(s * grow, .45); x += s; r.append(x)
    l = []; s, x = h, b
    while x > a: s = min(s * grow, .45); x -= s; l.append(x)
    return np.concatenate([l[::-1], mid, r])

SOLE = (.30, .108)
def sole(u, v):
    """Signed distance to a boot sole; u along the foot, v across."""
    e = lambda cu, cv, a, b: (np.sqrt(((u - cu) / a) ** 2 + ((v - cv) / b) ** 2) - 1) * min(a, b); f, h = e(.055, .004, .100, .054), e(-.100, 0, .056, .039); m = np.maximum(np.abs(v) - .029, np.abs(u + .03) - .08); k = .022; s = -k * np.log(np.exp(-f / k) + np.exp(-h / k) + np.exp(-m / k)); return s

class Ground:
    """rut(x): sideways drift of the wheel tracks behind the car. walks: paths of people. bare: places without snow (x, y, radius)."""
    def __init__(s, walks, bare, area=(-7.6, 8.6, -3.4, 5.6), h=.010, reach=27., tracks=.83, front=1.36, snow=.072, pile=True):
        s.pile = pile
        s.x, s.y = spaced(-reach, area[0], area[1], reach, h), spaced(-reach, area[2], area[3], reach, h); X, Y = np.meshgrid(s.x.astype('f4'), s.y.astype('f4'), indexing='ij'); s.X, s.Y = X, Y; R = np.hypot(X, Y); N = noise
        near = 1 - sm(3., 8., R); H = snow + (1 - near) * .10 * N(X, Y, 5.5, 1, 2.4) + (.010 + .030 * (1 - near)) * N(X, Y, 1.7, 2, 2.2) + .0065 * N(X, Y, .45, 3) + .0026 * N(X, Y, .13, 4, 2.2) + .0010 * N(X, Y, .05, 5, 2.2)
        H += .55 * sm(11, 25, R) * (1 + .35 * N(X, Y, 7., 6, 2.6))
        rough = sm(-.1, .9, N(X, Y, 1.7, 7) + .7 * sm(3.2, 1.2, np.abs(Y - 2.1)) + .9 * sm(2.7, 3.2, X) * sm(2.4, .8, np.abs(Y + .1))) * (1 - sm(7, 10, R)); rough *= 1 - sm(1.45, 1.2, np.abs(Y)) * sm(2.9, 2.6, X) * sm(-9., -8., X); H += rough * (.010 * N(X, Y, .34, 8, 2.3) + .0045 * N(X, Y, .11, 9, 2.1) - .008)
        s.crumbs = [];  s.rough = rough
        s.under(tracks, front); s.steps = []
        for w in walks: s.walk(**w)
        s.H = H if not hasattr(s, 'H') else s.H
        s.H = H; s._ruts(tracks, front); s._trample(); [s._foot(*f) for f in s.steps]
        G = -.020 + .014 * N(X, Y, .40, 11) + .005 * N(X, Y, .09, 12); d = np.full_like(X, 9.)
        for cx, cy, r in bare: d = np.minimum(d, np.hypot(X - cx, (Y - cy) * 1.25) - r)
        d = d + .13 * N(X, Y, .60, 13, 2.2) + .030 * N(X, Y, .15, 14, 2.1); lift = sm(-.02, .24, d) ** .75; s._settle(3, 2.2); s.H = np.where(d < .24, G + (np.maximum(s.H, G + .012) - G) * lift, s.H); s.mud = sm(.016, .002, s.H - G) * (d < .24); s.d = d

    def under(s, tracks, front): pass
    def walk(s, path, stride=.70, seed=0, depth=.050, end=1.):
        r = np.random.default_rng(seed); p = np.array(path, float); t = np.linspace(0, len(p) - 1, 400); q = np.stack([np.interp(t, np.arange(len(p)), p[:, i]) for i in (0, 1)], 1)
        for _ in range(40): q[1:-1] = (q[:-2] + q[2:]) / 2 * .5 + q[1:-1] * .5
        l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); n = int(l[-1] / (stride / 2))
        for i in range(n):
            a = i * stride / 2 + r.normal(0, .02); x, y = np.interp(a, l, q[:, 0]), np.interp(a, l, q[:, 1]); dx, dy = np.interp(a + .1, l, q[:, 0]) - x, np.interp(a + .1, l, q[:, 1]) - y; an = math.atan2(dy, dx); sd = 1 if i % 2 else -1; s.steps.append((x - math.sin(an) * sd * .095, y + math.cos(an) * sd * .095, an + sd * .13 + r.normal(0, .07), depth * r.uniform(.8, 1.15), sd, int(r.integers(1e6))))

    def _trample(s, n=420, seed=17):
        """Where people stood about: prints over prints, each breaking the edge of the last."""
        r = np.random.default_rng(seed); k = 0
        while k < n:
            x, y = r.uniform(-6, 7.5), r.uniform(-3.2, 5.2); i, j = min(np.searchsorted(s.x, x), len(s.x) - 1), min(np.searchsorted(s.y, y), len(s.y) - 1); k += .1
            if s.rough[i, j] < r.uniform(.25, 1.1): continue
            k += .9; s._foot(x, y, r.uniform(0, TAU), r.uniform(.018, .052), 1 if r.random() < .5 else -1, int(r.integers(1e6)), .45)
        s._settle(8)

    def _settle(s, times, most=1.1):
        """Loose snow does not stand in needles: whatever is steeper than it can hold slides down."""
        H, X, Y = s.H, s.x, s.y
        for _ in range(times):
            g = np.maximum(np.abs(np.gradient(H, X, axis=0)), np.abs(np.gradient(H, Y, axis=1))); w = sm(most * .7, most * 1.5, g); B = H.copy(); B[1:-1] = (H[:-2] + 2 * H[1:-1] + H[2:]) / 4; B[:, 1:-1] = (B[:, :-2] + 2 * B[:, 1:-1] + B[:, 2:]) / 4; H += (B - H) * w

    def _foot(s, x, y, a, depth, side, seed, edge=1.):
        i0, i1 = np.searchsorted(s.x, [x - .32, x + .32]); j0, j1 = np.searchsorted(s.y, [y - .32, y + .32]); W = (slice(i0, i1), slice(j0, j1)); X, Y = s.X[W] - x, s.Y[W] - y
        if not X.size: return
        u = X * math.cos(a) + Y * math.sin(a); v = (-X * math.sin(a) + Y * math.cos(a)) * side; d = sole(u, v) + .006 * noise(s.X[W], s.Y[W], .10, seed % 97); floor = np.median(s.H[W]) - depth; lug = .0075 * sm(-.25, .25, np.sin(u * TAU / .024 + 2.6 * np.abs(v) / .05)) * (np.abs(u + .045) > .022) * sm(-.004, -.012, d); inside = floor + lug + .012 * sm(-.05, .17, u)
        w = sm(.010, -.010, d); rim = edge * .017 * np.exp(-(np.clip(d, 0, 1) / .030) ** 2) * np.clip(1 + .5 * noise(s.X[W], s.Y[W], .16, seed % 89, 2.2), 0, None) * (1 + .9 * sm(0, .15, u)); s.H[W] = (s.H[W] + rim * (d > 0)) * (1 - w) + inside * w; s.crumbs.append((x, y, .17, 26))

    def _ruts(s, tracks, front):
        X, Y, H = s.X, s.Y, s.H; c = .020 * np.clip(-1.2 - X, 0, None) ** 2; on = 1 - sm(front + .10, front + .22, X); base = None
        flat = sm(1.02, .90, np.abs(Y - c)) * (1 - sm(front + .94, front + 1.06, X)) * sm(-11, -7, X); H[:] = H * (1 - flat) + np.minimum(.055 + .30 * (H - .072), .068) * flat          # brushed flat by the floor of the car
        for k in (1, -1):
            v = Y - c - k * tracks; d = np.abs(v) - .158; w = sm(.014, -.010, d + .008 * noise(X, Y, .12, 20 + k)) * on
            tread = .011 * sm(-.35, .35, np.sin(TAU * (X / .078 + np.abs(v) * 7.5))) + .008 * sm(.010, .004, np.abs(np.abs(v) - .045)) * 1.; floor = .001 + tread + .0025 * noise(X, Y, .06, 23) + .006 * noise(X, Y, .5, 24)
            berm = (.026 + .011 * noise(X, Y, .45, 25 + k, 2.4) + .0045 * noise(X, Y, .11, 26, 2.3)) * np.exp(-((d - .055) / .085) ** 2) * (1 - sm(front + .30, front + .52, X)) * (d > -.01); H += np.clip(berm, 0, None) * (1 - w); H[:] = H * (1 - w) + floor * w
            p = np.hypot((X - front - .36) / .15, v / .20); H += s.pile * np.clip(.042 * np.exp(-p ** 2) * (1 + .30 * noise(X, Y, .16, 28 + k, 2.3)), 0, None)                    # what the front wheel pushed ahead of itself
            for q in np.arange(-6.5, 1.5, .16): s.crumbs.append((q, k * tracks + .20 * k + .020 * max(0, -1.2 - q) ** 2, .15, 34))
        nose = np.hypot(np.clip(np.abs(Y) - .55, 0, None) / .35, (X - front - 1.11) / .10); H += s.pile * np.clip(.018 * np.exp(-nose ** 2) * (1 + .35 * noise(X, Y, .30, 30, 2.4)), 0, None)

    def at(s, x, y): i = np.clip(np.searchsorted(s.x, x), 1, len(s.x) - 1); j = np.clip(np.searchsorted(s.y, y), 1, len(s.y) - 1); return s.H[i, j]

    def track(s, other, x=(1.2, 12.6), y=1.5):
        """Cuts the strip the car will drive over out of this ground; other is the same ground already driven over. strip(front) then gives its heights for any position of the front wheels."""
        i0, i1 = np.searchsorted(s.x, x); j0, j1 = np.searchsorted(s.y, [-y, y]); s.hole = (i0, i1, j0, j1); W = (slice(i0, i1 + 1), slice(j0, j1 + 1)); s.sx, s.sy, s.s0, s.s1 = s.X[W], s.Y[W], s.H[W].copy(), other.H[W].copy(); s.sm = s.mud[W]
    def build(s):
        n, m = s.X.shape; v = np.stack([s.X, s.Y, s.H], -1).reshape(-1, 3); i = np.arange(n * m, dtype='i4').reshape(n, m); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)
        if hasattr(s, 'hole'): i0, i1, j0, j1 = s.hole; keep = np.ones(q.shape[:2], bool); keep[i0:i1, j0:j1] = False; q = q[keep]
        q = q.reshape(-1, 4); return fast_mesh('Snowfield', v, q, [ground_material()], dict(mud=s.mud.ravel()))


# ---------------------------------------------------------------- crumbs, leaves, twigs: points with an instance on each
def lumps(col, m, n=6, seed=3, detail=2):
    import bmesh; out = []
    for i in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=.5); r = np.random.default_rng(seed + i); a = r.normal(size=(7, 3)) * 3.2; p = r.uniform(0, TAU, 7); s = r.uniform(.65, 1., 3)
        for v in bm.verts: c = np.array(v.co[:]); v.co = c * s * (1 + .16 * np.sin(a @ c * 1.6 + p).sum() / 2.2)
        me = bpy.data.meshes.new('Crumb'); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new('Crumb', me); col.objects.link(o); out.append(o)
    return out

def scatter(name, points, sizes, protos, rot=None, seed=0, where=None):
    """One object of protos on every point. rot: (n, 3) euler angles, random when left out."""
    pts = np.asarray(points, 'f4'); r = np.random.default_rng(seed); me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', pts.ravel()); rot = r.uniform(0, TAU, pts.shape) if rot is None else rot
    a = me.attributes.new('size', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(sizes, 'f4')); a = me.attributes.new('turn', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(rot, 'f4').ravel()); a = me.attributes.new('kind', 'INT', 'POINT'); a.data.foreach_set('value', r.integers(0, len(protos), len(pts)).astype('i4'))
    col = bpy.data.collections.new(name + ' kinds')
    for p in protos:
        for c in p.users_collection: c.objects.unlink(p)
        col.objects.link(p)
    o = bpy.data.objects.new(name, me); (where or bpy.context.scene.collection).objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; k = g.links.new
    i, e, mp, ci, iop = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeMeshToPoints'), N('GeometryNodeCollectionInfo'), N('GeometryNodeInstanceOnPoints'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; iop.inputs['Pick Instance'].default_value = True
    def at(n, t): q = N('GeometryNodeInputNamedAttribute'); q.data_type = t; q.inputs['Name'].default_value = n; return next(x for x in q.outputs if x.enabled and x.name == 'Attribute')
    er = N('FunctionNodeEulerToRotation'); k(at('turn', 'FLOAT_VECTOR'), er.inputs[0]); k(i.outputs[0], mp.inputs['Mesh']); k(mp.outputs[0], iop.inputs['Points']); k(ci.outputs[0], iop.inputs['Instance']); k(at('kind', 'INT'), iop.inputs['Instance Index']); k(er.outputs[0], iop.inputs['Rotation']); k(at('size', 'FLOAT'), iop.inputs['Scale']); k(iop.outputs[0], e.inputs[0]); md = o.modifiers.new('scatter', 'NODES'); md.node_group = g; return o

def leaves(col, n=5):
    out = []
    for i in range(n):
        r = np.random.default_rng(40 + i); a, b = np.meshgrid(np.linspace(0, 1, 14), np.linspace(-1, 1, 9), indexing='ij'); w = .30 * np.sin(np.pi * a ** .8) ** .8 * (1 + .12 * np.sin(a * 24 + r.uniform(0, 6))); curl = r.uniform(.15, .5); x = a - .5; y = b * w; z = curl * (np.abs(b) * w) ** 1.2 * 1.6 + .25 * r.uniform(-1, 1) * (a - .5) ** 2 + .02 * np.sin(a * 20) * b + .03 * r.normal(); k = np.arange(14 * 9).reshape(14, 9)
        m = principled('Leaf', [(.055, .028, .014), (.080, .040, .018), (.040, .022, .013), (.10, .055, .025), (.035, .020, .014)][i % 5], .6); o = fast_mesh('Leaf', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4), [m], col=col); out.append(o)
    return out


# ---------------------------------------------------------------- trees
def tree(seed, m, snow, height=15., girth=.22, col=None, wind=(.75, .66)):
    """Trunk and four generations of branches as tubes; snow lies along whatever is not upright, and on the trunk's windward side."""
    r = np.random.default_rng(seed); V, Q, A, U, SV, SQ = [], [], [], [], [], []; cnt = [0, 0]
    def tube(p, rad, sides, trunk=False, buried=0.):
        n = len(p); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); ref = np.array([1., 0, 0]) if abs(t[0][2]) > .7 else np.array([0, 0, 1.]); u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; w = np.cross(t, u); a = np.linspace(0, TAU, sides, endpoint=False); ca, sa = np.cos(a), np.sin(a); d = ca[None, :, None] * u[:, None] + sa[None, :, None] * w[:, None]; R = np.repeat(rad[:, None], sides, 1); sn = np.zeros((n, sides)); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        if trunk:
            th = np.arctan2(d[..., 1], d[..., 0]); face = np.cos(th - math.atan2(wind[1], wind[0])); z = np.repeat(l[:, None], sides, 1); q = th * .30; k = noise(q, z, .9, seed % 50, 1.8) * .30 + noise(q, z, .22, seed % 40, 1.6) * .16; mask = face - .52 + 1.5 * k; sn = sm(.0, .10, mask); R = R * (1 + .45 * np.exp(-z / .28) * (1 + .35 * np.sin(5 * th + seed))) + .012 * noise(q, z, .16, 3 + seed % 9, 1.5) * (1 - sn) + sn * (.012 + .012 * np.clip(mask, 0, 1) + .003 * noise(q, z, .08, 5))
        v = p[:, None] + d * R[..., None]; i = np.arange(n * sides).reshape(n, sides) + cnt[0]; j = np.roll(i, -1, 1); V.append(v.reshape(-1, 3)); Q.append(np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)); A.append(sn.ravel()); per = max(1, round(TAU * rad[0] / .45)); U.append(np.stack([np.repeat((a / TAU * per)[None], n, 0) , np.repeat((l / .45)[:, None], sides, 1), 0 * R], -1).reshape(-1, 3)); cnt[0] += n * sides
        if not trunk:
            lie = 1 - np.abs(t[:, 2]); g = noise(l * 1. + seed, np.full(n, r.uniform(0, 50)), .5, 3, 1.4); th = np.where((lie > .22) & (g > -1.1), np.clip(lie * 1.4, 0, 1), 0) * (rad * .85 + .0065) * np.clip(1 + .25 * g, .5, 1.5)
            if th.max() > 0:
                th[0] *= .3; th[-1] *= .4; sd = max(5, sides - 1); a2 = np.linspace(0, TAU, sd, endpoint=False); up = np.array([0, 0, 1.]); w2 = np.cross(t, up); w2 /= np.linalg.norm(w2, axis=1, keepdims=True) + 1e-9; v = p[:, None] + up * (rad * .55 + th * .55)[:, None, None] + w2[:, None] * (np.cos(a2)[None, :] * np.maximum(th, 1e-4)[:, None])[..., None] + up * (np.sin(a2)[None, :] * np.maximum(th, 1e-4)[:, None] * .85)[..., None]; i = np.arange(n * sd).reshape(n, sd) + cnt[1]; j = np.roll(i, -1, 1); SV.append(v.reshape(-1, 3)); SQ.append(np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)); cnt[1] += n * sd
    def grow(p0, d, rad, length, level):
        n = [0, 11, 8, 6, 4][level]; p = [p0]; d = d / np.linalg.norm(d); bend = r.normal(size=3) * .10
        for i in range(n): d = d + bend + r.normal(size=3) * [0, .10, .15, .18, .2][level] + np.array([0, 0, [0, .055, .035, .01, 0][level]]); d /= np.linalg.norm(d); p.append(p[-1] + d * length / n)
        p = np.array(p); R = rad * np.linspace(1, .32, n + 1); tube(p, R, [0, 9, 6, 5, 4][level])
        if level == 4: return
        for q in np.sort(r.uniform(.22, .98, [0, 8, 6, 4][level])):
            i = min(int(q * n), n - 1); c = p[i] + (p[i + 1] - p[i]) * (q * n - i); t = p[i + 1] - p[i]; t /= np.linalg.norm(t); o = np.cross(t, r.normal(size=3)); o /= np.linalg.norm(o) + 1e-9; o[2] = o[2] * .6 + .15; grow(c, t * .75 + o * r.uniform(.6, 1.), R[i] * r.uniform(.45, .65), length * r.uniform(.35, .55) * (1.1 - .5 * q), level + 1)
    n = int(height / .035); z = np.linspace(-.3, height, n); lean = r.normal(size=2) * .018; wob = np.stack([noise(z, 0 * z + seed, 6., 1, 2.6) * .09, noise(z, 0 * z + seed + 9, 6., 2, 2.6) * .09], 1); wob -= wob[9]; p = np.stack([wob[:, 0] + lean[0] * z, wob[:, 1] + lean[1] * z, z], 1); R = girth * (1 - .72 * (np.clip(z, 0, None) / height) ** 1.1); tube(p, R, 72, True)
    for q in np.sort(r.uniform(.24, .99, 17)):
        i = int(q * (n - 1)); a = r.uniform(0, TAU); up = r.uniform(.15, .8) + .5 * q; grow(p[i], np.array([math.cos(a), math.sin(a), up]), R[i] * r.uniform(.32, .55), height * r.uniform(.16, .30) * (1.25 - .75 * q), 1)
    c = col or bpy.context.scene.collection; w = fast_mesh('Tree', np.concatenate(V), np.concatenate(Q), [m], dict(snow=np.concatenate(A), bark=np.concatenate(U)), col=c); s = fast_mesh('Tree snow', np.concatenate(SV), np.concatenate(SQ), [snow], col=c); return w, s
