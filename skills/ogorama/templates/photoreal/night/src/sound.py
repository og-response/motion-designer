"""The track and every noise in the film, from numbers. It is a ring: whatever rings out past the end is already there at the start. python sound.py out.wav"""
import sys, os, math, wave, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from beat import *
import fly
SR = 48000; B = int(S * SR); n = B * BEATS; t = np.arange(n) / SR; q = np.arange(n) / B; r = np.random.default_rng(12); TAU = 2 * math.pi
F = np.fft.rfftfreq(n, 1 / SR) + 1e-6
def bp(x, lo, hi, k=3): f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (lo / f) ** (2 * k)) / np.sqrt(1 + (f / hi) ** (2 * k)), len(x))
def e(d): return np.arange(int(d * SR)) / SR
class Bus:
    def __init__(s): s.x = np.zeros((2, n))
    def at(s, beat, y, g=1., pan=0.): i = (int(beat * B) + np.arange(len(y))) % n; a = (pan + 1) * math.pi / 4; np.add.at(s.x[0], i, y * g * math.cos(a) * 1.414); np.add.at(s.x[1], i, y * g * math.sin(a) * 1.414)
    def add(s, y, g=1.): s.x += y * g
drum, low, tune, fx, amb = (Bus() for _ in range(5))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# drums
def kick(): u = e(.34); return np.tanh(2.2 * np.sin(TAU * (47 * u + 118 / 34 * (1 - np.exp(-34 * u)))) * np.exp(-u * 9.5)) + .30 * r.normal(size=len(u)) * np.exp(-u * 700)
def clap(): u = e(.26); y = bp(r.normal(size=len(u)), 850, 7200); return y * (sum(np.exp(-np.clip(u - d, 0, 9) * 190) * (u >= d) for d in (0, .010, .021)) * .6 + np.exp(-u * 17) * (u > .028)) * .9
def hat(d): u = e(min(.4, d * 6)); return bp(r.normal(size=len(u)), 7200, 16500) * np.exp(-u / d)
full = [k for k in range(24) if 4 <= k < 12 or 16 <= k < 22]
for k in full:
    drum.at(k, kick(), 1.); drum.at(k + .5, hat(.055), .34, .15)
    if k % 2: drum.at(k, clap(), .62)
    for i in range(4):
        if i != 2: drum.at(k + i / 4, hat(.013), .20 if i else .28, -.2)
for k in (6.75, 9.75, 10.75, 18.75, 21.5): drum.at(k, kick(), .72)
for k0 in (7, 11, 19): [drum.at(k0 + .5 + i / 12, hat(.010), .10 + .03 * i, .35) for i in range(6)]
for i in range(16): drum.at(15 + (i / 8 if i < 4 else .5 + (i - 4) / 24), clap(), .10 + .022 * i, (-1) ** i * .2)

# the low end: one long note a bar that slides, bitten off by the kick
line = [(4, 1.4, 29, 29), (5.75, .7, 29, 32), (6.75, 1.1, 29, 29), (8, 1.4, 25, 25), (9.75, .7, 25, 27), (10.75, 1.2, 27, 27), (16, 1.4, 29, 29), (17.75, .7, 29, 32), (18.75, 1.1, 29, 29), (20, 1.4, 25, 25), (21.5, .9, 27, 24)]
for k, d, a, b_ in line: u = e(d * S); g = u / u[-1]; f = hz(a) * 2 ** ((b_ - a) / 12 * np.clip((g - .55) / .3, 0, 1)) * (1 + .8 * np.exp(-u * 45)); y = np.sin(TAU * np.cumsum(f) / SR); low.at(k, (np.tanh(3.0 * y) * .62 + .25 * np.sin(2 * TAU * np.cumsum(f) / SR)) * np.clip(u / .004, 0, 1) * np.clip((u[-1] - u) / .03, 0, 1) * np.exp(-u * .9))
u = e(1.9); low.at(12, np.tanh(2.6 * np.sin(TAU * (36 * u + 70 / 9 * (1 - np.exp(-9 * u))))) * np.exp(-u * 2.1), .95)

