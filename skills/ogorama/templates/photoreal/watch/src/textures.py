"""Fine finishing of metal, as height sheets: broad stripes, overlapping pearls, a sunburst, brushed lines. python textures.py <dir>"""
import sys, os, numpy as np, cv2
out = sys.argv[1]; os.makedirs(out, exist_ok=True); r = np.random.default_rng(2); n = 4096
save = lambda k, a: cv2.imwrite(os.path.join(out, k + '.png'), (np.clip(a, 0, 1) * 65535).astype('u2'))
y, x = np.mgrid[0:n, 0:n].astype('f4') / n
def lines(v, count, seed): q = np.random.default_rng(seed); t = q.normal(size=count).astype('f4'); t = np.convolve(np.tile(t, 3), [.25, .5, .25], 'same')[count:2 * count]; f = v * count; i = np.floor(f).astype(int); u = f - i; return t[i % count] * (1 - u) + t[(i + 1) % count] * u
# stripes: 16 across the sheet; the wheel that cuts them leaves arcs, each stripe tips a little towards one side
k = 16; u = x * k; i = np.floor(u); v = u - i; arcs = lines((y + .012 * np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1)) + i * .37) % 1., 1500, 3); save('stripes', .5 + .34 * (v - .5) + .0075 * arcs)
# pearls: every one a little brushed disc lying over the last
m = 24; H = np.zeros((n, n), 'f4'); s = n // m; R = int(s * .74); gy, gx = np.mgrid[-R:R + 1, -R:R + 1].astype('f4'); d = np.hypot(gx, gy); disc = d <= R; P = .5 + .10 * (1 - (d / R) ** 2) + .022 * lines(d / R * .999, 40, 5) * np.clip(d / R * 3, .3, 1)
for a in range(m):
    for b in range(m): ys, xs = (np.arange(-R, R + 1) + a * s) % n, (np.arange(-R, R + 1) + int((b + .5 * (a % 2)) * s)) % n; Y, X = np.meshgrid(ys, xs, indexing='ij'); H[Y[disc], X[disc]] = P[disc]
save('pearls', H)
a = (np.arctan2(y - .5, x - .5) / 2 / np.pi) % 1.; save('sunburst', .5 + .05 * lines(a, 3600, 7) + .016 * lines(a, 900, 8)); rr = np.hypot(x - .5, y - .5) * n; save('dial', .5 + .055 * lines(a, 1500, 12) * np.clip(rr / 760, 0, 1) ** 1.5 + .02 * lines(a, 420, 8) * np.clip(rr / 260, 0, 1)); save('brushed', .5 + .10 * lines(y, 3000, 9) + .05 * lines((y + .004 * np.sin(x * 9)) % 1, 900, 10)); print('textures')
