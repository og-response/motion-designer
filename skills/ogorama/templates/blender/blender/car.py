"""An original shark-nosed coupe, built entirely from numbers: 4.6 m long, nose along +x, standing on z = 0.

    c = Car(text="OG", paint=(.30, .012, .008))
    c.roll(lambda t: 22 * t, n); move(c.root, lambda t: at(22 * t), n); c.steer(lambda t: .1 * sin(t), n); c.beams()
"""
import math, numpy as np, bpy
from surf import *; import mats

FX, RX, FR, RR = 1.40, -1.34, .345, .362   # axles and wheel radii
K = dict(  # longitudinal character curves: (x, value)
 zc=[(2.36,.44),(2.2,.535),(1.9,.645),(1.5,.735),(1.15,.80),(.98,.845),(.75,.95),(.45,1.075),(.15,1.145),(-.15,1.165),(-.55,1.145),(-1.0,1.075),(-1.5,.975),(-1.95,.895),(-2.2,.875)],
 zb=[(2.36,.45),(2.2,.565),(1.9,.70),(1.6,.775),(1.4,.80),(1.1,.795),(.8,.79),(.3,.80),(-.3,.82),(-.8,.865),(-1.2,.905),(-1.5,.905),(-1.9,.88),(-2.2,.865)],
 wb=[(2.36,.70),(2.1,.76),(1.8,.80),(1.4,.83),(1.0,.80),(.5,.775),(0,.765),(-.5,.775),(-.9,.82),(-1.34,.86),(-1.8,.85),(-2.2,.80)],
 ws=[(2.36,.84),(2.1,.90),(1.8,.955),(1.4,.985),(1.0,.94),(.6,.895),(.1,.885),(-.4,.91),(-.9,.98),(-1.34,1.0),(-1.8,.985),(-2.2,.94)],
 zs=[(2.36,.42),(2.1,.51),(1.8,.60),(1.4,.655),(.9,.655),(.2,.665),(-.5,.70),(-1.34,.755),(-2.2,.765)],
 wm=[(2.36,.86),(2.1,.92),(1.8,.955),(1.4,.965),(1.0,.90),(.6,.845),(.1,.83),(-.4,.855),(-.9,.955),(-1.34,.985),(-1.8,.97),(-2.2,.92)],
 zm=[(2.36,.33),(1.8,.42),(1.4,.45),(0,.46),(-1.34,.50),(-2.2,.56)],
 wl=[(2.36,.87),(1.8,.95),(1.4,.96),(1.0,.93),(.5,.905),(0,.90),(-.5,.915),(-1.0,.955),(-1.34,.97),(-2.2,.89)],
 zl=[(2.36,.22),(1.4,.25),(0,.25),(-1.34,.27),(-1.9,.32),(-2.2,.40)],
 zu=[(2.36,.145),(1.8,.115),(0,.11),(-1.4,.115),(-1.9,.19),(-2.2,.30)],
 wr=[(1.05,.66),(.8,.63),(.5,.585),(.15,.555),(-.2,.545),(-.6,.54),(-1.0,.535),(-1.5,.54),(-2.2,.56)],
)


