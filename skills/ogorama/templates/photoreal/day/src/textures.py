"""Oak, cedar, board-marked concrete, plaster, gravel, from filtered noise. python textures.py <dir>   (about 20 s)"""
import sys, os, numpy as np, cv2
out = sys.argv[1]; os.makedirs(out, exist_ok=True); n = 3072; r = np.random.default_rng(5); k = np.fft.fftfreq(n) * n; KX, KY = k[None], k[:, None]


def field(sx, sy, beta=1.8, seed=0):
    """Noise whose largest lumps are 1/sx by 1/sy of the sheet; wraps."""
    q = np.random.default_rng(seed); K = np.sqrt((KX / sx) ** 2 + (KY / sy) ** 2); a = np.where(K < .7, 0, np.maximum(K, .7) ** -beta); f = np.fft.ifft2(np.fft.fft2(q.normal(size=(n, n))) * a).real; return (f / f.std()).astype('f4')


def save(name, a, deep=False): cv2.imwrite(os.path.join(out, name), (np.clip(a, 0, 1) * (65535 if deep else 255) + .5).astype('u2' if deep else 'u1'))


def boards(name, count, light, dark, rough, gap, seed, contrast=1., tone=.14, ends=2):
    """A sheet of boards lying along x, each cut from its own tree, with end joints."""
    w = n // count; y, x = np.mgrid[0:n, 0:n].astype('f4'); b = np.minimum(y // w, count - 1).astype(int); v = (y - b * w) / w - .5; q = np.random.default_rng(seed); warp = field(2.2, count * 1.1, 2.4, seed + 1); wob = field(9, count * 5, 1.9, seed + 2); pores = field(26, 900, .55, seed + 3)
    joint = q.uniform(0, 1, (count, ends)); joint.sort(1); u = x / n; piece = b * ends + sum((u > joint[b, i]).astype(int) for i in range(ends)) % ends; P = count * ends; cen, fr, sh, tn = q.uniform(-.9, .9, P), q.uniform(4.5, 9., P), q.uniform(0, 9, P), q.normal(0, 1, P)
    d = np.abs(v - cen[piece] + warp * .13 + wob * .012); ring = (d ** .85 * fr[piece] * 2 + sh[piece] + warp * .5) % 1.; ring = np.where(ring < .82, (ring / .82) ** 2.2, (1 - ring) / .18); g = np.clip(.16 + contrast * (.52 * ring + .10 * pores + .10 * wob + .08 * warp), 0, 1)[..., None]
    c = np.array(light) * (1 - g) + np.array(dark) * g; c = c * (1 + tone * tn[piece][..., None]) * (1 + .05 * tn[(piece * 7 + 3) % P][..., None] * np.array([1, 0, -1.])); edge = np.minimum(.5 - np.abs(v), 1) * w; ej = np.min([np.abs(u - joint[b, i]) for i in range(ends)], 0) * n; e = np.minimum(edge, ej + .5); slot = np.clip((e - gap) / 3, 0, 1); round_ = np.clip(e / (gap + 9), 0, 1) ** .5
    save(name + '_col.png', (c * (.12 + .88 * slot[..., None]))[..., ::-1] ** (1 / 2.2)); save(name + '_rough.png', rough + .16 * g[..., 0] + .03 * pores); save(name + '_height.png', .25 + .55 * round_ * slot - .10 * ring - .035 * np.clip(pores, 0, 2) + .03 * tn[piece] * slot, True)


boards('oak', 14, (.40, .26, .145), (.235, .135, .068), .34, 1.2, 11, .95, .10)
boards('cedar', 20, (.30, .150, .072), (.135, .058, .027), .52, 3.5, 23, 1.15, .20, 1)
boards('deck', 18, (.27, .235, .195), (.150, .125, .10), .62, 6., 37, 1.05, .12, 1)
# concrete poured against rough boards: a step at every board, its grain pressed into the wall, bubbles, clouds, tie holes
c = 20; w = n // c; y, x = np.mgrid[0:n, 0:n].astype('f4'); b = np.minimum(y // w, c - 1).astype(int); q = np.random.default_rng(3); lip = q.normal(0, 1, c); tn = q.normal(0, 1, c); grain = field(4, 240, 1.0, 51); cloud = field(3, 3, 1.7, 52); fine = field(60, 60, .8, 53); streak = field(14, 1.2, 1.6, 54)
edge = np.minimum(y - b * w, (b + 1) * w - y); ridge = np.exp(-(edge / 3.5) ** 2) * np.clip(.4 + .5 * field(8, 2, 1.4, 55), 0, 1); hole = np.zeros((n, n), 'f4'); bub = np.zeros((n, n), 'f4')
for i in range(4):
    for j in range(2): cv2.circle(hole, (int(n * (i + .5) / 4), int(n * (j + .5) / 2)), 17, 1, -1, cv2.LINE_AA)
for _ in range(1500): cv2.circle(bub, (int(q.integers(n)), int(q.integers(n))), int(q.choice([1, 1, 2, 2, 3, 5])), 1, -1, cv2.LINE_AA)
hole = cv2.GaussianBlur(hole, (0, 0), 1.5); h = .55 + .035 * lip[b] + .030 * grain + .010 * fine + .10 * ridge - .45 * hole - .16 * bub; t = .275 * (1 + .075 * tn[b] + .070 * cloud + .030 * fine + .045 * streak + .025 * grain) * (1 - .55 * hole) * (1 - .30 * bub) + .02 * ridge
save('wall_col.png', np.clip(t[..., None] * np.array([1.02, 1., .955]), 0, 1)[..., ::-1] ** (1 / 2.2)); save('wall_height.png', h, True); save('wall_rough.png', .70 + .05 * cloud - .06 * grain * .3)
v = field(5, 5, 1.5, 61); f = field(90, 90, .9, 62); save('plaster_height.png', .5 + .06 * v + .07 * f, True)
# a flat roof under gravel
m = 1536; p = q.uniform(0, m, (26000, 2)).astype(int); g = np.zeros((m, m), 'f4'); col = np.zeros((m, m, 3), 'f4') + .05
for i, (a, b_) in enumerate(p): s = int(q.integers(3, 8)); z = .3 + .7 * i / len(p); ax = (s, max(2, int(s * q.uniform(.6, 1)))); an = float(q.uniform(0, 180)); cv2.ellipse(g, (int(a), int(b_)), ax, an, 0, 360, z, -1); tone = float(q.uniform(.16, .46)); cv2.ellipse(col, (int(a), int(b_)), ax, an, 0, 360, (tone * .93, tone * .98, tone), -1)
save('gravel_col.png', col ** (1 / 2.2)); save('gravel_height.png', cv2.GaussianBlur(g, (0, 0), 1.2), True); print('textures', out)
