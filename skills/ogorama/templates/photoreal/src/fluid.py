"""Air that behaves like air. Steam from the pipes and the bonnet and powder from the tyres are carried by a real flow, solved on the graphics card:
advect with a corrected back-trace, add heat and gravity, take out whatever would squeeze the air (in frequency space, the ground being a mirror).
python fluid.py <rear|over|run> <out dir> [first:last]   needs torch; writes one half-float box a frame, vdb.py turns them into volumes"""
import sys, os, math, time, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from timing import *
FX, RX = 1.45, -1.40; dev = 'cuda' if torch.cuda.is_available() else 'cpu'
#            the box in metres, cell, frames, steps a frame, how long steam lasts, how strongly heat lifts
BOX = dict(rear=dict(lo=(-6.4, -2.3, 0), hi=(-1.36, 2.5, 2.56), h=.020, frames=(60, 276), sub=5, keep=3.6, lift=1.9),
           over=dict(lo=(-5.6, -2.4, 0), hi=(.4, 2.4, 3.36), h=.026, frames=(64, 222), sub=5, keep=6., lift=6.5, cool=3.2, wind=(.18, -.22)),      # hardly any wind, from behind: the exhaust climbs behind the car and leans over the roof
           run=dict(lo=(-5.2, -2.6, 0), hi=(12.0, 3.0, 2.8), h=.040, frames=(258, 360), sub=5, keep=3.4, lift=.9))


