"""The sound of a watch, from numbers: every part clicks home, screws bite, then the ticks carry the music. python sound.py out.wav"""
import sys, wave, numpy as np
from clock import *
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
def part(kind, slow=1.):
    """One of the three sounds inside a tick: the stone lets go, the pin is struck, the next tooth lands."""
    f, g, d = dict(go=((3900, 6100), .35, .0016), hit=((2500, 4700, 7300), .6, .0022), land=((3200, 5400, 8800), 1., .0034))[kind]; d *= slow ** .75; x = ring([(q / slow ** .42 * r.uniform(.99, 1.01), g / (i + 1), d * 1.6 / (1 + i * .4), r.uniform(0, 6)) for i, q in enumerate(f)], d * 14); e = np.arange(len(x)) / SR; return x + band(r.normal(size=len(x)), 1800 / slow ** .4, 11000 / slow ** .3) * np.exp(-e / d) * g * .7
def tick(even=True):
    x = np.zeros(int(.09 * SR))
    for k, at in (('go', 0), ('hit', .0032), ('land', .0112 if even else .0104)): q = part(k); i = int(at * SR); x[i:i + len(q)] += q[:len(x) - i] * (1. if even else .82)
    return x


def pluck(m, long=1.4, bright=1.): e = np.arange(int(long * SR)) / SR; return sum(np.sin(TAU * hz(m) * k * np.sqrt(1 + .0009 * k * k) * e + r.uniform(0, 6)) * k ** (-1.5 / bright) * np.exp(-e * (2.2 + 1.5 * k)) for k in range(1, 10) if hz(m) * k < 9000) * (1 - np.exp(-e * 900)) * np.clip((long - e) / .1, 0, 1)
def bell(m, long=2.6): return ring([(hz(m) * q, g, d, 0) for q, g, d in ((1, 1, .9), (2.0, .4, .55), (2.99, .28, .35), (4.21, .16, .2), (5.43, .1, .12))], long, .0009)
def low(m, long=1.1): e = np.arange(int(long * SR)) / SR; f = hz(m) * (1 + .9 * np.exp(-e * 38)); return np.tanh(1.6 * np.sin(TAU * np.cumsum(f) / SR)) * np.exp(-e * 3.2) * np.clip((long - e) / .1, 0, 1)
def pad(ms, beats, bright=1100):
    n = int((beats + 1.6) * S * SR); e = np.arange(n) / SR; x = np.zeros((n, 2)); env = np.clip(e / 1.0, 0, 1) ** 1.5 * np.clip((n / SR - e) / 1.2, 0, 1) ** 1.5
    for m in ms:
        for c in (0, 1):
            for d in (-6, 5): ph = hz(m) * 2 ** ((d + (c - .5) * 4) / 1200); x[:, c] += sum(np.sin(TAU * ph * k * e + r.uniform(0, 6)) / k ** 1.25 / (1 + (ph * k / bright) ** 2) for k in range(1, 10))
    return x * env[:, None] / len(ms)


# ---------------------------------------------------------------- the bench: parts and screws
SIZE = dict(plate=3.6, barrel=2.2, centre=1.5, third=1.3, fourth=1.15, escape=.8, pallet=.7, pallet_bridge=1.2, train=2.3, barrel_bridge=2.7, crown=1.2, ratchet=1.5, balance=1.7, cock=2.1); PAN = {k: float(np.clip(v[0] / 12, -.7, .7)) for k, v in AT.items()}
for k, b in LAND.items():
    if k == 'plate': continue
    both(clink(SIZE[k]), b, .30, .22, PAN.get(k, .1))
for j, b in enumerate((4.25, 4.375, 5.25, 5.375, 5.5, 5.625, 5.75, 7.5)):                    # the driver: soft teeth while it turns, a bite at the end
    for q in np.linspace(0, .5, 7): both(part('hit') * .5, b - .55 + q, .05 + .05 * q, .05, .3 * (-1) ** j)
    both(clink(.9, .8), b, .17, .14, .3 * (-1) ** j)
for b in np.arange(6.25, 6.95, .0625): both(part('land'), b, .07, .05, .3)                        # wound: the click of the ratchet
# ---------------------------------------------------------------- it runs
for i in range(int((BEATS - START) * 4)):
    b = START + i / 4; n = shot(b)[1]
    if n in ('lever', 'train'): continue
    g = (.34 if n == 'wheel' else .26) * (1 if i else 1.5) * (light(b) ** .35 if b > 18 else 1); both(tick(i % 2 == 0), b, g, .20 * g, .12 * (-1) ** i)
