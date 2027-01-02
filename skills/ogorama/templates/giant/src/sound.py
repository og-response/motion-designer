"""sound.py out.wav: every sound of the shot, worked out from what moves: cache/fall.npz, cache/pose.npz and shot.py. Far things are heard later: 340 m/s."""
import json, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter, sosfilt
import rig, shot as S

SR = 48000; n = int(S.LAST / S.FPS * SR); R = np.random.default_rng(3); dry = np.zeros((2, n + 3 * SR)); wet = np.zeros_like(dry); FAR = float(np.linalg.norm(json.load(open("cache/camera.json"))["C"][60])) / 340
bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x); sec = lambda f: (f - 1) / S.FPS + FAR; span = lambda s: np.arange(int(s * SR)) / SR


def put(x, at, pan, g, w=.5):
    i = int(at * SR); m = min(len(x), dry.shape[1] - i); pan = np.clip(pan, 0, 1)
    if m > 0: a = np.array([np.cos(pan * np.pi / 2), np.sin(pan * np.pi / 2)])[:, None] * x[:m] * g; dry[:, i:i + m] += a; wet[:, i:i + m] += a * w


def file(path):
    """Any sound file as mono at our rate, and as loud as every other line."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout; v = np.frombuffer(raw, np.float32).astype(float); loud = v[np.abs(v) > .02]; return v / np.sqrt((loud ** 2).mean()) if loud.size else v


def boom(hz, long): k = span(long); return np.sin(2 * np.pi * (hz * k + hz * .16 * (1 - np.exp(-k * 16)))) * np.exp(-k * 3.6 / long * 1.4)
def crack():
    """Ice under tension: the high notes of a break run ahead of the low ones, so it sounds as a falling chirp."""
    k = span(.5); f = 260 + 3800 * np.exp(-k * 26); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-k * 13) * .6 + bp(R.standard_normal(k.size), 1200, 9000) * np.exp(-k * 60) * 1.4


def ring(size):
    """A block that is struck: a few notes of its own, lower for a bigger one, and the crunch."""
    k = span(.35 + .3 * size); f = 620 / max(size, .25) * R.uniform(.85, 1.2); x = sum(np.sin(2 * np.pi * f * m * k + R.random() * 6) * np.exp(-k * (16 + 9 * j) / max(size, .4) ** .5) / (1 + j) for j, m in enumerate((1, 1.58, 2.31, 3.4))); return x * .3 + bp(R.standard_normal(k.size), 500, 7000) * np.exp(-k * 34) * .8 + bp(R.standard_normal(k.size), 70, 380) * np.exp(-k * 15) * 1.1


def roar(long):
    """A chest: slow uneven pulses, through a throat whose notes move as the jaw opens, with the breath in it."""
    k = span(long); e = k / long; f0 = (44 + 26 * np.sin(np.pi * np.clip(e * 1.15, 0, 1)) ** .8 - 12 * e) * (1 + .05 * np.interp(k * 19, np.arange(400), R.standard_normal(400))); ph = np.cumsum(f0) / SR; x = np.zeros(k.size)
    for m, g in ((1, 1.), (.5, .8), (1.49, .5), (2.02, .35)): q = (ph * m) % 1; x += g * (np.exp(-q * 9) - .11) * (1 + .5 * np.interp(k * 41 * m, np.arange(4000), R.standard_normal(4000)))
    x += bp(R.standard_normal(k.size), 90, 2600) * (.25 + .5 * np.exp(-((ph * 1) % 1) * 4)) * 1.3; out = np.zeros(k.size); size = 2400
    for i in range(0, k.size, size // 2):                                   # the throat, piece by piece
        w = x[i:i + size]; u = np.sin(np.pi * min(i / k.size * 1.1, 1)); y = w * 0
        for f, b, g in ((170 + 190 * u, 70, 1.), (480 + 380 * u, 130, .8), (1150 + 500 * u, 260, .42), (2500, 600, .16)): r = np.exp(-np.pi * b / SR); y += lfilter([(1 - r) * g * 3], [1, -2 * r * np.cos(2 * np.pi * f / SR), r * r], w)
        out[i:i + size] += y * np.hanning(size)[:len(w)]
    out = np.tanh(out / out.std() * .9); return (out + bp(out, 28, 90) * 1.6) * np.minimum(k / .16, 1) * np.minimum(1, (long - k) / (.45 * long)) ** 1.3


def main():
    D = np.load("cache/fall.npz"); I = np.load("cache/ice.npz"); X = D["x"].astype(float); V = np.diff(X, axis=0, prepend=X[:1]) * S.FPS; jolt = np.linalg.norm(np.diff(V, axis=0, prepend=V[:1]), axis=2); start = I["start"]; size = np.array([np.sqrt(np.prod(np.ptp(r, axis=0))) for r in np.split(I["ring"], start[1:-1])]); P = np.load("cache/pose.npz"); pan = lambda x: .5 + x / 26
    for at, reach in S.BLOWS:                                                # a blow from under the ice, then the cracks run
        put(boom(34, 1.5), sec(at), .5, 1.1); put(bp(R.standard_normal(SR), 40, 300) * np.exp(-span(1) * 7), sec(at), .5, 1.5)
        for _ in range(int(7 * reach)): r = reach * R.random(); put(crack(), sec(at) + r / (9 * S.FPS) + R.exponential(.09), .5 + R.uniform(-.3, .3), .13 * R.uniform(.3, 1.) ** 2, 1.)
    top = [(jolt[f, k] * size[k] ** 1.5, f, k) for f, k in zip(*np.where(jolt > 2.2))]
    for e, f, k in sorted(top)[::-1][:420]: put(ring(size[k]), sec(f + 1) + R.uniform(0, 1 / S.FPS), pan(X[f, k, 0]), .05 * min(e, 16) ** .8)
    for at, side in zip(rig.HITS, (1, -1)):                                  # a hand of tons comes down
        put(boom(29, 2.2), sec(at), .5 + .12 * side, 1.9); put(bp(R.standard_normal(SR), 50, 900) * np.exp(-span(1) * 10), sec(at), .5 + .12 * side, 2.2, .8); [put(crack(), sec(at) + R.exponential(.12), .5 + .2 * side * R.random(), .12, 1.) for _ in range(14)]
    t = np.arange(n + 3 * SR) / SR; go = lambda a: np.interp(t, (np.arange(len(a))) / S.FPS + FAR, a, right=0); air = R.standard_normal((2, t.size)); sp = np.array([np.linalg.norm(V[f] * size[:, None] ** 1.5) for f in range(S.LAST)]); rush = go(np.convolve(sp, np.ones(5) / 5, "same") / max(sp.max(), 1e-9)); own = P["shield"][:, :3, 3]; heave = go(np.r_[0, np.linalg.norm(np.diff(own, axis=0), axis=1) * S.FPS] / 5)
    for c in (0, 1): dry[c] += bp(air[c], 300, 5200) * rush * .22 + bp(air[c], 35, 160) * (rush * .9 + heave * .55) * (1 + .5 * np.interp(t * 17, np.arange(400), R.standard_normal(400)))
    water = go(np.convolve([np.load(f"cache/spray/{f:04d}.npz")["drop_p"].shape[0] for f in range(1, S.LAST + 1)], np.ones(5) / 5, "same") / 9e4)
    for c in (0, 1): dry[c] += bp(R.standard_normal(t.size), 700, 7000) * np.clip(water, 0, 1.2) * .20
    a, b = S.ROAR; put(roar((b - a) / S.FPS + .5), sec(a), .47, .62, .9)
    ir = np.array([bp(R.standard_normal(int(2.6 * SR)), 120, 3200) * np.exp(-6.9 * span(2.6) / 2.2) for _ in (0, 1)])            # the mountains answer
    for d, g in ((.0, 1.), (.62, .5), (1.05, .3)): i = int(d * SR); ir[:, i:i + 4000] += R.standard_normal((2, 4000)) * np.exp(-np.arange(4000) / 900) * g * .8
    ir /= np.sqrt((ir ** 2).sum(1))[:, None]; out = (dry + np.array([fftconvolve(wet[c], ir[c])[:dry.shape[1]] for c in (0, 1)]) * .5)[:, :n]
    gust = np.interp(np.arange(n) / SR * .9, np.arange(99), 1 + .4 * R.standard_normal(99)); out += np.array([bp(R.standard_normal(n), 140, 900) for _ in (0, 1)]) * .018 * gust
    if S.ROOM and os.path.exists("cache/room.wav"): v = wavfile.read("cache/room.wav")[1].T / 32768.; m = min(v.shape[1], n); out[:, :m] += v[:, :m] * S.ROOM
    lines = [(int(at * SR), file(p) * .16, p) for at, p in S.VOICE]; duck = np.ones(n)
    for i, v, p in lines:
        if i + len(v) > n: sys.exit(f"{p} is cut: it ends at {(i + len(v)) / SR:.2f} s, the film at {n / SR:.2f} s")
        duck[max(i - 3000, 0):i + len(v)] = .4
    k = np.hanning(9600); out *= np.convolve(np.pad(duck, 4800, mode="edge"), k / k.sum(), "same")[4800:-4800] * np.minimum(1, (n - np.arange(n)) / (.12 * SR)) * .5
    for i, v, _ in lines: out[:, i:i + len(v)] += v
    wavfile.write(sys.argv[1], SR, np.float32(np.tanh(out.T))); e = np.array([np.sqrt((out[:, int(i * SR / 2):int((i + 1) * SR / 2)] ** 2).mean()) for i in range(int(n / SR * 2))]); print("SOUND", f"{n / SR:.2f} s, each half second in dB:", *np.round(20 * np.log10(e + 1e-9)).astype(int))


if __name__ == "__main__": main()
