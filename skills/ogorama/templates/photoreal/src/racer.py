"""An original GT racer built from numbers: 4.6 m long, nose along +x, standing on z = 0. No real make or model."""
import os, math, numpy as np, bpy
from surf import *
import look as L

FX, RX, FR, RR = 1.36, -1.20, .345, .360
K = dict(
 zc=[(2.32,.40),(2.2,.485),(2.0,.565),(1.7,.635),(1.4,.690),(1.15,.745),(.98,.800),(.80,.905),(.52,1.060),(.25,1.165),(0,1.215),(-.25,1.225),(-.6,1.190),(-1.0,1.095),(-1.4,.975),(-1.8,.880),(-2.05,.862),(-2.30,.888)],
 zf=[(2.32,.41),(2.2,.525),(2.0,.665),(1.8,.755),(1.55,.812),(1.36,.822),(1.1,.808),(.8,.800),(.3,.805),(-.3,.835),(-.75,.890),(-1.2,.925),(-1.5,.918),(-1.9,.885),(-2.30,.868)],
 wf=[(2.32,.60),(2.1,.70),(1.8,.765),(1.36,.790),(1.0,.770),(.6,.752),(0,.745),(-.5,.765),(-.9,.815),(-1.2,.835),(-1.7,.815),(-2.30,.755)],
 ws=[(2.32,.80),(2.15,.885),(1.9,.945),(1.36,.985),(1.0,.950),(.6,.905),(.1,.890),(-.4,.915),(-.85,.985),(-1.2,1.010),(-1.7,.995),(-2.30,.905)],
 zs=[(2.32,.40),(2.1,.50),(1.8,.580),(1.36,.640),(.9,.640),(.2,.645),(-.5,.690),(-1.2,.750),(-2.30,.760)],
 wm=[(2.32,.835),(2.1,.925),(1.8,.955),(1.36,.965),(1.0,.905),(.6,.855),(.1,.840),(-.4,.860),(-.85,.950),(-1.2,.990),(-1.7,.975),(-2.30,.890)],
 zm=[(2.32,.31),(1.8,.400),(1.36,.440),(0,.440),(-1.2,.490),(-2.30,.560)],
 wl=[(2.32,.845),(1.8,.955),(1.36,.970),(1.0,.940),(.5,.915),(0,.905),(-.5,.920),(-1.0,.965),(-1.2,.980),(-2.30,.880)],
 zl=[(2.32,.205),(1.36,.230),(0,.230),(-1.2,.250),(-1.8,.300),(-2.30,.380)],
 zu=[(2.32,.130),(1.8,.110),(0,.105),(-1.3,.110),(-1.8,.170),(-2.30,.260)],
 wr=[(1.05,.640),(.8,.615),(.5,.570),(.15,.540),(-.2,.530),(-.6,.520),(-1.0,.510),(-1.5,.500),(-2.30,.500)],
)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, w: a * (1 - w) + b * w


def soft(keys, x, s=.055):
    """A key curve with its corners rounded off: highlights show every kink in the second derivative."""
    g = np.linspace(-3, 3, 13); w = np.exp(-g * g / 2); w /= w.sum(); lo, hi = min(k[0] for k in keys), max(k[0] for k in keys); r = np.minimum(1, np.minimum(np.asarray(x) - lo, hi - np.asarray(x)) / (3 * s) + 1e-6)
    return sum(a * pchip(keys, np.asarray(x) + q * s * r) for a, q in zip(w, g))


def surface(nu, nv):
    X = np.array([2.32,2.29,2.22,2.10,1.95,1.78,1.60,1.42,1.24,1.10,.98,.86,.72,.54,.34,.10,-.15,-.42,-.70,-.96,-1.20,-1.45,-1.70,-1.92,-2.10,-2.22,-2.28,-2.30]); k = {a: soft(b, X) for a, b in K.items()}; n = len(X)
    cab = (1 - smooth(.80, 1.10, X)) * (1 - smooth(1.45, 2.15, -X)); O = 0 * X; C = np.zeros((n, 15, 3))
    zr = k['zc'] - .040 * cab; hood = 1 - cab
    ring = [(O, k['zu']), (k['wl'] * .55, k['zu']), (k['wl'] - .11, k['zu'] + .002), (k['wl'] - .010, k['zu'] + .014), (k['wl'], k['zl']), (k['wm'], k['zm']), (k['ws'], k['zs']), (k['ws'] - .010, mix(k['zs'], k['zf'], .52)),
        (k['wf'] + .080, k['zf'] - .012), (k['wf'] - .030, k['zf'] + .012),
        (mix(k['wf'] - .150, k['wf'] - .100, cab), mix(mix(k['zf'], k['zc'], .52), k['zf'] + .020, cab)),
        (mix(k['wf'] * .60, mix(k['wf'], k['wr'], .55), cab), mix(mix(k['zf'], k['zc'], .96), mix(k['zf'], zr, .52), cab)),
        (mix(k['wf'] * .44, k['wr'] + .012, cab), mix(k['zc'] + .006, zr - .012, cab)), (mix(k['wf'] * .24, k['wr'] * .70, cab), mix(k['zc'] + .002, zr + .030, cab)), (O, k['zc'])]
    for j, (y, z) in enumerate(ring): C[:, j, 1], C[:, j, 2] = y, z
    sweep = np.interp(X, [-2.30, -1.7, 0, 1.0, 1.8, 2.32], [-.20, -.06, 0, .02, .17, .36]); C[:, :, 0] = X[:, None] - sweep[:, None] * (np.abs(C[:, :, 1]) / .95) ** 2.3
    for i, s, zm in ((0, .10, .28), (1, .70, .29), (n - 1, .10, .62), (n - 2, .78, .62)): C[i, :, 2] = zm + (C[i, :, 2] - zm) * s
    P = loft(C, nu, nv); return P, normals(P, np.array([0, 0, .55]))


