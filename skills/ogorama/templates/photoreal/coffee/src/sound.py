"""A kitchen at seven and a small band, from numbers: beans, tamper, pump, trickle and a drop, each where the picture has it, over nine bars at 120. python sound.py out.wav"""
import sys, wave, math, numpy as np
from bars import *
SR = 48000; M = int(round(N / FPS * SR)); r = np.random.default_rng(5); OUT = np.zeros((M, 2)); WET = np.zeros((M, 2)); t = np.arange(M) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def add(bus, x, beat, gain=1., pan=0.):
    i = int(round(beat * S * SR)) + np.arange(len(x)); k = (i >= 0) & (i < M); p = (pan + 1) * np.pi / 4; np.add.at(bus[:, 0], i[k], x[k] * gain * np.cos(p) * 1.414); np.add.at(bus[:, 1], i[k], x[k] * gain * np.sin(p) * 1.414)
def both(x, beat, dry, wet, pan=0.): add(OUT, x, beat, dry, pan); add(WET, x, beat, wet, pan)
def band(x, lo, hi, soft=.25): f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9; w = 1 / (1 + (lo / f) ** (2 / soft)) / (1 + (f / hi) ** (2 / soft)); return np.fft.irfft(np.fft.rfft(x) * w, len(x))



def ring(modes, long, hit=.0004):
    """Struck metal: a few partials that are not a chord, each dying at its own pace."""
    e = np.arange(int(long * SR)) / SR; return sum(g * np.sin(TAU * f * e + p) * np.exp(-e / d) for f, g, d, p in modes) * (1 - np.exp(-e / hit)) * np.clip((long - e) / .01, 0, 1)
def clink(size, bright=1.):
    """A part set home: small ones high and short, bridges low and full."""
    f = 5200 / size; k = [1, 1.52, 2.31, 2.89, 3.94, 5.1]; x = ring([(f * q * r.uniform(.98, 1.02), .9 / (i + 1) ** (1.1 / bright), .012 * size ** .8 / (1 + .35 * i), r.uniform(0, 6)) for i, q in enumerate(k) if f * q < 15000], .05 + .12 * size); e = np.arange(len(x)) / SR; return x + band(r.normal(size=len(x)), 900 / size, 9000) * np.exp(-e / .0025) * .8 + np.sin(TAU * 190 / size ** .5 * e) * np.exp(-e / (.012 * size)) * .7

def bell(m, long=2.6): return ring([(hz(m) * q, g, d, 0) for q, g, d in ((1, 1, .9), (2.0, .4, .55), (2.99, .28, .35), (4.21, .16, .2), (5.43, .1, .12))], long, .0009)
def pad(ms, beats, bright=1100):
    n = int((beats + 1.6) * S * SR); e = np.arange(n) / SR; x = np.zeros((n, 2)); env = np.clip(e / 1.0, 0, 1) ** 1.5 * np.clip((n / SR - e) / 1.2, 0, 1) ** 1.5
    for m in ms:
        for c in (0, 1):
            for d in (-6, 5): ph = hz(m) * 2 ** ((d + (c - .5) * 4) / 1200); x[:, c] += sum(np.sin(TAU * ph * k * e + r.uniform(0, 6)) / k ** 1.25 / (1 + (ph * k / bright) ** 2) for k in range(1, 10))
    return x * env[:, None] / len(ms)



def keys(m, long=1.9, hard=.5):
    """An old electric piano: a tine and its bar, the tine brighter when struck harder."""
    e = np.arange(int(long * SR)) / SR; f = hz(m); mod = hard * 2.6 * np.exp(-e * 5) * np.sin(TAU * f * e) + hard * .55 * np.exp(-e * 16) * np.sin(TAU * f * 14 * e); x = np.sin(TAU * f * e + mod) * np.exp(-e * 1.9) + .25 * np.sin(TAU * f * 2 * e) * np.exp(-e * 3.5); return np.tanh(1.3 * x) * (1 - np.exp(-e * 700)) * np.clip((long - e) / .15, 0, 1) * (1 + .12 * np.sin(TAU * 4.6 * e))
