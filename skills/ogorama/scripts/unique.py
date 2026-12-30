"""Is this film a copy of something? Compares it with other videos, picture by picture and sound by sound.

unique.py FILM OTHER... [--sheet out/unique.jpg] [--json out/unique.json]

OTHER: videos, or folders of videos: the references a film was inspired by, and earlier films.
Finds a shot that was taken over even when it is cropped, mirrored, recoloured, sped up or sits inside a phone's
screen recording, and music that was taken over at the same speed and pitch. Proves on every run that it can:
altered copies of the film itself must be caught, or the run fails. Ends with 1 when something matches.

It does not judge ideas: search the web for the film's one-sentence idea as well (reference/unique.md).
Needs ffmpeg and numpy. Nothing leaves the computer.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # the comparisons already share the processor
try:
    import numpy as np
except ImportError:
    sys.exit("unique.py needs numpy: python -m pip install numpy")

FPS = 4               # frames compared per second
SIDE = 144            # the short side of a frame while it is compared
COARSE, FINE = 12, 32 # cells along the side of a compared picture: to find a place, to judge it
BROAD = 1 / 6         # light that varies more slowly than this share of the picture is not its drawing
PLAIN = 6             # differences of brightness below this are noise, not drawing
SAYS = 0.02           # the share of a picture that must have a drawing in it
RUN = 6               # frames in a row that must agree: 1.5 s
SAME_PICTURE = 0.72   # agreement of a run from which it is the same picture: copies give 0.83 and more, strangers 0.61 at most
SAME_SOUND = 8.0      # times more matching sound marks at one offset than chance gives
RATE = 11025
VIDEOS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def run(args):
    r = subprocess.run(args, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace").strip().splitlines()[-1:] or "ffmpeg failed")
    return r.stdout


def load(path):
    """The film's frames, small and grey, and its sound; kept in the temp folder, since decoding is the slow part."""
    path = Path(path)
    st = path.stat()
    key = hashlib.sha1(f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}|{FPS}|{SIDE}|{RATE}".encode()).hexdigest()[:20]
    kept = Path(tempfile.gettempdir()) / "ogorama-unique" / f"{key}.npz"
    if kept.exists():
        z = np.load(kept)
        return z["frames"], z["sound"]
    info = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]))["streams"]
    v = next(s for s in info if s["codec_type"] == "video")
    w, h = v["width"], v["height"]
    if any(abs(int(d.get("rotation", 0))) == 90 for d in v.get("side_data_list", [])):
        w, h = h, w
    k = SIDE / min(w, h)
    w, h = round(w * k), round(h * k)
    raw = run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"fps={FPS},scale={w}:{h}:flags=area,format=gray",
               "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w)
    sound = np.zeros(0, np.float32)
    if any(s["codec_type"] == "audio" for s in info):
        sound = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(RATE),
                                   "-f", "f32le", "-"]), np.float32)
    kept.parent.mkdir(exist_ok=True)
    np.savez(kept, frames=frames, sound=sound)
    return frames, sound


# ---- pictures

def cells(total, box, n):
    """Mean brightness of n × n cells of a box (x, y, w, h) in every frame, from summed-area tables."""
    x, y, w, h = box
    xs = np.round(x + np.arange(n + 1) * w / n).astype(int)
    ys = np.round(y + np.arange(n + 1) * h / n).astype(int)
    c = total[:, ys][:, :, xs]
    area = np.maximum(np.diff(ys)[:, None] * np.diff(xs)[None], 1)
    return (c[:, 1:, 1:] - c[:, :-1, 1:] - c[:, 1:, :-1] + c[:, :-1, :-1]) / area.astype(np.float32)


def around(x, r):
    """The mean of the (2r + 1)² cells around each cell."""
    s = 2 * r + 1
    t = np.pad(x, ((0, 0), (r + 1, r), (r + 1, r)), mode="edge").cumsum(1, dtype=np.float64).cumsum(2)
    return ((t[:, s:, s:] - t[:, :-s, s:] - t[:, s:, :-s] + t[:, :-s, :-s]) / (s * s)).astype(np.float32)


