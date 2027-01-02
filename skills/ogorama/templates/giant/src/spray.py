"""What is light enough to fly: powder in the air, clumps of snow, drops, crumbs of ice, and the waves in the hole. cache/spray/0021.npz and on, cache/sea.npy
   Only what moves throws anything: the amounts come from the speeds and the blows in cache/fall.npz and cache/pose.npz."""
import os, shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import fft
from scipy.ndimage import map_coordinates, gaussian_filter
import ice, shot as S
from noise3 import fbm

R = np.random.default_rng(9); LO = np.array([-13., -12., -1.]); CELL = .25; SHAPE = np.array([104, 96, 64]); FINE = .125; SUB = 3; DT = 1 / S.FPS / SUB; WATER = -S.ICE["water"]; HALF = ice.HALF
POOL = ThreadPoolExecutor(8); SWIRL = 48, 8                             # the swirls too small for the air's grid: one block of them that repeats, points a side and how many points a metre


def read(g, at, mode):
    """The three fields of g at points, in threads: the points are cut into runs, and each run fills its own part of the answer."""
    out = np.empty((len(at), 3), np.float32); at = np.float32(at).T; cuts = np.linspace(0, len(out), min(8, len(out) // 4000 + 1) + 1).astype(int)
    def part(a, b, k): out[a:b, k] = map_coordinates(g[k], at[:, a:b], order=1, mode=mode, output=np.float32)
    list(POOL.map(lambda j: part(*j), [(a, b, k) for a, b in zip(cuts, cuts[1:]) for k in range(3)])); return out


sample = lambda g, p: read(g, (p - LO) / CELL - .5, "nearest")


def swirls():
    """Smooth noise that meets itself at the edges, as strong at every point as fbm is."""
    n = SWIRL[0]; k = np.sqrt(sum(a ** 2 for a in np.meshgrid(*[fft.fftfreq(n) * n] * 3, indexing="ij"))); w = np.where((k >= 5) & (k < n / 3), np.maximum(k, 1) ** -2.3, 0); g = np.stack([fft.ifftn(fft.fftn(R.normal(size=(n, n, n))) * w).real for _ in range(3)]); return np.float32(g / g.std((1, 2, 3), keepdims=True) * .26)


class Air:
    """Air that is pushed by what goes through it, and cannot be squeezed."""
    def __init__(s): s.u = np.zeros((3, *SHAPE), np.float32); k = np.meshgrid(*[fft.fftfreq(n) * 2 * np.pi for n in SHAPE[:2]], fft.rfftfreq(SHAPE[2]) * 2 * np.pi, indexing="ij"); s.k = np.array([np.sin(a) for a in k], np.float32); s.kk = (s.k ** 2).sum(0); s.kk[s.kk < 1e-9] = 1; s.P = np.stack(np.meshgrid(*[(np.arange(n) + .5) * CELL + l for n, l in zip(SHAPE, LO)], indexing="ij"), -1).astype(np.float32)
    def step(s, push):
        q = s.P.reshape(-1, 3); back = q - DT * s.u.reshape(3, -1).T; s.u = np.float32(sample(s.u, back).T.reshape(3, *SHAPE)) * .992
        for a, b, ra, rb, va, vb in push:
            lo = np.clip(((np.minimum(a, b) - max(ra, rb) - .3 - LO) / CELL).astype(int), 0, SHAPE); hi = np.clip(((np.maximum(a, b) + max(ra, rb) + .3 - LO) / CELL).astype(int) + 1, 0, SHAPE)
            if (hi <= lo).any(): continue
            w = tuple(slice(i, j) for i, j in zip(lo, hi)); p = s.P[w]; ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1)[..., None]; d = np.linalg.norm(p - a - t * ab, axis=-1); m = np.clip((ra + (rb - ra) * t[..., 0] - d) / CELL + 1, 0, 1); s.u[(slice(None), *w)] = s.u[(slice(None), *w)] * (1 - m) + m * np.moveaxis(va * (1 - t) + vb * t, -1, 0)
        s.u[2][s.P[..., 2] < 0] = 0; U = fft.rfftn(s.u, axes=(1, 2, 3), workers=-1); U -= s.k * (s.k * U).sum(0) / s.kk; s.u = fft.irfftn(U, s=tuple(SHAPE), axes=(1, 2, 3), workers=-1).astype(np.float32)


def on_cone(a, b, ra, rb, n):
    t = R.uniform(0, 1, n)[:, None]; d = R.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); return a + (b - a) * t + d * (ra + (rb - ra) * t), t


