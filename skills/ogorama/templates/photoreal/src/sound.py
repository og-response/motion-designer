"""The sound, from numbers: a silent wood, a starter that struggles, an engine that wakes, growls and leaves. python sound.py out.wav"""
import sys, os, math, wave, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from timing import *
SR = 48000; T = N / FPS + 1.1; n = int(SR * T); t = np.arange(n) / SR; r = np.random.default_rng(3); TAU = 2 * math.pi; out = np.zeros((2, n))
def band(x, lo, hi, order=3): f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (lo / f) ** (2 * order)) / np.sqrt(1 + (f / hi) ** (2 * order)), len(x))
def peak(x, f, q): g = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; return np.fft.irfft(np.fft.rfft(x) / (1 + 1j * q * (g / f - f / g)), len(x))
def smooth(x, s): k = max(1, int(s * SR)); c = np.cumsum(np.pad(x, (k, 0), 'edge')); return (c[k:] - c[:-k]) / k
def put(x, pan=0., g=1.): a = (np.asarray(pan) + 1) * math.pi / 4; out[0] += x * g * np.cos(a) * 1.414; out[1] += x * g * np.sin(a) * 1.414
def at(q, s, g=1., pan=0.):
    i = int(q * SR); s = s[:max(0, n - i)]; a = (pan + 1) * math.pi / 4; out[0, i:i + len(s)] += s * g * math.cos(a) * 1.414; out[1, i:i + len(s)] += s * g * math.sin(a) * 1.414
cut = np.array(CUTS) / FPS; shot = np.searchsorted(cut, t, 'right') - 1


def firing(rpm, load):
    """A V8 that fires unevenly: every cylinder is a burst of pressure down its own pipe. The two banks take turns 1-3-4... so the beat limps: that limp is the growl."""
    turn = np.cumsum(rpm / 60) / SR; ph = turn / 2; order = np.array([0, .5, .25, .75, .125, .625, .375, .875]) + np.array([.000, .004, -.006, .003, .012, -.010, .007, -.004]); strength = np.array([1., .84, .95, .78, 1.08, .88, .92, .80]); L = np.zeros(n); R = np.zeros(n); k = np.arange(int(ph[-1]) + 1)
    for c in range(8):
        w = np.interp(k + order[c], ph, t, right=np.nan); w = w[~np.isnan(w)]; w = w[w > .01]; i = (w * SR).astype(int); i = i[(i > 0) & (i < n)]; a = strength[c] * (1 + r.normal(0, .10, len(i))) * load[i]; np.add.at(L if c % 2 else R, i, a)
    return L, R


rpm = np.where(t < FIRE, 0, 620 + 6700 * smooth(rev(t), .05)); load = np.clip(smooth(push(t), .03), 0, 1.4) * .85 + .22; load = load * (t > FIRE); rpm = np.maximum(rpm * (1 + .012 * band(r.normal(size=n), .5, 9) / band(r.normal(size=n), .5, 9).std() * (rpm < 2200)), 1.)
L, R = firing(rpm, load); e = np.arange(int(.045 * SR)) / SR; pulse = np.exp(-e * 150) * np.sin(TAU * 78 * e + .4) + .55 * np.exp(-e * 260) * np.sin(TAU * 190 * e) + .30 * np.exp(-e * 420) * r.normal(size=len(e)); conv = lambda x: np.fft.irfft(np.fft.rfft(x, n + len(e)) * np.fft.rfft(pulse, n + len(e)), n + len(e))[:n]
hiss = band(r.normal(size=n), 300, 5200)
def bank(x, f0):
    """One pipe: the bursts, the tube's own notes, tearing at full load."""
    y = conv(x); y /= np.percentile(np.abs(y[(t > 3.8) & (t < 4.1)]), 99); z = y + 1.1 * peak(y, f0, 5) + .9 * peak(y, f0 * 2.03, 6) + .7 * peak(y, 430, 4) + .35 * peak(y, 1150, 3); d = 1.2 + 2.6 * np.clip(load, 0, 1.3); z = np.tanh(z * d) / np.tanh(d) ** .6; env = smooth(np.abs(y), .004); return z + hiss * env * (.10 + .32 * np.clip(load - .3, 0, 1))