# the bell tune: two squares a bent fifth apart
def bell(m, d=.20): u = e(d); f = hz(m); sq = lambda f_: np.sign(np.sin(TAU * f_ * u)) * .5 + .5 * np.sin(TAU * f_ * u); return bp((sq(f) + .8 * sq(f * 1.4835)), 380, 5200, 2) * (np.exp(-u * 26) * .75 + np.exp(-u * 9) * .32) * np.clip((d - u) / .02, 0, 1)
A = [(0, 77), (.75, 80), (1.5, 77), (2, 84), (2.75, 82), (3.25, 80), (3.5, 75)]; C = [(0, 77), (.75, 80), (1.5, 85), (2, 84), (2.5, 80), (3.25, 79), (3.5, 75)]
for k0, ph in ((4, A), (8, C), (16, A), (20, C)):
    for d, m in ph:
        if k0 + d < 22: tune.at(k0 + d, bell(m - 12), .42, .18 * math.sin(d * 5)); tune.at(k0 + d, bell(m), .16, -.35)
# a dark chord under the slow part and very low in the rest
for k, d, ns in ((0, 4, (53, 60, 63)), (12, 4, (53, 56, 60, 67)), (22, 2, (53, 60, 63))):
    u = e(d * S); w = np.sin(np.pi * np.clip(u / u[-1], 0, 1)) ** .5
    for m in ns: y = sum(np.sin(TAU * hz(m) * (1 + dt) * u + r.uniform(0, 6)) + .35 * np.sin(TAU * 2 * hz(m) * (1 - dt) * u) for dt in (-.004, .0013, .005)); tune.at(k, bp(y, 90, 1500) * w, .050 if k == 12 else .030, (m % 5 - 2) / 4)

# what moves: air past the lens, loudest where the lens is fastest
p = np.array([fly.lens(k / 40) for k in range(BEATS * 40 + 1)]); v = np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1) * 40 / S; look = np.cross(p[:-1, 3:6] - p[:-1, :3], [0, 0, 1.]); step_ = np.diff(p[:, :3], axis=0); side = np.clip((look * step_).sum(1) / (np.linalg.norm(look, axis=1) * np.linalg.norm(step_, axis=1) + 1e-9), -1, 1)
vv = np.interp(q, (np.arange(len(v)) + .5) / 40, v); pan = np.interp(q, (np.arange(len(v)) + .5) / 40, side) * .55; w = np.clip(vv / 13, 0, 1.5) ** 1.8; air = bp(r.normal(size=n), 250, 1400) * w + bp(r.normal(size=n), 1400, 7800) * w ** 2 * 1.2; an = (pan + 1) * math.pi / 4; fx.add(np.stack([air * np.cos(an), air * np.sin(an)]), .62)
for k in (4, 5, 6, 7, 8, 9, 16, 17, 18, 19, 20): u = e(.09); fx.at(k, bp(r.normal(size=len(u)), 1800, 9000) * np.exp(-u * 90) + .7 * np.sin(TAU * 1900 * u) * np.exp(-u * 120), .16, (-1) ** k * .3)

# electricity: relays under the roof, tubes that catch, the eyes
def relay(f0): u = e(.55); return np.tanh(3 * np.sin(TAU * f0 * u + 3 * np.exp(-u * 60)) * np.exp(-u * 17)) * .9 + bp(r.normal(size=len(u)), 500, 6000) * np.exp(-u * 75) * 1.1 + .22 * np.sin(TAU * 1330 * u) * np.exp(-u * 11) + .14 * np.sin(TAU * 2210 * u) * np.exp(-u * 15)
for i, k in enumerate(ON): fx.at(k, relay(58 + 7 * i), .62 + .12 * i, (-.35, .3, 0)[i])
for i, k in enumerate(OFF): fx.at(k, relay(66 - 7 * i), .60, (0, .3, -.35)[i])
def zap(d, f0, f1): u = e(d); f = f0 + (f1 - f0) * (u / d); return np.tanh(2 * np.sin(TAU * np.cumsum(f) / SR + 2.2 * np.sin(TAU * 100 * u))) * np.exp(-u * 2.2 / d) * np.clip(u / .001, 0, 1)
fx.at(.25, zap(.05, 2600, 900), .20, -.2); fx.at(.25 + .10 / S, zap(.17, 700, 3100), .22, .2); fx.at(23.55, zap(.13, 2400, 180), .22)
for k in WINK: fx.at(k, zap(.045, 1700, 500), .16); fx.at(k, relay(92), .20)
hum = sum(np.sin(TAU * round(100 * h * n / SR) * SR / n * t + h) / h ** 1.1 for h in (1, 2, 3, 4, 6, 8, 11, 14)); lit = np.zeros(n)
for i in range(3): lit += np.where((q >= ON[i]) & (q < OFF[i]), 1 / 3, 0)
lit = np.fft.irfft(np.fft.rfft(lit) / (1 + 1j * F / 12), n); quiet = np.interp(q, [0, 3.6, 4, 11.8, 12.2, 15.8, 16, 21.8, 22.2, 24], [1, 1, .25, .25, .7, .7, .25, .25, 1, 1]); hush = bp(r.normal(size=(1, n))[0], 60, 420, 1) * .6 + bp(r.normal(size=n), 420, 2600, 1) * .07; amb.add(np.stack([hum * lit * .020 * quiet + hush * .085 * quiet] * 2)); amb.x[1] = np.roll(amb.x[1], 900)

