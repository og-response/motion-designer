"""An original front-engined coupe built from numbers: 4.75 m long, nose along +x, standing on z = 0. Long bonnet, short tail, wide arches, four pipes. No real make or model."""
import os, math, numpy as np, bpy
from surf import *
import look as L
from racer import soft, smooth, mix, band, honeycomb, wheel, conform, face, glyphs

FX, RX, FR, RR = 1.45, -1.40, .348, .356
K = dict(
 zc=[(2.37,.640),(2.28,.700),(2.12,.752),(1.8,.812),(1.4,.862),(1.05,.902),(.84,.935),(.62,1.010),(.35,1.150),(.10,1.262),(-.15,1.332),(-.45,1.358),(-.80,1.330),(-1.15,1.242),(-1.45,1.125),(-1.68,1.052),(-1.90,1.034),(-2.12,1.036),(-2.36,1.045)],
 zf=[(2.37,.620),(2.2,.705),(2.0,.780),(1.7,.842),(1.45,.866),(1.1,.872),(.8,.882),(.3,.900),(-.3,.922),(-.8,.955),(-1.2,1.000),(-1.45,1.012),(-1.9,.996),(-2.36,.985)],
 wf=[(2.37,.62),(2.1,.715),(1.8,.765),(1.45,.790),(1.0,.772),(.6,.756),(0,.750),(-.5,.758),(-.9,.790),(-1.4,.822),(-1.8,.800),(-2.36,.725)],
 ws=[(2.37,.79),(2.2,.865),(1.9,.920),(1.45,.952),(1.0,.920),(.5,.896),(0,.892),(-.5,.902),(-.9,.940),(-1.4,.982),(-1.8,.960),(-2.36,.865)],
 zs=[(2.37,.555),(2.1,.615),(1.8,.655),(1.45,.682),(.9,.700),(.2,.716),(-.5,.740),(-1.4,.800),(-2.36,.805)],
 wm=[(2.37,.80),(2.1,.890),(1.8,.925),(1.45,.938),(1.0,.898),(.5,.872),(0,.866),(-.5,.876),(-.9,.916),(-1.4,.965),(-1.8,.945),(-2.36,.860)],
 zm=[(2.37,.42),(1.8,.460),(1.45,.480),(0,.470),(-1.40,.530),(-2.36,.580)],
 wl=[(2.37,.80),(1.8,.920),(1.45,.935),(1.0,.905),(0,.888),(-.9,.912),(-1.40,.952),(-2.36,.862)],
 zl=[(2.37,.210),(1.45,.232),(0,.232),(-1.40,.258),(-1.9,.300),(-2.36,.345)],
 zu=[(2.37,.150),(1.8,.125),(0,.118),(-1.5,.130),(-1.9,.185),(-2.36,.265)],
 wr=[(.95,.665),(.6,.625),(.3,.588),(0,.560),(-.4,.545),(-.9,.532),(-1.3,.530),(-1.6,.560),(-2.36,.600)],
)


