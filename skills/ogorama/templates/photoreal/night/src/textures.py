"""Concrete and carbon as pictures, made from noise. python textures.py <out dir>"""
import sys, os, numpy as np, cv2, torch
D = 'cuda' if torch.cuda.is_available() else 'cpu'; G = torch.Generator(device=D).manual_seed(5); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
N, SIZE = 8192, 12.                                                # pixels and metres of one tile: 1.5 mm a pixel
fx = torch.fft.fftfreq(N, device=D)[:, None] * N; fy = torch.fft.rfftfreq(N, device=D)[None] * N


def noise(lo, hi, slope=1., sx=1., sy=1.):
    """Tiling noise with sizes between lo and hi metres."""
    k = torch.sqrt((fx * sx) ** 2 + (fy * sy) ** 2) / SIZE; w = torch.where((k > 1 / hi) & (k < 1 / lo), k.clamp(min=1e-6) ** -slope, 0 * k); q = torch.fft.irfft2(torch.fft.rfft2(torch.randn((N, N), device=D, generator=G)) * w, s=(N, N)); return q / q.std()


s = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(((x - a) / (b - a)).clamp(0, 1))
y, x = torch.meshgrid(torch.arange(N, device=D) * SIZE / N, torch.arange(N, device=D) * SIZE / N, indexing='ij')
cloud = noise(.25, 6., 1.6); blot = noise(.05, 1.2, 1.4); grain = noise(.003, .02, .6); broom = noise(.0035, .012, .3, 1., 14.); pits = s(2.6, 3.4, noise(.004, .03, .5))
col = .30 + .030 * cloud + .018 * blot + .016 * grain + .007 * broom; h = .00016 * grain + .00012 * broom - .0012 * pits + .0008 * cloud; rough = .60 + .05 * blot + .03 * grain
# what cars leave behind: drips along the middle of the lane, old spills, rubber
r = np.random.default_rng(8); oil = torch.zeros((N, N), device=D); wob = noise(.02, .30, 1.3) * .020
for i in range(230):
    lane = r.random() < .72; cx, cy = r.uniform(0, SIZE), (r.normal(6., .42) if lane else r.uniform(0, SIZE)); R = float(np.exp(r.normal(-3.9, .75))) if i > 14 else r.uniform(.14, .38); a = r.uniform(.25, .9) if R < .08 else r.uniform(.18, .5)
    q = int((R * 1.9 + .08) / SIZE * N); ix, iy = int(cx / SIZE * N), int(cy / SIZE * N); ii = (torch.arange(-q, q, device=D) + iy) % N; jj = (torch.arange(-q, q, device=D) + ix) % N; yy, xx = torch.meshgrid(torch.arange(-q, q, device=D) * SIZE / N, torch.arange(-q, q, device=D) * SIZE / N, indexing='ij')
    d = torch.sqrt(xx ** 2 + (yy * r.uniform(.8, 1.25)) ** 2) + wob[ii][:, jj] * min(1., R / .05); p = oil[ii][:, jj]; oil[ii[:, None], jj[None]] = torch.maximum(p, a * (1 - s(R * .82, R * 1.08, d)) * (.75 + .25 * s(R * .3, R * .95, d)))
for cy in (5.18, 6.82): oil = torch.maximum(oil, .30 * torch.exp(-((y - cy - .05 * torch.sin(x * 2 * np.pi / SIZE)) / .10) ** 4) * (.55 + .35 * noise(.02, .8, 1.2)).clamp(0, 1))
gum = torch.zeros((N, N), device=D)
for i in range(110): cx, cy, R = r.uniform(0, SIZE), r.uniform(0, SIZE), r.uniform(.008, .017); gum = torch.maximum(gum, 1 - s(R * .8, R * 1.05, torch.sqrt((x - cx) ** 2 + (y - cy) ** 2) + wob * .15))
col = col * (1 - .72 * oil) * (1 - .55 * gum); rough = rough - .34 * oil * (oil > .42) - .10 * oil; h = h + .0010 * gum
# saw cuts every three metres, filled with dirt, chipped a little; two old cracks
cut = lambda v: ((v + 1.5) % 3. - 1.5).abs(); j = torch.minimum(cut(x), cut(y)) + .0015 * noise(.004, .05, .8).clamp(min=0) * -1; near = 1 - s(.0030, .0052, j); dirt = torch.exp(-(j / .035) ** 2) * (.6 + .4 * blot).clamp(0, 1)
col = col * (1 - .30 * dirt) * (1 - .82 * near); h = h - .0045 * near
wx, wy = noise(.05, 1.6, 1.7) * .11, noise(.05, 1.6, 1.7) * .11
for x0, y0, a0, L in ((3.4, 7.6, .5, 2.3), (8.7, 3.6, 2.2, 1.9)):
    u = (x - x0) * np.cos(a0) + (y - y0) * np.sin(a0); v = -(x - x0) * np.sin(a0) + (y - y0) * np.cos(a0) + wy; k = (1 - s(.0006, .0026, v.abs() * (1 + .4 * wx.abs()))) * s(0, .3, u) * (1 - s(L - .4, L, u)); col = col * (1 - .75 * k); h = h - .003 * k
tint = torch.stack([col * .955, col * .985, col * 1.015], -1)      # b, g, r: a touch warm
cv2.imwrite(OUT + '/concrete_col.png', (255 * tint.clamp(0, 1) ** (1 / 2.2)).round().byte().cpu().numpy()); cv2.imwrite(OUT + '/concrete_rough.png', (255 * rough.clamp(.08, 1)).round().byte().cpu().numpy())
lo, hi = -.007, .003; cv2.imwrite(OUT + '/concrete_height.png', (65535 * ((h - lo) / (hi - lo)).clamp(0, 1)).round().cpu().numpy().astype('u2')); print('concrete', float(col.mean()), float(col.min()), float(col.max()))
# carbon: 2 x 2 twill, every tow a flat arch that dives under two others
n = 256; t = np.arange(4 * n) / n; v, u = np.meshgrid(t, t, indexing='ij'); i, jj = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - i, v - jj; k = (i + jj) % 4; warp = k < 2
across = np.where(warp, fu, fv); along = np.where(warp, (k + fv) / 2, (k - 2 + fu) / 2); arch = (1 - np.abs(2 * across - 1) ** 2.6); crown = 1 - np.abs(2 * along - 1) ** 3.2; H = arch * .55 + crown * .45; q = np.random.default_rng(2); thread = q.normal(size=(4, 96)); thread = np.apply_along_axis(lambda z: np.interp(np.linspace(0, 96, n, endpoint=False), np.arange(96), z), 1, thread)
which = np.where(warp, i % 4, jj % 4); H = H + .018 * thread[which, np.clip((across * n).astype(int), 0, n - 1)] * arch; H = cv2.GaussianBlur(np.tile(H, (3, 3)).astype('f4'), (0, 0), 3)[4*n:8*n, 4*n:8*n]
cv2.imwrite(OUT + '/twill_height.png', (65535 * np.clip(H / 1.1, 0, 1)).astype('u2')); cv2.imwrite(OUT + '/twill_way.png', (255 * warp).astype('u1')); print('TEXTURES OK')
