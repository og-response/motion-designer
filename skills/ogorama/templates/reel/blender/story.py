"""The reel's story in one place: 16 seconds, a loop. tau is the time on its clock; the joint 16 -> 0 is buried in sand.
Everything is seen from the car: it stands at the origin and drives along +x, the desert slides by at V. Far off a mound of sand keeps pace with it, sinks, and a worm as tall as a tower stands up out of the ground, leans over and falls; the wave of sand from its fall swallows the lens.
What makes it look filmed: the sun is down, the beast is far away and half lost in the air, nothing is fast but what is near, the camera barely moves.
The picture (shots.py) and the sound (sound.py) both read these numbers, so they can never drift apart."""
import math, numpy as np
from surf import pchip
from dust import when
from kit import frames
T, V, LEAD = 16.0, 24.0, 17                          # seconds, metres a second, frames of run-up before tau = 0 (the joint melts into them)
BIG = 5.0                                            # the worm is modelled 7.4 m thick: here it is 37 m
SWITCH, BURST, FALL, BASE = 8.6, 9.7, 15.05, (-50.0, 172.0)
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
curve = lambda K, i, t: float(pchip([(a, b[i]) for a, b in K], t))

# ---------- the worm's path: under the sand beside the road until SWITCH, then up out of the ground and over in an arc
RUN_X = [(-3, -44), (0, 2), (2, 31), (4, 30), (6, 4), (8.6, -40)]
RUN_Z = [(-3, -24), (1, -19.5), (6.3, -19), (7.4, -26), (8.6, -60)]
ARC = np.array([(0, 0, -62), (0, 0, -40), (0, 0, -24), (0, 0, -12), (-.1, 0, -3), (0, 0, 4.0), (1.0, -.2, 9.6), (4.0, -.6, 13.6), (8.6, -1.2, 15.2), (14.0, -1.8, 14.2), (19.4, -2.4, 11.2), (24.0, -2.8, 7.2), (27.8, -3.1, 2.8), (31.0, -3.3, -2.5), (34, -3.5, -9), (38, -3.7, -17)], float)      # in the model's own metres
REACH, LEAN = 3.4, np.array([.36, -.93])             # how far it leans over, and to which side: towards the road
HEAD = [(8.6, -12), (9.2, -5.5), (9.7, .3), (10.3, 5.6), (11.0, 11.2), (11.8, 16.6), (12.6, 21.0), (13.3, 24.8), (13.9, 29.0), (14.4, 34.0), (14.9, 40.5), (15.4, 47.5), (16.4, 60)]      # metres of the arc past the ground: slow at the top, where it hangs


def _arc():
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ARC, axis=0), axis=1))]); s = np.linspace(0, d[-1], 1600); p = np.stack([pchip(list(zip(d, ARC[:, k])), s) for k in range(3)], 1); w = np.hanning(121); w /= w.sum(); q = np.stack([np.convolve(np.pad(p[:, k], 60, mode="reflect", reflect_type="odd"), w, "valid") for k in range(3)], 1); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); return d, q, float(np.interp(0, q[:700, 2], d[:700]))
_S, _Q, _S0 = _arc()


def spine(t, back):
    """Points of the body `back` metres behind the mouth, in the model's metres; the points themselves are real ones."""
    t, b = np.broadcast_arrays(np.asarray(t, float), np.asarray(back, float))
    A = np.stack([pchip(RUN_X, t) - b * BIG, BASE[1] + 4 * np.sin(b * .16 - .5 * t), pchip(RUN_Z, t) - 12 * np.exp(-b / 3.0) - .1 * b], -1)
    s = _S0 + pchip(HEAD, t) - b; q = np.stack([np.interp(s, _S, _Q[:, k]) for k in range(3)], -1); h = np.clip(q[..., 2] / 14, 0, 1.2); shiver = ease((t - 11.6) / .5) * ease((13.6 - t) / .5)
    side = q[..., 1] + h ** 1.3 * (1.5 * np.sin(.55 * t - b * .16 + 1.2) + shiver * .05 * np.sin(23 * t - b * .5)); B = np.stack([BASE[0] + REACH * (q[..., 0] * LEAN[0] - side * LEAN[1]), BASE[1] + REACH * (q[..., 0] * LEAN[1] + side * LEAN[0]), BIG * q[..., 2]], -1); return np.where((t < SWITCH)[..., None], A, B)


def gape(t): return float(np.clip(pchip([(0, .08), (9.7, .0), (11.3, .02), (12.1, .45), (12.9, .95), (13.6, .88), (14.2, .80), (14.9, 1.0), (16, 1.0)], t), 0, 1))
def ridge(t): return ease((np.asarray(t, float) - .4) / 1.8) * ease((7.6 - np.asarray(t, float)) / 1.5)      # how high it throws up the sand over its back
def collar(t): return ease((np.asarray(t, float) - 9.2) / 1.4)                       # the ring of sand where it came out
def veil(t): return math.exp(-(t / .75) ** 2) + math.exp(-((T - t) / .42) ** 2)      # how full of sand the air round the camera is
def stops(t): return 0.
def effort(t): return .5 if t < 1.4 or t > 15.3 else 1.                              # inside a cloud of sand the picture is soft, and each sample costs more
def jolt(t): return .004 + .012 * math.exp(-abs(t - BURST - .5) / .5) + .045 * math.exp(-abs(t - FALL - .15) / .3)

