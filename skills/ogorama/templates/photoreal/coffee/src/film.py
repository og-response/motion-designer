"""The first coffee under an open basket. A thin film hangs from a steel plate with holes: surface tension pulls it into beads, gravity pulls the beads down and to the middle,
beads that touch run together, and where one hangs too low it lets go and becomes a strand. Solved as a height on the plate, on the graphics card.
python film.py <out.npz> [seconds] [frames a second]"""
import sys, os, time, math, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from bars import *
dev = 'cuda'; n = 512; W = 6.4; dx = W / n; SIG, RHO, MU, ANG, HS = 45., 1., .42, math.radians(50), .010


def holes(pitch=.155):
    """Rows of holes in a triangle pattern, as they are punched."""
    P = [(i * pitch + (j % 2) * pitch / 2, j * pitch * .866) for j in range(-22, 23) for i in range(-22, 23)]; P = np.array(P); return P[np.hypot(*P.T) < BASKET - .32]


def solve(out, seconds=4., fps=30, dt=1.0e-4, seed=4):
    T = lambda a: torch.as_tensor(np.asarray(a), dtype=torch.float32, device=dev); g = (np.arange(n) + .5) * dx - W / 2; X, Y = np.meshgrid(g, g); R = np.hypot(X, Y); rng = np.random.default_rng(seed); H = holes()
    zb = T(DISH * R ** 2); inside = T(1 / (1 + np.exp((R - BASKET + .06) / .012))); k = torch.fft.fftfreq(n, d=dx, device=dev) * TAU; kx = torch.fft.rfftfreq(n, d=dx, device=dev) * TAU; K2 = k[:, None] ** 2 + kx[None] ** 2
    # the puck lets water through earlier here and later there: wet first at the rim and in a few places
    q = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-(np.hypot(*np.meshgrid(np.fft.fftfreq(n, dx), np.fft.fftfreq(n, dx))) * 1.1) ** 2)).real; q = (q - q.mean()) / q.std(); at = lambda P: q[((P[:, 1] + W / 2) / dx).astype(int), ((P[:, 0] + W / 2) / dx).astype(int)]
    start = np.clip(.55 - .30 * at(H) - .25 * (np.hypot(*H.T) / BASKET) ** 2 + rng.normal(0, .10, len(H)), .02, 2.); rate = np.exp(rng.normal(0, .5, len(H)))
    S_ = [T(r_ * np.exp(-((X - a) ** 2 + (Y - b) ** 2) / (2 * .020 ** 2))) for (a, b), r_ in zip(H, rate)]; S_ = torch.stack(S_); S_ /= S_.sum((1, 2)).mean() * dx * dx; start = T(start); h = torch.full((n, n), HS, device=dev); B = SIG * (1 - math.cos(ANG)) * 2 / HS
    A = None; strands = []; frames = []; path = []; flow = []; t = 0.; t0 = time.time(); steps = int(round(1 / fps / dt)); drain = torch.zeros_like(h)
    for f in range(int(seconds * fps)):
        for s in range(steps):
            t += dt; total = 1.15 * min(1., .25 + t / 2.2); src = (S_ * (torch.sigmoid((t - start) / .05) * total / len(H))[:, None, None]).sum(0) if s % 20 == 0 else src
            hh = h.clamp(min=HS * .6); e = HS / hh; fh = torch.fft.rfft2(h); lap = torch.fft.irfft2(-K2 * fh, s=(n, n)); P = RHO * G * (zb - h) - SIG * lap - B * (e ** 3 - e ** 2); M = (hh.clamp(max=.16) ** 3 / (3 * MU)) * inside
            mx = .5 * (M + torch.roll(M, -1, 1)); my = .5 * (M + torch.roll(M, -1, 0)); fx = mx * (torch.roll(P, -1, 1) - P) / dx; fy = my * (torch.roll(P, -1, 0) - P) / dx; N_ = (fx - torch.roll(fx, 1, 1) + fy - torch.roll(fy, 1, 0)) / dx
            a = float(M.max()) * SIG * .5 if s % 20 == 0 else a; L = a * K2 * K2; h = torch.fft.irfft2((fh + dt * torch.fft.rfft2(N_ + src - drain) + dt * L * fh) / (1 + dt * L), s=(n, n)).clamp(min=HS * .5)
            if s % 20 == 0:                                                   # a bead that hangs lower than it can carry lets go
                top = (h == F.max_pool2d(h[None, None], 41, 1, 20)[0, 0]) & (h > .30); i = torch.nonzero(top); drain = torch.zeros_like(h); now = []
                for y_, x_ in i.tolist():
                    hm = float(h[y_, x_]); px, py = float(g[x_]), float(g[y_]); w = torch.exp(-((T(X) - px) ** 2 + (T(Y) - py) ** 2) / (2 * .09 ** 2)); Q = 9. * (hm - .30) * 1.3; drain = drain + w * Q / (float(w.sum()) * dx * dx); now.append((px, py, Q, hm))
        frames.append(h.half().cpu().numpy()); path.append(now)
        if f % 15 == 0: print('%.2f s  highest %.3f  wet %.2f cm3  strands %s  %.0f s' % (t, float(h.max()), float(((h - HS) * inside).sum()) * dx * dx, ['%.1f,%.1f %.2f' % (a, b, q_) for a, b, q_, _ in now], time.time() - t0), flush=True)
    m = max(map(len, path)) or 1; J = np.zeros((len(path), m, 4), 'f4')
    for i, p in enumerate(path): J[i, :len(p)] = p if p else J[i, :0]
    np.savez(out, h=np.stack(frames), strands=J, holes=H, fps=fps)


if __name__ == '__main__': solve(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 3., int(sys.argv[3]) if len(sys.argv) > 3 else 30)
