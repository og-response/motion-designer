"""The ice breaks and everything in it moves: cache/ice.npz (shapes) and cache/fall.npz (where each piece is, frame by frame).
   The sheet is cut into cells that fit each other to the grain of the break. Each then is a solid body: it has weight, floats, is pushed by the
   beast's limbs and by the others, rubs, and lies where it comes to rest. ice.py prints what physics must hold to."""
import os
import numpy as np
from scipy.spatial import Voronoi, cKDTree
from scipy.ndimage import distance_transform_edt, map_coordinates, zoom
import rig, shot as S
from noise3 import value, fbm

T, WATER, HOLE = S.ICE["thick"], -S.ICE["water"], S.ICE["hole"]; G = 9.81; R = np.random.default_rng(5); STEPS = 20; SKIN = .3; DT = 1 / S.FPS / STEPS; RHO = (T + WATER) / T        # ice of this weight floats with its top at 0
CELL = .06; HALF = 16.                                                  # the map of the hole: metres a cell, half its width


def edge(a): return HOLE * (1 + .13 * fbm(np.c_[np.cos(a) * 1.3, np.sin(a) * 1.3, a * 0 + 3.3], 3) / .5 + .05 * np.sin(5 * a + 1))
def grain(p, amount=.11):
    """How far the break wanders at a point: the same for both sides of it, so the pieces fit."""
    return np.stack([fbm(p * (1.9, 1.9, 2.6) + o, 4, .62) for o in (0, 31.7, 77.1)], 1) * (amount * 2.2, amount * 2.2, amount * .5)


def cut():
    """Cells: small where the blow comes, bigger outwards, longer along the ring."""
    pts = []
    while len(pts) < 2600:
        a, r = R.uniform(0, 2 * np.pi), HOLE * 1.7 * R.uniform() ** .5; p = np.array([np.cos(a) * r, np.sin(a) * r]); gap = .24 + .088 * r + .04 * R.normal()
        if not pts or np.min(np.linalg.norm(np.array(pts[-2600:]) - p, axis=1)) > gap: pts.append(p); miss = 0
        else:
            miss += 1
            if miss > 900: break
    pts = np.array(pts); V = Voronoi(pts); out = []
    for i, p in enumerate(pts):
        reg = V.regions[V.point_region[i]]
        if -1 in reg or not reg: continue
        c = V.vertices[reg]; m = c.mean(0); c = c[np.argsort(np.arctan2(*(c - m).T[::-1]))]
        if np.hypot(*m) < edge(np.array([np.arctan2(m[1], m[0])]))[0]: out.append(c)
    return out


def ring(c, step=.13):
    """The outline with points close together. They start at the same end whichever cell they belong to, so neighbours share them."""
    out = []
    for a, b in zip(c, np.roll(c, -1, 0)):
        n = max(int(np.linalg.norm(b - a) / step), 1); t = np.arange(n)[:, None] / n; out.append(a + (b - a) * t if tuple(a) < tuple(b) else b + (a - b) * (1 - t))
    return np.concatenate(out)


def inside(c, p):
    x, y = p.T; r = np.zeros(len(p), bool)
    for a, b in zip(c, np.roll(c, -1, 0)): r ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / np.where(b[1] == a[1], 1e-12, b[1] - a[1]) + a[0])
    return r


def deep(c, p): return np.min([np.abs((b - a)[0] * (p - a)[:, 1] - (b - a)[1] * (p - a)[:, 0]) / max(np.linalg.norm(b - a), 1e-9) for a, b in zip(c, np.roll(c, -1, 0)) if np.linalg.norm(b - a) > 1e-6], 0)


def body(c, hi_, lo_):
    """Weight, balance, points that feel the water, balls that feel the others, corners that feel the ground."""
    lo, hi = c.min(0), c.max(0); T = hi_ - lo_; h = max(min((hi - lo).min() / 7, .2), .05); g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h), lo_ + (np.arange(8) + .5) * T / 8, indexing="ij"), -1).reshape(-1, 3); g = g[inside(c, g[:, :2])]; x, y = c.T; x2, y2 = np.roll(x, -1), np.roll(y, -1); area = abs((x * y2 - x2 * y).sum()) / 2; m = area * T * RHO * 1000; com = g.mean(0); q = g - com; I = m * (np.eye(3) * (q ** 2).sum(1).mean() - q.T @ q / len(q))
    f = g[R.choice(len(g), min(len(g), 48), False)]; f = f - f.mean(0) + com; fine = np.stack(np.meshgrid(np.linspace(*[lo[0], hi[0]], 24), np.linspace(lo[1], hi[1], 24), indexing="ij"), -1).reshape(-1, 2); fine = fine[inside(c, fine)]; d = deep(c, fine); r0 = d.max(); balls = []; left = np.ones(len(fine), bool); r = min(r0, T / 2)
    while left.any() and len(balls) < 14:
        i = np.argmax(np.where(left, d, -1)); ri = min(d[i], T / 2)
        if ri < .45 * r: break
        balls.append((*fine[i], ri)); left &= np.linalg.norm(fine - fine[i], axis=1) > ri * 1.25
    B = []
    for x, y, r in balls:
        n = max(int(np.ceil(T / (2.2 * r))), 1)
        for z in (np.linspace(hi_ - r, lo_ + r, n) if n > 1 else [(hi_ + lo_) / 2]): B.append((x, y, z, r * .97))
    k = np.concatenate([np.c_[c, c[:, :1] * 0 + hi_], np.c_[c, c[:, :1] * 0 + lo_]]); return m, com, np.linalg.inv(I), f - com, np.array(B) - (*com, 0), k - com, area * T


