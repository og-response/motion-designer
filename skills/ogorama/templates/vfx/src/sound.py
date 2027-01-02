"""sound.py out.wav: every sound of the shot, on the frame where it happens. VOICE and ROOM are in shot.py."""
import os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt
import shot as S

SR = 48000; n = int(S.END / S.FPS * SR); R = np.random.default_rng(3); dry = np.zeros((2, n + SR)); wet = np.zeros((2, n + SR)); t = np.arange(n) / SR
bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
sec = lambda f: (f - 1) / S.FPS


def put(x, at, pan, g, w=.3):
    i = int(at * SR); m = min(len(x), dry.shape[1] - i)
    if m > 0: a = np.array([np.cos(pan * np.pi / 2), np.sin(pan * np.pi / 2)])[:, None] * x[:m] * g; dry[:, i:i + m] += a; wet[:, i:i + m] += a * w


def file(path):
    """Any sound file as mono at our rate, and as loud as every other line."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout; v = np.frombuffer(raw, np.float32).astype(float); loud = v[np.abs(v) > .02]; return v / np.sqrt((loud ** 2).mean()) if loud.size else v


def main():
    hero = max(S.TRAVEL, key=lambda x: x["size"][1]) if S.TRAVEL else None; NOTES = [523, 587, 659, 784, 880, 1047]
    for i, x in enumerate(S.TRAVEL):
        a, b = sec(x["leave"]), sec(x["land"]); big = x is hero; k = np.arange(int(.05 * SR)) / SR; put(np.sin(2 * np.pi * (620 + 70 * (i % 7)) * k * (1 + 3 * k)) * np.exp(-k * 90), a, .4, .16)      # it comes unstuck
        m = int((b - a) * SR); e = np.linspace(0, 1, m); air = R.standard_normal(m); near = np.sin(np.pi * e) ** 2.2; put((bp(air, 180, 700) * 1.1 + bp(air, 900, 3800) * near * .8) * near * (1 + .55 * np.sin(2 * np.pi * (9 + 2 * (i % 7)) * e * (b - a) + i)), a, .35 + .3 * x["q"][0], .34 if big else .13, .5)      # louder as it passes
        if not big:
            k = np.arange(int(.9 * SR)) / SR; f = NOTES[i % 6]; put(np.sin(2 * np.pi * f * k) * np.exp(-k * 6) * .5 + np.sin(2 * np.pi * f * 2.76 * k) * np.exp(-k * 14) * .2, b, .3 + .4 * x["q"][0], .2, 1.); put(np.sin(2 * np.pi * (110 * k - 60 * k * k)) * np.exp(-k * 17), b, .5, .3, .5)
    if S.PICTURE and S.OPENS < S.END:                                       # the picture opens
        at = sec(S.OPENS); k = np.arange(int(2.2 * SR)) / SR; put(np.sin(2 * np.pi * (46 * k + 7 * (1 - np.exp(-k * 14)))) * np.exp(-k * 2.6), at, .5, .95, .35); put(bp(R.standard_normal(k.size), 80, 1500) * np.exp(-k * 9), at, .5, .8, .8)
        for j, f in enumerate((261.6, 392, 523.3, 659.3, 987.8)): put(np.sin(2 * np.pi * f * k + R.random() * 6) * np.minimum(k / .02, 1) * np.exp(-k * (1.7 + .3 * j)), at + .02 * j, .3 + .1 * j, .085, 1.)
    ir = np.array([bp(R.standard_normal(int(.7 * SR)), 200, 5000) * np.exp(-6.9 * np.arange(int(.7 * SR)) / SR / .6) for _ in (0, 1)]); ir /= np.sqrt((ir ** 2).sum(1))[:, None]; out = (dry + np.array([fftconvolve(wet[c], ir[c])[:dry.shape[1]] for c in (0, 1)]) * .55)[:, :n]
    hum = bp(R.standard_normal(n), 90, 260); out += hum / hum.std() * .006
    if S.WATER:                                                             # threads, then a fall, then a room that fills: the splash gets deeper with the water
        a = sec(S.WATER["start"]); few = np.clip((t - a) / 1.3, 0, 1); big = np.clip((t - a - 1.1) / 1.6, 0, 1) ** 1.3; deep = np.clip((t - a - 1.5) / 5, 0, 1); noise = R.standard_normal((2, n)); part = lambda lo, hi: np.array([bp(c, lo, hi) for c in noise]); out += (part(900, 6500) * .55 * (1 - .45 * deep) + part(160, 900) * (.9 + .4 * deep) + part(45, 170) * 1.5 * deep) * np.interp(t * 14, np.arange(4000), 1 + .28 * R.standard_normal(4000)) * (.02 * few ** 2 * (1 - big) + .16 * big)
        for _ in range(int(40 * max(t[-1] - a, 0))): at = a + .15 + R.random() * (t[-1] - a); k = np.arange(int(.1 * SR)) / SR; i = int(at * SR); p = R.random(); x = np.sin(2 * np.pi * R.uniform(260, 1500) * k * (1 + 1.5 * k)) * np.exp(-k * 55); m = min(len(x), n - i); out[:, i:i + m] += np.array([1 - p, p])[:, None] * x[:max(m, 0)] * R.uniform(.015, .06)
    if S.ROOM and os.path.exists("cache/room.wav"): v = wavfile.read("cache/room.wav")[1].T / 32768.; m = min(v.shape[1], n); fade = np.minimum(1, (m - np.arange(m)) / (.5 * SR)); out[:, :m] += v[:, :m] * fade * S.ROOM
    duck = np.ones(n); lines = [(int(at * SR), file(path) * .15, path) for at, path in S.VOICE]
    for i, v, path in lines:
        if i + len(v) > n: sys.exit(f"{path} is cut: it ends at {(i + len(v)) / SR:.2f} s, the film at {n / SR:.2f} s")
        duck[max(i - 3000, 0):i + len(v)] = .42
    k = np.hanning(9600); out *= np.convolve(np.pad(duck, 4800, mode="edge"), k / k.sum(), "same")[4800:-4800] * np.minimum(1, (n - np.arange(n)) / (.25 * SR))
    for i, v, _ in lines: out[:, i:i + len(v)] += v
    wavfile.write(sys.argv[1], SR, np.float32(np.tanh(out.T * 1.1))); print("SOUND", f"{n / SR:.2f} s,", len(lines), "lines")


if __name__ == "__main__": main()