def marks(c):
    """What is left of a picture when brightness, contrast, tone curve and broad light are taken out: its drawing.
    Rows of unit length, so that a product of two is their agreement, -1 to 1. A picture that says too little to be
    told from another (a plain ground, one edge, one dot) is zeros."""
    f, n = len(c), c.shape[1]
    r = max(1, round(n * BROAD))
    m = around(c, r)
    d = ((c - m) / np.sqrt(np.maximum(around(c * c, r) - m * m, 0) + PLAIN ** 2)).reshape(f, -1)
    d -= d.mean(1, keepdims=True)
    e = d * d
    size = e.sum(1, keepdims=True)
    says = size ** 2 / np.maximum((e * e).sum(1, keepdims=True), 1e-9) / (n * n)   # the share of cells that speak
    return np.where((says > SAYS) & (size > 1e-6), d / np.sqrt(np.maximum(size, 1e-6)), 0).astype(np.float32)


def table(frames):
    t = np.zeros((len(frames), frames.shape[1] + 1, frames.shape[2] + 1), np.int32)
    t[:, 1:, 1:] = frames.cumsum(1, dtype=np.int32).cumsum(2, dtype=np.int32)
    return t


def boxes(w, h, aspect):
    """Every place in a w × h frame where a picture of this aspect may sit."""
    out = []
    widest = min(w, h * aspect)
    for k in (1, .9, .8, .7, .6, .5):
        bw, bh = widest * k, widest * k / aspect
        nx, ny = (int(np.ceil((a - b) / (b * .09))) + 1 for a, b in ((w, bw), (h, bh)))
        out += [((w - bw) * i / max(1, nx - 1), (h - bh) * j / max(1, ny - 1), bw, bh) for i in range(nx) for j in range(ny)]
    return out


PACES = (.5, .67, .8, 1, 1.25, 1.5, 2)


def pictures(film, other):
    """The best run of agreeing frames: (agreement, film time, other time, film box, other box, mirrored)."""
    if len(film) < RUN or len(other) < RUN:
        return (0, 0, 0, None, None, False)
    H, W = film.shape[1:]
    h, w = other.shape[1:]
    sides = [(m, table(film[:, :, ::-1] if m else film)) for m in (False, True)]
    # The whole film frame, and its middle in case the other video was cropped more than the film.
    mine = [(0, 0, W, H), (W * .15, H * .15, W * .7, H * .7)]
    theirs = table(other)
    found = []
    for a in mine:
        A = np.stack([marks(cells(t, a, COARSE)) for _, t in sides])             # side, frame, marks
        places = boxes(w, h, a[2] / a[3])
        best = np.zeros((0, 6))
        for b in places:
            S = A @ marks(cells(theirs, b, COARSE)).T                            # side, film frame, other frame
            for pace in PACES:
                step = np.round(np.arange(RUN) * pace).astype(int)
                nf, no = S.shape[1] - RUN + 1, S.shape[2] - step[-1]
                if no < 1:
                    continue
                D = sum(S[:, i:i + nf, step[i]:step[i] + no] for i in range(RUN)) / RUN
                for m in (0, 1):
                    f, o = np.unravel_index(D[m].argmax(), D[m].shape)
                    found.append((float(D[m][f, o]), int(f), int(o), a, b, m, pace))
    found.sort(key=lambda r: -r[0])
    # The coarse look finds the places; a finer one, moved a little around each, judges them.
    best = (0, 0, 0, None, None, False)
    kept = []
    for r in found:
        if len(kept) < 14 and not any(abs(r[1] - q[1]) < 3 and abs(r[2] - q[2]) < 3 and r[3] == q[3] and r[5] == q[5]
                                      and abs(r[4][0] - q[4][0]) + abs(r[4][1] - q[4][1]) < r[4][2] * .15 for q in kept):
            kept.append(r)
    for _, f, o, a, b, m, pace in kept:
        A = marks(cells(sides[m][1][f:f + RUN], a, FINE))
        step = o + np.round(np.arange(RUN) * pace).astype(int)
        t = theirs[step]
        spot, top = b, -1
        for grain in (.045, .022, .011):
            tries = [(x, y, k) for x in (-1, 0, 1) for y in (-1, 0, 1) for k in (-1, 0, 1)]
            base = spot
            for x, y, k in tries:
                bw, bh = base[2] * (1 + k * grain), base[3] * (1 + k * grain)
                c = (base[0] + base[2] / 2 + x * grain * base[2] - bw / 2, base[1] + base[3] / 2 + y * grain * base[3] - bh / 2, bw, bh)
                if c[0] < -.5 or c[1] < -.5 or c[0] + bw > w + .5 or c[1] + bh > h + .5:
                    continue
                s = float((A * marks(cells(t, c, FINE))).sum(1).mean())
                if s > top:
                    top, spot = s, c
        if top > best[0]:
            best = (top, f / FPS, o / FPS, a, spot, bool(m))
    return best