def surface(nu, nv):
    X = np.array([2.37,2.355,2.32,2.25,2.14,1.98,1.80,1.62,1.45,1.28,1.10,.96,.82,.66,.48,.28,.06,-.18,-.44,-.70,-.95,-1.18,-1.40,-1.60,-1.80,-1.98,-2.14,-2.26,-2.33,-2.355,-2.36]); k = {a: soft(b, X) for a, b in K.items()}; n = len(X)
    cab = (1 - smooth(.66, .96, X)) * (1 - smooth(1.42, 1.80, -X)); O = 0 * X; C = np.zeros((n, 15, 3)); zr = k['zc'] - .034 * cab
    ring = [(O, k['zu']), (k['wl'] * .55, k['zu']), (k['wl'] - .10, k['zu'] + .002), (k['wl'] - .012, k['zu'] + .016), (k['wl'], k['zl']), (k['wm'], k['zm']), (k['ws'], k['zs']), (k['ws'] - .012, mix(k['zs'], k['zf'], .55)),
        (k['wf'] + .076, k['zf'] - .010), (k['wf'] - .026, k['zf'] + .012),
        (mix(k['wf'] - .150, k['wf'] - .072, cab), mix(mix(k['zf'], k['zc'], .50), k['zf'] + .024, cab)),
        (mix(k['wf'] * .60, mix(k['wf'], k['wr'], .50), cab), mix(mix(k['zf'], k['zc'], .94), mix(k['zf'], zr, .50), cab)),
        (mix(k['wf'] * .44, k['wr'] + .014, cab), mix(k['zc'] + .004, zr - .020, cab)), (mix(k['wf'] * .24, k['wr'] * .72, cab), mix(k['zc'] + .002, zr + .026, cab)), (O, k['zc'])]
    for j, (y, z) in enumerate(ring): C[:, j, 1], C[:, j, 2] = y, z
    sweep = np.interp(X, [-2.36, -1.8, 0, 1.0, 1.8, 2.37], [-.17, -.05, 0, .02, .13, .27]); C[:, :, 0] = X[:, None] - sweep[:, None] * (np.abs(C[:, :, 1]) / .95) ** 2.4
    lean = np.interp(X, [1.9, 2.37], [0, .085]); C[:, :, 0] -= lean[:, None] * np.clip((C[:, :, 2] - .42) / .3, -.6, 1.2)                             # the face leans forward at the top: a shark, not a wedge
    tuck = np.interp(-X, [2.0, 2.36], [0, .10]); C[:, :, 0] += tuck[:, None] * np.clip((.86 - C[:, :, 2]) / .5, 0, 1.2)
    C[:, :, 0] += np.interp(X, [1.9, 2.37], [0, .15])[:, None] * np.clip((C[:, :, 2] - .42) / .3, 0, 1.)
    for i, s, zm in ((0, .10, .42), (1, .60, .42), (2, .90, .42), (n - 1, .10, .66), (n - 2, .60, .66), (n - 3, .90, .66)): C[i, :, 1] *= mix(1, s, .55 if s < .5 else .25); C[i, :, 2] = zm + (C[i, :, 2] - zm) * s
    P = loft(C, nu, nv); return P, normals(P, np.array([0, 0, .6]))