def turned(q, v): u = q[..., 1:]; w = q[..., :1]; c = 2 * np.cross(u, v); return v + w * c + np.cross(u, c)
def times(a, b): w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
def matrix(q): w, x, y, z = np.moveaxis(q, -1, 0); return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(*q.shape[:-1], 3, 3)
def total(i, v, n): return np.stack([np.bincount(i, a, n) for a in v.T], 1)


def limbs():
    """The beast for the ice: every cone's two ends in every frame, with the radii."""
    P = np.load("cache/pose.npz"); a, b, ra, rb = [], [], [], []
    for n, cones in rig.SOLID.items():
        if n not in P.files: continue
        m = P[n]
        for p, q, r, s in cones: a.append(m[:, :3, :3] @ np.array(p) * rig.SIZE + m[:, :3, 3]); b.append(m[:, :3, :3] @ np.array(q) * rig.SIZE + m[:, :3, 3]); ra.append(r * rig.SIZE); rb.append(s * rig.SIZE)
    return np.stack(a, 1), np.stack(b, 1), np.array(ra), np.array(rb)


def main():
    whole = cut(); cells, span = [], []
    for c in whole:
        g = np.linspace(0, 1, 15); p = np.stack(np.meshgrid(c[:, 0].min() + np.ptp(c[:, 0]) * g, c[:, 1].min() + np.ptp(c[:, 1]) * g), -1).reshape(-1, 2); p = p[inside(c, p)]; r = deep(c, p).max(); k = -T * R.uniform(.32, .68); parts = [(0., k), (k, -T)] if r < .42 * T * R.uniform(.8, 1.4) else [(0., -T)]; cells += [c] * len(parts); span += parts
    n = len(cells); made = [body(c, *z) for c, z in zip(cells, span)]; m, com = np.array([b[0] for b in made]), np.array([b[1] for b in made]); Ii = np.array([b[2] for b in made]); many = lambda k: (np.concatenate([b[k] for b in made]), np.repeat(np.arange(n), [len(b[k]) for b in made])); fl, fi = many(3); bl, bi = many(4); br = bl[:, 3]; bl = bl[:, :3]; cr, ci = many(5); vol = np.array([b[6] for b in made]); fv = vol[fi] / np.bincount(fi)[fi]
    k = int(2 * HALF / CELL); ax = (np.arange(k) + .5) * CELL - HALF; X, Y = np.meshgrid(ax, ax, indexing="ij"); grid = np.c_[X.ravel(), Y.ravel()]; hole = np.zeros(k * k, bool)
    for c in whole: w = ((grid > c.min(0)) & (grid < c.max(0))).all(1); hole[w] |= inside(c, grid[w])
    hole = hole.reshape(k, k); away = np.float32(distance_transform_edt(~hole) - distance_transform_edt(hole)) * CELL; away -= np.sign(away) * CELL / 2; gx, gy = np.gradient(away, CELL); look = lambda f, p: map_coordinates(f, ((p[:, :2] + HALF) / CELL - .5).T, order=1, mode="nearest")
    A, B, ra, rb = limbs(); x = com.copy(); q = np.tile([1., 0, 0, 0], (n, 1)); v = np.zeros((n, 3)); w = np.zeros((n, 3)); far = np.hypot(*com[:, :2].T); free = np.full(n, 9999.)
    for f, reach in S.BLOWS: free = np.where(far < reach, np.minimum(free, f + far / 9), free)          # a crack runs fast, but it runs
    free = np.minimum(free, S.BLOWS[-1][0] + 8); keep = [], []; im = 1 / m; built = None; wide = np.array([np.linalg.norm(b[5], axis=1).max() for b in made])
    for f in range(1, S.LAST + 1):
        for s in range(STEPS if f >= free.min() - 1 else 0):
            now = f + s / STEPS; on = now >= free; u = s / STEPS; i0, i1 = f - 1, min(f, S.LAST - 1); a = A[i0] * (1 - u) + A[i1] * u; b = B[i0] * (1 - u) + B[i1] * u; va = (A[i1] - A[i0]) * S.FPS; vb = (B[i1] - B[i0]) * S.FPS; W = np.where(on, im, 0); M = matrix(q); J = M @ Ii @ M.transpose(0, 2, 1) * on[:, None, None]
            k_ = np.where((on & (x[:, 2] - wide < WATER + T / 16))[fi])[0]; wi = fi[k_]; arm = np.einsum("nij,nj->ni", M[wi], fl[k_]); p = x[wi] + arm; wet = np.clip((WATER - p[:, 2]) / (T / 8) + .5, 0, 1); wet[wet > 0] *= look(away, p[wet > 0]) < .3; lift = wet * fv[k_] * 1000; speed = v[wi] + np.cross(w[wi], arm); F = -lift[:, None] * speed * (1.1 + .9 * np.linalg.norm(speed, axis=1, keepdims=True)); F[:, 2] += lift * G
            v += DT * W[:, None] * (total(wi, F, n) - [0, 0, 1] * (m * G)[:, None]); w += DT * np.einsum("nij,nj->ni", J, total(wi, np.cross(arm, F), n)); w *= 1 - .15 * DT; x0, q0 = x.copy(), q.copy(); x = x + DT * v; q = q + .5 * DT * times(np.c_[np.zeros(n), w], q); q /= np.linalg.norm(q, axis=1, keepdims=True); M = matrix(q)
            rb_ = np.einsum("nij,nj->ni", M[bi], bl); c = x[bi] + rb_; hit = []                         # contacts: body, arm, normal, depth, the other body or -1, its arm, what the other's surface does in this step
            if built is None or ((c - built) ** 2).sum(1).max() > (SKIN / 2) ** 2:          # who can meet whom: worked out anew only when something has come far enough to matter
                built = c; pairs = cKDTree(c).query_pairs(2 * br.max() + SKIN, output_type="ndarray").T; pairs = pairs[:, bi[pairs[0]] != bi[pairs[1]]]; pairs = pairs[:, ((c[pairs[0]] - c[pairs[1]]) ** 2).sum(1) < (br[pairs[0]] + br[pairs[1]] + SKIN) ** 2]
            i, j = pairs; ok = on[bi[i]] | on[bi[j]]; i, j = i[ok], j[ok]; d = c[i] - c[j]; L = np.linalg.norm(d, axis=1); dep = br[i] + br[j] - L; ok = dep > 0; i, j, d, L, dep = i[ok], j[ok], d[ok], L[ok], dep[ok]; N = d / np.maximum(L, 1e-9)[:, None]; hit.append((bi[i], rb_[i] - N * br[i, None], N, dep, bi[j], rb_[j] + N * br[j, None], N * 0))
            live = np.where(on[bi])[0]; mid = (a + b) / 2; ab = b - a; reach = np.linalg.norm(ab, axis=1) / 2 + np.maximum(ra, rb); p = c[live]      # every limb against every ball at once: first by the sphere round the limb, then exactly
            l, z = np.nonzero((mid ** 2).sum(1)[:, None] + (p ** 2).sum(1) - 2 * mid @ p.T < (reach[:, None] + br[live]) ** 2); z = live[z]; d = c[z] - a[l]; t = np.clip((d * ab[l]).sum(1) / (ab[l] ** 2).sum(1), 0, 1); d -= t[:, None] * ab[l]; L = np.linalg.norm(d, axis=1); dep = ra[l] + (rb[l] - ra[l]) * t + br[z] - L; ok = dep > 0; l, z, t, d, L, dep = l[ok], z[ok], t[ok, None], d[ok], L[ok], dep[ok]; N = d / np.maximum(L, 1e-9)[:, None]
            if len(z): hit.append((bi[z], rb_[z] - N * br[z, None], N, np.minimum(dep, .12), np.full(len(z), -1), N * 0, DT * (va[l] * (1 - t) + vb[l] * t)))
            out = look(away, c); z = np.where((out > -br) & (c[:, 2] < br) & on[bi])[0]                  # the rim: over it a ball is lifted, under it it is pushed back into the hole
            if len(z): up = br[z] - c[z, 2]; back = out[z] + br[z]; side = (c[z, 2] < -.25) & (back < .5) | (out[z] < 0); N = np.where(side[:, None], -np.c_[look(gx, c[z]), look(gy, c[z]), 0 * up], [0, 0, 1.]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); ok = ~side; z, N, up = z[ok | (c[z, 2] < -.1)], N[ok | (c[z, 2] < -.1)], np.where(side, np.minimum(back, .05), np.minimum(up, .1))[ok | (c[z, 2] < -.1)]; zz = N[:, 2] < .5; hit.append((bi[z][zz], (rb_[z] - N * br[z, None])[zz], N[zz], up[zz], np.full(zz.sum(), -1), N[zz] * 0, N[zz] * 0))
            arm = np.einsum("nij,nj->ni", M[ci], cr); p = x[ci] + arm; z = np.where((p[:, 2] < 0) & (p[:, 2] > -.45) & on[ci])[0]; z = z[look(away, p[z]) > 0]
            if len(z): hit.append((ci[z], arm[z], np.tile([0, 0, 1.], (len(z), 1)), np.minimum(-p[z, 2], .05), np.full(len(z), -1), arm[z] * 0, arm[z] * 0))
            i, r1, N, dep, j, r2, go = [np.concatenate(q_) for q_ in zip(*hit)]
            if len(i):
                two = j >= 0; jj = np.where(two, j, 0); WJ = np.where(two, W[jj], 0); JJ = J[jj] * two[:, None, None]; soft = 1 / np.maximum(np.bincount(i, minlength=n) + np.bincount(jj[two], minlength=n), 1) ** .8; ease = np.minimum(soft[i], np.where(two, soft[jj], 1))
                def give(D, size):                                       # moves both bodies so that the contact points part by size along D
                    a1, a2 = np.cross(r1, D), np.cross(r2, D); k = W[i] + WJ + np.einsum("ni,nij,nj->n", a1, J[i], a1) + np.einsum("ni,nij,nj->n", a2, JJ, a2); P = D * (size / np.maximum(k, 1e-12) * ease)[:, None]; dx = total(i, P * W[i][:, None], n) - total(jj, P * WJ[:, None], n); dw = total(i, np.einsum("nij,nj->ni", J[i], np.cross(r1, P)), n) - total(jj, np.einsum("nij,nj->ni", JJ, np.cross(r2, P)), n); return dx, dw
                old = matrix(q0); want = None
                for _ in range(4):
                    M = matrix(q); step = lambda b_, r: x[b_] + r - x0[b_] - np.einsum("nij,nj->ni", old[b_], np.einsum("nji,nj->ni", M[b_], r)); slip = step(i, r1) - np.where(two[:, None], step(jj, r2), go); part = (slip * N).sum(1)
                    if want is None: want = np.minimum(dep + part, .002)     # what comes together is stopped; what overlaps is parted slowly and no faster, or it would fly
                    push = np.maximum(want - part, 0); dx, dw = give(N, push); slip -= N * part[:, None]; size = np.linalg.norm(slip, axis=1); ex, ew = give(-slip / np.maximum(size, 1e-9)[:, None], np.minimum(size, .35 * push)); dx += ex; dw += ew
                    x = x + dx; q = q + .5 * times(np.c_[np.zeros(n), dw], q); q /= np.linalg.norm(q, axis=1, keepdims=True)
            v = (x - x0) / DT; dq = times(q, q0 * [1, -1, -1, -1]); w = 2 * dq[:, 1:] / DT * np.sign(dq[:, :1]); sp = np.linalg.norm(v, axis=1, keepdims=True); v *= np.minimum(1, 26 / np.maximum(sp, 1e-9)); spin = np.linalg.norm(w, axis=1, keepdims=True); w *= np.minimum(1, 9 / np.maximum(spin, 1e-9)); v[~on] = 0; w[~on] = 0
        keep[0].append(x.copy()); keep[1].append(q.copy())
    x, q = np.array(keep[0]), np.array(keep[1]); rings = [ring(c) for c in cells]; np.savez("cache/fall.npz", x=np.float32(x), q=np.float32(q), free=free, com=com)
    np.savez("cache/ice.npz", ring=np.concatenate(rings), start=np.cumsum([0] + [len(r) for r in rings]), away=away, deep=np.array(span)); high = x[:, :, 2].max(1); move = np.linalg.norm(np.diff(x, axis=0), axis=2) * S.FPS; end = move[-6:].max(0); M = matrix(q[-1]); low = np.array([(x[-1, k] + made[k][5] @ M[k].T)[:, 2].min() for k in range(n)]); off = look(away, x[-1]) > .8
    print(f"ICE {n} pieces, {m.sum() / 1000:.0f} t; highest {high.max():.1f} m in frame {high.argmax() + 1}; before the first blow they move {np.abs(x[S.BLOWS[0][0] - 2] - com).max() * 1000:.1f} mm"); print(f"LAST {(off).sum()} pieces lie on the ice, {((low < -.25) & off).sum()} of them sunk into it; {(x[-1, :, 2] < -3).sum()} drowned; median speed at the end {np.median(end):.2f} m/s")


if __name__ == "__main__": main()
