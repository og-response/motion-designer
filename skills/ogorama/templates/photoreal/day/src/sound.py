"""The sound of the day, from numbers: birds at dawn, water, a felt piano, a note for every lamp, crickets. Everything wraps, so the end runs into the beginning. python sound.py out.wav"""
import sys, wave, numpy as np
from day import *
SR = 48000; M = int(round(N / FPS * SR)); r = np.random.default_rng(11); TAU = 2 * np.pi; OUT = np.zeros((M, 2)); WET = np.zeros((M, 2)); t = np.arange(M) / SR


def add(bus, x, beat, gain=1., pan=0.):
    i = (int(round(beat * S * SR)) + np.arange(len(x))) % M; p = (pan + 1) * np.pi / 4; np.add.at(bus[:, 0], i, x * gain * np.cos(p) * 1.414); np.add.at(bus[:, 1], i, x * gain * np.sin(p) * 1.414)


def band(x, lo, hi, soft=.25): f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9; w = 1 / (1 + (lo / f) ** (2 / soft)) / (1 + (f / hi) ** (2 / soft)); return np.fft.irfft(np.fft.rfft(x) * w, len(x))


def note(m, long=3.2, soft=.5):
    """A felt piano: partials a little sharp, three strings a little apart, the thump of the hammer."""
    f = 440 * 2 ** ((m - 69) / 12); e = np.arange(int(long * 1.5 * SR)) / SR; x = np.zeros(len(e))
    for k in range(1, 15):
        fk = f * k * np.sqrt(1 + .0004 * k * k)
        if fk > 9000: break
        for d in (-.35, 0, .4): x += np.sin(TAU * fk * 2 ** (d / 1200 * 2.2) * e + r.uniform(0, 6)) * k ** (-1.35 - soft) * np.exp(-e * (1.0 + .55 * k) * (f / 262) ** .35) / 3
    h = band(r.normal(size=len(e)), 90, 700) * np.exp(-e * 70) * .5; x = x * (1 - np.exp(-e * 420)) + h; end = np.clip((long * 1.5 - e) / .3, 0, 1); return x * end


def pad(ms, beats, bright=900):
    n = int((beats + 2.2) * S * SR); e = np.arange(n) / SR; x = np.zeros((n, 2)); env = np.clip(e / 1.5, 0, 1) ** 1.5 * np.clip((n / SR - e) / 1.7, 0, 1) ** 1.5
    for m in ms:
        f = 440 * 2 ** ((m - 69) / 12)
        for c in (0, 1):
            for d in (-7, 0, 6): ph = f * 2 ** ((d + (c - .5) * 3) / 1200); x[:, c] += sum(np.sin(TAU * ph * k * e + r.uniform(0, 6) + .25 * np.sin(TAU * .21 * e + d)) / k ** 1.3 / (1 + (ph * k / bright) ** 2) for k in range(1, 9))
    return x * env[:, None] / len(ms)


# harmony: a bar is four beats
BARS = [([50, 57, 61, 64, 66], 38), ([47, 54, 57, 61, 66], 35), ([43, 55, 59, 62, 66], 31), ([45, 57, 62, 64, 69], 33), ([50, 57, 61, 64, 69], 38)]
for b, (ms, low) in enumerate(BARS):
    p = pad(ms, 4); i = (int((b * 4 - .9) * S * SR) + np.arange(len(p))) % M; [np.add.at(WET[:, c], i, p[:, c] * .046) for c in (0, 1)]; add(OUT, note(low, 3.2, .9), b * 4, .55); add(OUT, note(low + 12, 2.6, .8), b * 4 + 2, .24)