A, B = bank(L, 96), bank(R, 108); eng = np.stack([.78 * A + .32 * B, .32 * A + .78 * B]); low = band(A + B, 26, 95, 2); vol = np.clip(.44 + .52 * smooth(rev(t), .03) ** .9, 0, 1.1) * np.clip((t - FIRE) / .02, 0, 1)
# where the microphone stands: right behind the pipes, in front of the bonnet, at the wheel, down the road
near = np.interp(t, [cut[1] - .01, cut[1], cut[2] - .01, cut[2], cut[3] - .01, cut[3], cut[4] - .01, cut[4], 10.4, 11.2, 11.6, 12., 12.8], [.6, 1., 1., .62, .62, .85, .85, .34, .55, 1., .85, .30, .05]); muff = band(eng[0], 30, 900, 1), band(eng[1], 30, 900, 1); m = np.interp(t, [cut[2] - .01, cut[2], cut[3] - .01, cut[3], cut[4] - .01, cut[4], 11.1, 11.35], [0, .65, .65, 0, 0, .5, .15, 0])
for c in (0, 1): out[c] += (eng[c] * (1 - m) + muff[c] * m * 1.3) * vol * near * .40 + low * vol * near * .34
whine = sum(np.sin(TAU * np.cumsum(rpm / 60 * h) / SR) * a for h, a in ((4, .5), (6.5, .25), (11, .20))) * np.clip(smooth(rev(t), .05) - .35, 0, 1) * (t > FIRE); put(whine, 0, .05)          # belts and gears over the top
# the catch: a deep bark, and pops when the throttle snaps shut
def bark(q, g, f=52, pan=0.): e = np.arange(int(.7 * SR)) / SR; s = np.sin(TAU * np.cumsum(f + 95 * np.exp(-e * 26)) / SR) * np.exp(-e * 7) + band(r.normal(size=len(e)), 90, 2600) * np.exp(-e * 16) * 1.6; at(q, np.tanh(s * 1.8), g, pan)
bark(FIRE, .50)
for i, q in enumerate((4.00, 4.10, 4.20, 6.93, 7.03, 7.10, 10.74)): bark(q, (.42, .30, .24)[i % 3], 70, (-.35, .35, .1)[i % 3])
# the starter: a gear grinding against eight cold cylinders
s = np.clip((t - STARTER) / .04, 0, 1) * np.clip((FIRE + .05 - t) / .05, 0, 1); drag = 1 + .16 * np.sin(TAU * 7.2 * (t - STARTER)); ph = TAU * np.cumsum(212 * drag * (1 + .10 * np.clip((t - STARTER) / .8, 0, 1))) / SR; y = (2 * ((ph / TAU) % 1) - 1) + .6 * np.sin(2.02 * ph) + .5 * np.sin(5.1 * ph); y = band(y, 180, 3600) * (.55 + .45 * np.sin(TAU * 7.2 * (t - STARTER) - 1) ** 2); thud = np.sin(TAU * 41 * t) * np.maximum(np.sin(TAU * 7.2 * (t - STARTER)), 0) ** 6; put((y * .15 + thud * .30) * s, -.1, .75)
e = np.arange(int(.05 * SR)) / SR; at(STARTER - .04, (np.sin(TAU * 1900 * e) * np.exp(-e * 160) + band(r.normal(size=len(e)), 800, 6000) * np.exp(-e * 200)), .16)                                     # the relay
# the wood: wind, a far crow of a branch, frost
for c in (0, 1): w = band(r.normal(size=n), 110, 620); w /= w.std(); g = 1 + .5 * np.sin(TAU * .17 * t + c * 1.4); h = band(r.normal(size=n), 1600, 5200); h /= h.std(); out[c] += (w * .020 + h * .0035) * g * np.interp(t, [0, .3, 2.1, 2.4], [0, 1, 1, .45])
for q in (.42, .88): e = np.arange(int(.25 * SR)) / SR; at(q, band(r.normal(size=len(e)) * np.exp(-e * 90), 900, 5200) + .4 * np.sin(TAU * 720 * e) * np.exp(-e * 60), .22, .6 if q < .6 else -.5)
# dry snow that slides off the shaken bonnet, soft and high; tyres that dig and throw
j = np.clip(rev(t) - rev(t - .10), 0, 1) * ((t > cut[2]) & (t < cut[3])); fall = smooth(np.interp(t - .16, t, j), .12); pat = np.zeros(n); k = r.uniform(cut[2], cut[3] + .3, 1600); k = np.minimum((k * SR).astype(int), n - 1); np.add.at(pat, k, r.normal(size=1600) * r.random(1600) ** 2 * fall[k]); put(band(r.normal(size=n), 3200, 9500) * fall * .22 + band(pat, 700, 5200) * 7, .1, .5)
sp = np.clip(slip(t) / 24, 0, 1.2) * np.interp(t, [7.4, 7.5, cut[4] - .01, cut[4], 10.6, 11.3, 11.9, 12., 12.4], [0, 1, 1, .35, .55, 1.3, .8, .2, 0]); flap = .6 + .4 * np.sin(TAU * np.cumsum(slip(t) / (TAU * .356) * 9) / SR)
for c in (0, 1): g = band(r.normal(size=n), 500, 7000) * flap + .8 * band(r.normal(size=n), 60, 300); out[c] += g * sp * .24
hits = np.zeros(n); k = r.uniform(7.5, 12, 900); np.add.at(hits, np.minimum((k * SR).astype(int), n - 1), r.normal(size=900) * r.random(900) ** 3 * sp[np.minimum((k * SR).astype(int), n - 1)]); put(band(hits, 300, 4200) * 9, .3, .9)
# it goes past: air, and then only what is left of it
p = 11.25; d = t - p; air = np.where(d < 0, np.exp(d / .20), np.exp(-d / .28)); put(band(r.normal(size=n), 60, 900) * air, np.clip(d * 2.4, -.9, .9), .95); put(band(r.normal(size=n), 25, 90) * air, 0, 1.3)
for q, g in ((11.59, .5), (11.64, .35), (11.71, .22)): e = np.arange(int(.18 * SR)) / SR; at(q, band(r.normal(size=len(e)) * np.exp(-e * 38), 180, 3400) * 1.2 + np.sin(TAU * 90 * e) * np.exp(-e * 45), g, .1)      # snow lands on the glass
# under it all one low note that opens when the engine does
def pad(notes, a, b, g): v = np.clip((t - a) / .9, 0, 1) * np.clip((b - t) / .5, 0, 1); v = v * v * (3 - 2 * v); [put(sum(np.sin(TAU * 440 * 2 ** ((m - 69) / 12) * (1 + q) * t + r.uniform(0, 6)) for q in (-.002, .0017)) + .4 * np.sin(TAU * 880 * 2 ** ((m - 69) / 12) * t), pan, g) if False else put((sum(np.sin(TAU * 440 * 2 ** ((m - 69) / 12) * (1 + q) * t + r.uniform(0, 6)) for q in (-.002, .0017)) + .4 * np.sin(TAU * 880 * 2 ** ((m - 69) / 12) * t)) * v, pan, g) for m, pan in zip(notes, (-.4, .4, -.2, .2))]
pad((38, 50, 57), 0, 2.3, .012); pad((38, 45, 50, 53), 4.9, 9.4, .016); pad((34, 46, 53, 58), 9.0, T, .022)
# the wood answers
D = int(1.1 * SR); ir = np.stack([band(r.normal(size=D), 160, 3200) * np.exp(-np.arange(D) / SR * 4.6) for _ in range(2)]); ir[:, :int(.028 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); M = n + D
for c in (0, 1): out[c] += np.fft.irfft(np.fft.rfft(out[c], M) * np.fft.rfft(ir[c], M), M)[:n] * .16
out *= np.clip((T - t) / .30, 0, 1); out = np.stack([band(o, 28, 17000, 2) for o in out]); out = np.tanh(out / np.percentile(np.abs(out), 99.7) * .80) * .74; w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out.T * 32767).astype('<i2').tobytes()); w.close(); print('SOUND OK', T)
