"""Walnut, oak, hand-made tiles, linen, a garden out of focus, from filtered noise. python textures.py <dir> [name ...]   about 20 s"""
import sys, os, numpy as np, cv2
out = sys.argv[1]; only = sys.argv[2:]; os.makedirs(out, exist_ok=True); n = 3072; k = np.fft.fftfreq(n) * n; KX, KY = k[None], k[:, None]


def field(sx, sy, beta=1.8, seed=0):
    """Noise whose largest lumps are 1/sx by 1/sy of the sheet; wraps."""
    q = np.random.default_rng(seed); K = np.sqrt((KX / sx) ** 2 + (KY / sy) ** 2); a = np.where(K < .7, 0, np.maximum(K, .7) ** -beta); f = np.fft.ifft2(np.fft.fft2(q.normal(size=(n, n))) * a).real; return (f / f.std()).astype('f4')
def save(name, a, deep=False): cv2.imwrite(os.path.join(out, name), (np.clip(a, 0, 1) * (65535 if deep else 255) + .5).astype('u2' if deep else 'u1'))


def plank(name, count, light, dark, rough, gap, seed, contrast=1., tone=.12, pore=.10):
    """Staves glued side by side along x, each cut from its own tree."""
    w = n // count; y, x = np.mgrid[0:n, 0:n].astype('f4'); b = np.minimum(y // w, count - 1).astype(int); v = (y - b * w) / w - .5; q = np.random.default_rng(seed); warp = field(2.2, count * 1.1, 2.4, seed + 1); wob = field(9, count * 5, 1.9, seed + 2); pores = field(22, 1100, .5, seed + 3)
    cen, fr, sh, tn = q.uniform(-.9, .9, count), q.uniform(3.5, 8., count), q.uniform(0, 9, count), q.normal(0, 1, count); d = np.abs(v - cen[b] + warp * .16 + wob * .014); ring = (d ** .85 * fr[b] * 2 + sh[b] + warp * .5) % 1.; ring = np.where(ring < .82, (ring / .82) ** 2., (1 - ring) / .18); g = np.clip(.18 + contrast * (.50 * ring + pore * pores + .10 * wob + .10 * warp), 0, 1)[..., None]
    c = np.array(light) * (1 - g) + np.array(dark) * g; c = c * (1 + tone * tn[b][..., None]); c *= (1 - .55 * np.clip(pores - 1.5, 0, 1))[..., None]; e = np.minimum(.5 - np.abs(v), 1) * w; slot = np.clip((e - gap) / 2.5, 0, 1)
    save(name + '_col.png', (c * (.45 + .55 * slot[..., None]))[..., ::-1] ** (1 / 2.2)); save(name + '_rough.png', rough + .12 * g[..., 0] + .04 * pores); save(name + '_height.png', .5 + .25 * slot - .06 * ring - .10 * np.clip(pores - .6, 0, 2), True)


