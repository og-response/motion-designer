"""The skin of an espresso: light and dark coffee stirred by the falling stream until it marbles. A flat flow solved on the graphics card, two dyes carried by it.
python crema.py <dir>   writes crema_col.png (colour) and crema_height.png (bubbles), 30 s"""
import sys, os, math, numpy as np, torch, torch.nn.functional as F, cv2
out = sys.argv[1]; n = 1536; dev = 'cuda'; torch.manual_seed(7); q = np.random.default_rng(7); g = (torch.arange(n, device=dev) + .5) / n * 2 - 1; Y, X = torch.meshgrid(g, g, indexing='ij'); R = torch.sqrt(X * X + Y * Y)
k = torch.fft.fftfreq(n, device=dev) * n * math.pi; kx = torch.fft.rfftfreq(n, device=dev) * n * math.pi; KX, KY = kx[None], k[:, None]; K2 = KX ** 2 + KY ** 2; K2[0, 0] = 1; grid = torch.stack([X, Y], -1); inside = torch.sigmoid((.94 - R) / .012)


def noise(lo, hi): f = torch.fft.rfft2(torch.randn(n, n, device=dev)); kk = torch.sqrt(K2) / math.pi; f = f * torch.exp(-((kk - (lo + hi) / 2) / (hi - lo)) ** 2 * 2); v = torch.fft.irfft2(f, s=(n, n)); return v / v.std()
def carry(a, u, dt): return F.grid_sample(a[None], (grid - dt * u.permute(1, 2, 0))[None], mode='bicubic', padding_mode='border', align_corners=False)[0]
def held(a, u, dt): b = carry(a, u, dt); return torch.minimum(torch.maximum(b, -F.max_pool2d(-b0(a, u, dt), 3, 1, 1)), F.max_pool2d(b0(a, u, dt), 3, 1, 1))
def b0(a, u, dt): return F.grid_sample(a[None], (grid - dt * u.permute(1, 2, 0))[None], mode='nearest', padding_mode='border', align_corners=False)[0]


w = noise(1.5, 4) * .9; dye = torch.stack([.5 + .25 * noise(1, 3), .5 + 0 * X]); dt = .010; cx, cy = 0., 0.
for s in range(760):
    t = s * dt
    if s % 60 == 0: cx, cy = q.normal(0, .17, 2); w = w + 11. * (torch.exp(-((X - cx - .10) ** 2 + (Y - cy) ** 2) / .005) - torch.exp(-((X - cx + .10) ** 2 + (Y - cy) ** 2) / .006)) * (1 if q.random() > .5 else -1) + .30 * noise(2, 6) * inside
    f = torch.fft.rfft2(w * inside) * torch.exp(-K2 / (math.pi * 110) ** 2); psi = f / K2; u = torch.stack([torch.fft.irfft2(1j * KY * psi, s=(n, n)), -torch.fft.irfft2(1j * KX * psi, s=(n, n))])
    fall = math.exp(-max(0, t - 6.4) * .9); push = .34 * fall * torch.exp(-R * 2.) / (R + .10); u = (u * .9 + torch.stack([X, Y]) * push) * inside; w = held(w[None], u, dt)[0]; w = w * (1 - 1.1 * dt); dye = held(dye, u, dt)
    spot = torch.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / .0030) * fall; tone = .5 + .5 * math.sin(t * 5.) ; dye[0] = dye[0] + (tone - dye[0]) * spot * .5; dye[1] = dye[1] + ((1. if (s // 40) % 2 else 0.) - dye[1]) * spot * .35
d = dye.cpu().numpy(); r = R.cpu().numpy(); a = np.clip((d[0] - .12) / .76, 0, 1); b = np.clip(d[1], 0, 1); v = np.clip(.62 * a + .38 * b, 0, 1); v = v - cv2.GaussianBlur(v, (0, 0), 60) * .35 + .17; fine = noise(60, 200).cpu().numpy(); mid = noise(14, 40).cpu().numpy(); v = np.clip(v + .030 * fine + .030 * mid, 0, 1)
ramp = np.array([[.070, .020, .006], [.200, .070, .018], [.400, .175, .050], [.560, .290, .100], [.690, .420, .180]]); c = np.stack([np.interp(v, np.linspace(.05, .95, 5), ramp[:, i]) for i in range(3)], -1)
h = np.zeros((n, n), 'f4'); ring = np.zeros((n, n), 'f4')                # fine foam everywhere, real bubbles at the rim and a few lost ones
for i in range(2600):
    rim = i % 5 < 3; rad = float(np.clip(q.lognormal(.55 if rim else .1, .55), .8, 9)); th = q.uniform(0, 2 * math.pi); rr = .925 - abs(q.normal(0, .020)) - rad / n if rim else math.sqrt(q.random()) * .9; x0, y0 = (1 + rr * math.cos(th)) * n / 2, (1 + rr * math.sin(th)) * n / 2; m = int(rad + 3); ix, iy = int(x0), int(y0); yy, xx = np.mgrid[iy - m:iy + m + 1, ix - m:ix + m + 1]; dd = np.hypot(xx - x0, yy - y0) / rad; cap = np.sqrt(np.clip(1 - dd * dd, 0, 1)) * rad / 9
    sl = np.s_[iy - m:iy + m + 1, ix - m:ix + m + 1]; h[sl] = np.maximum(h[sl], cap); ring[sl] = np.maximum(ring[sl], np.exp(-((dd - .92) / .16) ** 2) * (rad > 1.6))
c = c * (1 - .45 * ring[..., None]) ; cv2.imwrite(out + '/crema_col.png', (np.clip(c, 0, 1)[..., ::-1] ** (1 / 2.2) * 255 + .5).astype('u1')); cv2.imwrite(out + '/crema_height.png', (np.clip(.30 + .55 * h + .012 * fine, 0, 1) * 65535).astype('u2')); print('crema OK')