class Flow:
    def __init__(s, lo, hi, h, keep, lift, mirror=True, wind=(-.10, .12), **_):
        s.h, s.keep, s.lift, s.mirror = h, keep, lift, mirror; s.lo = np.array(lo, float); n = [int(round((b - a) / h / 8)) * 8 for a, b in zip(lo, hi)]; s.n = n; X, Y, Z = n; T = lambda a: torch.as_tensor(a, dtype=torch.float32, device=dev)
        s.z, s.y, s.x = torch.meshgrid(*[T(s.lo[i] + (np.arange(n[i]) + .5) * h) for i in (2, 1, 0)], indexing='ij'); s.q = torch.zeros((5, Z, Y, X), device=dev); s.wind = T([*wind, 0]); s.q[:3] = s.wind[:, None, None, None]      # u, v, w, heat, density
        k = [torch.fft.fftfreq(m, device=dev) * m * 2 * math.pi / (m * h) for m in ((2 * Z if mirror else Z), Y)] + [torch.fft.rfftfreq(X, device=dev) * 2 * math.pi / h]; s.K = torch.meshgrid(*k, indexing='ij'); s.K2 = sum(a * a for a in s.K); s.K2[0, 0, 0] = 1
        e = lambda m, lowwall=False: T(np.clip(np.minimum(np.full(m, 9.) if lowwall else np.arange(m) + .5, m - .5 - np.arange(m)) / 8, 0, 1)); s.edge = e(Z, True)[:, None, None] * e(Y)[None, :, None] * e(X)[None, None]; s.g = torch.stack(torch.meshgrid(*[torch.linspace(-1 + 1 / m, 1 - 1 / m, m, device=dev) for m in (Z, Y, X)], indexing='ij')[::-1], -1); s.unit = T([2 / X, 2 / Y, 2 / Z]); s.rng = torch.Generator(device=dev).manual_seed(5)
        def cloudy(c, *sizes):                                   # soft noise of several sizes, about -2..2
            o = 0
            for k in sizes:
                v = torch.randn((1, c, Z, Y, X), device=dev, generator=s.rng)
                for _ in range(2): v = F.avg_pool3d(v, k, 1, k // 2)
                o = o + v / v.std()
            return (o / o.std())[0]
        s.fuzz = cloudy(4, 3, 7); s.now = s.fuzz; s.q[:3] += .14 * cloudy(3, 13)      # no jet leaves its pipe smooth, and no air stands quite still

    def ragged(s, t, speed): s.now = torch.roll(s.fuzz, (int(t * 3.1 / s.h), int(t * 1.7 / s.h), -int(t * speed / s.h)), (1, 2, 3))

    def carry(s, q, u, dt): return F.grid_sample(q[None], (s.g - u.permute(1, 2, 3, 0) * (dt / s.h) * s.unit)[None], mode='bilinear', padding_mode='border', align_corners=False)[0]
    def advect(s, dt): q, u = s.q, s.q[:3]; a = s.carry(q, u, dt); b = s.carry(a, u, -dt); c = a + .5 * (q - b); m = lambda v: F.max_pool3d(v[None], 3, 1, 1)[0]; s.q = torch.minimum(torch.maximum(c, -m(-a)), m(a))

    def swirl(s, eps, dt):
        """Puts back the small eddies the grid eats."""
        u = s.q[:3]; d = lambda v, ax: (torch.roll(v, -1, ax) - torch.roll(v, 1, ax)) / (2 * s.h); w = torch.stack([d(u[2], 1) - d(u[1], 0), d(u[0], 0) - d(u[2], 2), d(u[1], 2) - d(u[0], 1)]); m = w.norm(dim=0); g = torch.stack([d(m, 2), d(m, 1), d(m, 0)]); g /= g.norm(dim=0, keepdim=True) + 1e-4; s.q[:3] += eps * s.h * dt * torch.cross(g, w, dim=0) * s.edge

    def press(s):
        u = s.q[:3]
        if s.mirror: u = torch.cat([torch.stack([u[0], u[1], u[2]]), torch.stack([u[0].flip(0), u[1].flip(0), -u[2].flip(0)])], 1)
        f = torch.fft.rfftn(u, dim=(1, 2, 3)); kz, ky, kx = s.K; p = (f[0] * kx + f[1] * ky + f[2] * kz) / s.K2; f = torch.stack([f[0] - p * kx, f[1] - p * ky, f[2] - p * kz]); s.q[:3] = torch.fft.irfftn(f, s=u.shape[1:], dim=(1, 2, 3))[:, :s.n[2]]

    def blob(s, at, r, flat=(1, 1, 1)): return torch.clamp(1.5 - torch.sqrt(((s.x - at[0]) / flat[0]) ** 2 + ((s.y - at[1]) / flat[1]) ** 2 + ((s.z - at[2]) / flat[2]) ** 2) / r, 0, 1)
    def blow(s, w, v, dens, heat, dt, rate=60.):
        a = (w * min(1., rate * dt) * (.45 + 1.0 * s.now[3]).clamp(0, 1.6))[None].clamp(max=1); q = .60 * math.sqrt(sum(float(k) ** 2 for k in v)); s.q[:3] += (torch.as_tensor(v, dtype=torch.float32, device=dev)[:, None, None, None] + q * s.now[:3] - s.q[:3]) * a; s.q[4] += (dens - s.q[4]).clamp(min=0) * a[0]; s.q[3] += (heat - s.q[3]) * a[0]
    def solid(s, m, v=0.): s.q[:3] *= 1 - m; s.q[0] += m * v; s.q[3:] *= 1 - m


def feed(s, kind, t, dt, r):
    s.ragged(t, 2.5 if kind == 'rear' else 1.); p, x0 = float(push(t)), float(way(t)); vx = (float(way(t + .01)) - float(way(t - .01))) / .02; j = lambda a: float(r.normal(0, a))
    if t > FIRE:
        for i, y in enumerate((.455, .585, -.455, -.585)):
            b = .62 + .38 * math.sin(2 * math.pi * 9.3 * t + i * 1.7); v = ((1.1 + 10. * p) * b + (9.5, 6., 7.5, 10.5)[i] * math.exp(-(t - FIRE) / .11)) * min(1, (t - FIRE) / .02); s.blow(s.blob((-2.30 + x0, y, .322), max(.046, s.h * 1.1), (1.6, 1, 1)), (-v + vx, j(.22) * v, (.05 + j(.19)) * v), .55 + .45 * min(1, p * 2), 1., dt)
    k = .17 * np.clip(torch.abs(s.y).cpu().numpy()[0, :, 0] / .95, 0, 1) ** 2.4; back = torch.as_tensor(-2.31 + k + x0, dtype=torch.float32, device=dev)[None, :, None]; m = torch.sigmoid((s.x - back) / (.5 * s.h)) * torch.sigmoid((2.3 + x0 - s.x) / (.5 * s.h)) * (s.y.abs() < .92) * (s.z > .20) * (s.z < torch.where(s.x - x0 > .9, .90, torch.where(s.x - x0 < -1.5, 1.04, 1.30))); s.solid(m, vx)


def main(kind, out, first=None, last=None):
    c = BOX[kind]; os.makedirs(out, exist_ok=True); s = Flow(**c); a, b = c['frames']; b = min(b, last or b); dt = 1 / FPS / c['sub']; r = np.random.default_rng(8); t0 = time.time(); print(kind, s.n, '%.1fM cells' % (np.prod(s.n) / 1e6), flush=True)
    for f in range(a, b):
        for k in range(c['sub']):
            t = (f - 1 + (k + 1) / c['sub']) / FPS; feed(s, kind, t, dt, r); s.q[2] += (s.lift * s.q[3] * (s.q[4] > .002) - 0.) * dt; s.swirl(2.2, dt); s.press(); s.advect(dt); s.q[:3] = s.wind[:, None, None, None] + (s.q[:3] - s.wind[:, None, None, None]) * (s.edge * (1 - .10 * dt)); s.q[3] *= math.exp(-dt / c.get('cool', 1.6)); s.q[4] = (s.q[4] * math.exp(-dt / c['keep']) - .004 * dt).clamp(min=0) * s.edge
        if first and f < first: continue
        d = s.q[4]; m = d > .003
        if m.any(): i = [torch.where(m.any(-1).any(-1))[0], torch.where(m.any(-1).any(0))[0], torch.where(m.any(0).any(0))[0]]; w = [(int(q[0]), int(q[-1]) + 1) for q in i]; np.savez('%s/%s-%04d.npz' % (out, kind, f), d=d[w[0][0]:w[0][1], w[1][0]:w[1][1], w[2][0]:w[2][1]].half().cpu().numpy(), lo=s.lo + np.array([w[2][0], w[1][0], w[0][0]]) * s.h, h=s.h)
        if f % 30 == 0 or f == b - 1: print('%s %d  max speed %.1f  dens %.2f  %.0f s' % (kind, f, float(s.q[:3].abs().max()), float(d.max()), time.time() - t0), flush=True)
    print('FLUID OK', kind, flush=True)


if __name__ == '__main__': w = [int(q) for q in sys.argv[3].split(':')] if len(sys.argv) > 3 else (None, None); main(sys.argv[1], sys.argv[2], *w)
