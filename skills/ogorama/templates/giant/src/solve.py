"""The camera of the footage in 3D: where it stood and looked in every frame, its lens, and the ground. cache/camera.json, out/solve.jpg.
   Points are followed from frame to frame; cameras and points are then moved together until every point falls where it was seen.
   The world: metres, Z up, the ground is z = 0, the origin is BURST, +Y goes away from the camera.
   solve.py check: against cache/truth.json of the sample."""
import json, os, sys
import cv2, numpy as np
from scipy import sparse
import shot as S

W, H = S.W, S.H; MID = np.array([W / 2, H / 2])


def follow(gray, most=1400):
    """Points through the whole take, there and back again. Returns seen[point, frame, 2], nan where it is not."""
    eq = cv2.createCLAHE(2, (8, 8)); im = [eq.apply(g) for g in gray]; lk = dict(winSize=(25, 25), maxLevel=4, criteria=(3, 40, .003)); n = len(im); tracks = []; live = []; gap = round(min(W, H) / 54)
    for f in range(n):
        if f and live:
            p = np.float32([tracks[i][-1][1] for i in live])[:, None]; guess = p + np.float32([tracks[i][-1][1] - tracks[i][-2][1] if len(tracks[i]) > 1 else (0, 0) for i in live])[:, None]
            q, a, _ = cv2.calcOpticalFlowPyrLK(im[f - 1], im[f], p, guess.copy(), flags=cv2.OPTFLOW_USE_INITIAL_FLOW, **lk); r, b, _ = cv2.calcOpticalFlowPyrLK(im[f], im[f - 1], q, p.copy(), flags=cv2.OPTFLOW_USE_INITIAL_FLOW, **lk)
            ok = (a[:, 0] == 1) & (b[:, 0] == 1) & (np.linalg.norm(p - r, axis=2)[:, 0] < .4) & ((q[:, 0] > 14) & (q[:, 0] < (W - 15, H - 15))).all(1)
            for i, k, v in zip(live, ok, q[:, 0]):
                if k: tracks[i].append((f, v.astype(float)))
            live = [i for i, k in zip(live, ok) if k]
        mask = np.full((H, W), 255, np.uint8)
        for i in live: cv2.circle(mask, tuple(int(v) for v in tracks[i][-1][1]), gap, 0, -1)
        rows = 6                                                        # the same share for every part of the frame: the sky has little, the far hills must not take all
        for y in range(rows):
            for x in range(4):
                box = (slice(H * y // rows, H * (y + 1) // rows), slice(W * x // 4, W * (x + 1) // 4)); have = sum(box[0].start <= tracks[i][-1][1][1] < box[0].stop and box[1].start <= tracks[i][-1][1][0] < box[1].stop for i in live); want = most // (rows * 4) - have
                if want < 8: continue
                p = cv2.goodFeaturesToTrack(im[f][box], want, .02, gap, mask=mask[box], blockSize=7)
                if p is None: continue
                p = cv2.cornerSubPix(im[f], np.float32(p + (box[1].start, box[0].start)), (5, 5), (-1, -1), (3, 20, .01))
                for v in p[:, 0]: live.append(len(tracks)); tracks.append([(f, v.astype(float))])
    tracks = [t for t in tracks if len(t) >= max(6, n // 12)]; seen = np.full((len(tracks), n, 2), np.nan)
    for i, t in enumerate(tracks):
        for f, v in t: seen[i, f] = v
    return seen


def gather(i, v, n):
    """Sums of the rows of v that share an index."""
    return sparse.csr_matrix((np.ones(len(i)), i, np.arange(len(i) + 1)), (len(i), n)).T.dot(v.reshape(len(v), -1)).reshape(n, *v.shape[1:])


def rot(w):
    """Turns from their axes, many at once."""
    a = np.linalg.norm(w, axis=-1)[..., None, None]; x, y, z = np.moveaxis(w, -1, 0); o = np.zeros_like(x); K = np.stack([o, -z, y, z, o, -x, -y, x, o], -1).reshape(*w.shape[:-1], 3, 3); s = np.where(a < 1e-8, 1., np.sin(a) / np.maximum(a, 1e-12)); c = np.where(a < 1e-8, .5, (1 - np.cos(a)) / np.maximum(a, 1e-12) ** 2); return np.eye(3) + s * K + c * K @ K


def project(R, t, lens, k, X, c, p):
    Y = np.einsum("nij,nj->ni", R[c], X[p]) + t[c]; u = Y[:, :2] / Y[:, 2:]; r = (u ** 2).sum(1, keepdims=True); return Y, u, lens * u * (1 + k * r) + MID


def adjust(R, t, lens, k, X, c, p, uv, rounds=30, soft=1., free=True, turn_only=False, fix=(0, 1)):
    """Bundle adjustment: Levenberg and Marquardt with the points taken out of the equations, so the time goes with the number of cameras."""
    nc, np_ = len(R), len(X); lam = 1e-3; G = 2 if free else 0; D = 6 * nc + G
    def cost(R, t, lens, k, X): Y, u, q = project(R, t, lens, k, X, c, p); r = q - uv; d = (r ** 2).sum(1); d[Y[:, 2] < 1e-4] = 1e6; return r, d, (np.log1p(d / soft ** 2) * soft ** 2).sum()
    r, d, now = cost(R, t, lens, k, X)
    for it in range(rounds):
        Y, u, _ = project(R, t, lens, k, X, c, p); z = Y[:, 2]; r2 = (u ** 2).sum(1); g = 1 + k * r2; w = 1 / (1 + d / soft ** 2); w[z < 1e-4] = 0
        du = lens * (g[:, None, None] * np.eye(2) + 2 * k * u[:, :, None] * u[:, None, :]); dz = np.zeros((len(z), 2, 3)); dz[:, 0, 0] = dz[:, 1, 1] = 1 / z; dz[:, :, 2] = -u / z[:, None]; J = du @ dz       # pixel by point in the camera
        V = Y - t[c]; cross = np.zeros((len(z), 3, 3)); cross[:, 0, 1], cross[:, 0, 2], cross[:, 1, 0], cross[:, 1, 2], cross[:, 2, 0], cross[:, 2, 1] = V[:, 2], -V[:, 1], -V[:, 2], V[:, 0], V[:, 1], -V[:, 0]
        Jc = np.concatenate([J @ cross, J], 2); Jp = J @ R[c]; Jg = np.stack([u * g[:, None], lens * u * r2[:, None]], 2)
        if turn_only: Jc[:, :, 3:] = 0
        Jw = Jc * w[:, None, None]; U = np.zeros((D, D)); b = np.zeros(D); Uc = gather(c, Jw.transpose(0, 2, 1) @ Jc, nc); bc = gather(c, np.einsum("nji,nj->ni", Jw, r), nc)
        for i in range(nc): U[6 * i:6 * i + 6, 6 * i:6 * i + 6] = Uc[i]
        b[:6 * nc] = bc.ravel(); Vp = gather(p, Jp.transpose(0, 2, 1) @ (Jp * w[:, None, None]), np_); bp = gather(p, np.einsum("nji,nj->ni", Jp * w[:, None, None], r), np_); E = np.zeros((np_, D, 3)); Wc = Jw.transpose(0, 2, 1) @ Jp
        for a in range(6): E[p, 6 * c + a] = Wc[:, a]                   # a point is seen once in a frame
        if free:
            Jgw = Jg * w[:, None, None]; U[-2:, -2:] = np.einsum("nji,njk->ik", Jgw, Jg); b[-2:] = np.einsum("nji,nj->i", Jgw, r); cg = gather(c, Jw.transpose(0, 2, 1) @ Jg, nc); U[:-2, -2:] = cg.reshape(-1, 2); U[-2:, :-2] = U[:-2, -2:].T; E[:, -2:] = gather(p, Jgw.transpose(0, 2, 1) @ Jp, np_)
        held = np.zeros(D, bool); held[6 * fix[0]:6 * fix[0] + 6] = True                       # the first camera stays; the size of the world is set after every step
        if turn_only: held[:6 * nc] |= np.tile([0, 0, 0, 1, 1, 1], nc).astype(bool)
        better = False
        for _ in range(8):
            Vi = np.linalg.inv(Vp + np.eye(3) * (lam * np.trace(Vp, axis1=1, axis2=2)[:, None, None] / 3 + 1e-9)); EV = E @ Vi; A = U + np.diag(lam * np.diag(U) + 1e-9); A -= np.tensordot(EV, E, axes=((0, 2), (0, 2))); rhs = -(b - np.einsum("pdk,pk->d", EV, bp)); A[held] = 0; A[:, held] = 0; A[held, held] = 1; rhs[held] = 0
            s = np.linalg.solve(A, rhs); sp = np.einsum("pij,pj->pi", Vi, -bp - np.einsum("pdk,d->pk", E, s)); sc = s[:6 * nc].reshape(nc, 6); R2, t2, X2 = rot(sc[:, :3]) @ R, t + sc[:, 3:], X + sp; l2, k2 = (lens + s[-2], k + s[-1]) if free else (lens, k); r2_, d2, c2 = cost(R2, t2, l2, k2, X2)
            if c2 < now: better = True; break
            lam *= 6
        if not better: break
        gain = (now - c2) / now; R, t, X, lens, k, r, d, now = R2, t2, X2, l2, k2, r2_, d2, c2; lam = max(lam / 5, 1e-9)
        if gain < 1e-6: break
    return R, t, lens, k, X, np.sqrt(d)


def rays(uv, lens, k):
    """Pixels to directions: the lens's bend is taken out by going back and forth."""
    q = (uv - MID) / lens; u = q.copy()
    for _ in range(8): u = q / (1 + k * (u ** 2).sum(-1, keepdims=True))
    return u


def triangulate(R, t, lens, k, seen):
    """Every point from all the frames it was seen in. Returns points, and the widest angle it was seen under."""
    ok = ~np.isnan(seen[..., 0]); u = rays(np.nan_to_num(seen), lens, k); P = np.concatenate([R, t[:, :, None]], 2); A = (u[..., :, None] * P[None, :, None, 2] - P[None, :, :2]) * ok[..., None, None]; M = np.einsum("pfai,pfaj->pij", A, A); X = np.linalg.eigh(M)[1][:, :, 0]; X = X[:, :3] / np.where(np.abs(X[:, 3:]) < 1e-9, 1e-9, X[:, 3:])
    C = -np.einsum("fji,fj->fi", R, t); d = X[:, None] - C[None]; d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-12); first, last = ok.argmax(1), ok.shape[1] - 1 - ok[:, ::-1].argmax(1); i = np.arange(len(X)); return X, np.degrees(np.arccos(np.clip((d[i, first] * d[i, last]).sum(1), -1, 1)))


def start(seen, lens):
    """Two frames far enough apart to see depth, and near enough to share points: the pair that gives most points at a good angle."""
    n = seen.shape[1]; best = (0,); K = np.array([[lens, 0, MID[0]], [0, lens, MID[1]], [0, 0, 1.]])
    for a in range(0, n, max(n // 8, 1)):
        for b in range(a + max(n // 10, 4), n, max(n // 12, 1)):
            ok = ~np.isnan(seen[:, [a, b], 0]).any(1)
            if ok.sum() < 60: continue
            p, q = seen[ok, a], seen[ok, b]; E, m = cv2.findEssentialMat(p, q, K, cv2.RANSAC, .999, 1.2)
            if E is None or E.shape != (3, 3): continue
            h, hm = cv2.findHomography(p, q, cv2.RANSAC, 1.5); k, R, t, m2 = cv2.recoverPose(E, p, q, K, mask=m)
            if k < 50: continue
            _, ang = triangulate(np.stack([np.eye(3), R]), np.stack([np.zeros(3), t[:, 0]]), lens, 0., np.stack([p, q], 1)[m2[:, 0] > 0]); score = (np.clip(ang, 0, 8) * (ang > .8)).sum() * (1 - .6 * hm.mean() if hm is not None else 1)
            if score > best[0]: best = (score, a, b, R, t[:, 0])
    return best


def cameras(seen, lens):
    """Cameras and points for the whole take, from two frames outwards."""
    n = seen.shape[1]; st = start(seen, lens)
    if len(st) == 1: return None
    _, a, b, Rb, tb = st; R = np.tile(np.eye(3), (n, 1, 1)); t = np.zeros((n, 3)); R[b], t[b] = Rb, tb; done = [a, b]; k = 0.; X = np.zeros((len(seen), 3)); K = np.array([[lens, 0, MID[0]], [0, lens, MID[1]], [0, 0, 1.]])
    def refine(free, rounds=12):
        nonlocal R, t, lens, k, X, good
        f = np.array(sorted(done)); some = seen[:, f]; count = (~np.isnan(some[..., 0])).sum(1); Xn, ang = triangulate(R[f], t[f], lens, k, some); new = ~good; X[new] = Xn[new]; front = np.einsum("fj,pj->pf", R[f][:, 2], X) + t[f][None, :, 2]; near = np.where(np.isnan(some[..., 0]), 1, front).min(1) > 0; good = (count >= 2) & near & (ang > .5)
        ids = np.where(good)[0]; p, c = np.where(~np.isnan(some[ids][..., 0])); uv = some[ids][p, c]; Rf, tf, lens_, k_, Xf, e = adjust(R[f], t[f], lens, k, X[ids], c, p, uv, rounds, free=free); size = np.linalg.norm(tf[list(f).index(b)] - tf[list(f).index(a)]); R[f], t[f], X[ids] = Rf, tf, Xf; lens, k = lens_, k_
        worst = np.zeros(len(ids)); np.maximum.at(worst, p, e); mean = np.bincount(p, e, len(ids)) / np.maximum(np.bincount(p, minlength=len(ids)), 1); good[ids[mean > 3]] = False; return e, p, c, ids
    good = np.zeros(len(seen), bool); refine(False)
    while len(done) < n:
        left = [f for f in range(n) if f not in done]; f = min(left, key=lambda f: min(abs(f - g) for g in done)); ok = good & ~np.isnan(seen[:, f, 0]); near = min(done, key=lambda g: abs(g - f))
        if ok.sum() < 12: print(f"LOST the camera in frame {f + 1}: {ok.sum()} points to hold on to"); return None
        flat = rays(seen[ok, f], lens, k); w, _ = cv2.Rodrigues(R[near]); _, w, v, _ = cv2.solvePnPRansac(X[ok], flat, np.eye(3), None, w.copy(), t[near][:, None].copy(), True, 200, 3 / lens); R[f], t[f] = cv2.Rodrigues(w)[0], v[:, 0]; done.append(f)
        if len(done) in (4, 7, 11, 16, 24, 36, 54, 80, 120, 180) or len(done) == n: refine(len(done) > 10)
    for _ in range(3): e, p, c, ids = refine(True, 25)
    return R, t, lens, k, X, good, e, c


def plane(p):
    """The plane most of the points lie on."""
    r = np.random.default_rng(1); best = (0,); size = np.median(np.linalg.norm(p - np.median(p, 0), axis=1))
    for _ in range(800):
        a, b, c = p[r.choice(len(p), 3, False)]; n = np.cross(b - a, c - a); l = np.linalg.norm(n)
        if l < 1e-9: continue
        n /= l; ok = np.abs((p - a) @ n) < .012 * size
        if ok.sum() > best[0]: best = (ok.sum(), ok)
    q = p[best[1]]; m = q.mean(0); n = np.linalg.svd(q - m)[2][2]; return m, n, best[0] / len(p)


def main():
    names = sorted(os.listdir("plate"))[:S.LAST]; im = [cv2.imread("plate/" + a) for a in names]; gray = [cv2.cvtColor(a, cv2.COLOR_BGR2GRAY) for a in im]; n = len(im); seen = follow(gray); print(f"FOLLOW {len(seen)} points, {np.mean((~np.isnan(seen[..., 0])).sum(0)):.0f} a frame"); got = cameras(seen, float(S.LENS))
    if got is None: sys.exit("no camera: the take needs a camera that moves sideways, not one that only turns, and something still to hold on to")
    R, t, lens, k, X, good, e, c = got; per = np.array([np.median(e[c == f]) for f in range(n)]); print(f"CAMERA a point falls within {np.median(e):.2f} px, in the worst frame {per.max():.2f} ({per.argmax() + 1}); lens {lens:.0f} px, bend {k:+.3f}, {good.sum()} points")
    at = S.GROUND["at"] - 1; area = np.float32(S.GROUND["area"]); cam = X @ R[at].T + t[at]; u = cam[:, :2] / cam[:, 2:]; uv = lens * u * (1 + k * (u ** 2).sum(1, keepdims=True)) + MID; inside = good & (cam[:, 2] > 0) & np.array([cv2.pointPolygonTest(area, tuple(float(x) for x in np.clip(q, -1e6, 1e6)), False) >= 0 for q in uv])
    if inside.sum() < 12: sys.exit(f"only {inside.sum()} points on the ground inside GROUND")
    m, N, share = plane(X[inside]); C = -np.einsum("fji,fj->fi", R, t); N = N * np.sign((C[at] - m) @ N); size = S.HEIGHT / ((C[at] - m) @ N); ray = R[at].T @ np.append(rays(np.float64([S.BURST]), lens, k)[0], 1); o = C[at] + ray * ((m - C[at]) @ N) / (ray @ N); y = o - C[at]; y -= N * (y @ N); y /= np.linalg.norm(y); B = np.stack([np.cross(y, N), y, N])            # world axes
    Xw = (X[good] - o) @ B.T * size; Rw = R @ B.T; Cw = (C - o) @ B.T * size; path = np.linalg.norm(np.diff(Cw, axis=0), axis=1).sum(); print(f"GROUND {inside.sum()} points, {share:.0%} on one plane; the camera goes {path:.1f} m; the burst is {np.hypot(*Cw[at][:2]):.1f} m away")
    os.makedirs("cache", exist_ok=True); json.dump(dict(lens=lens, bend=k, R=Rw.tolist(), C=Cw.tolist(), points=Xw.round(4).tolist()), open("cache/camera.json", "w")); look(im)
    print("out/solve.jpg: the grid has to lie on the ground, the posts have to stand still")


class Camera:
    def __init__(s): d = json.load(open("cache/camera.json")); s.lens, s.bend, s.R, s.C, s.points = d["lens"], d["bend"], np.array(d["R"]), np.array(d["C"]), np.array(d["points"])
    def pixel(s, X, f):
        """World points to pixels in frame f (from 1), and how far away they are."""
        Y = (np.atleast_2d(X) - s.C[f - 1]) @ s.R[f - 1].T; z = np.maximum(Y[:, 2:], 1e-3); u = Y[:, :2] / z; return s.lens * u * (1 + s.bend * np.minimum((u ** 2).sum(1, keepdims=True), 2)) + MID, Y[:, 2]
    def ground(s, uv, f): r = np.c_[rays(np.float64(np.atleast_2d(uv)), s.lens, s.bend), np.ones(len(np.atleast_2d(uv)))] @ s.R[f - 1]; return s.C[f - 1] + r * (-s.C[f - 1][2] / r[:, 2:])


def look(im):
    cam = Camera(); n = len(im); cells = []
    for f in np.linspace(1, n, 6).round().astype(int):
        a = im[f - 1].copy()
        def path(P, colour, thick=2):
            q, z = cam.pixel(P, f)
            for i in range(len(P) - 1):
                if z[i] > .5 and z[i + 1] > .5: cv2.line(a, *[tuple(int(v * 8) for v in np.clip(r, -30000, 30000)) for r in q[i:i + 2]], colour, thick, cv2.LINE_AA, 3)
        for i in range(-10, 11, 2): l = np.linspace(-10, 10, 21); path(np.c_[l * 0 + i, l, l * 0], (120, 255, 140)); path(np.c_[l, l * 0 + i, l * 0], (120, 255, 140))
        for x, y in ((-8, -6), (8, -6), (-8, 8), (8, 8), (0, 0)): path(np.float64([[x, y, 0], [x, y, 5]]), (90, 170, 255), 5)
        cells.append(cv2.resize(cv2.putText(a, str(f), (30, 90), 0, 2.6, (255, 255, 255), 5, cv2.LINE_AA), (W // 3, H // 3), interpolation=cv2.INTER_AREA))
    os.makedirs("out", exist_ok=True); cv2.imwrite("out/solve.jpg", np.vstack([np.hstack(cells[:3]), np.hstack(cells[3:])]))


def check():
    """How far a thing put on the ground stands from where it should, in pixels, and how much it trembles."""
    d = json.load(open("cache/truth.json")); cam = Camera(); V = np.array(d["view"]); at = S.GROUND["at"]; flip = np.diag([1, -1, -1.]); Rt = flip @ V[:, :3, :3]; tt = V[:, :3, 3] @ flip; Ct = -np.einsum("fji,fj->fi", Rt, tt)
    real = lambda X, f: (lambda Y: d["lens"] * Y[:, :2] / Y[:, 2:] + MID)(X @ Rt[f - 1].T + tt[f - 1]); ray = np.append((np.float64(S.BURST) - MID) / d["lens"], 1) @ Rt[at - 1]; o = Ct[at - 1] - ray * Ct[at - 1][2] / ray[2]; y = o - Ct[at - 1]; y[2] = 0; y /= np.linalg.norm(y); B = np.stack([np.cross(y, [0, 0, 1]), y, [0, 0, 1]]); k = S.HEIGHT / Ct[at - 1][2]
    G = np.float64([[x, y_, z] for x in (-7, 0, 7) for y_ in (-7, 0, 7) for z in (0, 6)]); at_ = np.stack([real(G / k @ B + o, f) for f in range(1, len(V) + 1)]); off = np.stack([cam.pixel(G, f)[0] for f in range(1, len(V) + 1)]) - at_; seen = ((at_ > 0) & (at_ < (S.W, S.H))).all(2); off = np.where(seen[..., None], off, np.nan); off = off[:, seen.all(0)]          # what is never out of the picture
    still = np.linalg.norm(off - off.mean(0), axis=2); shake = np.linalg.norm(off[2:] - 2 * off[1:-1] + off[:-2], axis=2)
    print(f"CHECK off by {np.linalg.norm(off, axis=2).mean():.2f} px, slides {still.max():.2f} px at worst over the take, trembles {np.sqrt((shake ** 2).mean()):.3f} px; lens {cam.lens:.1f} against {d['lens']:.1f}"); return dict(off=float(np.linalg.norm(off, axis=2).mean()), slide=float(still.max()), shake=float(np.sqrt((shake ** 2).mean())))


if __name__ == "__main__": check() if "check" in sys.argv else main()