OUT = ThreadPoolExecutor(4)                                             # frames are written while the next are worked out


def save(f, dust, fade, rest):
    """The powder of a frame as a block of densities. Where very much of it is together more makes it no whiter."""
    box = (SHAPE * CELL / FINE).astype(int); ix = np.int32((dust - LO) / FINE); k = ((ix >= 0) & (ix < box)).all(1); rho = np.bincount(np.ravel_multi_index(ix[k].T, box), fade[k], box.prod()).reshape(box).astype(np.float32); rho = gaussian_filter(rho, .75); most = rho.max(); rho = 60 * (1 - np.exp(-rho / 60)); rho[rho < .02] = 0
    np.savez("cache/spray/%04d.npz" % f, rho=np.float16(rho), **rest); return most


def main():
    shutil.rmtree("cache/spray", ignore_errors=True); os.makedirs("cache/spray"); D = np.load("cache/fall.npz"); X = D["x"].astype(float); I = np.load("cache/ice.npz"); away = I["away"]; start = I["start"]; A, B, ra, rb = ice.limbs(); N = S.LAST; n = X.shape[1]
    size = np.array([np.sqrt(abs(np.cross(np.c_[r, r[:, :1] * 0], np.c_[np.roll(r, -1, 0), r[:, :1] * 0])[:, 2].sum()) / 2) for r in np.split(I["ring"], start[1:-1])]) * np.minimum(1, np.ptp(I["deep"], axis=1) / ice.T * 1.4); dry = lambda p: ice.map_coordinates(away, ((p[:, :2] + HALF) / ice.CELL - .5).T, order=1, mode="nearest")
    V = np.diff(X, axis=0, prepend=X[:1]) * S.FPS; jolt = np.linalg.norm(np.diff(V, axis=0, prepend=V[:1]), axis=2); seams = I["ring"]; patchy = fbm(np.float32(np.c_[seams * .7, seams[:, :1] * 0]), 3) / .26; air = Air(); curl = swirls(); dust = np.zeros((0, 3)); age = np.zeros(0); life = np.zeros(0)
    G = {k: dict(p=np.zeros((0, 3)), v=np.zeros((0, 3)), r=np.zeros(0), s=np.zeros(0)) for k in ("snow", "drop", "crumb")}; fall = dict(snow=5., drop=8.5, crumb=16.)
    def add(k, p, v, r): g = G[k]; g["p"] = np.concatenate([g["p"], p]); g["v"] = np.concatenate([g["v"], v]); g["r"] = np.concatenate([g["r"], r]); g["s"] = np.concatenate([g["s"], R.uniform(0, 1000, len(p))])
    def puff(p, long): nonlocal dust, age, life; dust = np.concatenate([dust, p]); age = np.concatenate([age, np.zeros(len(p))]); life = np.concatenate([life, long * R.uniform(.5, 1.5, len(p))])
    gs = np.linspace(-HALF + 2, HALF - 2, 260); dx = gs[1] - gs[0]; GX, GY = np.meshgrid(gs, gs, indexing="ij"); q = np.c_[GX.ravel(), GY.ravel()]; open_ = (dry(q) < .15).reshape(GX.shape); z = np.zeros(GX.shape); zv = z.copy(); sea = []; late = []
    for f in range(1, N + 1):
        i, h = f - 1, max(f - 2, 0); va, vb = (A[i] - A[h]) * S.FPS, (B[i] - B[h]) * S.FPS
        if f >= S.BLOWS[0][0]:
            # snow off every piece that is struck or lands; crumbs from the breaks
            hitp = np.where((jolt[i] > 1.2) & (X[i, :, 2] < 6))[0]
            for k in hitp:
                e = min(jolt[i, k], 12.) * size[k]; m = int(420 * e); d = R.normal(size=(m, 3)) * size[k] * .5; puff(X[i, k] + d * (1, 1, .5) + (0, 0, .15), 1.5); m = R.poisson(2.2 * e); add("snow", X[i, k] + R.normal(size=(m, 3)) * size[k] * .4, V[i, k] * .7 + R.normal(size=(m, 3)) * (.5 + .12 * e), R.uniform(.008, .03, m)); m = R.poisson(1.3 * e); add("crumb", X[i, k] + R.normal(size=(m, 3)) * size[k] * .4, V[i, k] * .8 + R.normal(size=(m, 3)) * (.6 + .16 * e), .02 + .10 * R.uniform(size=m) ** 3)
            for at, reach in S.BLOWS:                                   # each blow lifts what lay on the ice, at the cracks first
                if 0 <= f - at < 4: m = 26000; c = seams[np.linalg.norm(seams + 1.1 * patchy[:, None], axis=1) < reach * .85]; c = c[R.choice(len(c), m, p=(lambda w: w / w.sum())(np.exp(3.2 * patchy[np.linalg.norm(seams + 1.1 * patchy[:, None], axis=1) < reach * .85])))]; puff(np.c_[c + R.normal(size=(m, 2)) * .07, R.exponential(.055 * (f - at + 1), m)], 1.1); m = 500; a = R.uniform(0, 6.283, m); r = reach * .8 * R.uniform(size=m) ** .7; add("snow", np.c_[np.cos(a) * r, np.sin(a) * r, r * 0 + .03], np.c_[np.cos(a), np.sin(a), a * 0 + R.uniform(1, 4.5, m)] * R.uniform(.3, 1.1, m)[:, None], R.uniform(.008, .025, m))
            for l in range(len(A[i])):                                  # the limbs: they bring water up, and it runs off them
                lo, hi = min(A[i, l, 2] - ra[l], B[i, l, 2] - rb[l]), max(A[i, l, 2] + ra[l], B[i, l, 2] + rb[l]); sp = np.linalg.norm(va[l] + vb[l]) / 2
                if hi < 0: continue
                if lo < WATER < hi and sp > .8: m = int(min(90 * sp, 900) * max(ra[l], .3)); p, t = on_cone(A[i, l], B[i, l], ra[l], rb[l], m * 4); w = (np.abs(p[:, 2] - WATER) < .8) & (dry(p) < 0); p, t = p[w][:m], t[w][:m]; add("drop", np.c_[p[:, :2], p[:, 2] * 0 + WATER + .05], (va[l] * (1 - t) + vb[l] * t) * R.uniform(.25, .9, (len(p), 1)) + R.normal(size=(len(p), 3)) * (.25 * sp + .4) + (0, 0, .25 * sp), R.uniform(.006, .026, len(p)))
                since = f - 1 - max([g for g in range(f) if min(A[g, l, 2], B[g, l, 2]) < WATER], default=0); m = R.poisson(130 * max(ra[l], .25) * np.exp(-since / 40)); p, t = on_cone(A[i, l], B[i, l], ra[l], rb[l], m); w = p[:, 2] > 0; add("drop", p[w], (va[l] * (1 - t) + vb[l] * t)[w] * .95 + R.normal(size=(w.sum(), 3)) * .15, R.uniform(.006, .02, w.sum())); m = int(22 * sp * ra[l]); p, _ = on_cone(A[i, l], B[i, l], ra[l], rb[l], m); puff(p[p[:, 2] > .2], .9)
            for at, l in zip(ice.rig.HITS, ("right", "left")):
                if 0 <= f - at < 3: c = np.load("cache/pose.npz")[l + "_hand"][i]; c = (c @ (0, 2.6 * S.SIZE, 0, 1))[:3]; m = 45000; a = R.uniform(0, 6.283, m); r = R.uniform(.3, 2.2, m) * S.SIZE; puff(np.c_[c[0] + np.cos(a) * r, c[1] + np.sin(a) * r, R.uniform(0, .12 * (f - at + 1), m)], 1.6); m = 900; a = R.uniform(0, 6.283, m); add("snow", np.c_[c[0] + np.cos(a), c[1] + np.sin(a), a * 0 + .05], np.c_[np.cos(a) * 3.2, np.sin(a) * 3.2, R.uniform(.5, 3.5, m)] * R.uniform(.3, 1.3, (m, 1)), R.uniform(.008, .03, m))
        for s in range(SUB):
            u = (s + 1) / SUB; push = [(A[h, l] * (1 - u) + A[i, l] * u, B[h, l] * (1 - u) + B[i, l] * u, ra[l], rb[l], va[l], vb[l]) for l in range(len(A[i]))]; fast = np.where(np.linalg.norm(V[i], axis=1) > 1.5)[0]; push += [(X[h, k] * (1 - u) + X[i, k] * u, X[h, k] * (1 - u) + X[i, k] * u + (0, 0, .01), size[k] * .55, size[k] * .55, V[i, k], V[i, k]) for k in fast]
            for at in ice.rig.HITS:                                     # the hand pushes the air out from under itself
                if 0 <= f - at < 2: l = 0 if at == ice.rig.HITS[0] else 1; c = np.load("cache/pose.npz")[("right", "left")[l] + "_hand"][i]; c = (c @ (0, 2.6 * S.SIZE, 0, 1))[:3]; d = air.P - c; r = np.linalg.norm(d[..., :2], axis=-1); m = np.exp(-(r / 1.8) ** 2) * (air.P[..., 2] < .8) * (air.P[..., 2] > 0); air.u[0] += m * d[..., 0] * 1.3; air.u[1] += m * d[..., 1] * 1.3
            air.step(push)
            if len(dust): w = sample(air.u, dust); w += .55 * read(curl, dust * SWIRL[1] + f * .2, "grid-wrap") * np.minimum(.3 + np.linalg.norm(w, axis=1, keepdims=True), 2.2); dust = dust + DT * (w - (0, 0, .35)); dust[:, 2] = np.maximum(dust[:, 2], .02); age += DT; k = age < life; dust, age, life = dust[k], age[k], life[k]
            for k, g in G.items():
                if not len(g["p"]): continue
                w = sample(air.u, g["p"]); rel = g["v"] - w; drag = 9.81 / (fall[k] * (g["r"] / .02) ** .5) ** 2; g["v"] = g["v"] + DT * (-rel * np.minimum(drag * np.linalg.norm(rel, axis=1), 20)[:, None] - (0, 0, 9.81)); g["p"] = g["p"] + DT * g["v"]; low = g["p"][:, 2] < np.where(dry(g["p"]) < 0, WATER, 0) + g["r"] * .5
                if k == "crumb": g["p"][low, 2] = (np.where(dry(g["p"]) < 0, WATER, 0) + g["r"] * .5)[low]; g["v"][low] *= (.86, .86, -.18); g["v"][low & (np.abs(g["v"][:, 2]) < .4), 2] = 0
                else:
                    for a in g: g[a] = g[a][~low]
        for _ in range(8):                                              # waves: what goes in or out pushes the water before it
            dt = 1 / S.FPS / 8; lap = -4 * z
            for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): nb = np.roll(z, d, ax); lap += np.where(np.roll(open_, d, ax), nb, z)
            zv += dt * (2.6 ** 2 * lap / dx ** 2 - .9 * zv); z += dt * zv * open_
        for l in range(len(A[i])):
            for c, r, w in ((A[i, l], ra[l], va[l]), (B[i, l], rb[l], vb[l])):
                if abs(c[2] - WATER) < r + .4: z += .010 * np.clip(w[2] + .35 * np.linalg.norm(w[:2]), -6, 6) * np.exp(-((GX - c[0]) ** 2 + (GY - c[1]) ** 2) / (r + .2) ** 2) * open_
        for k in np.where((np.abs(X[i, :, 2] - WATER) < .5) & (np.abs(V[i, :, 2]) > .5))[0]: z += .012 * np.clip(V[i, k, 2], -5, 5) * np.exp(-((GX - X[i, k, 0]) ** 2 + (GY - X[i, k, 1]) ** 2) / (size[k] * .7) ** 2) * open_
        z -= z[open_].mean() * open_; z = np.clip(z, -.7, .7); sea.append(np.float32(gaussian_filter(z, .8)))
        fade = np.clip(age / .08, .25, 1) * np.clip((1 - age / np.maximum(life, 1e-6)) * 1.6, 0, 1); late.append(OUT.submit(save, f, dust, fade, {a + "_" + b: np.float32(g[b]) for a, g in G.items() for b in g}))
        if f % 15 == 0: print(f"frame {f}: {len(dust)} specks, {len(G['snow']['p'])} snow, {len(G['drop']['p'])} drops, {len(G['crumb']['p'])} crumbs, air {np.abs(air.u).max():.0f} m/s, waves {np.abs(z).max():.2f} m", flush=True)
    most = max(t.result() for t in late); np.save("cache/sea.npy", np.array(sea)); print(f"SPRAY thickest {most:.0f}")


if __name__ == "__main__": main()
