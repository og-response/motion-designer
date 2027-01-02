"""Follows every plane of shot.py through the footage: cache/track.npz, and out/track.jpg to look at.
   A plane is followed by its own points from frame to frame, there and back again; a point that does not come back is dropped."""
import os
import cv2, numpy as np
import shot as S

HUGE = 1e5


def move(h, p): return cv2.perspectiveTransform(np.float64(p).reshape(1, -1, 2), np.float64(h))[0]


def line(p, q):
    """q = a p + b through the points, whatever a few of them say."""
    w = np.ones(len(p))
    for _ in range(25): a, b = np.polyfit(p, q, 1, w=w); r = np.abs(q - a * p - b); w = 1 / (1 + (r / 2) ** 2)
    return a, b, float(np.median(r))


def turn(p, q, size):
    """The step as a turn of the camera: three numbers, so a few points give the right perspective even for corners out of sight."""
    c = np.array([size[1] / 2, size[0] / 2]); ray = lambda a: (lambda r: r / np.linalg.norm(r, axis=1)[:, None])(np.c_[(a - c) / S.LENS, np.ones(len(a))]); a, b = ray(np.float64(p)), ray(np.float64(q)); w = np.ones(len(a))
    K = np.array([[S.LENS, 0, c[0]], [0, S.LENS, c[1]], [0, 0, 1]])
    for _ in range(25): u, _, v = np.linalg.svd((a * w[:, None]).T @ b); R = v.T @ np.diag([1, 1, np.sign(np.linalg.det(v.T @ u.T))]) @ u.T; r = np.linalg.norm(a @ R.T - b, axis=1) * S.LENS; w = 1 / (1 + (r / 1.5) ** 2) ** 2
    return K @ R @ np.linalg.inv(K), (r < 2.5).astype(np.uint8)[:, None]


def sides(gray, quad, reach):
    """The quad moved onto the edges that are really there. A corner needs both its sides in sight."""
    h, w = gray.shape; im = cv2.GaussianBlur(np.float32(gray), (0, 0), 2.5); gx, gy = cv2.Sobel(im, cv2.CV_32F, 1, 0), cv2.Sobel(im, cv2.CV_32F, 0, 1); found = []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]; d = (b - a) / max(np.hypot(*(b - a)), 1e-6); n = np.array([-d[1], d[0]]); t = np.linspace(.06, .94, 120)[:, None]; base = a + (b - a) * t
        off = np.arange(-reach, reach + 1); pts = base[:, None] + off[None, :, None] * n; x, y = pts[..., 0], pts[..., 1]; ok = ((x > 4) & (x < w - 5) & (y > 4) & (y < h - 5)).all(1)
        if ok.sum() < 14: found.append(None); continue
        g = cv2.remap(gx, np.float32(x[ok]), np.float32(y[ok]), 1) * n[0] + cv2.remap(gy, np.float32(x[ok]), np.float32(y[ok]), 1) * n[1]
        g = np.maximum(g, 0) * np.exp(-.5 * (off / (reach * .7)) ** 2); best = off[g.argmax(1)]; along = ((base[ok] - a) * d).sum(1)      # inside is brighter
        k, c, r = line(along, best.astype(float)); strong = np.median(g.max(1))
        found.append(None if r > reach * .25 or strong < 6 else (a + n * c, d + n * k))
    out = quad.copy(); known = []
    for i in range(4):
        p, q = found[i - 1], found[i]
        if p is None or q is None: continue
        out[i] = p[0] + p[1] * np.linalg.solve(np.stack([p[1], -q[1]], 1), q[0] - p[0])[0]; known.append(i)
    if known:                                                           # the corners out of sight go along with the ones in sight
        shift = np.mean([out[i] - quad[i] for i in known], 0)
        for i in range(4):
            if i not in known: out[i] = quad[i] + shift
    return out, len(known)