def surface(nu=940, nv=330):
    X = np.array([2.36,2.33,2.24,2.1,1.92,1.72,1.52,1.32,1.12,.98,.84,.66,.46,.24,0,-.25,-.5,-.75,-1.0,-1.25,-1.5,-1.75,-1.95,-2.1,-2.18,-2.2]); k = {a: pchip(b, X) for a, b in K.items()}; n = len(X); C = np.zeros((n, 12, 3))
    g = 1 - np.clip((X - .80) / .32, 0, 1); g = g * g * (3 - 2 * g)          # 1 where there is a cabin
    dk = np.clip((-X - 1.25) / .8, 0, 1); dk = dk * dk * (3 - 2 * dk); cab = g * (1 - dk)
    m = lambda a, b, w: a * (1 - w) + b * w
    zr = k['zc'] - .045 * cab - .004; top = m(k['zb'], k['zc'], .55)
    ring = [(0*X, k['zu']), (k['wl'] * .55, k['zu']), (k['wl'] - .10, k['zu'] + .004), (k['wl'], k['zl'] - .055), (k['wl'] + .002, k['zl'] + .03), (k['wm'], k['zm']), (k['ws'], k['zs']), (k['wb'] + .012, k['zb'] - .012),
            (m(k['wb'] * .80, k['wb'] - .045, cab), m(m(k['zb'], k['zc'], .28), k['zb'] + .035, cab)), (m(k['wb'] * .52, m(k['wb'], k['wr'], .62), cab), m(top, m(k['zb'], zr, .60), cab)), (m(k['wb'] * .30, k['wr'] * .90, cab), m(m(k['zb'], k['zc'], .88), zr + .014, cab)), (0*X, k['zc'])]
    for j, (y, z) in enumerate(ring): C[:, j, 1], C[:, j, 2] = y, z
    sweep = np.interp(X, [-2.2, -1.6, 0, 1.0, 1.9, 2.36], [-.17, -.05, 0, .02, .20, .40]); C[:, :, 0] = X[:, None] - sweep[:, None] * (np.abs(C[:, :, 1]) / .95) ** 2.4
    for i, s, zm in ((0, .10, .30), (1, .72, .31), (n - 1, .10, .62), (n - 2, .80, .62)): C[i, :, 2] = zm + (C[i, :, 2] - zm) * s
    P = loft(C, nu, nv); return P, normals(P, np.array([0, 0, .55]))


def flares(P, N):
    side = np.clip((P[..., 1] - .55) / .2, 0, 1)
    for x, z, r, h in ((FX, FR, .392, .020), (RX, RR, .410, .024)):
        d = np.hypot(P[..., 0] - x, P[..., 2] - z); b = np.where(d > r, np.exp(-((d - r) / .075) ** 2), 1) * side * (P[..., 2] > .14); P = P + np.array([0, 1, .12]) * (h * b)[..., None]
    return P, normals(P, np.array([0, 0, .55]))