# ---- sound

def landmarks(x):
    """Pairs of loud points in the spectrum: (which pair, when)."""
    n, hop = 1024, 256
    if len(x) < RATE * 2 or np.abs(x).max() < 1e-3:
        return np.zeros((0, 2), np.int64)
    i = np.arange(0, len(x) - n, hop)[:, None] + np.arange(n)
    S = np.log(1e-6 + np.abs(np.fft.rfft(x[i] * np.hanning(n), axis=1)))[:, 4:400]
    top = S.copy()
    for axis, r in ((0, 9), (1, 9)):
        base = top.copy()
        for d in range(1, r + 1):
            for sign in (d, -d):
                top = np.maximum(top, np.roll(base, sign, axis))
    # The loudest points of every second, so that a quiet passage counts as much as a loud one.
    t, f = np.nonzero((S == top) & (S > S.mean(1, keepdims=True) + 1.2))
    out, reach = [], 45
    for k in range(1, 7):
        dt = t[k:] - t[:-k]
        ok = (dt > 1) & (dt < reach)
        out.append(np.stack([(f[:-k][ok] * 400 + f[k:][ok]) * reach + dt[ok], t[:-k][ok]], 1))
    return np.concatenate(out)


def sounds(a, b):
    """Matching marks at the best offset, over what chance gives; and the offset in seconds."""
    if not len(a) or not len(b):
        return 0, 0, 0
    b = b[b[:, 0].argsort()]
    lo, hi = np.searchsorted(b[:, 0], a[:, 0]), np.searchsorted(b[:, 0], a[:, 0], "right")
    off = [b[l:h, 1] - t for l, h, t in zip(lo, hi, a[:, 1]) if h > l]
    if not off:
        return 0, 0, 0
    off = np.concatenate(off)
    count = np.bincount(off - off.min())
    near = np.convolve(count, [1, 1, 1], "same")
    chance = max(1.0, len(off) * 3 / len(count))
    # At chance the best of many offsets is a few marks: ask for a clear multiple of that.
    return float(near.max() / (chance + 3 * np.sqrt(chance))), int(near.max()), float((near.argmax() + off.min()) * 256 / RATE)


# ---- altered copies, to prove that the comparison works on this film

