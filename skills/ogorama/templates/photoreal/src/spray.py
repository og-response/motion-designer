"""Snow torn up by the tyres. Snow doesn't smoke: a tyre throws grains and clods off its tread along the tangent, the air stops the small ones first,
and all of it falls back. Every grain is followed by itself, on the graphics chip. python spray.py <out dir> [first:last]"""
import sys, os, math, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from timing import *
dev = 'cuda' if torch.cuda.is_available() else 'cpu'; HERE = os.path.dirname(os.path.abspath(__file__)); G = torch.Generator(device=dev).manual_seed(11)
R, RX, FX, SIDE, HALF, SUB, SHARD = .356, -1.40, 1.45, .823, .135, 4, 56      # tyre, axles, half a tread, steps a frame, grains in a clod
FIRST = CUTS[2] - 2; RATE, CLODS = 1300000, 1100                 # grains and clods a second from one tyre at full slip
U = lambda *n: torch.rand(n, device=dev, generator=G); W = lambda *n: torch.randn(n, device=dev, generator=G)
terminal = lambda r: 3.2 * torch.sqrt(r / .001)                    # how fast a grain of this radius falls when the air holds it: 1.4 m/s for dust, 14 for a clod


def gust(t, i):
    """A tyre doesn't pour snow, it tears it off in bites."""
    return max(.12, .80 + .42 * math.sin(2 * math.pi * 4.3 * t + 2.1 * i) + .38 * math.sin(2 * math.pi * 7.9 * t + 1 + 4 * i) + .25 * math.sin(2 * math.pi * 13.1 * t + 3 * i))


def speed(t): return (float(way(t + .01)) - float(way(t - .01))) / .02


def leave(n, t, big):
    """n grains off the two driven tyres: where on the tread, how fast, how big."""
    s, x0, vx = float(slip(t)), float(way(t)), speed(t); l, q = gust(t, 0), gust(t, 1); side = torch.where(U(n) < l / (l + q), 1., -1.); a = (torch.abs(W(n)) * .38 + .16 * U(n)).clamp(max=1.10); y = side * SIDE + (U(n) * 2 - 1) * HALF
    k = (.16 + .74 * U(n) ** 1.5) * (.75 if big else 1.); p = torch.stack([RX + x0 - R * torch.sin(a) - .02, y, R - R * torch.cos(a) + .055 + .03 * U(n)], 1); v = torch.stack([vx - s * k * torch.cos(a), W(n) * s * .045 + side * s * .05 * U(n) + ((y - side * SIDE) * side / HALF).clamp(min=-.3) * side * s * .22 * U(n), s * k * torch.sin(a) + torch.abs(W(n)) * .5], 1); return p, v


LIP, NOSE = .118, 2.40                                             # how low the splitter hangs, how far ahead of the middle it reaches


def plough(n, t, H):
    """Snow moves only where something already touches it: under the splitter where it stands higher than that, and at the foot of the front tyres.
    It gets less speed than the car has, so none of it runs ahead of the nose. H gives the height of the untouched snow."""
    x0, vx = float(way(t)), speed(t); y = (U(n) * 2 - 1) * .92; tyre = U(n) < .5; g = torch.where(U(n) < .5, 1., -1.); y = torch.where(tyre, g * (SIDE + HALF * (2 * U(n) - 1)), y); side = torch.sign(y); x = torch.where(tyre, FX + x0 + .08 + .14 * U(n), x0 + NOSE - .22 * (y / .92) ** 2 - .04 * U(n)); high = H(torch.stack([x, y], 1)); keep = tyre | (U(n) < ((high - LIP) / .06).clamp(0, 1)); p = torch.stack([x, y, torch.where(tyre, .05 + .07 * U(n), LIP + (high - LIP).clamp(min=0) * U(n))], 1)
    k = U(n); v = torch.stack([vx * torch.where(tyre, .05 + .35 * U(n), .15 + .60 * U(n)), side * vx * (.05 + .55 * k ** 1.6), vx * (.04 + .40 * k * U(n) ** .7)], 1); return p[keep], v[keep]


def shake(n, t):
    """The shell jumps with the engine and dry snow slides off the bonnet and the shoulders."""
    x0 = float(way(t)); e = U(n) < .55; side = torch.where(U(n) < .5, 1., -1.); u = U(n); p = torch.stack([x0 + torch.where(e, 2.31 - .55 * (2 * u - 1) ** 2 * .9, -1.6 + 3.8 * u), torch.where(e, .80 * (2 * u - 1), side * (.82 + .12 * U(n))), torch.where(e, .74 + .05 * U(n), .82 + .08 * U(n))], 1); return p, torch.stack([speed(t) + torch.where(e, .55 * U(n), .1 * W(n)), torch.where(e, .08 * W(n), side * .5 * U(n)), .4 * U(n) - .1], 1)