half = math.degrees(math.acos(0) * 0 + .46) / (280 * TAU * 2.5) * SLOW / S                          # beats from the letting go to the middle, slowed as in the picture
for k, at, g in (('go', -half, .5), ('hit', -half * .62, .5), ('land', half * .80, .85)): both(part(k, SLOW), TICK + at, g, .75, .0)
e = np.arange(int(3.4 * S * SR)) / SR; q = e / S; swell = band(r.normal(size=len(e)), 50, 260) * np.interp(q, [0, .35, 1.4, 1.52, 1.9, 2.8, 3.4], [0, .5, 1.6, .25, .7, .5, 0]); both(swell / 9, 10.0, .55, .5)
x = np.zeros(int(2.7 * S * SR)); i = 0.                                                                 # the train at 22 times: ticks melt into a note
while i < len(x) - 400: p = part('land')[:380] * (.8 + .2 * r.random()); x[int(i):int(i) + len(p)] += p; u = i / SR / S; i += SR / (5 * FAST * (1. + .06 * u))
x *= np.interp(np.arange(len(x)) / SR / S, [0, .15, 2.3, 2.55], [0, 1, .8, 0]); both(band(x, 200, 7000), 13., .15, .10)
# ---------------------------------------------------------------- the music stands on the ticks: D minor to a bright end
BARS = [([50, 57, 62, 65], 26, 0, 4), ([46, 58, 62, 65], 22, 4, 4), ([43, 58, 62, 67], 31, 8, 2), ([45, 57, 61, 64], 33, 10, 3), ([46, 58, 62, 65], 22, 13, 2.5), ([50, 57, 62, 66, 69], 26, 15.5, 4.5)]
for ms, lo, b, n in BARS:
    p = pad(ms, n); g = np.interp(b, [0, 4, 10, 13, 15.5], [.035, .05, .05, .06, .07]); i = int((b - .5) * S * SR) + np.arange(len(p)); k = (i >= 0) & (i < M); WET[i[k]] += p[k] * g; OUT[i[k]] += p[k] * g * .5
    if b: both(low(lo + 12), b, .42, .10)
for b in (2, 3, 5, 6, 7, 9, 14, 15, 16.5, 17.5): ms, lo, *_ = next(q for q in BARS if q[2] <= b < q[2] + q[3]); both(low(lo + 12, .8), b, .26, .05)
for b in np.arange(1, 18.5, .25):
    if 9.75 <= b < 13: continue
    ms = next(q for q in BARS if q[2] <= b < q[2] + q[3])[0]; j = int(b * 4); m = ms[(0, 2, 1, 3)[j % 4] % len(ms)] + (12 if j % 8 < 5 else 24); g = np.interp(b, [1, 4, 8, 13, 15.5, 17, 18.5], [.05, .10, .17, .20, .22, .14, .02]); both(pluck(m, .9, 1.1), b, g * (1.25 if j % 4 == 0 else .8), g * .5, .45 * np.sin(j * 1.9))
for b, m, g in ((0, 74, .16), (8, 81, .22), (11.5, 86, .16), (13, 77, .15), (15.5, 78, .24), (16.5, 81, .18), (17.5, 86, .18), (18.5, 90, .11)): both(bell(m), b + (half * .8 if b == 11.5 else 0), g, g * 1.1, .2 * (-1) ** int(b))
n = int(1.4 * S * SR); e = np.arange(n) / n; up = band(r.normal(size=n), 700, 6000) * e ** 3; both(up / 5, 15.5 - 1.4, .16, .12)
# the room it all sounds in
n = int(2.6 * SR); e = np.arange(n) / SR; ir = np.stack([band(r.normal(size=n) * np.exp(-e * 2.7) * np.clip(e / .006, 0, 1), 180, 7000) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); K = M + n; wet = np.stack([np.fft.irfft(np.fft.rfft(WET[:, c], K) * np.fft.rfft(ir[:, c], K), K)[:M] for c in (0, 1)], 1); mix = OUT + wet * .8; mix = np.stack([band(mix[:, c], 28, 18000) for c in (0, 1)], 1); mix *= np.clip(t / .004, 0, 1)[:, None] * np.clip((M / SR - t) / .25, 0, 1)[:, None]
if __name__ == '__main__':
    lv = np.sqrt((mix ** 2).mean()); mix = np.tanh(mix / lv * .165 / .80) * .80; w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes()); w.close(); print('sound %.2f s peak %.2f, slow tick %.2f beats either side' % (M / SR, np.abs(mix).max(), half))
