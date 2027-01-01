"""Steam over a cup: water leaves the hot skin, cools in the room and shows; warm air lifts it, its own eddies curl it. Solved on the graphics card. Centimetres.
python air.py <out dir> [first:last]   one half-float box a frame, vdb.py turns them into volumes"""
import sys, os, math, time, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from bars import *
dev = 'cuda' if torch.cuda.is_available() else 'cpu'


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


def main(out, frames=75, warm=3.2, sub=3):
    """Two seconds unseen, so the plume already stands; then the shot."""
    os.makedirs(out, exist_ok=True); s = Flow((-9.6, -9.6, 3.2), (9.6, 9.6, 28.8), .16, 2.6, 260., wind=(1.2, .8)); s.q[:3] *= 12.; dt = SPEED['morning'] / FPS / sub; t = -warm; t0 = time.time(); R = torch.sqrt(s.x ** 2 + s.y ** 2); cupw = torch.sigmoid((2.3 - R) / .12); wall = ((R > 2.42) & (R < 2.75) & (s.z < 5.6)).float(); f = 0; r = np.random.default_rng(3); k = 0; L0 = 3.62
    lump = lambda c: (lambda v: v / v.std())(F.interpolate(torch.randn((1, 1, c, 9, 9), device=dev, generator=s.rng), size=(64, s.n[1], s.n[0]), mode='trilinear', align_corners=True)[0, 0]); slow = lump(12)      # the skin gives off its steam in patches that wander
    while f < frames:
        t += dt; k += 1; s.ragged(t + warm, 5.); w_ = ((t + warm) * 6.) % 63; i0 = int(w_); big = (slow[i0] * (1 - w_ + i0) + slow[min(i0 + 1, 63)] * (w_ - i0))[None]; a = (cupw * torch.exp(-((s.z - L0 - .25) / .30) ** 2) * (s.z > L0) * (.34 + .26 * big + .22 * s.now[3]).clamp(0, 1.2))[None] * min(1., 16. * dt); s.q[4] += (1. - s.q[4]).clamp(min=0) * a[0]; s.q[3] += (1. - s.q[3]) * a[0] * .8; s.q[:2] += 5. * s.now[:2] * a; s.q[2] += s.lift * s.q[3] * dt; s.solid(wall); s.swirl(3.2, dt); s.press(); s.advect(dt); sway = torch.tensor([1.2 + 2.2 * math.sin(t * 1.7), .8 + 1.8 * math.sin(t * 1.1 + 1), 0.], device=dev)[:, None, None, None]; s.q[:3] = sway + (s.q[:3] - sway) * (s.edge * .06 + .94) * (1 - .25 * dt); s.q[3] *= math.exp(-dt / 1.5); s.q[4] = (s.q[4] * math.exp(-dt / (s.keep)) - .030 * dt).clamp(min=0) * s.edge
        if t < 0 or k % sub: continue
        d = s.q[4]; np.savez('%s/cup-%04d.npz' % (out, f), d=d.half().cpu().numpy(), lo=s.lo, h=s.h); f += 1
        if f % 15 == 1: print('%d  rises %.0f cm/s  dens %.2f  %.0f s' % (f, float(s.q[2].max()), float(d.max()), time.time() - t0), flush=True)
        if f == 30: im = d.sum(1).cpu().numpy()[::-1]; import cv2; cv2.imwrite(out + '/../air.jpg', cv2.resize(np.clip(im / 9 * 255, 0, 255).astype('u1'), None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC))
    print('AIR OK')


if __name__ == '__main__': main(sys.argv[1])