def fields(P, N):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; S = P[..., [0, 2]]; T = P[..., [0, 1]]; F = P[..., [1, 2]]; big = lambda c: np.where(c, 0., 9.)
    o = {}
    o['arch'] = np.minimum(np.maximum(np.hypot(x - FX, z - FR) - .392, .50 - y), np.maximum(np.hypot(x - RX, z - RR) - .410, .50 - y))
    wsy = .70 - .235 * np.clip((.98 - x) / .80, 0, 1)
    o['screen'] = np.maximum.reduce([x - (1.02 - .30 * (y / .66) ** 2), (.20 - .10 * (y / .5) ** 2) - x, y - wsy, .74 - z])
    o['dlo'] = np.maximum(sd(poly([(.70,.845),(.52,.955),(.24,1.045),(-.10,1.080),(-.46,1.060),(-.80,.985),(-.98,.925),(-.80,.895),(-.30,.862),(.30,.838)]), S), .40 - y)
    o['hatch'] = np.maximum.reduce([x - (-.70 + .05 * (y / .4) ** 2), -1.60 - x, y - (.44 - .10 * np.clip((-.7 - x) / .9, 0, 1)), .7 - z])
    o['door'] = np.maximum(sd(poly([(.80,.90),(.80,.77),(.775,.50),(.72,.225),(.50,.205),(-.30,.205),(-.42,.24),(-.50,.45),(-.545,.70),(-.60,.98)], n=6), S), .45 - y); o['door'] = np.maximum(o['door'], z - np.interp(x, [-.98, -.80, -.30, .30, .70, .80], [.925, .895, .862, .838, .845, .82]) + .006)
    o['hood'] = np.maximum.reduce([x - (2.06 - .22 * (y / .6) ** 2), (1.09 - .30 * (y / .66) ** 2) - x, y - np.interp(x, [.9, 1.4, 2.1], [.655, .615, .50]), .5 - z])
    lz = pchip([(2.3,.485),(2.1,.558),(1.9,.622),(1.6,.70)], x); lh = np.interp(x, [1.60, 1.75, 2.05, 2.3], [.002, .014, .021, .017])
    o['lamp'] = np.maximum.reduce([np.abs(z - lz) - lh, 1.62 - x, .50 - y])
    o['led'] = np.maximum.reduce([np.abs(z - lz - lh * .50) - .0042, 1.68 - x, .525 - y]); o['led2'] = np.maximum.reduce([np.abs(z - lz + lh * .55) - .0030, 1.86 - x, .60 - y])
    o['tail'] = np.maximum(np.abs(z - (.775 - .02 * (y / .9) ** 2)) - .017, x + 1.90)
    o['mouth'] = np.maximum(sd(poly([(-.62,.215),(-.56,.315),(-.30,.345),(0,.350),(.30,.345),(.56,.315),(.62,.215),(.3,.190),(-.3,.190)]), F), 1.7 - x)
    o['duct'] = np.maximum(sd(poly([(.665,.225),(.69,.40),(.80,.455),(.875,.40),(.87,.25),(.78,.205)]), F), 1.6 - x)
    g = []
    for i in range(5):
        c = .955 - i * .043; g.append(np.maximum(np.abs(x - c - .085 * (z - .52) / .15 * .5 - .018 * np.sin((z - .4) / .27 * math.pi)) - .0085, np.abs(z - .535 + i * .004) - (.125 - i * .011)))
    o['gills'] = np.maximum(np.minimum.reduce(g), .5 - y)
    o['scoop'] = np.maximum(sd(poly([(-.60,.40),(-.655,.60),(-.70,.775),(-.80,.790),(-.875,.735),(-.855,.60),(-.80,.45),(-.70,.375)]), S), .5 - y)
    o['grid'] = np.maximum(sd(poly([(-.70,.50),(-.72,.68),(-.60,.715),(0,.72),(.60,.715),(.72,.68),(.70,.50),(.5,.455),(-.5,.455)]), F), x + 1.8)
    o['sill'] = np.where((x < 1.75) & (x > -1.85), z - .215, np.where(x >= 1.75, z - .19, z - .30))
    o['deck'] = np.maximum.reduce([x + 1.63, -2.06 - x, y - .60, .7 - z])
    return o