def tiles(name, across=10, seed=9):
    """Glazed by hand: no two lie flat, none has quite the colour of the next, glaze pools at the edge."""
    w = n / across; y, x = np.mgrid[0:n, 0:n].astype('f4'); q = np.random.default_rng(seed); i, j = (x // w).astype(int) % across, (y // w).astype(int) % across; u, v = x / w % 1 - .5, y / w % 1 - .5; wob = field(5, 5, 1.6, seed + 1); fine = field(36, 36, 1.5, seed + 2); R = lambda s: q.normal(0, s, (across, across))[j, i]
    e = .5 - np.maximum(np.abs(u + .006 * wob), np.abs(v + .006 * np.roll(wob, 500, 0))) ; grout = np.clip((e - .016) / .008, 0, 1); round_ = np.clip((e - .016) / .07, 0, 1) ** .45; tone = R(.055) + .05 * wob + .025 * fine; c = np.array([.66, .655, .60]) * (1 + tone[..., None]) * (1 + R(.011)[..., None] * np.array([1.4, .2, -1.6])); pool = np.exp(-(np.clip(e - .02, 0, 1) / .035) ** 2)[..., None]; c = c * (1 - .22 * pool * np.array([.8, .7, 1.2])); crack = np.clip(field(28, 28, .9, seed + 5) - 3.0, 0, 1)[..., None]; c *= 1 - .5 * crack
    save(name + '_col.png', np.where(grout[..., None] > .5, c, np.array([.40, .385, .355]) * (1 + .1 * fine[..., None])).clip(0, 1)[..., ::-1] ** (1 / 2.2)); save(name + '_rough.png', np.where(grout > .5, .10 + .05 * np.abs(wob) * .5 + .03 * R(1.) ** 2 * .5, .85)); save(name + '_height.png', .45 * grout * round_ + .22 + (R(.16) * u + R(.16) * v) * grout + .020 * wob * grout + .006 * fine, True)


def linen(name, threads=150):
    y, x = np.mgrid[0:n, 0:n].astype('f4'); a, b = field(3, 300, .9, 31), field(300, 3, .9, 32); p, q = x / n * threads * 2 * np.pi, y / n * threads * 2 * np.pi; warp, weft = np.sin(p + .25 * b) ** 2 * (1 + .22 * b), np.sin(q + .25 * a) ** 2 * (1 + .22 * a); over = np.sin(p) * np.sin(q) > 0; h = np.where(over, .60 * warp + .25 * weft, .25 * warp + .60 * weft); save(name + '_height.png', h * .8, True); c = .80 + .05 * a * (1 - over) + .05 * b * over; save(name + '_col.png', (c * (.72 + .35 * h))[..., None] * np.array([.80, .86, .90]))


def garden(name, seed=3):
    """What stands behind the window at seven in the morning, out of focus: linear light, sky over trees, the low sun in the leaves."""
    H, Wd = 1400, 1800; q = np.random.default_rng(seed); y, x = np.mgrid[0:H, 0:Wd].astype('f4'); v = y / H; im = np.zeros((H, Wd, 3), 'f4'); im[:] = (np.array([5.2, 3.7, 2.25]) * (1 - v[..., None] * .5) + np.array([.0, .5, 1.6]) * np.clip(.55 - v, 0, 1)[..., None])
    low = cv2.GaussianBlur(q.normal(size=(H, Wd)).astype('f4'), (0, 0), 90); low /= low.std(); hill = .50 + .07 * low; m = 1 / (1 + np.exp(-(v - hill) / .03)); im = im * (1 - m[..., None]) + np.array([.62, .56, .24]) * (1.1 - .5 * v[..., None]) * m[..., None]
    for layer, (count, size, a, b) in enumerate([(900, 46, (.50, .50, .17), (1.6, 1.25, .40)), (700, 34, (.16, .22, .07), (.85, .80, .20)), (300, 30, (2.6, 1.9, .75), (5., 3.6, 1.6))]):
        for _ in range(count):
            cx, cy = q.uniform(0, Wd), H * np.clip(q.normal(.66 if layer < 2 else .50, .20 if layer < 2 else .16), 0, 1.05); rr = size * q.uniform(.55, 1.5); t = q.uniform() ** 1.6; col = np.array(a) * (1 - t) + np.array(b) * t; al = q.uniform(.25, .75) if layer < 2 else q.uniform(.12, .55); x0, x1, y0, y1 = int(max(cx - rr - 2, 0)), int(min(cx + rr + 3, Wd)), int(max(cy - rr - 2, 0)), int(min(cy + rr + 3, H))
            if x1 <= x0 or y1 <= y0: continue
            d = np.hypot(x[y0:y1, x0:x1] - cx, y[y0:y1, x0:x1] - cy); k_ = np.clip(rr - d, 0, 1) * al * (.82 + .18 * np.clip(d / rr, 0, 1) ** 4); im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - k_[..., None]) + col * k_[..., None]
    sun = np.exp(-(((x / Wd - .58) / .20) ** 2 + ((v - .36) / .17) ** 2)); im += sun[..., None] * np.array([5.5, 3.4, 1.35]); im = cv2.GaussianBlur(im, (0, 0), 5); cv2.imwrite(os.path.join(out, name + '.hdr'), im[..., ::-1].astype('f4'))


JOBS = dict(walnut=lambda: plank('walnut', 7, (.215, .112, .058), (.070, .032, .016), .30, .6, 11, 1.05, .14), grip=lambda: plank('grip', 1, (.25, .125, .060), (.085, .038, .018), .26, 0., 27, .80, 0., .12), tiles=lambda: tiles('tiles'), linen=lambda: linen('linen'), garden=lambda: garden('garden'))
for j in only or JOBS: JOBS[j]()
print('textures', out)
