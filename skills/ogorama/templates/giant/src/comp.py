"""The finished frame: frames/0001.png and on. comp.py first last | only 24,80 . In the light as it was, not in the picture's numbers."""
import os, sys; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"; import functools
import cv2, numpy as np
import shot as S
from solve import Camera

cv2.setNumThreads(int(os.environ.get("THREADS", 0)) or -1); W, H = S.W, S.H
LIN = np.float32((np.arange(256) / 255.) ** 2.2); raw = lambda f: LIN[cv2.imread(f"plate/{f:04d}.png")]; exr = lambda p: cv2.imread(p, -1)


@functools.cache
def lens():
    """Where each pixel of the footage is in the picture of a lens that does not bend. None if this one does not."""
    c = Camera(); y, x = np.mgrid[:H, :W].astype(np.float32); u, v = (x + .5 - W / 2) / c.lens, (y + .5 - H / 2) / c.lens; a, b = u.copy(), v.copy()
    for _ in range(6): k = 1 + c.bend * (a * a + b * b); a, b = u / k, v / k
    mx, my = a * c.lens + W / 2 - .5, b * c.lens + H / 2 - .5; return None if max(np.abs(mx - x).max(), np.abs(my - y).max()) < .25 else (np.float32(mx), np.float32(my))


@functools.cache
def grit():
    """The camera's noise by brightness, measured in the footage where nothing else is: the calmest small blocks of one frame against the next."""
    a, b = cv2.imread("plate/0001.png").astype(np.float32), cv2.imread("plate/0002.png").astype(np.float32); hi = lambda q: q - cv2.GaussianBlur(q, (0, 0), 1.2); n = hi(a); k = 16; h, w = H // k * k, W // k * k; cell = lambda q: q[:h, :w].reshape(h // k, k, w // k, k, 3); s, m = cell(n).std((1, 3)).mean(2).ravel(), cell(a).mean((1, 3, 4)).ravel(); out = []
    for lo in range(0, 256, 32): i = (m >= lo) & (m < lo + 32); out.append(np.percentile(s[i], 15) if i.sum() > 20 else np.nan)
    out = np.array(out); ok = ~np.isnan(out); return np.interp(np.arange(256), np.arange(16, 256, 32)[ok], out[ok]).astype(np.float32)


def front(f):
    """What was really there and stands nearer stays in front."""
    m = np.zeros((H, W), np.float32)
    for keys in S.FRONT.values(): k = sorted(keys); q = np.array([[np.interp(f, k, [keys[i][j][a] for i in k]) for a in (0, 1)] for j in range(len(keys[k[0]]))]); cv2.fillPoly(m, [np.int32(q.round())], 1.)
    return cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]


def shake(f):
    """Shift and turn of the hand after each jolt: a knock that dies away, and never before it."""
    d = np.zeros(3)
    for i, (at, hard) in enumerate(S.JOLTS):
        t = (f - at) / S.FPS
        if t >= 0: e = hard * np.exp(-t * 5.5); d += e * np.array([np.sin(t * 41 + i), 1.3 * np.cos(t * 53 + 2 * i), .7 * np.sin(t * 33 + 3 * i)])
    return d * S.SHAKE


def frame(f, parts=("cg", "shade"), still=False):
    p = raw(f); keep = p.copy(); p2 = f"cg/{f:04d}.exr"; c = exr(p2); s = exr(f"cg/{f:04d}_shade.exr"); M = lens()
    if c is None or s is None: sys.exit(f"{p2} is missing: film.sh render")
    if M: c, s = (cv2.remap(a, *M, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for a in (c, s))
    a = np.clip(c[..., 3:], 0, 1); air = cv2.resize(p[:H // 2], (1, 1), interpolation=cv2.INTER_AREA)[0, 0]; q = np.maximum(c[..., :3], 0) * (1 - S.HAZE) + air * a * S.HAZE; knee = .75; q = np.where(q > knee, knee + (1 - knee) * (1 - np.exp(-(q - knee) / (1 - knee))), q); q = cv2.GaussianBlur(q, (0, 0), .55)          # no white harder and no edge sharper than the phone's
    o = p * np.clip(s, 0, 1.3) * (1 - a) + q; g = front(f); o = o * (1 - g) + keep * g; out = np.clip(o, 0, 1) ** (1 / 2.2) * 255; grain = np.random.default_rng(f).standard_normal((H, W, 3), np.float32); grain = (grain * .8 + grain.mean(2, keepdims=True) * .9) * grit()[np.uint8(out.mean(2))][..., None]; out += grain * a * (1 - g)
    if not still and S.SHAKE: dx, dy, r = shake(f); z = 1 + 2.6 * S.SHAKE * max([h for _, h in S.JOLTS], default=0) / W; m = cv2.getRotationMatrix2D((W / 2, H / 2), r * .03, z); m[:, 2] += dx, dy; out = cv2.warpAffine(out, m, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return np.uint8(np.clip(out, 0, 255) + .5)


if __name__ == "__main__":
    os.makedirs("frames", exist_ok=True); arg = sys.argv[1:]
    for f in ([int(v) for v in arg[1].split(",")] if arg[0] == "only" else range(int(arg[0]), int(arg[1]) + 1)): cv2.imwrite(f"frames/{f:04d}.png", frame(f), [cv2.IMWRITE_PNG_COMPRESSION, 2])
