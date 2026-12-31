"""The clock. Everything happens on a beat of 14 frames (128.6 a minute); the last frame leads into the first."""
import numpy as np
FPS, BEAT, BEATS = 30, 14, 24
N = BEAT * BEATS
S = BEAT / FPS                                                     # seconds in a beat
def b(f): return f / BEAT


def step(x, at, up=.10): return float(np.clip((x - at) / up, 0, 1))


# the lamps under the roof come on row by row and go off the same way
ON, OFF = (1.0, 1.5, 2.0), (22.5, 22.75, 23.0)
def lamp(q, i):
    """Row i (0 far, 2 near) at beat q: a snap, a blink, then steady."""
    if q < ON[i] or q >= OFF[i]: return 0. if q < ON[i] else max(0., 1 - (q - OFF[i]) / .06)
    u = (q - ON[i]) * S; return float(np.interp(u, [0, .02, .05, .08, .12], [0, 1.15, .45, 1.1, 1.]))


def eyes(q):
    """The car wakes first and falls asleep last."""
    if q < .25: return 0.
    if q < 23.55: return float(np.interp((q - .25) * S, [0, .03, .06, .10, .16], [0, .9, .15, .15, 1.]))
    return max(0., 1 - (q - 23.55) / .25)


WINK = (12.5, 13., 13.5, 14.5)
def tail(q):
    """The rear lamps answer the drum while we stand behind the car."""
    for w in WINK:
        if 0 <= q - w < .32: return float(np.interp((q - w) * S, [0, .015, .06, .13], [.12, .05, .05, 1.]))
    return 1.


def rev(q):
    """The engine: idle, a short blip, then a climb that throws us into the second half. 0..1"""
    return np.interp(q, [0, 13.9, 14.1, 14.45, 14.7, 15.95, 16.15, 17.4, 24], [.0, .0, .42, .05, .10, 1., .35, .0, .0])