def sculpt(P, N):
    """What a spline is too soft for: arches that stand proud, a taut shoulder line, a hollow flank, the bonnet's two ribs."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; side = smooth(.52, .72, y)
    for x0, z0, r, h in ((FX, FR, .378, .026), (RX, RR, .388, .038)):
        d = np.hypot(x - x0, z - z0); w = np.where(d > r, np.exp(-((d - r) / .095) ** 2), 1) * side * smooth(.12, .20, z); P = P + np.array([0, 1, .12]) * (h * w)[..., None]
    line = np.interp(x, [-1.9, -1.2, 0, 1.2, 1.9], [.835, .815, .770, .728, .690]); c = np.exp(-((z - line) / .022) ** 2) * side * smooth(-2.0, -1.5, x) * (1 - smooth(1.5, 2.0, x)); P = P + np.array([0, 1, 0]) * (.009 * c)[..., None]
    dish = np.exp(-((z - line + .125) / .085) ** 2) * side * smooth(-.98, -.45, x) * (1 - smooth(.70, 1.06, x)); P = P - np.array([0, 1, 0]) * (.024 * dish)[..., None]
    low = np.interp(x, [-1.0, .9], [.360, .315]); c = np.exp(-((z - low) / .026) ** 2) * side * smooth(-.95, -.6, x) * (1 - smooth(.6, .98, x)); P = P + np.array([0, 1, 0]) * (.012 * c)[..., None]
    rib = np.interp(x, [.9, 2.2], [.47, .335]); b = np.exp(-((y - rib) / .040) ** 2) * smooth(.92, 1.15, x) * (1 - smooth(1.98, 2.24, x)) * (N[..., 2] > .3); P = P + np.array([0, 0, 1]) * (.013 * b)[..., None]
    return P, normals(P, np.array([0, 0, .6]))


def fields(P, N):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; S, T, F = P[..., [0, 2]], P[..., [0, 1]], P[..., [1, 2]]; up = .02 - N[..., 2]; f = {}
    f['arch'] = np.minimum(np.maximum(np.hypot(x - FX, z - FR) - .378, .66 - y), np.maximum(np.hypot(x - RX, z - RR) - .388, .66 - y))
    wsy = np.interp(x, [-.12, .2, .55, .90], [.488, .530, .580, .628])
    f['screen'] = np.maximum.reduce([x - (.880 - .22 * (y / .66) ** 2), (.010 - .11 * (y / .5) ** 2) - x, y - wsy, .80 - z])
    f['dlo'] = np.maximum(sd(poly([(.585,.940),(.40,1.028),(.14,1.150),(-.12,1.222),(-.48,1.252),(-.82,1.222),(-1.06,1.150),(-1.225,1.060),(-1.16,1.020),(-.70,.990),(0,.962)]), S), .40 - y)
    f['back'] = np.maximum.reduce([x - (-.900 + .06 * (y / .4) ** 2), (-1.520 + .05 * (y / .4) ** 2) - x, y - (.455 - .02 * np.clip((-.9 - x) / .6, 0, 1)), .9 - z])
    f['door'] = np.maximum(sd(poly([(.865,1.0),(.870,.80),(.850,.50),(.820,.200),(.60,.180),(-.46,.180),(-.585,.260),(-.640,.50),(-.690,.74),(-.735,1.0)], n=6), S), .45 - y); f['door'] = np.maximum(f['door'], z - np.interp(x, [-.80, -.3, .30, .60, .87], [.985, .966, .945, .930, .885]))
    # the face: one long slot from lamp to lamp, a wide mouth under it, a blade of air at each side
    f['slot'] = np.maximum(sd(poly([(-.470,.578),(-.452,.640),(0,.655),(.452,.640),(.470,.578),(0,.590)], n=10), F), 1.9 - x)
    f['mouth'] = np.maximum(sd(poly([(-.650,.140),(-.560,.420),(-.50,.462),(0,.474),(.50,.462),(.560,.420),(.650,.140),(.52,.130),(0,.130),(-.52,.130)], n=8), F), 1.7 - x)
    f['duct'] = np.maximum(sd(poly([(.735,.215),(.690,.420),(.715,.480),(.790,.500),(.818,.440),(.822,.260),(.800,.215)], n=8), F), 1.55 - x)
    f['lamp'] = np.maximum(sd(poly([(.520,.588),(.508,.634),(.590,.664),(.740,.698),(.870,.736),(.912,.732),(.884,.694),(.780,.640),(.640,.598)], n=8), F), 1.72 - x)
    f['hood'] = np.maximum.reduce([x - (2.165 - .20 * (y / .6) ** 2), (.955 - .20 * (y / .66) ** 2) - x, y - np.interp(x, [.8, 1.4, 1.9, 2.2], [.655, .640, .600, .52]), up])
    f['vent'] = np.maximum(np.minimum.reduce([sd(poly([(1.66 - i * .120, .175), (1.70 - i * .120, .420), (1.655 - i * .120, .430), (1.612 - i * .120, .180)], sharp=True), T) - .006 for i in range(3)]), up)
    f['gill'] = np.maximum(sd(poly([(1.015,.360),(.965,.360),(.930,.500),(.955,.640),(.985,.650),(.975,.500)], n=8), S), .5 - y)
    # the tail
    a = np.interp(y, [.30, .60, .92], [.868, .872, .850]); hook = np.interp(z, [.66, .86], [.875, .905])
    f['tail'] = np.maximum(np.minimum(np.maximum(np.abs(z - a) - .011, .300 - y), np.maximum.reduce([np.abs(y - hook + .10 * np.clip(-1.9 - x, 0, 0)) - .012, .700 - z, z - .87]) + 9), x + 1.66)
    f['tray'] = np.maximum(sd(poly([(.270,.905),(.60,.912),(.96,.900),(.99,.815),(.90,.760),(.70,.800),(.300,.830)], n=8), F), x + 1.62)
    f['plate'] = np.maximum(sd(poly([(-.560,.612),(-.520,.716),(.520,.716),(.560,.612)], sharp=True), F) - .016, x + 1.9)
    f['boot'] = np.maximum(np.minimum(np.maximum.reduce([x + 1.590, -2.60 - x, y - .640, .93 - z]), np.maximum.reduce([y - .640, .566 - z, z - .96, x + 1.9])), up * 0 - 1); f['cut'] = np.maximum(sd(poly([(.72,.300),(.700,.420),(.745,.520),(.800,.540),(.832,.480),(.826,.330)], n=8), F), x + 1.8)
    f['valance'] = np.maximum(z - (.430 + .05 * smooth(.35, .75, y)), x + 1.70)
    f['sill'] = np.where((x < 1.8) & (x > -1.8), z - .232, np.where(x >= 1.8, z - .172, z - .28)); return f


def build(name='OGORAMA', res=1., paint=(.52, .070, .006), plate='OGO  -24'):
    nu, nv = int(1000 * res), int(420 * res); P, N = surface(nu, nv); P, N = sculpt(P, N); f = fields(P, N); x, y, z = P[..., 0], P[..., 1], P[..., 2]; M = L.car_materials(paint)
    M['paint'] = L.lacquer('Paint', paint, .30, .30); M['rim'] = L.principled('Rim', (.115, .078, .040), .30, .9, .5); M['yellow'] = L.principled('Sidewall', (.045, .045, .046), .55); M['lampline'] = L.principled('Lamp line', (0, 0, 0), .2, emit=(.86, .94, 1.), strength=16.); M['caliper'] = L.principled('Caliper', (.50, .10, .008), .3, 0, 1.)
    M['pipe'] = L.principled('Pipe', (.16, .15, .16), .20, 1.); M['leather'] = L.principled('Leather', (.030, .012, .008), .5); M['dash'] = L.principled('Dash light', (0, 0, 0), .2, emit=(1., .42, .12), strength=3.)
    col = bpy.data.collections.new('Coupe'); bpy.context.scene.collection.children.link(col); root = bpy.data.objects.new('Coupe', None); body = bpy.data.objects.new('Sprung', None); [col.objects.link(o) for o in (root, body)]; body.parent = root
    def add(n, m, k, p=body):
        o = to_object(n, m, M[k], p, collection=col); o['mat'] = k; return o
    cut = lambda *n: np.minimum.reduce([f[k] for k in n])
    holes = cut('arch', 'screen', 'dlo', 'back', 'slot', 'mouth', 'duct', 'lamp', 'vent', 'gill', 'tray', 'plate', 'cut'); skin = np.maximum.reduce([-holes, -f['sill'], -f['valance']]); lids = cut('door', 'hood', 'boot'); on = lambda a: np.maximum(skin, a)
    bump = np.maximum(np.where(x > 1.5, 1.78 + .10 * np.clip(z - .3, 0, 1) - x, 9), z - pchip([(1.6, .80), (1.9, .640), (2.05, .580), (2.4, .565)], x)); shell = np.maximum(on(-lids), -bump); mid = x - .905; rearb = np.maximum(x + 1.80 + .06 * (z - .6), z - .560)
    add('Door', panel(P, N, on(f['door']), gap=.002), 'paint'); add('Bonnet', panel(P, N, on(f['hood']), gap=.002), 'paint'); add('Boot', panel(P, N, on(f['boot']), gap=.002), 'paint'); add('Nose', panel(P, N, np.maximum(on(-lids), bump), gap=.002), 'paint')
    add('Front wing', panel(P, N, np.maximum(shell, -mid), gap=.0018), 'paint'); add('Body', panel(P, N, np.maximum.reduce([shell, mid, -rearb]), gap=.0018), 'paint'); add('Rear bumper', panel(P, N, np.maximum.reduce([shell, mid, rearb]), gap=.002), 'paint')
    add('Sill', panel(P, N, np.maximum(f['sill'], -f['arch']), depth=.012), 'carbon'); add('Valance', panel(P, N, np.maximum.reduce([f['valance'], -f['sill'], -f['cut'], -f['arch']]), depth=.012), 'carbon')
    for nm, k, b in (('Windscreen', 'screen', .045), ('Side glass', 'dlo', .026), ('Rear screen', 'back', .040)):
        add(nm, panel(P - N * .003, N, f[k], .003, .005), 'glass'); add(nm + ' border', panel(P - N * .0085, N, np.maximum(f[k], -f[k] - b), .003, 0), 'frit'); add(nm + ' seal', panel(P - N * .001, N, np.maximum(f[k] - .004, -f[k] - .004), 0, .010), 'gloss' if k == 'dlo' else 'rubber')
    add('B post', panel(P - N * .002, N, np.maximum(f['dlo'], np.abs(x + .665 + .16 * (z - 1.05)) - .030), .001, .004), 'gloss')
    # eyes: a dark glass wedge with two thin hooked lines of light
    fl = f['lamp']; yy, zz = y, z; add('Lamp bowl', panel(P - N * .050, N, fl - .004, 0, 0), 'bowl')
    for d, g in ((.044, .012), (.030, .005)): add('Lamp step', panel(P - N * d, N, np.maximum(fl - .003, -fl - g), 0, .016), 'gloss')
    for i, (y0, y1, dz) in enumerate(((.560, .720, .0), (.735, .880, .004))):
        zl_ = np.interp(yy, [.52, .70, .90], [.628, .664, .710]) + dz; ln = np.maximum(np.abs(zz - zl_) - .0062, band(yy, y0, y1)); hk = np.maximum(np.abs(yy - y0 - .45 * (zl_ - zz)) - .0062, band(zz, zl_ - .026, zl_)); g = np.minimum(ln, hk); g = np.maximum(g, 1.7 - x)
        add('Lamp shelf', panel(P - N * .021, N, g - .003, 0, .02), 'gloss'); add('Lamp line', panel(P - N * .0185, N, g, 0, .002), 'lampline')
    for y0 in (.665, .815):
        i = np.unravel_index(np.argmin((y - y0) ** 2 + (z - (.626 + (y0 - .60) * .27)) ** 2 + 9 * (x < 1.7)), x.shape); add('Lens', ellipsoid(P[i] - N[i] * .034, (.010, .014, .012), 24, 16, 1.).both(), 'chrome')
    add('Lamp ring', panel(P - N * .012, N, np.maximum(fl + .003, -fl - .006), 0, .012), 'gloss'); add('Lamp cover', panel(P - N * .001, N, fl, .0025, .004), 'clear')
    add('Inside', panel(P - N * .060, N, np.maximum.reduce([-cut('screen', 'dlo', 'back', 'slot', 'mouth', 'duct', 'cut', 'vent') + .012, -f['arch'] - .02, -(fl - .01), -(f['plate'] - .01), np.minimum(-2.1 - x, np.abs(y) - .79)]), 0, 0), 'void')
    add('Vent floor', panel(P - N * .055, N, np.maximum(f['vent'] - .02, up_(N)), 0, 0), 'void')
    # the front openings: slats in the slot, honeycomb and three blades in the mouth
    bend = lambda y_, z_: 2.300 - .27 * (abs(y_) / .95) ** 2.4 + .05 * (z_ - .2)
    add('Front mesh', honeycomb(-.63, .63, .14, .47, lambda a, b: bend(a, b) - .035), 'wire'); add('Duct mesh', honeycomb(.69, .825, .215, .50, lambda a, b: 2.13 - .27 * (abs(a) / .95) ** 2.4).both(), 'wire')
    for y0 in np.linspace(-.44, .44, 23): add('Slot fin', slab([(2.28 - .22 * abs(y0) ** 2, .562), (2.340 - .24 * abs(y0) ** 2, .566), (2.348 - .24 * abs(y0) ** 2, .666), (2.28 - .22 * abs(y0) ** 2, .672)], .006, .001, y0), 'gloss')
    add('Slot back', slab([(2.18, .54), (2.20, .54), (2.20, .70), (2.18, .70)], 1.02), 'void'); add('Slot floor', slab([(2.18, .545), (2.295, .555), (2.295, .562), (2.18, .552)], .92), 'void')
    add('Cut mesh', honeycomb(.70, .85, .295, .545, lambda a, b: -2.15 + .17 * (abs(a) / .95) ** 2.4 + .05).both(), 'wire')
    for zz_ in (.268, .362): t = np.linspace(-.60, .60, 40); add('Mouth blade', tube(np.stack([[bend(q, zz_) - .012 for q in t], t, np.full(40, zz_)], 1), .008, 10, flat=2.2), 'gloss')
    add('Bulk', slab([(1.95, .14), (1.97, .14), (1.97, .70), (1.95, .70)], 1.30), 'void'); add('Tail bulk', slab([(-1.90, .30), (-1.88, .30), (-1.88, .90), (-1.90, .90)], 1.70), 'void')
    # the tail: two red blades, a plate that says nothing, a lip
    add('Tail tray', panel(P - N * .022, N, f['tray'], .002, .022), 'gloss'); ln = np.maximum(f['tail'], f['tray'] + .010)
    add('Tail line', panel(P - N * .008, N, ln, .001, .010), 'tail'); add('Tail core', panel(P - N * .0070, N, ln + .0075, .0005, .001), 'tailcore'); low = np.maximum(np.maximum(np.abs(f['tray'] + .020) - .0030, z - .835), x + 1.62); add('Tail low', panel(P - N * .010, N, low, .0005, .006), 'tail'); add('Tail cover', panel(P - N * .003, N, f['tray'], .003, .004), 'smoke')
    # the loft ends in a slit here, so the black panel gets a floor of its own, bent like the tail
    t = np.linspace(-.60, .60, 49); g = []
    for zz_ in (.590, .738): pick = np.abs(z - zz_) < .010; pick &= x < -1.9; yy_, xx_ = y[pick], x[pick]; o = np.argsort(yy_); q = np.convolve(np.pad(xx_[o], 20, 'edge'), np.ones(41) / 41, 'valid'); g.append(np.interp(np.abs(t), yy_[o], q))
    v = np.concatenate([np.stack([g[k] + .030, t, np.full(49, zz_)], 1) for k, zz_ in enumerate((.590, .738))]); add('Black panel', Mesh(v, [(i, i + 1, 50 + i, 49 + i) for i in range(48)]), 'gloss'); x0 = float(g[0][24] + g[1][24]) / 2 + .018
    add('Plate', slab([(x0, .618), (x0 - .004, .618), (x0 - .006, .710), (x0 - .002, .710)], .40, .002), 'white')
    import bmesh; c = bpy.data.curves.new('p', 'FONT'); c.body = plate; c.size = .085; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.fill_mode = 'FRONT'; c.font = face('ariblk.ttf'); o = bpy.data.objects.new('p', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); bm = bmesh.new(); glyphs(bm, o, plate + ' plate'); w = np.array([q.co[:] for q in bm.verts]); w[:, 0] *= .34 / np.ptp(w[:, 0]); add('Plate text', Mesh(np.stack([np.interp(w[:, 1], [-.046, .046], [x0 - .0050, x0 - .0070]), -w[:, 0], .664 + w[:, 1]], 1), [tuple(q.index for q in k.verts) for k in bm.faces]), 'black'); bm.free(); bpy.data.objects.remove(o)
    if name: add('Tail name', conform(P, N, name, (0, .806), .03, 'rear', width=.36, lift=.0015), 'machined')
    for x0, z0, r in ((FX, FR, .382), (RX, RR, .392)):
        a = np.linspace(-.5, math.pi + .5, 48); w = np.stack([np.stack([x0 + r * np.cos(a), np.full_like(a, q), z0 + r * np.sin(a)], -1) for q in (.925, .635)], 1); add('Well', Mesh(w.reshape(-1, 3), [(i*2, i*2+1, i*2+3, i*2+2) for i in range(47)]).both(), 'void'); add('Well wall', Mesh(np.concatenate([[[x0, .635, z0]], w[:, 1]]), [(0, i+1, i+2) for i in range(47)]).both(), 'void')
    trim(add, P, N); cabin(add); wheels = []
    for x0, z0, R, w, front in ((FX, FR, FR, .270, True), (RX, RR, RR, .300, False)):
        for s in (1, -1):
            h = bpy.data.objects.new('Wheel', None); hub = bpy.data.objects.new('Spin', None)
            for o in (h, hub): col.objects.link(o)
            h.parent = root; hub.parent = h; h.location = (x0, s * ((.955 if front else .985) - w / 2 - .012), z0); h.rotation_euler = (0, 0, 0 if s > 0 else math.pi); wheel(add, hub, h, R, w, front, M); wheels.append((hub, R, h, front))
    return dict(root=root, body=body, wheels=wheels, M=M, P=P, N=N, f=f, skin=skin, collection=col)


def up_(N): return .02 - N[..., 2]


def trim(add, P, N):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; a = np.linspace(-1, 1, 61); a = np.sin(a * math.pi / 2)
    edge = lambda x0: x0 - .10 * np.abs(a) ** 2.2 - .20 * np.abs(a) ** 12
    lip = lambda x0, x1, w, z0, th: Mesh(np.concatenate([np.stack([edge(x0), a * w, np.full_like(a, z0)], 1), np.stack([np.full_like(a, x1), a * w, np.full_like(a, z0 + .004)], 1), np.stack([edge(x0) - .005, a * w, np.full_like(a, z0 + th)], 1), np.stack([np.full_like(a, x1), a * w, np.full_like(a, z0 + th + .004)], 1)]), [(i, i+1, 62+i, 61+i) for i in range(60)] + [(122+i, 183+i, 184+i, 123+i) for i in range(60)] + [(i, 122+i, 123+i, i+1) for i in range(60)])
    add('Splitter', lip(2.415, 1.85, .900, .118, .014), 'carbon'); add('Side blade', slab([(1.02, .112), (-.98, .112), (-1.02, .150), (-.96, .128), (.98, .128)], .10, .004, .872).both(), 'carbon')
    # four pipes, cut at a slant, and the fins between them
    for y0 in (.455, .585):
        m = lathe([(.0445, -2.05), (.0545, -2.07), (.0570, -2.345), (.0550, -2.362), (.0490, -2.358), (.0455, -2.330), (.0440, -2.07)], 56, 'x').moved((.105, y0, .322)); m.v[:, 0] += np.where(m.v[:, 0] < -2.1, (m.v[:, 2] - .322) * -.22, 0); add('Pipe', m.both(), 'pipe'); add('Pipe hole', lathe([(0, -2.14), (.0455, -2.14)], 32, 'x').moved((.105, y0, .322)).both(), 'void')
    for y0 in np.linspace(-.30, .30, 5): add('Diffuser fin', slab([(-1.75, .112), (-2.14, .135), (-2.245, .190), (-2.235, .330), (-1.95, .30), (-1.75, .14)], .008, .002, y0), 'carbon')
    v = [(-1.65, s * .70, .118) for s in (1, -1)] + [(-2.235, s * .70, .262) for s in (1, -1)] + [(-2.235, s * .70, .274) for s in (1, -1)] + [(-1.65, s * .70, .130) for s in (1, -1)]; add('Diffuser', Mesh(v, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)]), 'carbon')
    # a ducktail that follows the edge of the boot
    t = np.linspace(-.70, .70, 61); q = []
    for w in t: i = np.unravel_index(np.argmin((y - abs(w)) ** 2 + (x + 2.255 - .10 * (abs(w) / .8) ** 2.4) ** 2 + 9 * (N[..., 2] < .55)), x.shape); q.append(P[i])
    q = np.array(q); q[:, 1] = t; q[:, 2] = np.convolve(np.pad(q[:, 2], 4, 'edge'), np.ones(9) / 9, 'valid'); q[:, 0] = np.convolve(np.pad(q[:, 0], 4, 'edge'), np.ones(9) / 9, 'valid'); fade = 1 - np.abs(t / .70) ** 6; sec = [(.110, -.004), (.030, .012), (-.045, .046), (-.070, .056), (-.074, .050), (-.040, .020), (-.030, -.006)]
    v = np.concatenate([np.stack([q[:, 0] + a_, t, q[:, 2] + b_ * (fade if b_ > 0 else 1)], 1) for a_, b_ in sec]); n = len(t); add('Lip', Mesh(v, [(j * n + i, j * n + i + 1, ((j + 1) % 7) * n + i + 1, ((j + 1) % 7) * n + i) for j in range(7) for i in range(n - 1)]), 'carbon')
    add('Mirror', ellipsoid((.560, .925, 1.005), (.056, .100, .052), 36, 24, .62).both(), 'gloss'); add('Mirror glass', ellipsoid((.512, .925, 1.005), (.014, .088, .042), 32, 16, .62).both(), 'chrome'); add('Mirror arm', tube([(.610, .715, .925), (.590, .790, .945), (.570, .860, .980)], .013, 10, flat=2.4).both(), 'gloss')
    for s, y0 in ((1, .10), (1, -.42)): add('Wiper', tube([(.905, y0, .925), (.820, y0 + .06, .962), (.640, y0 + .20, 1.032), (.430, y0 + .33, 1.128)], [.009, .008, .006, .004], 8), 'black'); add('Wiper blade', tube([(.800, y0 - .02, .962), (.640, y0 + .13, 1.026), (.420, y0 + .30, 1.128)], .006, 8, flat=1.6), 'rubber')
    i = np.unravel_index(np.argmin((x - .02) ** 2 + (z - .845) ** 2 + 9 * (y < .5)), x.shape); add('Handle', ellipsoid(P[i] - [0, .002, 0], (.105, .008, .013), 32, 12, .5).both(), 'paint')
    j = np.unravel_index(np.argmin((x + .95) ** 2 + y ** 2 + 9 * (N[..., 2] < .3)), x.shape); add('Fin', slab(poly([(-.80, 1.325), (-.93, 1.375), (-.975, 1.380), (-.965, 1.290)], n=6), .034, .012), 'gloss')


def cabin(add):
    for y0 in (.36, -.36):
        c, s = math.cos(.38), math.sin(.38); R = [[c, 0, -s], [0, 1, 0], [s, 0, c]]; add('Seat', ellipsoid((.02, y0, .47), (.27, .235, .10), 32, 20, .55), 'leather'); add('Seat back', ellipsoid((0, 0, 0), (.075, .235, .33), 32, 24, .55).moved((-.30, y0, .78), R), 'leather'); add('Headrest', ellipsoid((-.44, y0, 1.115), (.045, .115, .080), 24, 16, .6), 'leather')
    add('Rear bench', ellipsoid((-.95, 0, .78), (.12, .60, .24), 32, 20, .5), 'leather'); add('Dash', slab(poly([(.92, .82), (.74, .925), (.52, .915), (.46, .86), (.54, .72), (.92, .62)], n=10), 1.36, .01), 'suede'); add('Display', slab([(.480, .860), (.474, .860), (.452, .935), (.458, .935)], .56, .002, .24), 'dash'); add('Console', slab(poly([(.55, .40), (.50, .72), (.40, .76), (-.20, .56), (-.20, .40)], n=6), .24, .01), 'gloss')
    a = np.linspace(0, 2 * math.pi, 48, endpoint=False); add('Wheel rim', tube(np.stack([.330 + .055 * np.sin(a), .36 + .180 * np.cos(a), .855 + .165 * np.sin(a)], 1), .0145, 10, closed=True), 'suede'); add('Wheel boss', ellipsoid((.335, .36, .85), (.025, .075, .055), 24, 12, .6), 'suede'); add('Column', tube([(.34, .36, .85), (.62, .36, .80)], .022), 'black')
    add('Floor', slab([(1.0, .150), (-1.7, .150), (-1.7, .175), (1.0, .175)], 1.60), 'black'); add('Parcel shelf', slab([(-1.05, .985), (-1.62, 1.000), (-1.62, .985), (-1.05, .970)], 1.10), 'suede')
