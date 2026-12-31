"""Sound from numbers: the hum of a studio, a hit on the cut, then a winter wood - wind, boots on snow in step with the lens, a ticking engine."""
import sys, os, math, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from timing import FPS, N as FRAMES, CUT as CUTF, STEP
SR = 48000; T = FRAMES / FPS; CUT = CUTF / FPS; n = int(SR * T); t = np.arange(n) / SR; r = np.random.default_rng(12)
def band(x, lo, hi, soft=.25):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; g = 1 / (1 + (lo / f) ** (2 / soft)) / (1 + (f / hi) ** (2 / soft)); return np.fft.irfft(F * g, len(x))
def slow(rate, seed): k = np.random.default_rng(seed); p = np.arange(0, T + 2 / rate, 1 / rate); v = k.random(len(p)); i = np.interp(t, p, v); return i
def add(buf, at, s, gain=1., pan=0.):
    i = int(at * SR); s = s[:max(0, n - i)]; buf[0, i:i + len(s)] += s * gain * math.cos((pan + 1) * math.pi / 4); buf[1, i:i + len(s)] += s * gain * math.sin((pan + 1) * math.pi / 4)
out = np.zeros((2, n)); after = np.clip((t - CUT) / .05, 0, 1)
# before the cut: a dry room, a soft pulse that rises
hum = np.sin(2 * np.pi * 55 * t) * .05 + np.sin(2 * np.pi * 110.4 * t) * .022; out += hum * (1 - after) * np.clip(t / .3, 0, 1)
rise = band(r.normal(size=n), 300, 5000) * np.clip((t - .7) / (CUT - .7), 0, 1) ** 3 * (t < CUT) * .55; out += rise
for i in range(4):
    e = np.arange(int(.09 * SR)) / SR; add(out, .10 + i * .5417, np.sin(2 * np.pi * 1250 * e) * np.exp(-e * 90) + r.normal(size=len(e)) * np.exp(-e * 300) * .5, .10)
# the cut
e = np.arange(int(2.6 * SR)) / SR; f = 38 + 74 * np.exp(-e * 11); hit = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-e * 2.1); hit += band(r.normal(size=len(e)), 60, 900) * np.exp(-e * 9) * .9; add(out, CUT, np.tanh(hit * 1.7), .62)
# wind in two layers, different on each side
for ch in (0, 1):
    w = band(r.normal(size=n), 120, 620); w /= w.std(); h = band(r.normal(size=n), 900, 3600); h /= h.std(); g = .35 + .65 * slow(.55, 5 + ch); out[ch] += (w * .019 * g + h * .0045 * (.3 + .7 * slow(.8, 9 + ch))) * after
# boots: a squeak of packed snow made of many tiny cracks; in step with the bob of the lens
k = 0; s0 = math.ceil(CUT * STEP) / STEP + .12
while s0 + k / STEP < T - .2:
    L = int(.34 * SR); e = np.arange(L) / SR; env = np.clip(e / .03, 0, 1) * np.exp(-np.clip(e - .05, 0, 1) * 13) + .55 * np.exp(-((e - .20) / .045) ** 2); c = np.zeros(L); m = 420; at = (r.beta(1.6, 3.0, m) * L * .95).astype(int); np.add.at(c, np.minimum(at, L - 1), r.normal(size=m) * r.random(m) ** 2); c = band(c, 700, 6500); c /= np.abs(c).max() + 1e-9; low = band(r.normal(size=L), 60, 260); low /= np.abs(low).max(); sq = np.sin(2 * np.pi * np.cumsum(620 + 260 * r.random() + 500 * e) / SR) * np.exp(-((e - .10) / .05) ** 2) * .05
    add(out, s0 + k / STEP, (c * .8 + low * np.exp(-e * 16) * .45 + sq) * env, .30 * r.uniform(.8, 1.1), -.18 if k % 2 else .18); k += 1
# hot metal ticking as it cools, louder when the lens is beside the car
for q in np.arange(CUT + 1.6, T - .3, .31):
    if r.random() < .62: e = np.arange(int(.05 * SR)) / SR; f0 = r.uniform(2300, 4200); add(out, q + r.uniform(0, .2), np.sin(2 * np.pi * f0 * e) * np.exp(-e * 150), .05 * math.exp(-((q - 8.6) / 2.4) ** 2), r.uniform(-.5, .5))
# a slow choir of soft tones: four chords that open while the lens walks from the lamp to the tail
def pad(notes, a, b, g):
    env = np.clip((t - a) / 1.6, 0, 1) * np.clip((b - t) / 1.8, 0, 1); env = env * env * (3 - 2 * env); p = np.zeros((2, n))
    for m in notes:
        f0 = 440 * 2 ** ((m - 69) / 12)
        for j, dt in enumerate((-.0016, .0004, .0019)):
            for h, w in ((1, 1.), (2, .34), (3, .12), (4, .05)): s = np.sin(2 * np.pi * f0 * (1 + dt) * h * t + r.uniform(0, 6.28) + .5 * np.sin(2 * np.pi * .11 * t + m)) * w * (55 / f0) ** .35; p[0] += s * (1 - .3 * (j - 1)); p[1] += s * (1 + .3 * (j - 1))
    return p * env * g
L = (T - CUT) / 4
for c, notes in enumerate(((33, 45, 52, 57, 60, 64), (29, 41, 53, 57, 60, 67), (36, 43, 52, 55, 60, 62), (31, 43, 50, 55, 59, 66))): out += pad(notes, CUT + c * L - (.2 if c else 0), CUT + (c + 1) * L + 1.5, .024)
# single glassy notes when a detail comes close: lamp, wheel, number, wheel, tail
for at, m in ((5.6, 76), (7.9, 79), (9.6, 72), (12.3, 81), (14.9, 84), (15.4, 79)):
    e = np.arange(int(3.2 * SR)) / SR; f0 = 440 * 2 ** ((m - 69) / 12); s = (np.sin(2 * np.pi * f0 * e) + .35 * np.sin(2 * np.pi * f0 * 2.01 * e) * np.exp(-e * 3) + .12 * np.sin(2 * np.pi * f0 * 4.02 * e) * np.exp(-e * 8)) * np.exp(-e * 1.7) * np.clip(e / .006, 0, 1); add(out, at, s, .050, .3 * math.sin(m))
D = int(.9 * SR); ir = np.stack([band(r.normal(size=D), 200, 3800) * np.exp(-np.arange(D) / SR * 5.5) for _ in range(2)]); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); N = n + D
for ch in (0, 1): out[ch] += np.fft.irfft(np.fft.rfft(out[ch], N) * np.fft.rfft(ir[ch], N), N)[:n] * .13
out *= np.clip((T - t) / .5, 0, 1); out = np.tanh(out / np.percentile(np.abs(out), 99.95) * .95) * .84; w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out.T * 32767).astype('<i2').tobytes()); w.close(); print('ok', T)