# ---------- the camera: beside the car at the height of a man, one slow move, never cutting
AT = [(0, (-10.8, -9.6, 2.05)), (2.5, (-9.6, -10.2, 1.95)), (5, (-4.6, -9.6, 1.6)), (7.5, (.6, -9.2, 1.3)), (10, (3.4, -9.7, 1.12)), (13, (4.5, -10.4, 1.05)), (16, (4.9, -10.8, 1.05))]
TO = [(0, (1.7, 6, 2.3)), (2.5, (1.7, 6, 2.35)), (5, (0, 6, 2.4)), (7.5, (-1.2, 6, 2.6)), (10, (-1.5, 6, 3.4)), (13, (-1.6, 6, 4.5)), (16, (-1.5, 6, 4.6))]
ANGLE = [(0, 58), (5, 58), (10, 60), (16, 61)]                                       # degrees, from top to bottom


def camera(t):
    w = lambda q, h: math.sin(q * t + h) * .6 + math.sin(q * 1.73 * t + 2.1 * h) * .4; k = .010 + .012 * math.exp(-abs(t - BURST - .5) / .5) + .05 * math.exp(-abs(t - FALL - .15) / .3)
    return np.array([curve(AT, i, t) + 1.6 * k * w(1.3 + .3 * i, i) for i in range(3)]), np.array([curve(TO, i, t) + k * (3 * w(1.1 + .4 * i, i + 4) + w(9 + 2 * i, i + 2)) for i in range(3)]), float(pchip(ANGLE, t))


# ---------- everything that throws sand: near the car, and far away on the beast's own scale
def near(add, many, r):
    u, col = r.uniform, np.column_stack
    n = many(24000); born = u(0, T, n); side = r.choice([-1, 1], n)                 # the rear wheels, then the front ones
    add(born, col([u(-1.8, -1.3, n), side * u(.6, 1.0, n), u(.02, .2, n)]), col([u(-9, -2, n), side * u(-.6, 2.2, n) + r.normal(0, .7, n), np.abs(r.normal(0, 1.6, n)) + .6]), u(.4, 1.1, n), 1.3, .30, .85, 4.4)
    n = many(4000); born = u(0, T, n); side = r.choice([-1, 1], n); add(born, col([u(1., 1.2, n), side * u(.8, 1., n), u(.02, .1, n)]), col([u(-9, -4, n), side * u(.2, 1.2, n), np.abs(r.normal(0, .7, n)) + .2]), u(.3, .6, n), .5, .16, .6, 2.2)


def far(add, many, r):
    u, g, col = r.uniform, lambda s, n: r.normal(0, s, n), np.column_stack; ring = lambda n: (lambda a: (np.cos(a), np.sin(a)))(u(0, 2 * math.pi, n))
    n = many(4500); born = when(r, n, .3, 7.8, lambda q: ridge(q) + .02); b = u(-1, 26, n); p = spine(born, np.maximum(b, 0)); p[:, 0] -= np.minimum(b, 0) * BIG; p[:, 1] += g(9, n); p[:, 2] = u(1, 5, n)      # a plume along its back
    add(born, p, col([u(-8, 14, n), g(4, n), np.abs(g(6, n)) + 3]), u(1.5, 4, n), 4., 3.0, 2.6, 6.0)
    n = many(6500); born = when(r, n, 9.2, 11.4, lambda q: np.exp(-((q - BURST - .1) / .55) ** 2)); c, s = ring(n); d = np.abs(g(13, n)); q = r.random(n)                                                  # it breaks through
    add(born, col([BASE[0] + d * c, BASE[1] + d * s, u(0, 3, n)]), col([c * (3 + 22 * q) + u(8, 26, n), s * (3 + 22 * q), (5 + 34 * r.random(n) ** 1.5) * np.exp(-(d / 22) ** 2)]), u(2.0, 5, n), 5., 3.0, 2.8, 5.5)
    n = many(6000); born = when(r, n, 10.4, T); c, s = ring(n); d = u(19, 27, n)                                                                                                                                       # its foot ploughing on
    add(born, col([BASE[0] + d * c, BASE[1] + d * s, u(0, 3, n)]), col([c * u(2, 14, n) + u(6, 24, n), s * u(2, 16, n), np.abs(g(8, n)) + 3]), u(1.5, 4, n), 5., 3.0, 2.8, 5.5)
    n = many(11000); born = when(r, n, 9.9, 14.9, lambda q: np.exp(-(q - 9.9) / 3.2)); b = u(0, 24, n); p, F = frames(spine, born, b); a = u(0, 2 * math.pi, n); p = p + 19.5 * (np.cos(a)[:, None] * F[..., 1] + np.sin(a)[:, None] * F[..., 2]); v = (spine(born + .02, b) - p * 0 - spine(born, b)) / .02      # pouring off the armour in long veils
    k = p[:, 2] > 3; add(born[k], p[k], (v * .7 + col([g(1.5, n) + 12, g(1.5, n), -u(4, 16, n)]))[k], u(3, 6, n)[k], 2.4, 1.3, 1.2, 4.6)
    n = many(22000); born = when(r, n, 14.75, 15.9, lambda q: np.exp(-((q - FALL) / .22) ** 2) + .1); c, s = ring(n); d = 24 * np.sqrt(r.random(n)); q = r.random(n); hit = spine(FALL, 0.)                       # it comes down, and the ground runs away from it as a wave
    add(born, col([hit[0] + d * c, hit[1] + d * s, u(0, 3, n)]), col([c * (20 + 75 * q) + 20, s * (20 + 75 * q), 4 + 30 * r.random(n) ** 1.6]), u(1.6, 4, n), 8., 4.0, 6.0, 6.0)
