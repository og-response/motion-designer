"""What the phone hears: rain, wet tyres, the car behind; then something that moves a great deal of air, and for a moment no rain falls."""
from foley import *
import story as S
SECONDS = S.T


def make(s):
    side, far = s.where(lambda t: (0, 0, 0), S.camera); over = lambda b: s.where(lambda t: S.spine(t, b), S.camera)
    head, dist = over(3.); tail, tdist = over(8.5); high = 12.; near = 14 / (np.hypot(dist, high) + 2); fin = 14 / (np.hypot(tdist, high) + 2)
    lull = 1 - .72 * s.smooth(np.clip(2.4 * (near - .55), 0, 1), 260)      # its body keeps the rain off the camera
    s.rain(lull)
    s.engine(far, side, pitch=61., revs=s.env((0, 0), (3, 2), (6, 1), (8, -3), (10, 1), (12, 0)), gain=.40); s.tyres(far, side, 1.5); s.wide(1500, 6500, 1 + .3 * s.drift, np.asarray(side) * .6, .030); s.wind(.05)

    # the air it pushes: a pressure more felt than heard, a soft stroke at every beat of the tail, water running off it
    s.wide(22, 62, near ** 1.5 * (1 + .3 * s.drift), head * .4, 2.1); s.wide(70, 260, near ** 2.2, head * .7, .60)
    for k in range(int(2 * S.BEAT * S.T) + 1):
        q = (k + .5) / (2 * S.BEAT) + .62 * 8.5 / (2 * math.pi * S.BEAT)
        if q < S.T: g = float(np.interp(q, s.t, fin)); s.wide(90, 900, s.swell(q, .34, .42), float(np.interp(q, s.t, tail)) * .8, .75 * g ** 1.6)
    s.pour(s.smooth(np.clip(near - .35, 0, 1), 200) * 1.1, head * .5, .30)
    b = s.env((0, 0), (3.0, 0), (4.2, .5), (5.4, .9), (6.3, .3), (7.0, 0), (12, 0), ms=200); ph = 2 * math.pi * np.cumsum(46 + 13 * np.sin(math.pi * np.clip((s.t - 3) / 4, 0, 1)) + 1.5 * s.drift) / SR; x = np.tanh(1.4 * (np.sin(ph) + .45 * np.sin(2 * ph + .4) + .22 * np.sin(3.01 * ph))) * b; s.put(x, head * .4, .045)      # one long low note, far off
    for lag, g, p in ((.27, .5, -.8), (.44, .4, .8), (.83, .25, -.3)): s.put(s.filter(np.roll(x, int(lag * SR)), 40, 420), p, .045 * g)
    s.drone((41.2, 61.7, 82.4), .5 + .5 * np.clip(near, 0, 1), .5)
    return s.opens