def build(text='OG', paint=(.030, .042, .060), accent=(.55, .035, .012), rim=(.045, .046, .050), letters=(.62, .63, .65), driver=True, wing=True, collection=None):
    P, N = surface(); P, N = flares(P, N); f = fields(P, N); x = P[..., 0]; z = P[..., 2]
    M = dict(paint=mats.paint('Car paint', paint), carbon=mats.principled('Carbon', (.008, .008, .009), .35, 0, .6), black=mats.principled('Black', (.003,)*3, .8), glass=mats.glass('Glass', (.50, .51, .53)), rubber=mats.principled('Rubber', (.010, .010, .011), .62),
        rim=mats.principled('Rim', rim, .24, .9, .5), chrome=mats.principled('Machined', (.55, .56, .58), .18, 1.), disc=mats.principled('Disc', (.30, .30, .31), .35, 1.), caliper=mats.principled('Caliper', accent, .3, 0, 1.),
        lamp=mats.principled('Headlamp', (0, 0, 0), .2, emit=(1., .76, .46), strength=9), tail=mats.principled('Taillamp', (0, 0, 0), .2, emit=(1., .035, .018), strength=4.5), gloss=mats.principled('Gloss black', (.004,) * 3, .12), clear=mats.glass('Lamp cover', (.93, .94, .95)), cabin=mats.principled('Cabin', (.012, .012, .013), .7), suit=mats.principled('Suit', (.02, .02, .025), .8), helmet=mats.principled('Helmet', (.32, .33, .35), .2, 0, 1.), text=mats.principled('Lettering', letters, .45))
    root = bpy.data.objects.new('Car', None); (collection or bpy.context.scene.collection).objects.link(root); add = lambda n, m, k, p=root: to_object(n, m, M[k], p, collection=collection)
    openings = np.minimum.reduce([f[k] for k in ('arch', 'screen', 'dlo', 'lamp', 'tail', 'mouth', 'duct', 'gills', 'scoop', 'grid', 'hatch')]); low = np.maximum(f['sill'], -f['arch']); skin = np.maximum(-openings, -f['sill'])
    lids = np.minimum.reduce([f['door'], f['hood'], f['deck']]); cut = lambda a: np.maximum(skin, a); nose = x - (.80 + 0 * x); nose = np.where(z > .84, x - .92, nose)
    add('Door', panel(P, N, cut(f['door'])), 'paint'); add('Hood', panel(P, N, cut(f['hood'])), 'paint'); add('Deck', panel(P, N, cut(f['deck'])), 'paint')
    bump = np.maximum(np.where(x > 1.7, 1.70 + .30 * np.clip(z - .3, 0, 1) - x, 9), z - pchip([(1.6, .705), (1.9, .60), (2.3, .455)], x)); shell = np.maximum(cut(-lids), -bump)
    add('Front bumper', panel(P, N, np.maximum(cut(-lids), bump)), 'paint'); add('Front fender', panel(P, N, np.maximum(shell, -nose)), 'paint'); add('Body side', panel(P, N, np.maximum(shell, nose)), 'paint')
    add('Skirt', panel(P, N, low, depth=.012), 'carbon'); add('Windscreen', panel(P - N * .004, N, f['screen'], .004, .006), 'glass'); add('Side glass', panel(P - N * .004, N, f['dlo'], .005, .006), 'glass'); add('Hatch glass', panel(P - N * .004, N, f['hatch'], .004, .006), 'glass')
    add('Lamp housing', panel(P - N * .016, N, f['lamp'], .002, .01), 'gloss'); add('Headlamp', panel(P - N * .011, N, np.minimum(f['led'], f['led2']), 0, .004), 'lamp'); add('Lamp cover', panel(P - N * .003, N, f['lamp'], .003, .004), 'clear'); add('Taillamp', panel(P - N * .006, N, f['tail'], .003, .01), 'tail')
    back = np.maximum.reduce([-np.minimum.reduce([f['screen'], f['dlo'], f['hatch']]) + .012, -f['arch'] - .02, -(.0 * x + 1)]); add('Backing', panel(P - N * .045, N, back, 0, 0), 'black')
    for nme, k in (('Screen seal', 'screen'), ('Window seal', 'dlo'), ('Hatch seal', 'hatch')): add(nme, panel(P - N * .003, N, np.maximum(f[k] - .004, -f[k] - .007), 0, .012), 'black')
    # wheel wells
    for x0, z0, r in ((FX, FR, .400), (RX, RR, .418)):
        a = np.linspace(-.35, math.pi + .35, 40); w = np.stack([np.stack([x0 + r*np.cos(a), np.full_like(a, y), z0 + r*np.sin(a)], -1) for y in (.93, .58)], 1); add('Well', Mesh(w.reshape(-1, 3), [(i*2, i*2+1, i*2+3, i*2+2) for i in range(39)]).both(), 'black')
        add('Well wall', Mesh(np.concatenate([[[x0, .58, z0]], w[:, 1]]), [(0, i+1, i+2) for i in range(39)]).both(), 'black')
    # splitter, diffuser, side blades
    a = np.linspace(-1, 1, 41); e = np.stack([2.352 - .36 * np.abs(a) ** 2.6, a * .845, np.full_like(a, .098)], 1); b = np.stack([np.full_like(a, 1.78), a * .845, np.full_like(a, .105)], 1); s = Mesh(np.concatenate([e, b, e + [-.004, 0, .016], b + [0, 0, .016]]), [(i, i+1, 42+i, 41+i) for i in range(40)] + [(82+i, 123+i, 124+i, 83+i) for i in range(40)] + [(i, 82+i, 83+i, i+1) for i in range(40)]); add('Splitter', s, 'carbon')
    add('Side blade', slab([(1.0, .094), (-.90, .094), (-.93, .150), (-.86, .112), (.96, .112)], .05, .004, .945).both(), 'carbon')
    for y in (.16, .36, .56): add('Diffuser fin', slab([(-1.60, .112), (-2.02, .150), (-2.06, .28), (-1.75, .20)], .010, .002, y).both(), 'carbon')
    # a wing on two swan necks
    if wing:
        q = np.linspace(0, 1, 26); up_ = .058 * np.sqrt(q) * (1 - q) + .010 * (1 - q); low_ = -.030 * np.sqrt(q) * (1 - q); bow = .055 * q ** 1.7; leaf = np.concatenate([np.stack([-1.80 - .34 * q, 1.145 + bow + up_], 1), np.stack([-1.80 - .34 * q, 1.145 + bow + low_], 1)[::-1]])
        add('Wing', slab(leaf, 1.60, .003).both(), 'carbon'); add('Wing flap', slab([(-2.118, 1.203), (-2.20, 1.252), (-2.206, 1.246), (-2.124, 1.193)], 1.58, .001).both(), 'carbon')
        for y in (.80, -.80): add('Wing end', slab(poly([(-1.77, 1.125), (-1.80, 1.185), (-1.95, 1.215), (-2.215, 1.265), (-2.225, 1.165), (-2.05, 1.118)]), .010, .003, y).both(), 'carbon')
        for y in (.36, -.36): add('Wing neck', slab(poly([(-1.70, .86), (-1.80, 1.06), (-1.86, 1.185), (-1.94, 1.215), (-2.02, 1.205), (-2.03, 1.190), (-1.95, 1.175), (-1.91, 1.10), (-1.90, .98), (-1.94, .84)]), .016, .003, y).both(), 'carbon')
    # mirrors, exhausts, mesh behind the openings
    add('Mirror', ellipsoid((.60, .985, .895), (.065, .095, .052), power=.75).both(), 'paint'); add('Mirror arm', tube([(.64, .80, .845), (.62, .88, .862), (.61, .95, .880)], .011, flat=1.8).both(), 'carbon')
    for y in (.085,): add('Exhaust', lathe([(.036, -2.02), (.050, -2.02), (.052, -2.17), (.047, -2.185), (.041, -2.18), (.038, -2.03)], 40, 'x').moved((0, y, .585)).both(), 'chrome')
    for zz in np.linspace(.21, .34, 5): add('Mouth slat', tube([(2.17 - .16 * (abs(q) / .6) ** 2, q, zz) for q in np.linspace(-.58, .58, 15)], .0045), 'carbon')
    # cabin
    for y in (.33, -.33):
        add('Seat', ellipsoid((-.20, y, .42), (.26, .23, .10), power=.6), 'cabin'); add('Seat back', ellipsoid((0, 0, 0), (.075, .22, .33), power=.6).moved((-.42, y, .68), [[math.cos(.28), 0, -math.sin(.28)], [0, 1, 0], [math.sin(.28), 0, math.cos(.28)]]), 'cabin'); add('Head rest', ellipsoid((-.515, y, .955), (.045, .11, .075), power=.7), 'cabin')
    add('Dash', ellipsoid((.66, 0, .70), (.27, .70, .10), power=.7), 'cabin'); add('Floor', slab([(1.0, .14), (-1.0, .14), (-1.0, .17), (1.0, .17)], 1.5), 'cabin'); add('Bulkhead', slab([(-.70, .2), (-.86, .2), (-.90, .86), (-.76, .86)], 1.30), 'cabin')
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False); add('Steering wheel', tube(np.stack([.36 + .055 * np.sin(a), .33 + .155 * np.cos(a), .775 + .145 * np.sin(a)], 1), .013, closed=True), 'cabin'); add('Roll hoop', tube([(-.66, q, .30 + .72 * (1 - (abs(q) / .60) ** 5)) for q in np.linspace(-.6, .6, 31)], .020), 'cabin')
    if driver:
        add('Helmet', ellipsoid((-.30, .33, .955), (.135, .115, .130)), 'helmet'); add('Visor', ellipsoid((-.272, .33, .960), (.118, .108, .062)), 'black'); add('Torso', ellipsoid((-.30, .33, .68), (.14, .22, .24), power=.8), 'suit')
        for y in (.17, .49): add('Arm', tube([(-.28, y, .78), (-.06, y + (.02 if y > .3 else -.02), .66), (.17, y, .74), (.34, .33 + (y - .33) * .9, .79)], [.055, .05, .042, .035]), 'suit')
    if text:
        c = bpy.data.curves.new('Lettering', 'FONT'); c.body = text; c.size = .30; c.align_x = 'CENTER'; c.space_character = 1.12; c.shear = .18; c.fill_mode = 'FRONT'; c.resolution_u = 6; t = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update(); c.size *= min(1, 1.25 / max(t.dimensions.x, .01)); bpy.context.view_layer.update(); me = t.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
        for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .02], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
        tv = np.array([v.co[:] for v in bm.verts]); tf = [tuple(v.index for v in q.verts) for q in bm.faces]; bm.free(); bpy.data.objects.remove(t); side = (P[..., 1] > .6) & (z > .25) & (z < .75) & (np.abs(x - .1) < .8); A, B = P[side], N[side]
        for sg in (1, -1):
            X = .11 - sg * tv[:, 0]; Z = .385 + tv[:, 1]; k = np.array([np.argmin((A[:, 0] - a) ** 2 + (A[:, 2] - b) ** 2) for a, b in zip(X, Z)]); q = A[k] - B[k] * (((A[k][:, [0, 2]] - np.stack([X, Z], 1)) * B[k][:, [0, 2]]).sum(1) / np.maximum(B[k][:, 1], .3))[:, None] * 0; Y = A[k][:, 1] + ((A[k][:, 0] - X) * B[k][:, 0] + (A[k][:, 2] - Z) * B[k][:, 2]) / np.maximum(B[k][:, 1], .3) + .0016
            add('Lettering', Mesh(np.stack([X, sg * Y, Z], 1), tf), 'text')
    wheels = []
    for x0, z0, R, w, st in ((FX, FR, FR, .265, True), (RX, RR, RR, .325, False)):
        for sgn in (1, -1):
            h = bpy.data.objects.new('Wheel', None); (collection or bpy.context.scene.collection).objects.link(h); h.parent = root; h.location = (x0, sgn * (.985 - w / 2 - (.012 if st else 0)), z0); hub = bpy.data.objects.new('Spin', None); (collection or bpy.context.scene.collection).objects.link(hub); hub.parent = h; wheels.append((hub, R, h, st))
            if sgn < 0: h.rotation_euler = (0, 0, math.pi)
            q = w / 2; rr = R - .088; add('Tyre', lathe([(rr, -q + .012), (rr + .012, -q), (R - .045, -q - .006), (R - .014, -q + .008), (R - .002, -q + .034), (R, -q + .07), (R, q - .07), (R - .002, q - .034), (R - .014, q - .008), (R - .045, q + .006), (rr + .012, q), (rr, q - .012)], 128), 'rubber', hub)
            for g in (-.055, 0, .055): add('Tread groove', lathe([(R + .0006, g - .006), (R + .0006, g + .006)], 128), 'black', hub)
            add('Rim barrel', lathe([(rr + .002, -q + .012), (rr - .012, -q + .02), (rr - .020, 0), (rr - .016, q - .035), (rr - .004, q - .018), (rr + .004, q - .010), (rr + .002, q - .002), (rr - .010, q - .001), (rr - .018, q - .012)], 128), 'rim', hub); add('Rim edge', lathe([(rr - .001, q - .0015), (rr + .003, q + .0015), (rr - .008, q + .002), (rr - .011, q - .001)], 128), 'chrome', hub)
            dish = q - .050
            for i in range(10):
                for s in (-1, 1):
                    t = np.linspace(0, 1, 12); rad = .050 + (rr - .064) * t; ang = s * (.20 - .085 * t); px = np.stack([rad * np.cos(ang), dish + .038 * t ** 2.2 + 0 * t, rad * np.sin(ang)], 1); a0 = i * math.pi / 5; Ry = np.array([[math.cos(a0), 0, -math.sin(a0)], [0, 1, 0], [math.sin(a0), 0, math.cos(a0)]]); add('Spoke', tube(px @ Ry.T, .0115 - .002 * t, 8, flat=1.35), 'rim', hub)
            add('Hub', lathe([(0, dish + .030), (.026, dish + .030), (.030, dish + .022), (.034, dish + .012), (.060, dish + .008), (.066, dish - .010), (.066, dish - .05)], 48), 'rim', hub); add('Nut', lathe([(0, dish + .046), (.017, dish + .046), (.021, dish + .040), (.021, dish + .02)], 6), 'caliper', hub)
            add('Disc', lathe([(.075, dish - .075), (.190, dish - .075), (.190, dish - .105), (.075, dish - .105)], 96), 'disc', hub); a = np.linspace(.45, 1.45, 14) + (math.pi if st else 0); add('Caliper', tube(np.stack([.172 * np.cos(a), np.full_like(a, dish - .090), .172 * np.sin(a)], 1), .040, 10, flat=.9), 'caliper', h)
    return root, wheels, M