# the engine behind the glass, then right in front of us
rpm = 740 + 5200 * rev(q); turnv = np.cumsum(rpm / 60) / SR / 2; order = np.array([0, .5, .25, .75, .125, .625, .375, .875]) + np.array([0, .004, -.006, .003, .012, -.010, .007, -.004]); amp = np.array([1., .84, .95, .78, 1.08, .88, .92, .80]); load = .30 + .9 * np.clip(rev(q), 0, 1); H = np.zeros((2, n)); K = np.arange(int(turnv[-1]) + 1)
for c in range(8): i = np.interp(K + order[c], turnv, np.arange(n), right=np.nan); i = i[~np.isnan(i)].astype(int); np.add.at(H[c % 2], i, amp[c] * (1 + r.normal(0, .10, len(i))) * load[i])
u = e(.045); pulse = np.zeros(n); pulse[:len(u)] = np.exp(-u * 150) * np.sin(TAU * 78 * u + .4) + .55 * np.exp(-u * 260) * np.sin(TAU * 190 * u) + .3 * np.exp(-u * 420) * r.normal(size=len(u)); tube_ = lambda x, f, k: np.fft.irfft(np.fft.rfft(x) / (1 + 1j * k * (F / f - f / F)), n); eng = []
for x, f0 in zip(H, (96, 108)): y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(pulse), n); y /= np.percentile(np.abs(y[(q > 12) & (q < 14)]), 99) + 1e-9; z = y + 1.1 * tube_(y, f0, 5) + .9 * tube_(y, f0 * 2.03, 6) + .7 * tube_(y, 430, 4) + .35 * tube_(y, 1150, 3); eng.append(np.tanh(z * (1.1 + 2.2 * rev(q))))
near = np.interp(q, [0, 2, 3.6, 4, 9.5, 11.8, 12.2, 14, 15.9, 16.05, 17.2, 18.5, 20, 22, 24], [.0, .05, .10, .03, .03, .14, .30, .34, .62, .20, .10, .08, .03, .0, .0]); fx.add(np.stack([.8 * eng[0] + .3 * eng[1], .3 * eng[0] + .8 * eng[1]]) * near)
# rise into the first drop, and the moment before the second
u = (q - 2) / 2; fx.add(np.stack([bp(r.normal(size=n), 600, 9000) * np.where((q > 2) & (q < 4), u, 0) ** 2.4] * 2), .20)

# a hall made of concrete and steel, then everything steps back for the kick
u = e(1.5); wet = np.zeros((2, n)); send = .30 * drum.x + .55 * tune.x + .42 * fx.x
for c in (0, 1): ir = np.zeros(n); ir[:len(u)] = bp(r.normal(size=len(u)), 250, 6500, 1) * np.exp(-u * 4.6); ir /= np.sqrt((ir ** 2).sum()); wet[c] = np.fft.irfft(np.fft.rfft(send[c]) * np.fft.rfft(ir), n)
duck = np.ones(n)
for k in full + [12]: i = (int(k * B) + np.arange(int(.20 * SR))) % n; duck[i] = np.minimum(duck[i], .28 + .72 * (np.arange(len(i)) / len(i)) ** .8)
mix = .82 * drum.x + .60 * low.x * (.35 + .65 * duck) + .85 * tune.x * duck + 1.0 * fx.x * (.5 + .5 * duck) + amb.x + .34 * wet * duck
stop = np.interp(q, [0, 21.9, 22.15, 24], [1, 1, .85, .85]); mix = np.tanh(mix * stop * 1.25) / 1.12; mix = np.stack([bp(m, 24, 18500, 2) for m in mix]); mix *= .60 / np.abs(mix).max()
with wave.open(sys.argv[1], 'wb') as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('SOUND OK %.2f s' % (n / SR), 'seam', abs(mix[:, 0] - mix[:, -1]).round(4), 'rms a beat', [int(1000 * np.sqrt((mix[:, i * B:(i + 1) * B] ** 2).mean())) for i in range(BEATS)])
