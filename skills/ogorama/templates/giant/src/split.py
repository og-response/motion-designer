"""split.py: how it was done: what was filmed, the film, its layers one after another, a last card. Writes split/0001.png and on.
   split.py time prints the seconds of every part, to lay a voice on."""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import functools, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import shot as S
from solve import Camera

cv2.setNumThreads(int(os.environ.get("THREADS", 0)) or -1); w, h, fps = S.W, S.H, S.FPS; U = min(w, h) / 1080; clip = lambda x: np.clip(x, 0, 1); ease = lambda x: clip(x) ** 2 * (3 - 2 * clip(x)); tone = lambda a: np.uint8(clip(a) ** (1 / 2.2) * 255); cam = Camera()
font = functools.cache(lambda s: ImageFont.truetype(S.FONT, int(s * U)) if S.FONT else ImageFont.load_default(int(s * U))); read = lambda d, f: cv2.imread(f"{d}/{int(f):04d}.png")
LAYERS = dict(ice=(30, 2.9), clay=(96, 2.5), powder=(72, 2.8))             # the first frame each layer shows, and for how many seconds
PARTS = [("filmed", 2.2), ("film", S.LAST / fps), ("track", 2.9), *[(k, v[1]) for k, v in LAYERS.items()], ("card", 3.2)]; STARTS = np.cumsum([0] + [p[1] for p in PARTS]); TOTAL = int(round(STARTS[-1] * fps))


def layer(name, f):
    """One layer over a dark field with a faint grid."""
    e = cv2.resize(cv2.imread(f"layers/{name}/{f:04d}.exr", -1), (w, h), interpolation=cv2.INTER_LINEAR); g = np.full((h, w, 3), .012, np.float32); g[::60] = g[:, ::60] = .028; return tone(g * (1 - e[..., 3:]) + e[..., :3] * .85)


def tracked(f, k):
    """The points the camera was solved from, the ground they gave, and a post as high as the beast: k from 0 to 1 draws them."""
    a = np.uint8(read("plate", f) * (1 - .45 * ease(k * 3))); o = a.copy(); see = lambda X: cam.pixel(np.float64(X), f)[0]
    far = np.linalg.norm(cam.points - cam.C[f - 1], axis=1); near = np.argsort(far)[:int(len(far) * ease(k * 2))]; uv = see(cam.points[near])
    for (x, y), d in zip(uv, far[near]):
        if 0 < x < w and 0 < y < h: cv2.circle(o, (int(x), int(y)), int(np.clip(90 / d ** .9, 3, 7)), (90, 230 - int(min(d, 110)), 255 if d < 60 else 120), -1, cv2.LINE_AA)
    reach = 14 * ease((k - .3) * 2.2)
    def line(p, q, c, t=2):
        X = np.linspace(p, q, 40); X = X[cam.pixel(X, f)[1] > .5]
        if len(X) > 1: cv2.polylines(o, [np.int32(np.clip(see(X), -2e4, 2e4))], False, c, t, cv2.LINE_AA)
    if reach > .5:
        for i in np.arange(-14, 15, 2.):
            r = np.sqrt(max(reach ** 2 - i * i, 0))
            if r: line((i, -r, 0), (i, r, 0), (255, 220, 120)); line((-r, i, 0), (r, i, 0), (255, 220, 120))
        t = np.linspace(0, 6.2832, 90); m = S.ICE["hole"] * min(reach / 9, 1); cv2.polylines(o, [np.int32(see(np.c_[np.cos(t) * m, np.sin(t) * m, t * 0]))], True, (90, 120, 255), 5, cv2.LINE_AA); u = 5.4 * S.SIZE * ease((k - .5) * 3); line((0, 0, 0), (0, 0, u + .01), (90, 120, 255), 7)
    return cv2.addWeighted(a, .2, o, .8, 0)


def wipe(a, b, k):
    x = int(ease(k) * (w + 8)); o = a.copy(); o[:, :x] = b[:, :x]
    if 0 < x < w: o[:, max(x - 3, 0):x + 3] = 255
    return o


def lay(a, big, small, t):
    k = ease(t / .22); l = Image.new("L", (w, h)); d = ImageDraw.Draw(l); y = h * .125 + 16 * (1 - k); d.text((w * .083, y), big, font=font(74), fill=255); d.text((w * .085, y + 98 * U), small, font=font(40), fill=215)
    s = cv2.GaussianBlur(np.float32(l), (0, 0), 16) / 255; m = np.float32(l)[..., None] / 255 * k; return np.uint8(a * (1 - np.clip(s * 1.6, 0, .75) * k)[..., None] * (1 - m) + 255 * m)


def frame(i):
    k = int(np.searchsorted(STARTS * fps, i + .01, "right") - 1); name, long = PARTS[k]; t = i / fps - STARTS[k]; say = S.SPLIT.get(name, ("", "")); e = t / long; now = int(t * fps + .01)
    if name == "filmed": return lay(read("plate", min(now + 1, S.LAST)), *say, t + .3)
    if name == "film": return read("frames", min(now + 1, S.LAST))
    if name == "track": return lay(tracked(min(20 + now, S.LAST), e * 1.25), *say, t)
    if name in LAYERS: f = min(LAYERS[name][0] + now, S.LAST); return lay(wipe(layer(name, f), read("frames", f), (e - .62) / .28), *say, t)
    a = read("frames", S.LAST) * (1 - .55 * clip(t / .4)); l = Image.new("L", (w, h)); d = ImageDraw.Draw(l)
    for s, y, line in zip((104, 42), (.45, .52), say): d.text((w / 2, h * y), line, font=font(s), fill=255, anchor="mm")
    m = np.float32(l)[..., None] / 255 * clip(t / .3); return np.uint8(a * (1 - m) + 255 * m)


if __name__ == "__main__":
    if sys.argv[1:] == ["layers"]: [print(k, a, min(a + int(s * fps), S.LAST)) for k, (a, s) in LAYERS.items()]; sys.exit()
    for (name, long), at in zip(PARTS, STARTS): print(f"PART {name} {at:.2f} {long:.2f}")
    if sys.argv[1:] != ["time"]:
        os.makedirs("split", exist_ok=True)
        for i in range(*[int(x) for x in sys.argv[1:3]]) if len(sys.argv) > 2 else range(TOTAL): cv2.imwrite(f"split/{i + 1:04d}.png", frame(i), [cv2.IMWRITE_PNG_COMPRESSION, 2])