def kick(): e = np.arange(int(.34 * SR)) / SR; return np.sin(TAU * np.cumsum(47 + 95 * np.exp(-e * 42)) / SR) * np.exp(-e * 9) + band(r.normal(size=len(e)), 900, 4000) * np.exp(-e * 400) * .25
def snap(): e = np.arange(int(.2 * SR)) / SR; return band(r.normal(size=len(e)), 1100, 5200) * (np.exp(-e * 38) + .7 * np.exp(-np.abs(e - .011) * 500) + .5 * np.exp(-np.abs(e - .021) * 500)) * .8
def hat(d=.02): e = np.arange(int(d * 7 * SR)) / SR; return band(r.normal(size=len(e)), 6500, 15000) * np.exp(-e / d)
def bass(m, long=.45): e = np.arange(int(long * SR)) / SR; f = hz(m); return np.tanh(1.5 * (np.sin(TAU * f * e) + .35 * np.sin(TAU * 2 * f * e) * np.exp(-e * 9))) * (1 - np.exp(-e * 250)) * np.exp(-e * 2.6) * np.clip((long - e) / .06, 0, 1)
def thud(f=85, d=.05): e = np.arange(int(d * 9 * SR)) / SR; return np.sin(TAU * f * e * (1 + .4 * np.exp(-e * 60))) * np.exp(-e / d) + band(r.normal(size=len(e)), 250, 2600) * np.exp(-e / .007) * .8
def drip(f=900, slow=1.): d = .055 * slow; e = np.arange(int(d * 5 * SR)) / SR; return np.sin(TAU * np.cumsum(f / slow * (1 + .9 * (e / d))) / SR) * np.exp(-e / d) * (1 - np.exp(-e * 1500 / slow))
def wind(beats, lo, hi, env): n = int(beats * S * SR); e = np.arange(n) / SR / S; return band(r.normal(size=n), lo, hi) * np.interp(e, *env)
def bird(f=4200, k=5):
    x = np.zeros(int(.16 * k * SR))
    for i in range(k): e = np.arange(int(r.uniform(.05, .10) * SR)) / SR; g = f * r.uniform(.85, 1.2); q = np.sin(TAU * np.cumsum(g + 900 * np.sin(e * r.uniform(50, 110) + r.uniform(0, 6))) / SR) * np.sin(np.pi * e / e[-1]) ** 2; a = int(i * .15 * SR * r.uniform(.9, 1.1)); x[a:a + len(q)] += q[:len(x) - a]
    return x


# ---------------------------------------------------------------- what the picture does
for b, f, k, g, p in ((.3, 4300, 4, .05, -.7), (1.9, 3700, 3, .035, -.5), (3.1, 4700, 5, .045, -.8), (32.4, 4300, 5, .06, -.7), (33.7, 3800, 3, .045, -.4), (34.8, 4600, 4, .05, -.8)): both(bird(f, k), b, g, g * 1.4, p)
both(wind(5, 150, 900, ([0, 1, 4, 5], [1, .8, .6, 0])), 0, .012, .02); both(clink(.7), 2.0, .30, .2, -.1); both(thud(140, .02), 2.0, .30, .12); both(clink(.45), 2.06, .10, .08, -.1)
for i in range(330):                                                                        # beans: many small knocks, lower because time is slow
    b = 4 + 3.96 * (i + r.random()) / 330; g = r.lognormal(-.3, .7) * (.8 + .5 * (abs(b * 2 % 1 - .0) < .12)); f = r.uniform(420, 1500); both(ring([(f, 1, .014, 0), (f * 2.3, .5, .008, 1), (f * 3.9, .3, .004, 2)], .09) + 0, b, .050 * g, .025 * g, r.uniform(-.7, .7))