def altered(frames):
    """The film as somebody would pass it off: mirrored, cropped, recoloured, 25 % faster, inside a phone's screen."""
    n, h, w = frames.shape
    c = frames[np.round(np.arange(0, n - 1, 1.25)).astype(int)]
    c = c[:, int(h * .07):int(h * .93), int(w * .07):int(w * .93)][:, :, ::-1]
    c = 255 * (c / 255.) ** .7 * .8 + 25
    H, W = int(c.shape[1] * 1.3), int(c.shape[2] * 1.16)
    out = np.full((len(c), H, W), 18.)
    y, x = int(H * .1), (W - c.shape[2]) // 2
    out[:, y:y + c.shape[1], x:x + c.shape[2]] = c
    out[:, int(H * .92):int(H * .95), ::7] = 220
    out[:, int(H * .7):int(H * .73), x:x + c.shape[2] // 2] = 240
    return np.clip(out, 0, 255).astype(np.uint8)


def noisy(x):
    """The film's sound under noise a third as loud, starting later."""
    r = np.random.default_rng(1)
    return np.concatenate([np.zeros(int(RATE * 3.3), np.float32), x + r.normal(0, np.sqrt((x ** 2).mean()) / 3, len(x)).astype(np.float32)])


def label(path):
    p = Path(path).resolve()
    return f"{p.parent.name}/{p.name}"[-52:] if len(p.stem) < 12 else p.name[:52]


def sheet(rows, film, out):
    """What was compared: for every video its nearest moment beside the film's, so a person can judge it too."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return print("no sheet: it needs pillow")
    tall = 260
    def tile(frames, t):
        im = Image.fromarray(frames[min(len(frames) - 1, int(t * FPS) + RUN // 2)])
        return im.resize((round(im.width * tall / im.height), tall))
    film = load(film)[0]
    pairs = [(r, tile(film, r["film_at"]), tile(load(r["file"])[0], r["other_at"])) for r in rows]
    per = 5
    wide = max(a.width + b.width for _, a, b in pairs) + 24
    im = Image.new("RGB", (wide * min(per, len(pairs)), (tall + 34) * -(-len(pairs) // per)), "#15161a")
    draw = ImageDraw.Draw(im)
    for i, (r, a, b) in enumerate(pairs):
        x, y = i % per * wide + 10, i // per * (tall + 34) + 6
        im.paste(a.convert("RGB"), (x, y))
        im.paste(b.convert("RGB"), (x + a.width + 4, y))
        draw.text((x, y + tall + 6), f'{label(r["file"])[:26]}  {r["picture"]:.2f}', fill="#ff7a6b" if r["copied"] else "#c9ccd6")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    print(out)


PART = 60 * FPS       # a long video is compared a minute at a time, by several processes


def length(path):
    return len(load(path)[0])


def compare(film, other, start):
    """One comparison, in a process of its own. Without another video: the altered copy."""
    frames, sound = load(film)
    if other:
        f, x = load(other)
    else:
        f, x = altered(frames), noisy(sound) if len(sound) else sound
    pic = pictures(frames, f[start:start + PART + 2 * RUN])
    return (pic[0], pic[1], pic[2] + start / FPS, *pic[3:]), sounds(landmarks(sound), landmarks(x)) if start == 0 else (0, 0, 0)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("film")
    p.add_argument("others", nargs="+")
    p.add_argument("--sheet")
    p.add_argument("--json")
    a = p.parse_args()
    me = Path(a.film).resolve()
    files = []
    for o in map(Path, a.others):
        if not o.exists():
            sys.exit(f"{o}: not found")
        files += sorted(f for f in o.rglob("*") if f.suffix.lower() in VIDEOS) if o.is_dir() else [o]
    files = [str(f) for f in dict.fromkeys(files) if f.resolve() != me]
    if not files:
        sys.exit("nothing to compare the film with")
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 4) // 2))) as pool:
        long = dict(zip([a.film, *files], pool.map(length, [a.film, *files])))
        tasks = [(None, 0)] + [(f, k) for f in files for k in range(0, max(1, long[f] - 2 * RUN), PART)]
        parts = list(pool.map(compare, [a.film] * len(tasks), *zip(*tasks)))
    seen = [(max((p[0] for (f, _), p in zip(tasks, parts) if f == name), key=lambda v: v[0]), max((p[1] for (f, _), p in zip(tasks, parts) if f == name), key=lambda v: v[0]))
            for name in [None, *files]]
    (pic, *_), (snd, *_) = seen[0]
    quiet = not len(load(a.film)[1])
    proof = pic >= SAME_PICTURE and (quiet or snd >= SAME_SOUND)
    print(f"{'PASS' if proof else 'FAIL'}  an altered copy of this film is caught: picture {pic:.2f} (same from {SAME_PICTURE}), "
          + ("no sound to compare" if quiet else f"sound {snd:.0f}× (same from {SAME_SOUND:.0f}×)"))
    rows = []
    for name, ((pic, f, o, _, _, m), (snd, n, off)) in zip(files, seen[1:]):
        rows.append({"file": name, "seconds": round(long[name] / FPS, 1), "picture": round(pic, 3), "film_at": f, "other_at": o,
                     "mirrored": m, "sound": round(snd, 2), "sound_marks": n, "sound_offset": round(off, 2),
                     "copied": pic >= SAME_PICTURE or snd >= SAME_SOUND})
    rows.sort(key=lambda r: -max(r["picture"] / SAME_PICTURE, r["sound"] / SAME_SOUND))
    for r in rows:
        said = []
        if r["picture"] >= SAME_PICTURE:
            said.append(f"same picture at {r['film_at']:.1f}s, theirs at {r['other_at']:.1f}s{', mirrored' if r['mirrored'] else ''}")
        if r["sound"] >= SAME_SOUND:
            said.append(f"same sound, {r['sound_offset']:+.1f}s apart")
        print(f"{'COPY' if r['copied'] else 'PASS'}  {label(r["file"]):52}  picture {r['picture']:.2f}  sound {r['sound']:4.1f}×  {'; '.join(said)}")
    copied = [r for r in rows if r["copied"]]
    print("the comparison cannot be trusted for this film" if not proof else
          f"{len(copied)} of {len(rows)} videos share a shot or the sound" if copied else
          f"no shot and no sound shared with any of the {len(rows)} videos")
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps({"film": a.film, "control": {"picture": seen[0][0][0], "sound": seen[0][1][0], "passed": proof},
                                            "videos": rows}, indent=1), encoding="utf-8")
    if a.sheet:
        sheet(rows, a.film, a.sheet)
    sys.exit(1 if copied or not proof else 0)


if __name__ == "__main__":
    main()