def follow(gray, name, plane):
    """The plane's corners in every frame, and how well each step fitted, in pixels."""
    n = len(gray); at = plane["at"] - 1; until = min(plane.get("until", n), n); since = plane.get("since", 1) - 1
    quad0 = np.float64(plane["quad"]); mask = np.zeros(gray[0].shape, np.uint8); cv2.fillPoly(mask, [np.int32(quad0)], 255); quads = {at: quad0}; fit = {at: 0.}
    if plane.get("edges"): quads[at], _ = sides(gray[at], quad0, 40)
    eq = cv2.createCLAHE(3, (8, 8)); start = quads[at].copy(); H = np.eye(3)
    for path in (range(at, until), range(at, since - 1, -1)):
        H = np.eye(3); last = start
        for a, b in zip(path, path[1:]):
            m = cv2.warpPerspective(mask, H, mask.shape[::-1]); A, B = eq.apply(gray[a]), eq.apply(gray[b]); step = None
            p = cv2.goodFeaturesToTrack(A, 500, .01, 10, mask=m)
            if p is not None and len(p) >= 8:
                lk = dict(winSize=(61, 61), maxLevel=5); q, s, _ = cv2.calcOpticalFlowPyrLK(A, B, p, None, **lk); r, s2, _ = cv2.calcOpticalFlowPyrLK(B, A, q, None, **lk)
                ok = (s[:, 0] == 1) & (s2[:, 0] == 1) & (np.linalg.norm(p - r, axis=2)[:, 0] < 1.5); p, q = p[ok][:, 0], q[ok][:, 0]
                if len(p) >= 30 and not plane.get("edges"): step, good = cv2.findHomography(p, q, cv2.RANSAC, 2.5)
                elif len(p) >= 6:
                    step, good = turn(p, q, gray[a].shape)
                    if good.sum() < 5: step = None
            if step is None: print(f"LOST {name} in frame {b + 1}: too little to hold on to"); break
            fit[b] = float(np.median(np.linalg.norm(move(step, p) - q, axis=1)[good[:, 0] == 1])); H = step @ H; H /= H[2, 2]; last = move(step, last)
            if plane.get("edges"):
                new, seen = sides(gray[b], last, 26)
                if seen: last = new; H = cv2.getPerspectiveTransform(np.float32(start), np.float32(last))
            quads[b] = last
    return quads, fit


def main():
    names = sorted(os.listdir("plate"))[:S.LAST]; im = [cv2.imread("plate/" + n) for n in names]; gray = [cv2.cvtColor(a, cv2.COLOR_BGR2GRAY) for a in im]; n = len(im); save = {}
    for name, plane in S.PLANES.items():
        quads, fit = follow(gray, name, plane); got = sorted(quads); all_ = np.full((n, 4, 2), np.nan)
        for f in got: all_[f] = quads[f]
        print(f"PLANE {name}: frames {got[0] + 1} to {got[-1] + 1}, a step fits to {np.median(list(fit.values())):.2f} px, the worst {max(fit.values()):.2f} in frame {max(fit, key=fit.get) + 1}"); save[name] = all_
    # where a plane is out of sight it goes on with the others: the whole picture moves as the camera turns
    for name, q in save.items():
        seen = np.where(~np.isnan(q[:, 0, 0]))[0]
        for order in (range(seen[-1] + 1, n), range(seen[0] - 1, -1, -1)):
            for f in order:
                b = f - 1 if order.step > 0 else f + 1; o = [(r[f] - r[b]).mean(0) for k, r in save.items() if k != name and not np.isnan(r[[f, b]]).any()]; q[f] = q[b] + (np.mean(o, 0) if o else 0)
    os.makedirs("cache", exist_ok=True); np.savez("cache/track.npz", **save); cells = []
    for f in np.unique(np.linspace(0, n - 1, 8).round().astype(int)):
        a = im[f].copy()
        for (name, q), c in zip(save.items(), ((90, 210, 255), (140, 255, 120), (255, 160, 90), (200, 120, 255))): draw(a, q[f], c)
        cells.append(cv2.resize(cv2.putText(a, str(f + 1), (30, 90), 0, 2.6, (255, 255, 255), 5, cv2.LINE_AA), (405, round(405 * S.H / S.W)), interpolation=cv2.INTER_AREA))
    cells += [np.zeros_like(cells[0])] * (-len(cells) % 4); cv2.imwrite("out/track.jpg", np.vstack([np.hstack(cells[i:i + 4]) for i in range(0, len(cells), 4)])); print("out/track.jpg: the grids have to lie still on their things")


def draw(a, quad, colour, n=6, thick=2):
    """The plane as a grid."""
    h = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(quad))
    for i in range(n + 1):
        for ends in ([[i / n, 0], [i / n, 1]], [[0, i / n], [1, i / n]]): cv2.line(a, *[tuple(int(v * 8) for v in np.clip(p, -HUGE / 16, HUGE / 16)) for p in move(h, ends)], colour, thick, cv2.LINE_AA, 3)


if __name__ == "__main__": main()
