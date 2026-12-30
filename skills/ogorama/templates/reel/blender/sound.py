"""What is heard in the reel, on the story's own clock. The beast is 170 m away: it is mostly low, and it is heard half a second after it is seen."""
from foley import *
import story as S
SECONDS, LATE = S.T, .5


def make(s):
    head = lambda t: S.spine(max(0., t - LATE), 0.); side, far = s.where(lambda t: (0, 0, 0), S.camera); wside, _ = s.where(head, S.camera); wide = np.asarray(wside) * .6
    s.engine(far, side, revs=s.env((0, 4), (3, 0), (7, 3), (10.0, 6), (10.6, -4), (11.4, 8), (15, 10), (16, 4))); s.tyres(far, side); s.wind(.12)
    under = s.smooth(S.ridge(s.t - LATE), 120); s.grind(under, 30., wide, steps=s.t * 1.1, gain=.62)      # it is under the sand there
    dread = s.dread(7.9, S.BURST + LATE - .04, .8); s.boom(S.BURST + LATE, -.1, .85); s.pour(s.env((0, 0), (10.1, 0), (11.2, .9), (13.6, .6), (15.0, .35), (15.6, 0), (16, 0), ms=90), wide, .9)
    s.roar(12.3, 14.7, wide, pitch=33., gain=.72, breath=s.env((0, 0), (12.3, 0), (12.8, .85), (13.5, 1), (14.2, .55), (14.8, .25), (15.1, 0), (16, 0), ms=60), echo=((.31, .40, -.8), (.55, .30, .8), (.92, .20, -.4)))
    s.boom(S.FALL + .28, .05, 1.1); s.rush(S.FALL + .55, .5, .2, .9); s.bury(15.85, .35, 1.3); s.drone(e=1 + .5 * dread + .7 * s.swell(13.2, 1.2, 1.2))
    return s.opens - S.LEAD / s.fps      # where on this clock the film begins
