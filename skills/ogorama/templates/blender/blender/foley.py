"""The sound of a 3D film, synthesised from the same numbers as its picture, so every bang sits on its frame and every engine passes where the car passes. Runs in Blender's own Python: blender.mjs sound film.

    from foley import *
    def make(s):                                                  # s: a Sound as long as the story; s.t is its time, sample by sample
        pan, far = s.where(lambda t: (0, 0, 0), camera)           # camera(t) -> at, to: where a thing is heard, left (-1) to right (1), and how many metres off
        s.engine(far, pan); s.wind(.1); s.boom(7.75); s.roar(9.0, 11.4); s.rush(11.3)

Everything is written round the lap: what still rings at the end sounds on at the beginning."""
import importlib, json, math, os, sys, wave
import numpy as np
SR = 48000


class Sound:
    def __init__(s, seconds, seed=9): s.T = seconds; s.n = int(round(seconds * SR)); s.t = np.arange(s.n) / SR; s.rng = np.random.default_rng(seed); s.mix = np.zeros((s.n, 2)); s.drift = s.band(.2, 1.6); s.drift /= np.abs(s.drift).max()

    # ---------- the parts everything is made of
    def filter(s, x, lo, hi, order=2):
        f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
        if lo: g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
        if hi: g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
        return np.fft.irfft(np.fft.rfft(x) * g, len(x))
    def noise(s): return s.rng.normal(size=s.n)
    def band(s, lo, hi): return s.filter(s.noise(), lo, hi)
    def smooth(s, e, ms=20): return s.filter(e, 0, 1000 / ms / 2, 1)
    def env(s, *keys, ms=30): return s.smooth(np.interp(s.t, [a for a, _ in keys], [b for _, b in keys]), ms)
    def swell(s, at, up, down): d = (s.t - at + s.T / 2) % s.T - s.T / 2; return np.where(d < 0, np.exp(d / up), np.exp(-d / down))
    def hit(s, at, down): d = (s.t - at) % s.T; return np.exp(-d / down) * np.clip(d / .003, 0, 1) * np.clip((s.T - d) / .3, 0, 1)
    def put(s, x, pan=0., gain=1.): a = (np.asarray(pan) + 1) * math.pi / 4; s.mix[:, 0] += x * gain * np.cos(a) * 1.414; s.mix[:, 1] += x * gain * np.sin(a) * 1.414
    def wide(s, lo, hi, e, pan=0., gain=1.):
        """Noise between two pitches, a little different in each ear: air, sand, rubble."""
        s.put(s.band(lo, hi) * e, pan, gain * .6); a = (np.asarray(pan) + 1) * math.pi / 4; s.mix[:, 0] += s.band(lo, hi) * e * gain * .8 * np.cos(a) * 1.414; s.mix[:, 1] += s.band(lo, hi) * e * gain * .8 * np.sin(a) * 1.414
    def where(s, thing, camera, steps=30):
        T = np.linspace(0, s.T, int(s.T * steps) + 1); got = []
        for q in T:
            at, to = (np.asarray(v, float) for v in camera(q % s.T)[:2]); d = (to - at)[:2] / np.linalg.norm((to - at)[:2]); v = np.asarray(thing(q % s.T), float)[:2] - at[:2]; got.append((np.clip(v @ np.array([d[1], -d[0]]) / (abs(v @ d) + 3), -1, 1), np.linalg.norm(v)))
        return np.interp(s.t, T, [g[0] for g in got]), np.interp(s.t, T, [g[1] for g in got])

    # ---------- things that sound
    def engine(s, far, pan=0., pitch=92., revs=None, gain=1.):
        """revs: Hz added to the pitch over time, an array or s.env(...). It rises as the car comes and falls as it goes."""
        come = -np.gradient(far, 1 / SR); f = (pitch + 7 * s.drift + (0 if revs is None else revs)) * (1 + s.smooth(come, 120) / 343); ph = 2 * math.pi * np.cumsum(f) / SR; ph += (2 * math.pi * round(ph[-1] / 2 / math.pi) - ph[-1]) * s.t / s.T; near = 7 / (far + 2)
        x = sum(a * np.sin(k * ph + p) for k, a, p in ((.5, .55, 0), (1, 1., .4), (1.5, .5, 1.), (2, .62, 2.), (3, .36, .7), (4, .24, 1.9), (6, .15, .2), (8, .07, 2.2))); x = np.tanh(x * 1.5) * (1 + .3 * s.band(20, 90)); x = s.filter(x, 45, 3000); x = x + .7 * s.filter(np.tanh(x * 3), 260, 1900)
        s.put(x, np.asarray(pan) * .8, .17 * near * gain); s.wide(500, 3200, 1 + .4 * np.sin(ph * .5), np.asarray(pan) * .8, .026 * near * gain)
    def tyres(s, far, pan=0., gain=1.): s.wide(250, 2600, 1 + .5 * s.drift, np.asarray(pan) * .6, .034 * 7 / (far + 2) * gain)
    def wind(s, gain=.10): s.put(s.band(60, 520), -.4, gain * (1 + .6 * s.drift)); s.put(s.band(60, 520), .4, gain * (1 - .6 * s.drift))
    def grind(s, e, far, pan=0., steps=None, gain=1.):
        """A huge body dragging past. e: how much of it touches; steps: rises by one with every knock, such as metres / ring length."""
        thud = np.exp(-((s.t * 2 if steps is None else steps) % 1) * 5.5); near = 14 / (far + 6) * gain; s.wide(26, 95, e * (.45 + .9 * thud), np.asarray(pan) * .5, 2.6 * near); s.wide(90, 480, e * (.35 + thud), pan, 1.0 * near); s.wide(500, 3200, e * (.6 + .7 * thud), pan, .13 * near)
    def dread(s, a, b, gain=1.):
        """Something comes up from below between a and b, then a breath of nothing."""
        e = s.env((0, 0), (a, 0), (a + (b - a) * .6, .5), (b - .10, 1.), (b, 0), (s.T, 0)); ph = 2 * math.pi * np.cumsum(30 + 26 * np.clip((s.t - a) / (b - a), 0, 1) ** 2) / SR; s.put(np.sin(ph) + .5 * np.sin(2.01 * ph), 0, .24 * e * gain); s.wide(180, 1300, np.maximum(e, 0) ** 3, 0, .16 * gain); return e
    def boom(s, at, pan=0., gain=1.):
        d = (s.t - at) % s.T; s.put(np.sin(2 * math.pi * (27 * d + 9.2 * (1 - np.exp(-d / .20)))) * s.hit(at, .85), 0, .64 * gain); s.wide(55, 800, s.hit(at, .55), pan, 1.15 * gain); s.wide(1000, 7500, s.hit(at, 1.1), pan, .24 * gain); s.wide(3000, 13000, s.hit(at + .05, 1.6) * (1 + 8 * s.band(6, 24)), pan, .075 * gain)
    def rain(s, e=1., roof=1., gain=1.):
        """Rain all round, and single drops of every size on the roof over the microphone. e: how much of it reaches us (a curve: less while something huge passes overhead)."""
        for lo, hi, g in ((900, 5200, .050), (4200, 12500, .030), (160, 700, .034)): s.wide(lo, hi, e * (1 + .22 * s.drift), 0, g * gain)
        for rate, lo, hi, pan, g in ((420, 700, 5200, -.35, .016), (380, 900, 6500, .4, .014), (46, 260, 1500, .05, .020)):
            n = int(rate * s.T); x = np.zeros(s.n); np.add.at(x, s.rng.integers(0, s.n, n), s.rng.lognormal(0, .9, n) * s.rng.choice([-1, 1], n)); x = s.filter(x, lo, hi, 2); s.put(x / x.std() * e, pan, g * roof * gain)
    def pour(s, e, pan=0., gain=1.): s.wide(900, 7000, e * (1 + .5 * s.drift), pan, .085 * gain); s.wide(30, 110, e, 0, .55 * gain)
    def roar(s, a, b, pan=0., pitch=41., gain=1., breath=None, echo=((.19, .34, -.8), (.31, .26, .8), (.52, .15, -.4))):
        """A throat the size of a house, from a to b. breath: its loudness, 0..1, as s.env(...). echo: (seconds, how loud, side): what comes back from the hills."""
        e = s.env((0, 0), (a - .05, 0), (a + .25, 1), (b - .12, .75), (b, 0), (s.T, 0)) if breath is None else breath; f = pitch + 17 * np.sin(math.pi * np.clip((s.t - a) / 1.5, 0, 1)) + 9 * np.clip((s.t - b + .9) / .8, 0, 1) + 3 * s.drift; ph = 2 * math.pi * np.cumsum(f * (1 + .84 * s.band(10, 45))) / SR; saw = 2 * ((ph / 2 / math.pi) % 1) - 1
        x = np.tanh(2.3 * sum(s.filter(saw + .6 * s.noise() * (saw > 0), lo, hi) * w for lo, hi, w in ((42, 150, 1.5), (240, 430, 1.15), (640, 1000, .60), (1700, 2500, .20)))) * e; s.put(x, np.asarray(pan) * .6, .30 * gain)
        for lag, g, side in echo: s.put(s.filter(np.roll(x, int(lag * SR)), 90, 1300), side, .30 * g * gain)
        return e
    def rush(s, at, up=.38, down=.10, gain=1.):
        """Air pushed at the camera by something that comes fast."""
        e = s.swell(at, up, down); s.wide(150, 1300, e, 0, .85 * gain); s.put(s.band(25, 110) * e, 0, 1.3 * gain)
    def bury(s, at, up=.25, down=1.15, gain=1.): s.wide(120, 3600, s.swell(at, up, down), 0, .20 * gain)
    def pulse(s, a, b, bpm=90, gain=1., shape=((0, 0), (.16, .55), (.7, 1), (1, 1.15))):
        x = np.zeros(s.n)
        for q in np.arange(a, b, 60 / bpm): d = (s.t - q) % s.T; x += np.sin(2 * math.pi * (47 * d + 3.2 * (1 - np.exp(-d / .035)))) * np.exp(-d / .20) * np.interp((q - a) / (b - a), *zip(*shape)) * np.clip(d / .002, 0, 1) * (d < 2)
        s.put(x, 0, .30 * gain)
    def drone(s, notes=(55, 82.4, 110, 130.8, 164.8), e=1., gain=1.): s.put(s.filter(np.tanh(sum(np.sin(2 * math.pi * round(f * s.T) / s.T * s.t + i) * (.5, .32, .26, .22, .12)[i % 5] for i, f in enumerate(notes))), 40, 900), 0, .055 * e * gain)

    def save(s, path, start=0.):
        """start: the moment of the story at which the film opens."""
        y = np.stack([s.filter(s.mix[:, k], 26, 17000) for k in (0, 1)], 1); y = np.tanh(y / np.abs(y).max() * 2.3); y *= 10 ** (-1.2 / 20) / np.abs(y).max(); y = np.roll(y, -int(round(start * SR)), axis=0)
        with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
        loud = lambda a, b: 20 * math.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9); print(f"sound {s.T:.3f}s: peak {np.abs(y).max():.2f}, joint {np.abs(y[0] - y[-1]).max():.3f}, dB a second: " + " ".join(f"{loud(i, i + 1):.0f}" for i in range(int(s.T))), flush=True)


def main():
    """Called by blender.mjs with one JSON argument: fps, seconds, opens (seconds into its first shot at which the film begins), out."""
    o = json.loads(sys.argv[-1])
    try: m = importlib.import_module("sound"); s = Sound(getattr(m, "SECONDS", o["seconds"])); s.opens, s.fps = o["opens"], o["fps"]; start = m.make(s); s.save(o["out"], start if isinstance(start, (int, float)) else 0.)
    except Exception:
        import traceback; traceback.print_exc(); print("SOUND FAILED", flush=True); os._exit(1)