class Car:
    def __init__(s, **options):
        import kit
        s.kit, s.objects = kit, kit.model('car', **options); s.root = next(o for o in s.objects if o.name.startswith('Car') and o.type == 'EMPTY'); s.spins = [o for o in s.objects if o.name.startswith('Spin')]; s.wheels = [o.parent for o in s.spins]
        s.body = [o for o in s.objects if o.type == 'MESH']

    def roll(s, distance, n, first=0):
        """distance(t): metres driven, so the tyres never slip."""
        for o in s.spins: r, side = (FR if o.parent.location.x > 0 else RR), (1 if abs(o.parent.rotation_euler.z) < 1 else -1); s.kit.vary(o, 'rotation_euler', lambda t: side * distance(t) / r, n, first, 1)
        return s

    def steer(s, angle, n, first=0):
        for o in s.wheels:
            if o.location.x > 0: rest = o.rotation_euler.z; s.kit.vary(o, 'rotation_euler', lambda t: rest + angle(t), n, first, 2)
        return s

    def beams(s, watts=2600, color=(1., .78, .42), glow=1.6):
        """Headlights that reach the ground and the dust, and the red glow behind."""
        import mathutils
        for y in (.72, -.72): l = bpy.data.lights.new('Beam', 'SPOT'); l.energy = watts; l.color = color; l.spot_size = .62; l.spot_blend = .8; l.shadow_soft_size = .06; o = s.kit.put(bpy.data.objects.new('Beam', l)); o.location = (2.22, y, .55); o.rotation_euler = mathutils.Vector((1, 0, -.06)).to_track_quat('-Z', 'Y').to_euler(); o.parent = s.root
        l = bpy.data.lights.new('Tail glow', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 1.5, .06; l.energy = glow; l.color = (1, .05, .03); o = s.kit.put(bpy.data.objects.new('Tail glow', l)); o.location = (-2.30, 0, .76); o.rotation_euler = mathutils.Vector((-1, 0, 0)).to_track_quat('-Z', 'Y').to_euler(); o.parent = s.root; return s
