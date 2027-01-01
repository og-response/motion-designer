"""The clock of the film: nine bars of pressure, nine bars of music. Picture, liquid, steam and sound all read it. Centimetres, seconds."""
import numpy as np
FPS, BEAT, BAR = 30, 15, 60; BARS = 9; BEATS = 36; N = BARS * BAR; S = BEAT / FPS; TAU = 2 * np.pi; G = 981.
SHOTS = [('dawn', 0, 1), ('beans', 1, 2), ('press', 2, 3), ('gauge', 3, 4), ('beads', 4, 5), ('stream', 5, 6), ('glass', 6, 7), ('drop', 7, 8), ('morning', 8, 9)]
# seconds of the thing in every second of film
SPEED = dict(dawn=240., beans=.16, press=1., gauge=1.6, beads=1., stream=.5, glass=5., drop=.05, morning=1.)
CUP = np.array([0., -6.]); BASKET = 2.9; DISH = .060; FLOOR = 18.6            # where the coffee falls, radius of the basket, how much its bottom is dished, height of its lowest point


def shot(f):
    """Number, name, 0..1 inside it, for a frame."""
    k = int(np.clip(f // BAR, 0, BARS - 1)); return k, SHOTS[k][0], (f - k * BAR) / BAR


def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
