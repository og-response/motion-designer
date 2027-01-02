"""split.py: how it was done: what was filmed, the film, its layers one after another, a last card. Writes split/0001.png and on.
   split.py time prints the seconds of every part, to lay a voice on."""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import itertools, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import shot as S, space as P
from track import draw

w, h, fps = S.W, S.H, S.FPS; U = min(w, h) / 1080; clip = lambda x: np.clip(x, 0, 1); ease = lambda x: clip(x) ** 2 * (3 - 2 * clip(x)); tone = lambda a: np.uint8(clip(a) ** (1 / 2.2) * 255)
def font(s): return ImageFont.truetype(S.FONT, int(s * U)) if S.FONT else ImageFont.load_default(int(s * U))
def read(d, f): return cv2.imread(f"{d}/{int(f):04d}.png")
def exr(d, f): return cv2.imread(f"{d}/{int(f):04d}.exr", -1)


def filmed(f):
    """The footage. A picture in it that belongs to somebody else (shot.BLUR) is out of focus."""
    a = read("plate", f)
    for name in S.BLUR: m = np.zeros((h, w), np.float32); q = P.quad(name, f); c = q.mean(0); cv2.fillPoly(m, [np.int32(np.clip(c + (q - c) * 1.03, -2e4, 2e4))], 1.); b = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (w // 40, h // 40), interpolation=cv2.INTER_AREA), (0, 0), 1.1), (w, h), interpolation=cv2.INTER_CUBIC); a = np.uint8(a * (1 - m[..., None]) + b * m[..., None])
    return a


def tracked(f):
    a = np.uint8(filmed(f) * .8); o = a.copy()
    for (name, p), c in zip(S.PLANES.items(), itertools.cycle(((90, 210, 255), (140, 255, 120), (255, 160, 90)))):
        if f <= p.get("until", 9999): draw(o, P.quad(name, f), c, 8)
    return cv2.addWeighted(a, .3, o, .7, 0)


def things(f): e = exr("things", f); g = np.full((h, w, 3), .018, np.float32); g[::60] = g[:, ::60] = .04; return tone(g if e is None else g * (1 - e[..., 3:]) + e[..., :3] * .85)
def clay(f): return tone(exr("clay", f)[..., :3])
def wipe(a, b, k):
    x = int(ease(k) * (w + 8)); o = a.copy(); o[:, :x] = b[:, :x]
    if 0 < x < w: o[:, max(x - 3, 0):x + 3] = 255
    return o
def lay(a, big, small, t):
    k = ease(t / .22); l = Image.new("L", (w, h)); d = ImageDraw.Draw(l); y = h * .155 + 16 * (1 - k); d.text((w * .083, y), big, font=font(74), fill=255)
    if small: d.text((w * .085, y + 98 * U), small, font=font(40), fill=215)
    s = cv2.GaussianBlur(np.float32(l), (0, 0), 16) / 255; m = np.float32(l)[..., None] / 255 * k; return np.uint8(a * (1 - np.clip(s * 1.6, 0, .75) * k)[..., None] * (1 - m) + 255 * m)


a0, b0 = (min(t["leave"] for t in S.TRAVEL), max(t["land"] for t in S.TRAVEL)) if S.TRAVEL else (1, P.N)
PARTS = [("filmed", P.N / fps), ("film", S.END / fps), ("track", 1.4)]
if S.PICTURE or S.TRAVEL: PARTS.append(("clean", 1.4))
if S.TRAVEL: PARTS.append(("things", 2.6))
if S.WATER: PARTS.append(("water", 3.2))
PARTS.append(("card", 2.5)); STARTS = np.cumsum([0] + [p[1] for p in PARTS]); TOTAL = int(round(STARTS[-1] * fps))


def frame(i):
    k = int(np.searchsorted(STARTS * fps, i + .01, "right") - 1); name, long = PARTS[k]; t = i / fps - STARTS[k]; say = S.SPLIT.get(name, ("", "")); e = t / long
    if name == "filmed": return lay(filmed(min(int(t * fps + .01) + 1, P.N)), *say, t + .3)
    if name == "film": return read("frames", min(int(t * fps + .01) + 1, S.END))
    if name == "track": return lay(tracked(1 + int(e * .7 * P.N)), *say, t)
    if name == "clean": s = min(a0, P.N); f = s + int(e * (min(b0, P.N) - s)); return lay(wipe(filmed(f), read("bare", f), (e - .1) / .6), *say, t)
    if name == "things": f = a0 + int(e * (b0 - a0)); return lay(wipe(things(f), read("frames", f), (e - .5) / .35), *say, t)
    if name == "water": f = min(S.WATER["start"] + 38 + int(t * fps * .7), S.END); return lay(wipe(clay(f), read("frames", f), (e - .45) / .35), *say, t)
    a = read("frames", min(S.END - int((1 - e) * long * fps * .5), S.END)) * (1 - .55 * clip(t / .4)); l = Image.new("L", (w, h)); d = ImageDraw.Draw(l)
    for s, y, line in zip((120, 44), (.45, .52), say): d.text((w / 2, h * y), line, font=font(s), fill=255, anchor="mm")
    m = np.float32(l)[..., None] / 255 * clip(t / .3); return np.uint8(a * (1 - m) + 255 * m)


if __name__ == "__main__":
    for (name, long), at in zip(PARTS, STARTS): print(f"PART {name} {at:.2f} {long:.2f}")
    if sys.argv[1:] != ["time"]:
        os.makedirs("split", exist_ok=True)
        for i in range(*[int(x) for x in sys.argv[1:3]]) if len(sys.argv) > 2 else range(TOTAL): cv2.imwrite(f"split/{i + 1:04d}.png", frame(i))
