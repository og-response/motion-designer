"""The story in one place: 12 seconds, an exact loop. tau is the time on its clock.
Seen from a car driving ahead: the black coupe stands at the origin and drives along +x, the street slides by at V. A shark 31 m long comes out of the haze behind it, swims over the car between the houses and out over the lens.
The picture (shots.py) and the sound (sound.py) both read these numbers."""
import math, numpy as np
from surf import pchip
T, V = 12.0, 12.0                                    # seconds, metres a second: 144 m, two blocks of the street
BIG = 3.4                                            # the shark is modelled 9 m long: here it is 31 m
BEAT = .40                                           # strokes of the tail a second
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
curve = lambda K, i, t: float(pchip([(a, b[i]) for a, b in K], t))

# ---------- the shark: where its nose is along the street, and the line in the air it follows
NOSE = [(0, -270), (1.5, -130), (3, -70), (4.5, -42), (6, -23), (7.5, -7), (9, 10), (10.3, 30), (12, 75)]
HIGH = [(-330, 28), (-230, 24), (-130, 18.5), (-80, 14.8), (-40, 12.7), (-10, 12.4), (15, 13.4), (45, 17), (90, 24)]
SIDE = [(-330, -2), (-230, -2), (-120, -1.6), (-75, 1.2), (-45, 2.2), (-15, 1.9), (5, .2), (30, -1.2), (90, -1.5)]


def spine(t, back):
    """Points of the body `back` metres behind the nose, back in the model's metres; the points themselves are real ones."""
    t, b = np.broadcast_arrays(np.asarray(t, float), np.asarray(back, float)); x = pchip(NOSE, t) - b * BIG
    swing = BIG * (.05 + .85 * (np.clip(b, 0, 12) / 9) ** 1.9) * np.sin(2 * math.pi * BEAT * t - b * .62)
    return np.stack([x, pchip(SIDE, x) + swing, pchip(HIGH, x)], -1)


# ---------- the camera: a phone in a hand, everything in it repeats after T
def wave(t, *parts): return sum(a * math.sin(2 * math.pi * k * t / T + p) for a, k, p in parts)
TILT = [(-1.2, 12.0), (0, 10.0), (2, 9.6), (4.2, 11.5), (6.2, 16.0), (7.8, 20.2), (9.4, 20.8), (10.8, 12.0), (12, 10.0), (14, 9.6)]
ANGLE = 66                                           # degrees from top to bottom: the main lens of a phone held upright


def camera(t):
    at_ = np.array([8.9 + wave(t, (.35, 1, .5), (.05, 7, 1)), -2.75 + wave(t, (.30, 1, 2.2), (.04, 5, 2)), 1.42 + wave(t, (.03, 6, .3), (.012, 19, 1.1), (.006, 41, 2.0))])
    pan = 180 - 15.5 + wave(t, (.9, 1, 1.0), (.45, 4, .4), (.22, 11, 2.0), (.08, 29, .7)); tilt = float(pchip(TILT, t)) + wave(t, (.35, 5, 1.7), (.20, 13, .2), (.10, 31, 1.4)); a, b = math.radians(pan), math.radians(tilt)
    return at_, at_ + 8 * np.array([math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)]), ANGLE


def roll(t): return wave(t, (.5, 2, .3), (.35, 7, 1.9), (.12, 23, .8))


# ---------- spray behind the wheels
def near(add, many, r):
    u, col = r.uniform, np.column_stack
    for x, k, up in ((-1.75, .8, .8), (1.0, .15, .4)):
        n = many(int(12000 * k)); born = u(0, T, n); side = r.choice([-1, 1], n)
        add(born, col([u(x - .3, x + .2, n), side * u(.68, .98, n), u(.02, .16, n)]), col([u(-5, -1, n), side * u(-.4, 1.3, n) + r.normal(0, .35, n), np.abs(r.normal(0, 1.1, n)) * up + .3]), u(.4, .9, n), 1., .14, .55, 1.5)
