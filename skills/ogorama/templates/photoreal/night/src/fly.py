"""The flight: one unbroken move around the car. It hangs on a detail, then snaps to the next one so that it arrives on the beat."""
import math, numpy as np
from beat import *

# beat of arrival, place of the lens, what it looks at, roll in degrees, focal length; 'v' marks a place it only passes through
KEYS = [
 (0,  (4.95, 0, .98), (1.0, 0, .66), 0, 19), (3.0, (3.95, 0, 1.02), (1.0, 0, .64), 0, 19),
 (4,  (2.53, .06, .93), (2.262, .0, .720), -7, 25), (5, (2.58, 1.00, .80), (2.12, .70, .665), 9, 20), (6, (1.82, .50, 1.13), (1.10, -.02, .87), -14, 17),
 (7,  (1.76, 1.66, .50), (1.42, .92, .365), 6, 20), (8, (1.26, 1.30, .66), (.92, .89, .52), -11, 20), (9, (1.00, 1.25, 1.13), (.53, .92, 1.0), 9, 20),
 ('v', (-.35, .98, 1.86), (-1.05, .10, 1.10), 20, 16), ('v', (-2.75, 1.22, 1.66), (-1.75, .05, .95), 14, 16), (12, (-4.70, -.05, 1.16), (-1.4, 0, .74), 0, 18), (15, (-3.90, .10, 1.00), (-1.4, 0, .74), 0, 18),
 (16, (-2.72, -1.00, .95), (-2.20, -.72, .83), 10, 20), (17, (-2.70, .13, .92), (-2.34, -.01, .795), -5, 21), (18, (-2.90, -.82, .47), (-2.31, -.52, .47), -8, 20),
 (19, (-1.80, -1.75, .50), (-1.42, -.95, .37), 7, 19), (20, (.62, -1.62, .30), (1.32, -.95, .40), -9, 17), ('v', (3.3, -1.75, .45), (1.6, -.3, .62), -6, 17), (22, (4.95, 0, .98), (1.0, 0, .66), 0, 19), (24, (4.95, 0, .98), (1.0, 0, .66), 0, 19)]
DRIFT, SNAP = .10, .52                                              # share of the way spent hanging; share of the time spent moving
V = np.array([[*k[1], *k[2], k[3], k[4]] for k in KEYS], float); HOLD = [i for i, k in enumerate(KEYS) if k[0] != 'v']; AT = [KEYS[i][0] for i in HOLD]


def catmull(u):
    i = int(np.clip(math.floor(u), 0, len(V) - 2)); f = u - i; a, b_, c, d = V[max(i - 1, 0)], V[i], V[i + 1], V[min(i + 2, len(V) - 1)]; m0, m1 = (c - a) * .5, (d - b_) * .5
    lim = np.abs(c - b_) * 1.6; m0, m1 = np.clip(m0, -lim - .02, lim + .02), np.clip(m1, -lim - .02, lim + .02); return (2*f**3 - 3*f*f + 1) * b_ + (f**3 - 2*f*f + f) * m0 + (-2*f**3 + 3*f*f) * c + (f**3 - f*f) * m1


def ease(u, beats):
    move = min(1., SNAP if beats <= 1 else (.86 if beats <= 2.01 else .82)); w = np.clip((u - (1 - move)) / move, 0, 1); s = w * w * w * (w * (w * 6 - 15) + 10); return DRIFT * u + (1 - DRIFT) * s


def lens(q):
    """Place, target, roll and focal length at beat q."""
    q = float(np.clip(q, 0, BEATS)); k = int(np.clip(np.searchsorted(AT, q, 'right') - 1, 0, len(AT) - 2)); a, c = AT[k], AT[k + 1]; u = (q - a) / (c - a); slow = a in (0, 12, 22); e = u if slow else ease(u, c - a)
    v = catmull(HOLD[k] + e * (HOLD[k + 1] - HOLD[k])).copy(); t = q * S; g = float(np.clip(min(q, BEATS - q) / 1., 0, 1))
    v[:3] += g * np.array([math.sin(t * 2.1 + 1) + .5 * math.sin(t * 5.3), math.sin(t * 2.6 + 4) + .5 * math.sin(t * 4.7 + 2), math.sin(t * 3.1 + 2) + .4 * math.sin(t * 6.1)]) * .0035; v[6] += g * .5 * math.sin(t * 1.9); return v


def turn(v):
    """Quaternion that looks from place to target with the roll."""
    from mathutils import Vector, Quaternion
    d = Vector(v[3:6]) - Vector(v[:3]); return d.to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(v[6]))


def frame_of(v):
    """The same view as a matrix, without Blender."""
    d = v[3:6] - v[:3]; d = d / np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, d); a = math.radians(v[6]); return np.stack([r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a), -d])


if __name__ == '__main__':                                          # how fast the lens goes and turns: python fly.py
    L = [lens(f / BEAT) for f in range(N + 1)]; R = [frame_of(v) for v in L]; turns = [math.degrees(math.acos(np.clip((np.trace(a @ b_.T) - 1) / 2, -1, 1))) for a, b_ in zip(R, R[1:])]; way = [float(np.linalg.norm(a[:3] - b_[:3])) * FPS for a, b_ in zip(L, L[1:])]
    print('TURN %.0f degrees in a frame at beat %.2f (keep it under 30)' % (max(turns), turns.index(max(turns)) / BEAT)); print('SPEED %.1f m/s at beat %.2f' % (max(way), way.index(max(way)) / BEAT)); print('SEAM %.4f between the end and the start' % np.abs(L[0] - L[-1]).max())