both(wind(4, 300, 2600, ([0, .2, 3.8, 4], [0, 1, 1, 0])), 4, .030, .02)
both(thud(95, .045), 9., .55, .2); both(wind(1, 900, 5200, ([0, .1, .8, .9], [0, 1, .5, 0])), 9., .10, .05); [both(hat(.003), 9 + r.random() * .9, .10 * r.random(), .03, r.uniform(-.4, .4)) for _ in range(90)]; both(thud(62, .06), 9.85, .45, .15); both(wind(1, 1600, 6500, ([0, .3, .7, .95], [0, .7, 1, 0])), 10., .035, .03); both(clink(1.6, .7), 11.05, .13, .16)
both(thud(70, .05), 12., .55, .2); both(clink(1.9, .8), 12., .22, .2)                            # the handle bites, the pump starts
n = int(16.1 * S * SR); e = np.arange(n) / SR; bb = e / S; rate = 50 * (1 - .10 * np.interp(bb, [0, 1, 2.3, 3], [0, .2, .9, 1])); ph = np.cumsum(rate) / SR; buzz = sum(np.sin(TAU * ph * k + k * k) / k ** .9 for k in range(1, 22)); buzz = band(buzz, 90, 900) * (1 + .35 * np.sin(TAU * ph)) * np.interp(bb, [0, .05, 1, 2.3, 4, 8, 15.95, 16.05], [0, 1, .8, 1, .55, .42, .42, 0]); both(buzz, 12., .034, .016, .15)
for b, f in ((16.9, 1150), (17.6, 1320), (18.1, 980), (18.35, 1240)): both(drip(f), b, .07, .09, r.uniform(-.2, .2))
n = int(9.3 * S * SR); e = np.arange(n) / SR / S; x = band(r.normal(size=n), 500, 5200) * np.interp(e, [0, .3, 1.2, 8.7, 9.3], [0, .4, 1, 1, 0]); both(x, 18.7, .016, .016); q = np.arange(0, 9., .022)
for a in q: u = a / 9; f = np.interp(u, [0, .25, 1], [520, 620, 1500]) * r.uniform(.75, 1.35); both(drip(f, .5), 18.9 + a + r.uniform(0, .03), .055 * r.lognormal(0, .5) * min(1, .2 + a), .03, r.uniform(-.3, .3))
both(thud(75, .05), 28., .35, .2); both(wind(1.6, 1500, 9000, ([0, .03, .25, 1.6], [0, 1, .5, 0])), 28., .05, .05)     # pump off, the valve sighs
both(drip(330, 5.), 29., .50, .7); both(thud(48, .16), 29., .45, .5); [both(drip(520 + 90 * i, 2.5), 29.7 + .33 * i, .13 / (1 + i), .2, .3 * (-1) ** i) for i in range(4)]
# ---------------------------------------------------------------- nine bars
BARS_ = [([53, 60, 64, 67, 69], 29), ([52, 59, 62, 67, 69], 28), ([50, 57, 60, 64, 65], 26), ([55, 59, 62, 64, 69], 31), ([46, 57, 60, 62, 65], 34), ([48, 58, 60, 64, 69], 24), ([45, 55, 60, 64, 67], 33), ([46, 57, 62, 65, 69], 22), ([53, 60, 64, 67, 72], 29)]
for k, (ms, lo) in enumerate(BARS_):
    b = k * 4; p = pad(ms, 4); g = (.035, .035, .035, .04, .06, .04, .04, .07, .06)[k]; i = int((b - .5) * S * SR) + np.arange(len(p)); q = (i >= 0) & (i < M); WET[i[q]] += p[q] * g; OUT[i[q]] += p[q] * g * .5
    for at, h in (((0, .5), (2.5, .35)) if k not in (4, 7, 8) else ((0, .55),)):
        for j, m in enumerate(ms): both(keys(m + 12 * (j == 0), 2.4 if k in (4, 7, 8) else 1.5, h), b + at + .012 * j, .070 * (h + .5), .05, -.3 + .15 * j)
    if k in (0, 4, 7, 8):
        if k in (0, 8): both(bass(lo + 12, 1.8), b, .22, .03)
        continue
    for at, m, l in ((0, lo + 12, .5), (1.5, lo + 12, .25), (2.25, lo + 19, .25), (2.75, lo + 24, .3), (3.5, lo + 12 + (BARS_[k + 1][1] - lo) // 2, .3)): both(bass(m, l), b + at, .30, .02)
    for a in range(4): both(kick(), b + a, .42 if k > 1 else .34, .02)
    for a in (1, 3): both(snap(), b + a, .13, .09, .1)
    for a in np.arange(0, 4, .25): sw = .035 * (a * 4 % 2); both(hat(.016 if a % 1 != .5 else .05), b + a + sw, (.045 if a % 1 == .5 else .020) * r.uniform(.8, 1.1), .008, .35)
for b, m, g in ((3.5, 76, .5), (4, 77, .6), (7.5, 72, .5), (10.5, 76, .5), (11, 74, .55), (11.5, 72, .5), (14.5, 74, .5), (15, 76, .5), (15.5, 79, .6), (16, 81, .6), (19.5, 79, .5), (20, 81, .6), (21.5, 79, .5), (22.5, 76, .5), (24, 79, .6), (25.5, 76, .5), (26.5, 74, .5), (27, 72, .5), (32, 81, .55), (33, 84, .55), (34, 88, .45)): both(keys(m, 1.6, g * .8), b, .085, .09, .25 * np.sin(b * 2))
for b, m, g in ((0, 84, .06), (16, 89, .07), (29, 81, .10), (33, 89, .09), (34, 96, .06)): both(bell(m), b, g, g * 1.4)
n = int(1.5 * S * SR); e = np.arange(n) / n; both(band(r.normal(size=n), 700, 7000) * e ** 3 / 5, 20 - 1.5, .30, .2)
# the room it all sounds in
n = int(2.6 * SR); e = np.arange(n) / SR; ir = np.stack([band(r.normal(size=n) * np.exp(-e * 2.7) * np.clip(e / .006, 0, 1), 180, 7000) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); K = M + n; wet = np.stack([np.fft.irfft(np.fft.rfft(WET[:, c], K) * np.fft.rfft(ir[:, c], K), K)[:M] for c in (0, 1)], 1); mix = OUT + wet * .8; mix = np.stack([band(mix[:, c], 28, 18000) for c in (0, 1)], 1); mix *= np.clip(t / .004, 0, 1)[:, None] * np.clip((M / SR - t) / .25, 0, 1)[:, None]
if __name__ == '__main__':
    lv = np.sqrt((mix ** 2).mean()); mix = np.tanh(mix / lv * .165 / .80) * .80; w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes()); w.close(); print('sound %.2f s peak %.2f' % (M / SR, np.abs(mix).max()))