# the tune: it wakes, walks through the rooms, and leaves the evening to the lamps
TUNE = [(0, 78, .5), (1.5, 76, .4), (2, 73, .45), (3, 69, .4), (3.5, 71, .35), (4, 73, .55), (4.5, 78, .38), (5, 76, .42), (5.5, 73, .32), (6, 71, .5), (6.5, 78, .36), (7, 80, .42), (7.5, 78, .34), (8, 74, .55), (9, 71, .4), (9.5, 73, .36), (10, 74, .44), (11, 81, .5), (11.5, 78, .36), (12, 76, .5), (12.5, 74, .34), (13, 73, .5)]
for b, m, g in TUNE: x = note(m, 2.4, .55); add(OUT, x, b + r.normal(0, .006), g * .50, r.uniform(-.25, .25)); add(WET, x, b, g * .30)
for b in np.arange(4, 13, .5): ms = BARS[int(b // 4)][0]; x = note(ms[1 + int(b * 2) % 4] + 12, 1.2, .8); add(OUT, x, b, .13, .4 * (-1) ** int(b * 2)); add(WET, x, b, .08)
# a lamp is a switch and a note; going out it falls back down the same ladder
LADDER = dict(tower=69, study=73, bed=76, living=78, dining=81, deck=85)
for room, m in LADDER.items():
    for when, g, up in ((ON[room], .62, 0), (OFF[room], .30, -12)):
        x = note(m + up, 3., .35); add(OUT, x, when, g * .5, r.uniform(-.4, .4)); add(WET, x, when, g * .55); e = np.arange(int(.05 * SR)) / SR; c = band(r.normal(size=len(e)), 1400, 6000) * (np.exp(-e * 900) + .6 * np.exp(-np.abs(e - .011) * 1100)); add(OUT, c, when, .11 if up == 0 else .08, .1)
# the place
h = np.array([hour(b) % 24 for b in t / S]); near = lambda keys, v: np.interp(h, keys, v); inside = np.array([shot(b)[1] in ('study', 'living', 'gold') for b in t / S]).astype(float); k = int(.10 * SR); inside = np.convolve(np.concatenate([inside[-k:], inside, inside[:k]]), np.hanning(2 * k + 1) / k, 'same')[k:-k]
w = band(r.normal(size=(M)), 180, 900); lap = np.clip(band(r.normal(size=M), .15, .9, .4), -9, 9); lap = np.clip(lap / lap.std() * .5 + .6, .05, 2.2); w2 = band(r.normal(size=M), 500, 2600); air = (w / w.std() * .010 + w2 / w2.std() * .006) * lap * (1 - .72 * inside); add(OUT, air, 0, 1., -.15); add(OUT, np.roll(air, SR // 3), 0, .8, .4)
def bird(kind):
    n = int(SR * (.10 + .10 * r.random())); e = np.arange(n) / n; f = {0: 3600 + 1500 * np.sin(e * np.pi) + 300 * np.sin(e * 40), 1: 5200 - 1900 * e, 2: 2700 + 500 * (e > .5)}[kind]; return np.sin(TAU * np.cumsum(f) / SR) * np.sin(np.pi * e) ** 1.4
for _ in range(17):
    b = r.uniform(0, 7.6) ** 1.0; g = near([4, 5, 7, 12, 15], [.6, 1, .7, .35, 0])[int(b * S * SR) % M] * (1 - .7 * inside[int(b * S * SR) % M]); kd = int(r.integers(3)); pn = r.uniform(-.9, .9)
    for j in range(int(r.integers(2, 6))): x = bird(kd); add(OUT, x, b + j * .21, .016 * g, pn); add(WET, x, b + j * .21, .034 * g, pn)
cr = np.zeros(M); e = np.arange(int(.018 * SR)) / SR
for f, rate, ph in ((4150, 2.6, 0), (4480, 2.2, .3), (3900, 3.1, .1)):
    for q in np.arange(ph, N / FPS, 1 / rate):
        for j in range(4): i = (int((q + j * .032) * SR) + np.arange(len(e))) % M; np.add.at(cr, i, np.sin(TAU * f * e) * np.sin(np.pi * e / e[-1]))
night = np.interp(t / S, [14.5, 16.5, 19., 20.], [0, 1, .8, 0]) + np.interp(t / S, [0, .8], [.0, 0]); add(OUT, cr * night, 0, .0085, .5); add(WET, np.roll(cr, 4000) * night, 0, .010, -.5)
# the room it all sounds in
n = int(3.4 * SR); e = np.arange(n) / SR; ir = np.stack([band(r.normal(size=n) * np.exp(-e * 2.0) * np.clip(e / .012, 0, 1), 160, 5200) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); F = np.fft.rfft; pad_ = lambda q: np.concatenate([q, np.zeros(M - n)]); wet = np.stack([np.fft.irfft(F(WET[:, c]) * F(pad_(ir[:, c])), M) for c in (0, 1)], 1); mix = OUT + wet * .95; mix = np.stack([band(mix[:, c], 28, 17000) for c in (0, 1)], 1)
if __name__ == '__main__':
    lv = np.sqrt((mix ** 2).mean()); mix = np.tanh(mix / lv * .175 / .80) * .80; x = (np.clip(mix, -1, 1) * 32767).astype('<i2'); w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close(); print('sound %.2f s peak %.2f' % (M / SR, np.abs(mix).max()))