def sculpt(P, N):
    """What a spline is too soft for: arches that stand proud, a crease along the door, a power bulge."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; side = smooth(.52, .72, y)
    for x0, z0, r, h in ((FX, FR, .388, .030), (RX, RR, .404, .036)):
        d = np.hypot(x - x0, z - z0); w = np.where(d > r, np.exp(-((d - r) / .085) ** 2), 1) * side * smooth(.12, .20, z); P = P + np.array([0, 1, .16]) * (h * w)[..., None]
    crease = np.interp(x, [-1., -.5, .6, 1.0], [.60, .555, .505, .49]); c = np.exp(-((z - crease) / .030) ** 2) * smooth(.55, .8, y) * smooth(-.85, -.55, x) * (1 - smooth(.72, .95, x)); P = P + np.array([0, 1, 0]) * (.007 * c)[..., None]
    scallop = np.exp(-((z - crease + .095) / .075) ** 2) * smooth(.55, .8, y) * smooth(-.80, -.35, x) * (1 - smooth(.62, .98, x)); P = P - np.array([0, 1, 0]) * (.020 * scallop)[..., None]
    b = np.exp(-((y - .235) / .085) ** 2) * smooth(1.02, 1.25, x) * (1 - smooth(1.7, 2.05, x)) * (N[..., 2] > .3); P = P + np.array([0, 0, 1]) * (.004 * b)[..., None]
    return P, normals(P, np.array([0, 0, .55]))


def cornered(pts, q, r=.018): return sd(poly(pts, sharp=True), q) - r
def band(v, lo, hi): return np.maximum(lo - v, v - hi)


def fields(P, N):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; S, T, F = P[..., [0, 2]], P[..., [0, 1]], P[..., [1, 2]]; up = .02 - N[..., 2]; f = {}
    f['arch'] = np.minimum(np.maximum(np.hypot(x - FX, z - FR) - .388, .68 - y), np.maximum(np.hypot(x - RX, z - RR) - .404, .68 - y))
    wsy = np.interp(x, [.10, .45, .75, 1.02], [.468, .520, .575, .625])
    f['screen'] = np.maximum.reduce([x - (1.015 - .26 * (y / .66) ** 2), (.235 - .10 * (y / .5) ** 2) - x, y - wsy, .74 - z])
    f['dlo'] = np.maximum(sd(poly([(.735,.852),(.56,.958),(.30,1.050),(0,1.100),(-.34,1.098),(-.62,1.040),(-.74,.985),(-.62,.915),(-.30,.878),(.30,.850)]), S), .40 - y)
    f['quarter'] = np.maximum(sd(poly([(-.80,.980),(-.70,1.030),(-.95,.985),(-1.16,.935),(-1.02,.925)]), S), .38 - y)
    f['back'] = np.maximum.reduce([x - (-.60 + .05 * (y / .4) ** 2), -1.30 - x, y - (.42 - .06 * np.clip((-.6 - x) / .7, 0, 1)), .7 - z])
    f['door'] = np.maximum(sd(poly([(.83,.95),(.835,.77),(.80,.48),(.755,.215),(.52,.200),(-.36,.200),(-.47,.235),(-.545,.44),(-.585,.70),(-.63,.96)], n=6), S), .45 - y); f['door'] = np.maximum(f['door'], z - np.interp(x, [-.74, -.62, -.30, .30, .735, .83], [.985, .905, .868, .840, .842, .82]))
    # nose
    f['mouth'] = np.maximum(sd(poly([(-.60,.175),(-.565,.300),(-.50,.345),(0,.352),(.50,.345),(.565,.300),(.60,.175),(.30,.160),(-.30,.160)], n=8), F), 1.7 - x)
    f['duct'] = np.maximum(sd(poly([(.655,.180),(.645,.290),(.680,.355),(.770,.380),(.840,.360),(.862,.285),(.850,.190),(.76,.170)]), F), 1.55 - x)
    a = math.radians(24); u = (x - 1.865) * math.cos(a) + (y - .742) * math.sin(a); v = -(x - 1.865) * math.sin(a) + (y - .742) * math.cos(a)
    f['lamp'] = np.maximum((np.sqrt((u / np.where(u > 0, .140, .200)) ** 2 + (v / .092) ** 2) - 1) * .09, up - .1); f['lu'], f['lv'] = u, v
    f['hood'] = np.maximum.reduce([x - (2.045 - .20 * (y / .6) ** 2), (1.085 - .26 * (y / .66) ** 2) - x, y - np.interp(x, [.9, 1.4, 1.75, 2.05], [.60, .575, .535, .46]), up])
    f['vent'] = np.maximum(cornered([(1.600,.075),(1.625,.375),(1.500,.425),(1.395,.395),(1.375,.075)], T, .020), up)
    f['slots'] = np.maximum(np.minimum.reduce([np.maximum(np.abs(x - (1.555 - i * .058) + .10 * (y - .80)) - .0125, band(y, .690 + .004 * i, .868)) for i in range(7)]), up - .1)
    f['gill'] = np.maximum(sd(poly([(.985,.165),(.930,.165),(.880,.300),(.868,.480),(.905,.640),(.965,.655),(1.005,.560)], n=8), S), .5 - y)
    # flank and tail
    f['scoop'] = np.maximum(sd(poly([(-.640,.640),(-.655,.790),(-.720,.845),(-.835,.820),(-.850,.760),(-.770,.690),(-.715,.625)]), S), .5 - y)
    f['cutout'] = np.maximum(sd(poly([(-1.58,.10),(-1.625,.40),(-1.74,.560),(-1.95,.585),(-2.12,.52),(-2.10,.30),(-1.9,.10)], n=8), S), .72 - y)
    f['tail'] = np.maximum.reduce([np.abs(z - (.800 - .014 * (y / .9) ** 2)) - .0125, x + 1.86]); f['tray'] = np.maximum(np.abs(z - (.782 - .014 * (y / .9) ** 2)) - .052, x + 1.80)
    f['grid'] = np.maximum(sd(poly([(-.66,.535),(-.69,.670),(-.60,.700),(0,.704),(.60,.700),(.69,.670),(.66,.535),(.5,.500),(-.5,.500)], n=8), F), x + 1.85)
    f['valance'] = np.maximum(z - (.455 + .03 * (y / .8) ** 2), x + 1.70)
    f['deck'] = np.maximum.reduce([x + 1.34, -2.10 - x, y - .56, .7 - z]); f['louvre'] = np.maximum(np.minimum.reduce([np.maximum(np.abs(x + 1.42 + i * .070) - .020, y - (.40 - .012 * i)) for i in range(6)]), up)
    f['sill'] = np.where((x < 1.72) & (x > -1.72), z - .205, np.where(x >= 1.72, z - .168, z - .28)); return f


FONTS, LETTERS = 'C:/Windows/Fonts/', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'letters.npz')
def face(file='ariblk.ttf'): return bpy.data.fonts.load(FONTS + file if os.path.exists(FONTS + file) else '<builtin>', check_existing=True)
def glyphs(bm, o, k):
    """The outlines of a word. Where the font is installed they are kept in letters.npz, so a machine without it draws the same word."""
    st = dict(np.load(LETTERS)) if os.path.exists(LETTERS) else {}
    if not os.path.exists(FONTS + 'ariblk.ttf') and k + '|v' in st:
        me = bpy.data.meshes.new('letters'); me.from_pydata(st[k + '|v'].tolist(), [], st[k + '|t'].tolist()); bm.from_mesh(me); return
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); st[k + '|v'] = np.array([v.co for v in me.vertices], 'f4'); st[k + '|t'] = np.array([t.vertices for t in me.loop_triangles], 'i4'); np.savez_compressed(LETTERS, **st); bm.from_mesh(me)


def conform(P, N, text, where, size, axis='side', slant=0., width=None, lift=.0014, font=None):
    """Lettering laid on the body: axis side (x along, z up), top (y along, x up) or rear (y along, z up)."""
    import bmesh
    c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.shear = slant; c.fill_mode = 'FRONT'; c.resolution_u = 5; c.font = font or face('ariblk.ttf'); c.space_character = 1.06
    t = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
    if width: c.size *= width / max(t.dimensions.x, .001); bpy.context.view_layer.update()
    bm = bmesh.new(); glyphs(bm, t, '%s %s %s' % (text, size, width)); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .02], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    v = np.array([q.co[:] for q in bm.verts]); F = [tuple(q.index for q in g.verts) for g in bm.faces]; bm.free(); bpy.data.objects.remove(t); out = []
    for sg in ((1, -1) if axis == 'side' else (1,)):
        if axis == 'side': a = where[0] - sg * v[:, 0]; b = where[1] + v[:, 1]; i, j, k = 0, 2, 1; pick = P[..., 1] > .5
        elif axis == 'top': a = where[0] - v[:, 1]; b = where[1] + v[:, 0]; i, j, k = 0, 1, 2; pick = N[..., 2] > .25
        else: a = where[0] - v[:, 0]; b = where[1] + v[:, 1]; i, j, k = 1, 2, 0; pick = P[..., 0] < -1.8
        q = np.concatenate([P[pick], P[pick] * [1, -1, 1]]); n = np.concatenate([N[pick], N[pick] * [1, -1, 1]]) if axis != 'side' else N[pick]; q = q if axis != 'side' else P[pick]
        near = (q[:, i] > a.min() - .1) & (q[:, i] < a.max() + .1) & (q[:, j] > b.min() - .1) & (q[:, j] < b.max() + .1); q, n = q[near], n[near]
        m = np.array([np.argmin((q[:, i] - s) ** 2 + (q[:, j] - t_) ** 2) for s, t_ in zip(a, b)]); d = np.where(np.abs(n[m][:, k]) < .25, .25 * np.sign(n[m][:, k] + 1e-9), n[m][:, k])
        o = q[m][:, k] + ((q[m][:, i] - a) * n[m][:, i] + (q[m][:, j] - b) * n[m][:, j]) / d; w = np.zeros((len(a), 3)); w[:, i], w[:, j], w[:, k] = a, b, o; w += n[m] * lift
        if axis == 'side': w[:, 1] *= sg
        out.append(Mesh(w, F))
    m = out[0]
    for e in out[1:]: m.add(e)
    return m


def honeycomb(y0, y1, z0, z1, x, r=.0125, wire=.0016):
    """Real wire mesh: hexagon cells as thin strips, bent to x(y, z)."""
    v, f = [], []; h = r * math.sqrt(3); row = 0; zz = z0
    while zz < z1:
        yy = y0 + (r * 1.5 if row % 2 else 0)
        while yy < y1:
            p = [(yy + r * math.cos(q * math.pi / 3), zz + r * math.sin(q * math.pi / 3)) for q in range(6)]; s = 1 - wire / r * 1.2; b = len(v)
            for a, c in p: v.append((x(a, c), a, c))
            for a, c in p: v.append((x(a, c) - .0005, yy + (a - yy) * s, zz + (c - zz) * s))
            for a, c in p: v.append((x(a, c) - .006, yy + (a - yy) * s, zz + (c - zz) * s))
            for q in range(6): f.append((b + q, b + (q + 1) % 6, b + 6 + (q + 1) % 6, b + 6 + q)); f.append((b + 6 + q, b + 6 + (q + 1) % 6, b + 12 + (q + 1) % 6, b + 12 + q))
            yy += r * 3
        zz += h / 2; row += 1
    return Mesh(v, f)


def wheel(add, hub, still, R, w, front, M):
    q = w / 2; rr = R - .098
    add('Tyre', lathe([(rr - .002, -q + .016), (rr + .010, -q + .002), (rr + .030, -q - .008), (R - .046, -q - .012), (R - .020, -q - .004), (R - .006, -q + .014), (R - .001, -q + .040), (R, -q + .08), (R, q - .08), (R - .001, q - .040), (R - .006, q - .014), (R - .020, q + .004), (R - .046, q + .012), (rr + .030, q + .008), (rr + .010, q - .002), (rr - .002, q - .016)], 160), 'rubber', hub)
    for r0 in (rr + .018, R - .030): add('Bead', lathe([(r0, q + (.0050 if r0 < R - .05 else .0090)), (r0 + .0015, q + (.0068 if r0 < R - .05 else .0100)), (r0 + .003, q + (.0062 if r0 < R - .05 else .0085))], 160), 'rubber', hub)
    v, f = [], []                                                                   # wet tyre: slanted sipes across the tread
    for i in range(44):
        for s in (-1, 1):
            a0 = i * 2 * math.pi / 44 + (0 if s > 0 else math.pi / 44); b = len(v)
            for t in np.linspace(0, 1, 7):
                yy = s * (.012 + t * (q - .035)); aa = a0 + .20 * t ** 1.5
                for da in (-.0085, .0085): v.append(((R + .0007) * math.cos(aa + da), yy, (R + .0007) * math.sin(aa + da)))
            f += [(b + 2 * k, b + 2 * k + 1, b + 2 * k + 3, b + 2 * k + 2) for k in range(6)]
    add('Sipes', Mesh(v, f), 'void', hub)
    for g in (-.045, .045): add('Groove', lathe([(R + .0009, g - .005), (R + .0009, g + .005)], 128), 'void', hub)
    add('Rim', lathe([(rr, -q + .014), (rr - .014, -q + .02), (rr - .030, 0), (rr - .024, q - .050), (rr - .008, q - .022), (rr + .002, q - .012), (rr + .006, q - .004), (rr + .002, q + .001), (rr - .006, q + .0005), (rr - .012, q - .006), (rr - .016, q - .020)], 160), 'rim', hub)
    dish = q - .066; Ry = lambda a: np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    for i in range(10):                                                             # ten forged spokes, I-beam: broad face, thin web, forked at the rim
        t = np.linspace(0, 1, 16); rad = .046 + (rr - .060) * t; yy = dish + .046 * t ** 2.4; wd = .0165 - .0070 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) + .006 * t ** 6; v = []
        for k in range(16):
            for a, b in ((-1, 0), (-.72, .006), (.72, .006), (1, 0), (.8, -.010), (.35, -.030), (-.35, -.030), (-.8, -.010)): v.append((rad[k], yy[k] + b, a * wd[k]))
        F = [(k * 8 + j, k * 8 + (j + 1) % 8, (k + 1) * 8 + (j + 1) % 8, (k + 1) * 8 + j) for k in range(15) for j in range(8)]; add('Spoke', Mesh(np.array(v) @ Ry(i * math.pi / 5).T, F), 'rim', hub)
    add('Hub', lathe([(0, dish + .010), (.040, dish + .010), (.052, dish + .006), (.060, dish - .006), (.060, dish - .05)], 64), 'rim', hub)
    add('Centre lock', lathe([(0, dish + .044), (.012, dish + .044), (.014, dish + .040), (.014, dish + .032), (.026, dish + .030), (.030, dish + .026), (.031, dish + .012), (.036, dish + .010)], 48), 'machined', hub); add('Nut', lathe([(0, dish + .034), (.0255, dish + .034), (.0275, dish + .031), (.0275, dish + .010)], 6), 'red' if front else 'red', hub)
    b0 = dish - .082; add('Disc', lathe([(.085, b0), (.192, b0), (.193, b0 - .002), (.193, b0 - .034), (.192, b0 - .036), (.085, b0 - .036)], 128), 'disc', hub); add('Bell', lathe([(.050, b0 + .022), (.078, b0 + .018), (.090, b0 + .002)], 64), 'black', hub)
    v, f = [], []
    for i in range(48):
        a = i * 2 * math.pi / 48
        for k, r0 in enumerate((.108, .138, .168)):
            aa = a + k * .05; b = len(v); c = (r0 * math.cos(aa), r0 * math.sin(aa)); v += [(c[0] + .0032 * math.cos(s * math.pi / 4), b0 + .0004, c[1] + .0032 * math.sin(s * math.pi / 4)) for s in range(8)]; f.append(tuple(range(b, b + 8)))
    add('Drilling', Mesh(v, f), 'void', hub)
    a = np.linspace(.35, 1.55, 18) + (math.pi if front else 0); add('Caliper', tube(np.stack([.160 * np.cos(a), np.full_like(a, b0 - .012), .160 * np.sin(a)], 1), .046, 12, flat=.95), 'caliper', still)
    # lettering raised on the sidewall, and a coloured ring beside it
    for txt, at in (('STORMGRIP', math.pi / 2), ('STORMGRIP', -math.pi / 2)):
        import bmesh
        c = bpy.data.curves.new('s', 'FONT'); c.body = txt; c.size = .034; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.fill_mode = 'FRONT'; c.resolution_u = 3; c.space_character = 1.15; c.font = face('ariblk.ttf'); o = bpy.data.objects.new('s', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); bm = bmesh.new(); glyphs(bm, o, txt + ' small'); bmesh.ops.triangulate(bm, faces=bm.faces)
        v = np.array([k.co[:] for k in bm.verts]); F = [tuple(k.index for k in g.verts) for g in bm.faces]; bm.free(); bpy.data.objects.remove(o); r0 = (rr + R) / 2 - .004 + v[:, 1]; aa = at + v[:, 0] / ((rr + R) / 2); add('Sidewall', Mesh(np.stack([r0 * np.cos(aa), np.full_like(aa, q + .0128), r0 * np.sin(aa)], 1), F), 'yellow', hub)
    for s0, s1 in ((.62, 1.02), (math.pi + .62, math.pi + 1.02), (-.95, -.55), (math.pi - .95, math.pi - .55)):
        a = np.linspace(s0, s1, 20); v = np.concatenate([np.stack([r * np.cos(a), np.full_like(a, q + .0128), r * np.sin(a)], 1) for r in (R - .044, R - .040)]); add('Stripe', Mesh(v, [(i, i + 1, 21 + i, 20 + i) for i in range(19)]), 'yellow', hub)


def build(name='OGORAMA', number='07', res=1., driver=False):
    nu, nv = int(1000 * res), int(400 * res); P, N = surface(nu, nv); P, N = sculpt(P, N); f = fields(P, N); x, y, z = P[..., 0], P[..., 1], P[..., 2]; M = L.car_materials()
    col = bpy.data.collections.new('Racer'); bpy.context.scene.collection.children.link(col); root = bpy.data.objects.new('Racer', None); col.objects.link(root)
    def add(n, m, k, p=root):
        o = to_object(n, m, M[k], p, collection=col); o['mat'] = k; return o
    cut = lambda *n: np.minimum.reduce([f[k] for k in n]); neg = lambda a: -a
    holes = cut('arch', 'screen', 'dlo', 'quarter', 'back', 'mouth', 'duct', 'lamp', 'vent', 'slots', 'gill', 'scoop', 'cutout', 'tray', 'grid', 'louvre'); skin = np.maximum.reduce([-holes, -f['sill'], -f['valance']]); lids = cut('door', 'hood', 'deck')
    on = lambda a: np.maximum(skin, a)
    bump = np.maximum(np.where(x > 1.6, 1.655 + .34 * np.clip(z - .3, 0, 1) - x, 9), z - pchip([(1.6, .70), (1.9, .555), (2.3, .430)], x)); shell = np.maximum(on(-lids), -bump); mid = x - (.835 - .0 * z); rearb = np.maximum(x + 1.72 + .10 * (z - .6), z - .735)
    add('Door', panel(P, N, on(f['door']), gap=.002), 'paint'); add('Bonnet', panel(P, N, on(f['hood']), gap=.002), 'paint'); add('Engine lid', panel(P, N, on(f['deck']), gap=.002), 'paint'); add('Nose', panel(P, N, np.maximum(on(-lids), bump), gap=.002), 'paint')
    add('Front wing', panel(P, N, np.maximum(shell, -mid), gap=.0018), 'paint'); add('Body', panel(P, N, np.maximum.reduce([shell, mid, -rearb]), gap=.0018), 'paint'); add('Rear bumper', panel(P, N, np.maximum.reduce([shell, mid, rearb]), gap=.002), 'paint')
    add('Sill', panel(P, N, np.maximum(f['sill'], -f['arch']), depth=.012), 'carbon'); add('Valance', panel(P, N, np.maximum.reduce([f['valance'], -f['sill'], -f['cutout'], -f['arch']]), depth=.012), 'carbon')
    # glass, with the printed black border every real screen has
    for nm, k, b in (('Windscreen', 'screen', .045), ('Side glass', 'dlo', .030), ('Quarter glass', 'quarter', .018), ('Rear screen', 'back', .040)):
        add(nm, panel(P - N * .003, N, f[k], .003, .005), 'glass'); add(nm + ' border', panel(P - N * .0085, N, np.maximum(f[k], -f[k] - b), .003, 0), 'frit'); add(nm + ' seal', panel(P - N * .001, N, np.maximum(f[k] - .003, -f[k] - .004), 0, .010), 'rubber')
    # lamps: a deep dark bowl, three lit blades with a lens each, a clear cover
    lu, lv = f['lu'], f['lv']; add('Lamp bowl', panel(P - N * .055, N, f['lamp'] - .004, 0, 0), 'bowl')
    for d, g in ((.050, .010), (.034, .004)): add('Lamp step', panel(P - N * d, N, np.maximum(f['lamp'] - .003, -f['lamp'] - g), 0, .02), 'gloss')
    for i, c in enumerate((-.043, 0, .043)):
        bar = np.maximum(np.abs(lv - c) - .0095, band(lu, -.105 + .022 * i, .070 - .022 * i)); add('Lamp shelf', panel(P - N * .024, N, bar - .0035, 0, .022), 'machined'); add('Lamp blade', panel(P - N * .0215, N, bar, 0, .002), 'lamp')
    add('Lamp ring', panel(P - N * .014, N, np.maximum(f['lamp'] + .003, -f['lamp'] - .0065), 0, .012), 'gloss'); add('Lamp cover', panel(P - N * .001, N, f['lamp'], .0025, .004), 'clear')
    # what is behind each opening: dark, with depth
    add('Inside', panel(P - N * .060, N, np.maximum.reduce([-cut('screen', 'dlo', 'quarter', 'back', 'mouth', 'duct', 'grid', 'cutout', 'vent') + .012, -f['arch'] - .02, -(f['lamp'] - .01), np.minimum(-2.06 - x, np.abs(y) - .79)]), 0, 0), 'void')
    for i in range(7): add('Slot fin', panel(P - N * .004 + np.array([-.012, 0, -.004]), N, np.maximum(np.abs(x - (1.555 - i * .058) + .10 * (y - .80) + .010) - .0035, band(y, .690 + .004 * i, .868)), 0, .016), 'paint')
    for i in range(6): add('Lid fin', panel(P - N * .006 + np.array([-.010, 0, -.006]), N, np.maximum.reduce([np.abs(x + 1.42 + i * .070 + .012) - .006, y - (.40 - .012 * i), .7 - z]), 0, .016), 'carbon')
    for k in range(4): add('Vent fin', panel(P - N * .006 + np.array([-.02, 0, -.012]), N, np.maximum.reduce([f['vent'], np.abs(x - 1.578 + k * .052 - .05 * y) - .009, .3 - z]), 0, .034), 'carbon')
    add('Rear shade', panel(P - N * .15, N, f['grid'] - .10, 0, 0), 'void')
    sf = P[(y > .5) & (x > -1.0) & (x < -.5) & (z > .5) & (z < .95)]; sn = N[(y > .5) & (x > -1.0) & (x < -.5) & (z > .5) & (z < .95)]
    # the hot wire inside the tail line, drawn as a wire: the skin's own grid is too coarse for 6 mm
    zc = lambda y_: .800 - .014 * (y_ / .9) ** 2; D = z - zc(y); hot = []
    for j in range(P.shape[0]):
        k = np.nonzero((D[j, :-1] * D[j, 1:] <= 0) & (x[j, :-1] < -1.868) & (y[j, :-1] > -.001))[0]
        for i in k: t = D[j, i] / (D[j, i] - D[j, i + 1] + 1e-12); hot.append(np.concatenate([P[j, i] * (1 - t) + P[j, i + 1] * t, N[j, i] * (1 - t) + N[j, i + 1] * t]))
    hot = np.array(hot); an = np.arctan2(hot[:, 1], -(hot[:, 0] + 1.70)); hot = hot[np.argsort(an)]; an = np.sort(an); g = np.linspace(an[0], an[-1] - .004, 90); hot = np.stack([np.interp(g, an, hot[:, i]) for i in range(6)], 1); hot = np.concatenate([hot[:0:-1] * [1, -1, 1, 1, -1, 1], hot])
    q = hot[:, :3] - hot[:, 3:] * .0075; [q.__setitem__(slice(1, -1), (q[:-2] + 2 * q[1:-1] + q[2:]) / 4) for _ in range(4)]; add('Tail core', tube(q, .0030, 8), 'tailcore')
    # the loft ends in a narrow slit across the tail: close what the grille does not cover
    e = P[-1]; w = int(np.argmax(e[:, 1])); lo, hi = e[:w + 1], e[w:][::-1]; q = np.concatenate([np.linspace(.688, e[w, 1] - .012, 26), e[w, 1] - .012 * (1 - np.linspace(.2, 1, 6)) ]); ev = lambda A: np.stack([np.interp(q, A[:, 1], A[:, 0]), q, np.interp(q, A[:, 1], A[:, 2])], 1); a, b = ev(lo), ev(hi); n = len(q); a[:, 2] -= .003; b[:, 2] += .003; a[:, 0] += .0008; b[:, 0] += .0008
    m = Mesh([tuple(r) for r in np.concatenate([a, b])], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]); add('Tail seam', m.both(), 'paint')
    for k in range(5):
        q = np.stack([np.linspace(-.880, -.605, 14), .655 + k * .042 + np.linspace(-.012, .020, 14)], 1); j = np.argmin(((q[:, None] - sf[None][:, :, [0, 2]]) ** 2).sum(-1), 1)
        for d, w in ((.020, .0050), (.034, .0062)): m = tube(sf[j] - sn[j] * d + np.array([0, 0, -.35 * (d - .02)]), w, 8); add('Scoop slat', m.both(), 'carbon')
    add('Vent floor', panel(P - N * .075, N, f['vent'] - .02, 0, 0), 'void')
    # grilles
    bend = lambda y_, z_: 2.215 - .36 * (abs(y_) / .95) ** 2.3 + .10 * (z_ - .2); m = honeycomb(-.60, .60, .165, .350, bend); add('Front mesh', m, 'wire')
    m = honeycomb(.645, .862, .175, .415, lambda y_, z_: 2.10 - .36 * (abs(y_) / .95) ** 2.3); add('Duct mesh', m.both(), 'wire'); m = honeycomb(-.68, .68, .505, .702, lambda y_, z_: -2.20 + .20 * (abs(y_) / .95) ** 2.3 + .02); add('Rear mesh', m, 'wire')
    for zz in np.arange(.165, .36, .0075): add('Radiator', slab([(1.98, zz), (2.02, zz), (2.02, zz + .0015), (1.98, zz + .0015)], 1.20, .0003), 'machined')
    add('Radiator core', slab([(1.95, .14), (1.985, .14), (1.985, .37), (1.95, .37)], 1.24), 'black'); add('Bulk', slab([(1.80, .13), (1.82, .13), (1.82, .47), (1.80, .47)], 1.30), 'void'); add('Tail bulk', slab([(-1.80, .30), (-1.78, .30), (-1.78, .74), (-1.80, .74)], 1.76), 'void')
    m = slab([(-2.17, .40), (-1.95, .34), (-1.62, .34), (-1.62, .74), (-1.95, .74), (-2.17, .73)], .012); m.v = [(q[0], q[1] + .800 - .30 * max(0, -1.95 - q[0]), q[2]) for q in m.v]; add('Tail cheeks', m.both(), 'void')
    for zz in np.arange(.52, .70, .011): add('Rear cooler', slab([(-2.02, zz), (-1.98, zz), (-1.98, zz + .002), (-2.02, zz + .002)], 1.1, .0003), 'steel')
    # tail: one lit line in a gloss tray, the name glowing under it
    add('Tail tray', panel(P - N * .020, N, f['tray'], .002, .02), 'gloss'); add('Tail line', panel(P - N * .008, N, f['tail'], .001, .010), 'tail'); add('Tail cover', panel(P - N * .003, N, f['tray'], .003, .004), 'smoke')
    if name: add('Tail name', conform(P, N, name, (0, .754), .03, 'rear', width=.46, lift=-.012), 'tailname')
    # wells
    for x0, z0, r in ((FX, FR, .392), (RX, RR, .408)):
        a = np.linspace(-.5, math.pi + .5, 48); w = np.stack([np.stack([x0 + r * np.cos(a), np.full_like(a, q), z0 + r * np.sin(a)], -1) for q in (.955, .665)], 1); add('Well', Mesh(w.reshape(-1, 3), [(i*2, i*2+1, i*2+3, i*2+2) for i in range(47)]).both(), 'void'); add('Well wall', Mesh(np.concatenate([[[x0, .665, z0]], w[:, 1]]), [(0, i+1, i+2) for i in range(47)]).both(), 'void')
    aero(add); cockpit(add)
    # fixings
    for px, py in ((1.985, .30), (1.985, -.30)): i = np.unravel_index(np.argmin((x - px) ** 2 + (y - abs(py)) ** 2 + 9 * (N[..., 2] < .3)), x.shape); q = P[i] * [1, np.sign(py), 1]; add('Pin plate', lathe([(0, .0015), (.017, .0015), (.0185, .0005), (.0185, -.004)], 32, 'z').moved(q), 'machined'); add('Pin', lathe([(0, .012), (.0035, .012), (.0045, .010), (.0045, 0)], 12, 'z').moved(q), 'machined')
    i = np.unravel_index(np.argmin((x - 1.20) ** 2 + (y - 0) ** 2 + 9 * (N[..., 2] < .3)), x.shape); add('Filler', lathe([(0, .004), (.040, .004), (.046, .002), (.050, -.003)], 48, 'z').moved(P[i] + [0, .20, .004]), 'black')
    for xx in np.linspace(-.30, .62, 9): add('Rivet', lathe([(0, .0016), (.0035, .0014), (.0055, 0)], 12).moved((xx, float(P[..., 1][np.unravel_index(np.argmin((x - xx) ** 2 + (z - .225) ** 2 + 9 * (y < .5)), x.shape)]) + .0005, .225)).both(), 'machined')
    # lettering
    if name: add('Banner', conform(P, N, name, (.335, 0), .08, 'top', width=.72, lift=-.0005), 'white')
    if number: add('Number', conform(P, N, number, (.26, .455), .27, 'side', slant=.18), 'white'); add('Bonnet number', conform(P, N, number, (1.80, 0), .10, 'top', slant=.12, lift=.0012), 'white')
    if name: add('Side name', conform(P, N, name, (.20, .290), .05, 'side', slant=.18, width=.62), 'white')
    wheels = []
    for x0, z0, R, w, front in ((FX, FR, FR, .300, True), (RX, RR, RR, .330, False)):
        for s in (1, -1):
            h = bpy.data.objects.new('Wheel', None); hub = bpy.data.objects.new('Spin', None)
            for o in (h, hub): col.objects.link(o)
            h.parent = root; hub.parent = h; h.location = (x0, s * (.992 + (.014 if not front else 0) - w / 2 - .014), z0); h.rotation_euler = (0, 0, 0 if s > 0 else math.pi); wheel(add, hub, h, R, w, front, M); wheels.append((hub, R, h, front))
    return dict(root=root, wheels=wheels, M=M, P=P, N=N, f=f, skin=skin, collection=col)


def aero(add):
    a = np.linspace(-1, 1, 61); a = np.sin(a * math.pi / 2); edge = lambda x0: x0 - .13 * np.abs(a) ** 2.2 - .26 * np.abs(a) ** 14; lip = lambda x0, x1, w, z0, th: Mesh(np.concatenate([np.stack([edge(x0), a * w, np.full_like(a, z0)], 1), np.stack([np.full_like(a, x1), a * w, np.full_like(a, z0 + .004)], 1), np.stack([edge(x0) - .005, a * w, np.full_like(a, z0 + th)], 1), np.stack([np.full_like(a, x1), a * w, np.full_like(a, z0 + th + .004)], 1)]), [(i, i+1, 62+i, 61+i) for i in range(60)] + [(122+i, 183+i, 184+i, 123+i) for i in range(60)] + [(i, 122+i, 123+i, i+1) for i in range(60)])
    add('Splitter', lip(2.425, 1.75, .965, .078, .014), 'carbon'); add('Splitter lip', lip(2.428, 2.00, .967, .0745, .0045), 'black')
    add('Splitter fence', slab(poly([(2.03, .08), (2.01, .19), (1.93, .225), (1.76, .215), (1.76, .08)], n=8),   .006, .002, .958).both(), 'carbon')
    for y0 in (.30, -.30): add('Stay', tube([(2.36, y0, .088), (2.245, y0, .215)], .004, 8), 'machined')
    for z0, l in ((.300, .20), (.405, .17)):                                       # dive planes
        t = np.linspace(0, 1, 18); xx = 2.035 - l * t * 1.7; inner = np.interp(xx, [1.6, 1.9, 2.1], [.952, .925, .880]) - .012; out = inner + .070 * np.sin(np.pi * np.clip(t * .62 + .06, 0, 1)); zz = z0 - .012 + .115 * t ** 1.7
        v = np.concatenate([np.stack([xx, inner, zz], 1), np.stack([xx, out, zz + .010 * t], 1), np.stack([xx, out, zz + .022 + .012 * t], 1)]); add('Dive plane', Mesh(v, [(i, i+1, 19+i, 18+i) for i in range(17)] + [(18+i, 19+i, 37+i, 36+i) for i in range(17)]).both(), 'carbon')
    add('Side blade', slab([(.92, .082), (-.72, .082), (-.76, .125), (-.70, .100), (.88, .100)], .13, .004, .945).both(), 'carbon'); add('Side fence', slab(poly([(-.44, .09), (-.62, .235), (-.755, .245), (-.755, .09)], n=6), .006, .002, 1.004).both(), 'carbon')
    add('Gill blade', slab(poly([(.955, .16), (.915, .30), (.905, .48), (.930, .62), (.945, .62), (.925, .48), (.935, .30), (.975, .16)], n=6), .06, .003, .895).both(), 'carbon')
    for y0 in np.linspace(-.60, .60, 7): add('Diffuser fin', slab([(-1.62, .098), (-2.20, .118), (-2.34, .165), (-2.33, .27), (-1.95, .22), (-1.62, .12)], .008, .002, y0), 'carbon')
    v = [(-1.55, s * .74, .105) for s in (1, -1)] + [(-2.36, s * .74, .285) for s in (1, -1)] + [(-2.36, s * .74, .297) for s in (1, -1)] + [(-1.55, s * .74, .117) for s in (1, -1)]; add('Diffuser', Mesh(v, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)]), 'carbon')
    for y0 in (.075, -.075): add('Exhaust', lathe([(.040, -2.00), (.053, -2.02), (.055, -2.285), (.052, -2.298), (.046, -2.292), (.043, -2.02)], 48, 'x').moved((0, y0, .455)), 'steel'); add('Exhaust hole', lathe([(0, -2.10), (.044, -2.10)], 32, 'x').moved((0, y0, .455)), 'void')
    add('Tow strap', slab(poly([(2.27, .200), (2.335, .196), (2.34, .188), (2.27, .186)], n=4), .035, .001, -.37), 'red'); add('Rear strap', slab(poly([(-2.22, .400), (-2.335, .392), (-2.335, .380), (-2.22, .388)], n=4), .035, .001, -.36), 'red'); add('Rain light', slab([(-2.255, .56), (-2.262, .56), (-2.262, .63), (-2.255, .63)], .10, .002), 'smoke')
    # wing on swan necks
    q = np.linspace(0, 1, 40); up_ = .075 * np.sqrt(q) * (1 - q) + .006; lo_ = -.040 * np.sqrt(q) * (1 - q); bow = .060 * q ** 1.6; sec = np.concatenate([np.stack([-1.930 - .335 * q, 1.180 + bow + up_], 1), np.stack([-1.930 - .335 * q, 1.180 + bow + lo_], 1)[::-1]]); add('Wing', slab(sec, 1.80, .002), 'carbon')
    fl = [(-2.248, 1.246), (-2.300, 1.268), (-2.345, 1.300), (-2.349, 1.296), (-2.305, 1.258), (-2.252, 1.236)]; add('Wing flap', slab(fl, 1.80, .001), 'carbon'); add('Gurney', slab([(-2.342, 1.296), (-2.346, 1.296), (-2.348, 1.314), (-2.344, 1.314)], 1.80, .0005), 'black')
    add('End plate', slab(poly([(-1.885, 1.110), (-1.880, 1.205), (-1.915, 1.250), (-2.12, 1.290), (-2.355, 1.335), (-2.375, 1.320), (-2.370, 1.090), (-2.335, 1.040), (-2.20, 1.035), (-1.97, 1.070)], n=10), .008, .003, .904).both(), 'carbon')
    add('Swan neck', slab(poly([(-1.60, .885), (-1.70, 1.090), (-1.790, 1.235), (-1.890, 1.292), (-2.010, 1.288), (-2.075, 1.262), (-2.070, 1.245), (-1.990, 1.252), (-1.900, 1.232), (-1.835, 1.150), (-1.800, 1.010), (-1.830, .870)], n=10), .014, .003, .340).both(), 'carbon')
    for xx, zz in ((-1.97, 1.268), (-2.04, 1.257)): add('Bolt', lathe([(0, .0105), (.006, .0105), (.007, .008), (.007, 0)], 6).moved((xx, .340, zz)).both(), 'machined')
    # mirrors, wiper, roof scoop, aerials
    add('Mirror', ellipsoid((.640, .880, .945), (.052, .085, .043), 36, 24, .68).both(), 'paint'); add('Mirror glass', ellipsoid((.596, .880, .945), (.014, .074, .034), 32, 16, .68).both(), 'chrome'); add('Mirror arm', tube([(.700, .690, .868), (.680, .750, .892), (.650, .815, .915)], .009, 10, flat=2.4).both(), 'carbon')
    add('Wiper arm', tube([(1.010, .02, .800), (.955, .02, .850), (.760, .03, .958), (.560, .04, 1.062)], [.011, .009, .007, .005], 10), 'black'); add('Wiper blade', tube([(.930, -.012, .866), (.760, .010, .958 + .003), (.560, .040, 1.056), (.385, .070, 1.128)], .0055, 8, flat=1.6), 'rubber'); add('Wiper boss', lathe([(0, .03), (.016, .03), (.020, .024), (.022, 0)], 24, 'z').moved((1.012, .02, .775)), 'black')
    t = np.linspace(0, 1, 14); v, F = [], []
    for k in t:
        xx = -.02 - .56 * k; h = .050 * (1 - k) ** .8 * min(1, 1.4 - .4 * k) + .002; w = .125 + .02 * k; b = 1.2245 - .03 * ((xx + .22) / .4) ** 2 - .004
        for a_ in np.linspace(0, math.pi, 13): v.append((xx, w * np.sign(math.cos(a_)) * abs(math.cos(a_)) ** .45, b + h * abs(math.sin(a_)) ** .45))
    F = [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(13) for j in range(12)]; add('Roof scoop', Mesh(v, F), 'paint'); add('Scoop mouth', Mesh([v[j] if False else (v[j][0] - .012, v[j][1] * .93, 1.219 + (v[j][2] - 1.219) * .88) for j in range(13)], [tuple(range(13))]), 'void')
    for y0, h in ((.22, .055), (-.22, .10)): add('Aerial', tube([(-.66, y0, 1.165), (-.70, y0, 1.165 + h)], [.0045, .0022], 8), 'black')


def cockpit(add):
    """What is seen through the glass: a cage, a shell seat, a wheel, a net. Empty cars look like toys because they are empty."""
    T = lambda pts, r=.021: add('Cage', tube(poly(pts, closed=False, n=8), r, 14), 'cage')
    for s in (1, -1):
        T([(.80, s*.58, .30), (.78, s*.555, .72), (.56, s*.490, .925), (.30, s*.445, 1.040), (-.10, s*.450, 1.105), (-.40, s*.450, 1.090)]); T([(-.42, s*.60, .20), (-.42, s*.575, .80), (-.42, s*.455, 1.060), (-.42, s*.30, 1.110), (-.42, 0, 1.120)]); T([(-.42, s*.44, 1.06), (-.80, s*.41, .92), (-1.15, s*.38, .72)]); T([(.62, s*.64, .30), (.10, s*.67, .50), (-.42, s*.62, .72)], .018); T([(.62, s*.64, .60), (.10, s*.67, .50), (-.42, s*.62, .30)], .018)
    T([(-.42, .56, .85), (-.42, 0, .85), (-.42, -.56, .85)], .018); T([(-.42, .50, 1.05), (-.42, -.05, .70), (-.42, -.56, .40)], .018); T([(.31, .46, 1.062), (.31, 0, 1.092), (.31, -.46, 1.062)], .018); T([(.30, .45, 1.06), (-.40, -.43, 1.09)], .016)
    y0 = -.34; c, s = math.cos(.30), math.sin(.30); R = [[c, 0, -s], [0, 1, 0], [s, 0, c]]
    add('Seat', ellipsoid((-.06, y0, .345), (.27, .235, .095), 32, 20, .55), 'cabin'); add('Seat back', ellipsoid((0, 0, 0), (.065, .235, .37), 32, 24, .55).moved((-.30, y0, .64), R), 'cabin')
    for k in (1, -1): add('Head wing', slab(poly([(-.40, .84), (-.44, 1.045), (-.30, 1.060), (-.17, .985), (-.18, .87)], n=8), .035, .012, y0 + k * .165), 'cabin')
    for k in (1, -1): add('Belt', tube([(-.345, y0 + k * .07, .93), (-.215, y0 + k * .075, .74), (-.120, y0 + k * .05, .50)], .024, 8, flat=.12), 'red')
    add('Dash', slab(poly([(.95, .74), (.74, .815), (.52, .800), (.47, .745), (.55, .66), (.95, .60)], n=10), 1.26, .01), 'suede'); add('Display', slab([(.475, .775), (.470, .775), (.452, .855), (.457, .855)], .17, .002, y0), 'screen'); add('Console', slab(poly([(.55, .30), (.50, .62), (.42, .66), (.10, .42), (.10, .30)], n=6), .22, .01), 'carbon')
    a = np.linspace(0, 2 * math.pi, 48, endpoint=False); r = 1 + .12 * np.cos(2 * a); add('Wheel rim', tube(np.stack([.335 + .045 * np.sin(a), y0 + .140 * np.cos(a) * r, .735 + .105 * np.sin(a)], 1), .0145, 10, closed=True), 'suede'); add('Wheel boss', slab(poly([(.342, .69), (.330, .69), (.322, .78), (.336, .78)], n=4), .20, .004, y0), 'carbon'); add('Column', tube([(.34, y0, .735), (.62, y0, .70)], .022), 'black')
    add('Floor', slab([(1.0, .125), (-1.0, .125), (-1.0, .150), (1.0, .150)], 1.60), 'black'); add('Bulkhead', slab([(-.60, .15), (-.62, .15), (-.62, .84), (-.60, .84)], 1.36), 'cabin'); add('Fire bottle', lathe([(0, -.17), (.05, -.165), (.062, -.14), (.062, .14), (.05, .165), (0, .17)], 32).moved((-.18, .30, .24)), 'red')
    for i in range(6): add('Net', tube([(.10 - .08 * i, -.655 + .02 * abs(i - 2.5) * 0, .86), (.13 - .085 * i, -.560, 1.07)], .008, 6, flat=.25), 'black')
    for j in range(3): add('Net', tube([(.12, -.640 + .038 * j, .90 + .065 * j), (-.33, -.640 + .038 * j, .90 + .065 * j)], .008, 6, flat=.25), 'black')