class Snow:
    def __init__(s):
        z = np.load(os.path.join(HERE, '..', 'cache', 'ground.npz')); s.H = torch.as_tensor(z['H'], dtype=torch.float32, device=dev); s.h, s.x0, s.y0 = float(z['h']), float(z['x0']), float(z['y0']); s.p = torch.zeros((0, 3), device=dev); s.v = s.p.clone(); s.u = s.p.clone(); s.r = torch.zeros(0, device=dev); s.lie = torch.zeros((0, 4), device=dev); s.nose = 2.3
        s.cp = s.p.clone(); s.cv = s.p.clone(); s.cr = s.r.clone(); s.cw = s.p.clone(); s.ca = s.p.clone(); s.cs = torch.zeros(0, dtype=torch.long, device=dev); s.hit = s.r.clone(); q = W(40, SHARD, 3); s.shape = q / q.norm(dim=2, keepdim=True) * (U(40, SHARD, 1) ** .45) * (1 + .35 * W(40, 1, 3)).clamp(.45, 1.5)

    def body(s, p, v, x0):
        """The tail of the car is in the way: what hits it drops, the rest leaves under it and past its side."""
        x = p[:, 0] - x0; m = (x < -1.80) & (x > -2.30) & (p[:, 1].abs() < .935 - .55 * ((-1.95 - x).clamp(min=0) / .35) ** 2 * .35) & (p[:, 2] > .235 + .12 * ((-1.95 - x).clamp(min=0) / .35)) & (p[:, 2] < 1.0); v[m] = v[m] * torch.tensor([.10, .25, -.12], device=dev); p[m, 2] -= .03; return m

    def ground(s, p): i = ((p[:, 0] - s.x0) / s.h).long().clamp(0, s.H.shape[0] - 1); j = ((p[:, 1] - s.y0) / s.h).long().clamp(0, s.H.shape[1] - 1); h = s.H[i, j]; return torch.where((p[:, 0] < s.nose) & (p[:, 0] > 1.2) & (p[:, 1].abs() < .92), h.clamp(max=.105), h)      # what the car has been over is pressed

    def air(s, p, t):
        """The jet drags the air along and stirs it: slow swirls of about a foot."""
        a, b, c = p[:, 0], p[:, 1], p[:, 2]; return torch.stack([torch.sin(7.1 * b + 5.3 * t) + torch.cos(9.7 * c - 4.1 * t), torch.sin(6.3 * c + 4.7 * t) + torch.cos(8.1 * a + 3.3 * t), torch.sin(5.9 * a - 6.1 * t) + torch.cos(7.7 * b + 2.9 * t)], 1)

    def step(s, t, dt):
        s.nose = float(way(t)) + 2.3; g, vx = min(1., float(slip(t)) / 20), speed(t); j = max(0., float(rev(t) - rev(t - .10))); j = j * (j > .03); full = g * .5 * (gust(t, 0) + gust(t, 1))
        wave = (max(0., vx - .7) / 8.5) ** 1.6                       # nothing while it stands, little at a walk
        for n, make, size in ((int(2 * RATE * full * dt), lambda n: leave(n, t, False), .00050), (int(900000 * j * dt), lambda n: shake(n, t), .00042), (int(6000000 * wave * dt), lambda n: plough(n, t, s.ground), .00062)):
            if n: p, v = make(n); n = len(p); r = torch.exp(W(n) * .55) * size; s.p = torch.cat([s.p, p + v * dt * U(n, 1)]); s.v = torch.cat([s.v, v]); s.u = torch.cat([s.u, v * .55]); s.r = torch.cat([s.r, r.clamp(.00012, .0024)])
        for n, make in ((2 * CLODS * full, lambda n: leave(n, t, True)), (5000 * j * (g < .05), lambda n: shake(n, t)), (7000 * wave, lambda n: plough(n, t, s.ground))):
            n = int(n * dt + float(U(1)))
            if not n: continue
            p, v = make(n); n = len(p); s.cp = torch.cat([s.cp, p + v * dt * U(n, 1)]); s.cv = torch.cat([s.cv, v]); s.cr = torch.cat([s.cr, .0024 + .019 * U(n) ** 4]); s.cw = torch.cat([s.cw, W(n, 3) * 14]); s.ca = torch.cat([s.ca, U(n, 3) * 6.28]); s.cs = torch.cat([s.cs, (U(n) * 40).long()]); s.hit = torch.cat([s.hit, torch.zeros(n, device=dev)])
        s.u *= math.exp(-dt / .22); w = s.u + s.air(s.p, t) * (.10 + .10 * s.u.norm(dim=1, keepdim=True)); d = s.v - w; k = 9.8 * d.norm(dim=1) / terminal(s.r) ** 2; s.v = w + d / (1 + k * dt)[:, None]; s.v[:, 2] -= 9.8 * dt / (1 + k * dt); s.p += s.v * dt; m = s.body(s.p, s.v, float(way(t))); s.u[m] *= .1
        z = s.ground(s.p); down = s.p[:, 2] < z + s.r; far = (s.p[:, 0] < -7.4) | (s.p[:, 1].abs() > 5); keep = down & ~far & (s.r > .0008) & (U(len(s.r)) < .35); q = s.p[keep].clone(); q[:, 2] = z[keep] + s.r[keep] * .5; s.lie = torch.cat([s.lie, torch.cat([q, s.r[keep, None]], 1)])[-900000:]; m = ~(down | far); s.p, s.v, s.u, s.r = s.p[m], s.v[m], s.u[m], s.r[m]
        if len(s.cr):
            f = s.hit < 2; k = 9.8 * s.cv.norm(dim=1) / terminal(s.cr) ** 2; s.cv = torch.where(f[:, None], s.cv / (1 + k * dt)[:, None], 0 * s.cv); s.cv[:, 2] -= 9.8 * dt * f; s.cp += s.cv * dt; s.body(s.cp, s.cv, float(way(t))); s.ca += s.cw * dt * f[:, None]; z = s.ground(s.cp); b = f & (s.cp[:, 2] < z + s.cr * .5); s.cp[b, 2] = z[b] + s.cr[b] * .5; s.hit += b; s.cv[b] = s.cv[b] * torch.tensor([.45, .45, -.18], device=dev); s.cv[s.hit >= 2] = 0

    def clods(s):
        if not len(s.cr): return s.p[:0], s.v[:0], s.r[:0]
        c, n = torch.cos(s.ca), torch.sin(s.ca); o = 0 * c[:, 0]; i = o + 1; rot = lambda *m: torch.stack(m, 1).reshape(-1, 3, 3); M = rot(c[:, 2], -n[:, 2], o, n[:, 2], c[:, 2], o, o, o, i) @ rot(c[:, 1], o, n[:, 1], o, i, o, -n[:, 1], o, c[:, 1]) @ rot(i, o, o, o, c[:, 0], -n[:, 0], o, n[:, 0], c[:, 0]); q = (M @ s.shape[s.cs].transpose(1, 2)).transpose(1, 2) * s.cr[:, None, None]; e = (.30 * s.cr)[:, None].expand(-1, SHARD); return (s.cp[:, None] + q).reshape(-1, 3), s.cv[:, None].expand(-1, SHARD, 3).reshape(-1, 3), e.reshape(-1)

    def save(s, path):
        P, V, E = s.clods(); p = torch.cat([s.p, P, s.lie[:, :3]]); v = torch.cat([s.v, V, 0 * s.lie[:, :3]]); r = torch.cat([s.r, E, s.lie[:, 3]]); np.savez(path, p=p.cpu().numpy(), v=v.half().cpu().numpy(), r=(r * 1000).half().cpu().numpy()); return len(s.r), len(s.cr), len(s.lie)


if __name__ == '__main__':
    out = sys.argv[1]; a, b = [int(q) for q in sys.argv[2].split(':')] if len(sys.argv) > 2 else (FIRST, N); os.makedirs(out, exist_ok=True); s = Snow(); dt = 1 / FPS / SUB; ph = float(slip(0))
    for f in range(FIRST, b):
        for k in range(SUB): s.step((f - 1 + (k + 1) / SUB) / FPS, dt)
        if f in CUTS: s.lie = s.lie[:0]                            # another lens: what lies on the ground starts afresh only for the count
        if f >= a: n = s.save('%s/%04d.npz' % (out, f), )
        if f % 20 == 0 and f >= a: print(f, 'in the air %d, clods %d, fallen %d' % n, flush=True)
    print('SPRAY OK')
