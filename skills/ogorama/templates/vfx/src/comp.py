"""comp.py first last, or comp.py only 9 40 70: the finished frames, put together in linear light: frames/0001.png and on.
   BARE=1 leaves out what flies and lands, into bare/. STEADY=1 is the resting room for the water, into base/."""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import math, sys
import cv2, numpy as np
import shot as S, space as P

w, h = S.W, S.H; yy, xx = np.mgrid[:h, :w].astype(np.float32); BARE = bool(os.environ.get("BARE")); STEADY = P.STEADY; PIC = S.PICTURE
TABLE = np.float32((np.arange(256) / 255.) ** 2.2)
lin = lambda a: cv2.LUT(a, TABLE)
wide = lambda a: cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)
ys, xs = yy[4::8, 4::8] - .5, xx[4::8, 4::8] - .5                       # the middles of blocks of 8: light that changes slowly is worked out here
SHOW = np.linspace(0, 2, 65536) ** 2; SHOW = np.float32(np.where(SHOW > .7, .7 + .3 * (1 - np.exp(-(SHOW - .7) / .3)), SHOW) ** (1 / 2.2))          # light to screen, by the root of the light
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
raw = lambda f: cv2.imread(f"plate/{f:04d}.png")
plate = lambda f: lin(raw(f))
def shift(a, d): return cv2.warpAffine(a, np.float32([[1, 0, d[0]], [0, 1, d[1]]]), (w, h), borderMode=cv2.BORDER_REPLICATE)
def poly(pts, soft=3.): m = np.zeros((h, w), np.float32); cv2.fillPoly(m, [np.int32(np.clip(pts, -2e4, 2e4))], 1.); return blur(m, soft)
def small(a, k=8): return cv2.resize(a, (w // k, h // k), interpolation=cv2.INTER_AREA)


def held():
    """The last frames laid on one another: no noise, nothing that moves. It carries the film on after the footage ends."""
    if os.path.exists("cache/held.npy"): return np.load("cache/held.npy")
    lead = P.Q[PIC or next(iter(P.Q))]; n = P.N; a = [cv2.warpPerspective(plate(f), cv2.getPerspectiveTransform(np.float32(lead[f - 1]), np.float32(lead[n - 1])), (w, h), borderMode=cv2.BORDER_REPLICATE) for f in range(max(n - 11, 1), n + 1)]
    still = [x for x in a if np.abs(small(x) - small(a[-1])).mean() < .01]; np.save("cache/held.npy", np.float32(np.mean(still, 0))); return np.load("cache/held.npy")


HELD = held(); NOISE = float(np.clip((plate(P.N) ** (1 / 2.2) - np.clip(HELD, 0, None) ** (1 / 2.2)).std(), .003, .012)); rng = np.random.default_rng(5); SPARKS = []
for t in S.TRAVEL:
    for _ in range(int(t["size"][1] / 3)): SPARKS.append((t, rng.uniform(0, 2 * np.pi), rng.gamma(2.2, 5.5) * t["size"][1] / 350, rng.uniform(1.2, 4.2), rng.uniform(14, 60), rng.uniform(0, 6.28), rng.random()))


def footage(f, p):
    """What was filmed; past its end the held room, with the hand still moving."""
    k = np.clip((f - P.N + 6) / 6, 0, 1)
    return shift(HELD, P.drift(f)) if f > P.N else p if k <= 0 else p * np.float32(1 - k) + cv2.warpPerspective(HELD, cv2.getPerspectiveTransform(np.float32(P.Q[PIC or next(iter(P.Q))][-1]), np.float32(P.quad(PIC or next(iter(P.Q)), f))), (w, h), borderMode=cv2.BORDER_REPLICATE) * np.float32(k)


def wipe(a, f):
    """What has left a plane is taken off it; the surface comes from what lies round it, never from across the plane's edge."""
    for name in {t["a"] for t in S.TRAVEL}:
        g = P.unit(name, f); c = P.quad(name, f); x0, y0 = np.int32(np.clip(c.min(0) - 24, 0, (w, h))) // 8 * 8; x1, y1 = np.int32(np.clip(c.max(0) + 24, 0, (w, h))) // 8 * 8
        if x1 - x0 < 16 or y1 - y0 < 16 or not any(f > t["leave"] for t in S.TRAVEL if t["a"] == name): continue
        size = (int(x1 - x0), int(y1 - y0)); m = np.zeros(size[::-1], np.float32); every = m.copy(); put = lambda on, p: cv2.fillPoly(on, [np.int32(np.clip(P.move(g, p) - (x0, y0), -2e4, 2e4))], 1.)
        for t in S.TRAVEL:
            if t["a"] != name: continue
            u0, v0, u1, v1 = t["hide"]; q = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]; put(every, q)
            if f > t["leave"]: put(m, q)
        ok = np.zeros_like(m); put(ok, [[.02, .02], [.98, .02], [.98, .98], [.02, .98]]); ok = cv2.erode(ok * (cv2.dilate(every, np.ones((21, 21))) < .5), np.ones((13, 13)), borderType=cv2.BORDER_REPLICATE).astype(np.float32); part = a[y0:y1, x0:x1]
        less = lambda z: cv2.resize(z, (size[0] // 8, size[1] // 8), interpolation=cv2.INTER_AREA); q = lambda z: blur(z, 5) + .02 * blur(z, 20); s = cv2.resize(q(less(part * ok[..., None])) / np.maximum(q(less(ok)), 1e-5)[..., None], size, interpolation=cv2.INTER_CUBIC); m = blur(cv2.dilate(m, np.ones((13, 13))), 4)[..., None]; a[y0:y1, x0:x1] = part * (1 - m) + s * m
    return a


FH = 720; FW = round(FH * P.aspect(PIC)) if PIC else FH; u, v = np.meshgrid(np.float32(np.arange(FW) / FH), np.float32(np.arange(FH) / FH)); ASP = FW / FH
def content(f):
    """The new picture on its own, with the rings of everything that has landed."""
    a = np.float32(S.idle(u, v)); glow = np.zeros((FH, FW), np.float32); hero = max(S.TRAVEL, key=lambda t: t["land"]) if S.TRAVEL else dict(q=(.5, .5), land=S.OPENS)
    for t in S.TRAVEL:
        n = f - t["land"]
        if t is hero or not 0 <= n <= 16: continue
        d = np.hypot(u - t["q"][0] * ASP, v - t["q"][1]); glow += .8 * np.exp(-((d - .05 * n - .02) / (.006 + .0012 * n)) ** 2) * math.exp(-n / 3.2) + 1.9 * np.exp(-(d / .13) ** 2) * math.exp(-n / 2.2)
    a = a + glow[..., None] * np.float32((1., .62, .32)) * (not BARE); n = f - S.OPENS
    if n < 0 or BARE: return a
    path = f"film/{n + 1:04d}.png"; new = cv2.resize(lin(cv2.imread(path)), (FW, FH), interpolation=cv2.INTER_AREA) if os.path.exists(path) else np.float32(S.picture(n / S.FPS, u, v))
    du, dv = u - hero["q"][0] * ASP, v - hero["q"][1]; an = np.arctan2(dv, du); d = np.hypot(du, dv) + (.010 * np.sin(an * 5 + n * .5) + .006 * np.sin(an * 11 - n * .4)) * min(n / 4, 1); r = .03 + 1.75 * (1 - math.exp(-(n / 10) ** 1.5))
    m = np.clip((r - d) / .02 + .5, 0, 1)[..., None]; rim = np.exp(-((r - d) / .014) ** 2) * math.exp(-n / 7) * 2.2; return a * (1 - m) + new * (1 + 1.5 * math.exp(-n / 5)) * m + rim[..., None] * np.float32((1., .85, .65))


def sharpness(f, photo):
    """How soft the lens is on the picture: the width of its own edge in the footage."""
    g = blur(np.float32(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)) / 255, .8); q = P.quad(PIC, min(f, P.N)); best = []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]; d = (b - a) / np.hypot(*(b - a)); n = np.array([-d[1], d[0]]); off = np.arange(-30, 31); p = (a + (b - a) * np.linspace(.1, .9, 60)[:, None])[:, None] + off[None, :, None] * n; ok = ((p[..., 0] > 2) & (p[..., 0] < w - 3) & (p[..., 1] > 2) & (p[..., 1] < h - 3)).all(1)
        if ok.sum() < 8: continue
        s = np.diff(cv2.remap(g, np.float32(p[ok][..., 0]), np.float32(p[ok][..., 1]), 1), axis=1); k = s.max(1) > .04
        if k.sum() > 5: best.append(np.median(np.maximum(s[k], 0).sum(1) / s[k].max(1)) / 2.5)
    return float(np.clip(min(best) if best else 1.2, .8, 7.))


def light(f, p):
    """How much light the filmed picture threw into the room in this frame: its own mean."""
    f = min(f, P.N); a = HELD if f == P.N else p; q = P.quad(PIC, f); m = np.zeros((h // 8, w // 8), np.uint8); cv2.fillPoly(m, [np.int32(np.clip(q / 8, -4000, 4000))], 1)
    return small(a)[m > 0].mean(0) if m.sum() > 60 else None


def front(f):
    """What stands nearer than the wall: the planes things leave from, and the outlines of shot.py."""
    m = np.zeros((h, w), np.float32)
    for name in {t["a"] for t in S.TRAVEL} - {PIC}: m = np.maximum(m, poly(P.move(P.unit(name, f), [[-.01, -.01], [1.01, -.01], [1.01, 1.01 + S.PLANES[name].get("below", 0)], [-.01, 1.01 + S.PLANES[name].get("below", 0)]]), 2.))
    for q in S.FRONT: m = np.maximum(m, poly(np.float64(q) + P.drift(f), 3.))
    return m


def sparks(f, out):
    """Drawn and blurred only in the part of the frame they are in."""
    a = np.zeros((h, w, 3), np.float32); ends = []
    for t, an, sp, r, life, ph, c in SPARKS:
        n = f - t["land"]
        if not 0 <= n <= life: continue
        o = P.move(P.unit(t["b"], f), [t["q"]])[0]; at = lambda n: o + np.array([np.cos(an) * sp * (1 - np.exp(-n * .11)) / .11 + 6 * np.sin(ph + n * .12) * min(n / 10, 1), np.sin(an) * sp * (1 - np.exp(-n * .11)) / .11 * .9 + .048 * n * n]); col = (np.float32((1., .72, .42)) * (1 - c) + np.float32((.75, .95, 1.)) * c) * (1 - n / life) ** 1.3 * (.55 + .45 * np.sin(ph + n * .9)) * 1.5
        p, q = at(max(n - .5, 0)), at(n)
        if np.abs(q).max() < 4000: ends += [p, q]; cv2.line(a, tuple(int(k * 16) for k in p), tuple(int(k * 16) for k in q), tuple(float(k) for k in col), max(int(r), 1), cv2.LINE_AA, 4)
    if not ends: return
    x0, y0 = np.int32(np.clip(np.min(ends, 0) - 32, 0, (w, h))); x1, y1 = np.int32(np.clip(np.max(ends, 0) + 32, 0, (w, h)))
    if x1 > x0 and y1 > y0: a = a[y0:y1, x0:x1]; out[y0:y1, x0:x1] += blur(a, .9) + .5 * cv2.resize(blur(cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), 1.7), a.shape[1::-1])


LAST_LIGHT = next((l for l in (light(f, None if f == P.N else plate(f)) for f in range(P.N, 0, -1)) if l is not None), None) if PIC else None
def frame(f):
    photo = raw(min(f, P.N)); p = lin(photo); was = light(f, p) if PIC else None; out = wipe(footage(f, p), f);          # the filmed light is read first: from here on the frame is changed in place
    near = front(f)[..., None]
    if PIC:
        q = P.quad(PIC, f); K = content(f); H = P.unit(PIC, f); inside = q[:, 0].min() < w and q[:, 1].min() < h and q.max(0).min() > 0
        if inside:                                                      # 1. the old picture goes: the wall's light is carried across from its rim
            s = sharpness(f, photo); e = 14 + 2.2 * s; m = poly(q + np.array([[-e, -e], [e, -e], [e, e], [-e, e]]), 3 + s / 2)[..., None] * (1 - near); y0, y1 = int(np.clip(q[:2, 1].mean() - e - 12, 0, h - 30)), int(np.clip(q[2:, 1].mean() + e + 2, 30, h - 1))
            A, B = [cv2.blur(out[max(a, 0):b].mean(0)[None], (161, 1)) for a, b in ((y0 - 12, y0 + 12), (y1, min(y1 + 24, h)))]; r0, r1 = int(np.clip(q[:, 1].min() - e - 30, 0, h)), int(np.clip(q[:, 1].max() + e + 30, 0, h)); t = np.clip((yy[r0:r1, :1] - y0) / max(y1 - y0, 1), 0, 1)[..., None]; out[r0:r1] += (A * (1 - t) + B * t - out[r0:r1]) * m[r0:r1]
        was = LAST_LIGHT if was is None else was                        # 2. the room is lit by the new one
        gain = np.ones(3) if was is None else np.clip(.10 + .90 * K.mean((0, 1)) / np.maximum(was, .004), .12, 6); far = np.exp(-np.maximum(np.maximum(q[:, 0].min() - xs, xs - q[:, 0].max()).clip(0) / 900, np.maximum(q[:, 1].min() - ys, ys - q[:, 1].max()).clip(0) / 1100)); out *= 1 + wide(np.float32(far[..., None] * (gain - 1))) * (1 - near)
    things = P.travellers(f) if not BARE else {}
    if things:                                                          # 3. the light of what flies past: smooth, so an eighth of the size is enough
        up = np.ones((*xs.shape, 3), np.float32); add = np.zeros_like(up)
        for d in things.values(): r = np.hypot(xs - d["p"][0], ys - d["p"][1]); i = .9 * d["open"] + .12; g = np.float32(1 + (i * 1.7 * np.exp(-r / (d["size"] * 1.1 + 60)))[..., None] * np.float32((1.25, 1., .8))); up *= g; add = add * g + np.float32((i * .0016 * np.exp(-r / (d["size"] * .9 + 40)))[..., None] * np.float32((1.3, .8, .5)))
        out *= 1 + (wide(up) - 1) * (1 - .85 * near); out += wide(add)
    if PIC and inside:                                                  # 4. the new picture: on the wall, as soft as the lens was, moved as the hand moved
        x0, y0 = np.int32(np.clip(q.min(0) - 60, 0, (w, h))); x1, y1 = np.int32(np.clip(q.max(0) + 60, 0, (w, h))); x0, y0 = x0 // 8 * 8, y0 // 8 * 8; x1, y1 = min(-(-x1 // 8) * 8, w), min(-(-y1 // 8) * 8, h)
        acc = np.zeros((y1 - y0, x1 - x0, 3), np.float32); n = 6 if f <= P.N else 1; K = cv2.copyMakeBorder(K, 8, 8, 8, 8, cv2.BORDER_CONSTANT); fit = np.diag([1 / FW, 1 / FH, 1.]) @ np.float64([[1, 0, -8], [0, 1, -8], [0, 0, 1]]); off = np.float64([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]])
        for j in range(n): cv2.accumulateWeighted(cv2.warpPerspective(K, off @ P.unit(PIC, f, .5 * (1 - (j + 1) / n)) @ fit, (x1 - x0, y1 - y0)), acc, 1 / (j + 1))
        acc = blur(acc, s) * (1 - near[y0:y1, x0:x1]); haze = np.zeros((h // 4, w // 4, 3), np.float32); part = cv2.resize(acc, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); haze[y0 // 4:y0 // 4 + part.shape[0], x0 // 4:x0 // 4 + part.shape[1]] = part; out[y0:y1, x0:x1] += acc * .62; out += .05 * wide(blur(haze, 14))
    path = f"things/{f:04d}.exr"                                        # 5. the things themselves, and what they throw off
    if things and os.path.exists(path): e = blur(cv2.imread(path, -1), .7); out = out * (1 - e[..., 3:]) + e[..., :3] * .72 + .13 * wide(blur(small(e[..., :3], 4), 9))
    if not BARE: sparks(f, out)
    if STEADY:                                                          # the room without what stands in front: the water mirrors and bends this
        k = blur(np.float32(cv2.dilate(near, np.ones((21, 21)))), 4)[..., None]; ok = np.float32((cv2.dilate(near, np.ones((25, 25))) < .02) & (yy > P.quad(PIC, f)[2:, 1].mean() - .2 * h)); q = lambda z: cv2.resize(blur(small(z), 12) + .001 * blur(small(z), 60), (w, h)); return np.float32(out * (1 - k) + q(out * ok[..., None]) / np.maximum(q(ok), 1e-6)[..., None] * k)
    path = f"wet/{f:04d}.exr"
    if S.WATER and not BARE and f >= S.WATER["start"] and os.path.exists(path):                   # 6. the same room with the water in it, behind what stands in front
        d = P.drift(f); sill = P.Q[PIC][-1][2:, 1].mean(); k = shift(np.clip((yy - sill + 16) / 16, 0, 1) , d)[..., None] * (1 - near); out = out * (1 - k) + shift(cv2.imread(path, -1)[..., :3], d) * k
    o = SHOW[np.uint16(np.sqrt(np.clip(out, 0, 3.999)) * 32767.5)]; g = np.random.default_rng(f).standard_normal((h // 2, w // 2, 3), np.float32); o += wide(g) * np.float32(NOISE * (1.5 if f > P.N - 6 else .9))
    z = 1 + .05 * np.clip((f - P.N) / 150, 0, 1.5) ** 1.3               # 7. the camera's noise, and a slow step in over the held end
    return np.uint8(np.clip(cv2.warpAffine(o, np.float32([[z, 0, (1 - z) * w / 2], [0, z, (1 - z) * h / 2]]), (w, h), flags=cv2.INTER_CUBIC) if z > 1 else o, 0, 1) * 255 + .5)


if __name__ == "__main__":
    cv2.setNumThreads(int(os.environ.get("THREADS", 0)) or cv2.getNumThreads())
    a = sys.argv[1:]; to = "base" if STEADY else "bare" if BARE else "frames"; os.makedirs(to, exist_ok=True)
    for f in [int(x) for x in a[1:]] if a[0] == "only" else range(int(a[0]), int(a[1]) + 1):
        r = frame(f); cv2.imwrite(f"{to}/{f:04d}.{'exr' if STEADY else 'png'}", r, [cv2.IMWRITE_EXR_TYPE, cv2.IMWRITE_EXR_TYPE_HALF] if STEADY else [cv2.IMWRITE_PNG_COMPRESSION, 1])
