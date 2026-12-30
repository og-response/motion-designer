"""The scene of the reel: one shot without a cut. What happens when stands in story.py; here are the things it happens to."""
from kit import *
import story as S
from car import Car
from worm import Worm
from desert import Desert
from dust import Dust
from surf import fbm

clock = lambda t: t - S.LEAD / FPS      # a shot counts from its first frame, the story from tau = 0


@shot(grade="dusk", exposure=lambda t: S.stops(clock(t)), effort=lambda t: S.effort(clock(t)), scatter=2, keep=True, fstop=8)
def chase(n):
    d = Desert(n, run=lambda t: S.V * clock(t), hour="afterglow", ruts=.45, stones=0); car = Car(text="OG", paint=(.050, .053, .060)); worm = Worm(); [d.fog(m, .0042, 1.2, dict(Hide=.44, Tooth=.26).get(m.name.split(".")[0], .10)) for m in worm.materials]

    def ride(t):
        t = clock(t); j = S.jolt(t); w = lambda k, h: sin(k * t + h) * .6 + sin(k * 1.61 * t + 2 * h) * .4
        return Matrix.Translation((0, .03 * w(2.1, 1), .003 + j * w(23, 0))) @ Matrix.Rotation(.010 * w(1.9, 5), 4, "Z") @ Matrix.Rotation(.004 + j * .5 * w(21, 3), 4, "Y") @ Matrix.Rotation(j * .45 * w(19, 2), 4, "X")
    move(car.root, ride, n); car.roll(lambda t: S.V * clock(t), n); car.beams(900, (1, .80, .36))
    worm.follow(lambda t, back: S.spine(clock(t), back), n, size=S.BIG); worm.open(lambda t: S.gape(clock(t)), n)
    for x in (-190, 90): lamp((x, 300, 70), (*S.BASE, 55), 90, 1.2e6, (1, .74, .52), only=worm.body)      # the afterglow along its edges

    # the mound over its back, and the ring where it comes out
    X, Y = np.meshgrid(np.linspace(-190, 45, 420), np.linspace(-55, 55, 150), indexing="ij"); q = np.stack([X, Y, 0 * X], -1); H = 5.5 * np.exp(-(np.abs(Y) / 24) ** 2.4) * np.clip((X + 190) / 90, 0, 1) * np.where(X > 0, np.exp(-(X / 16) ** 2), 1); side = d.heap("Ridge", X, Y, H * (1 + .30 * fbm(q, 34.) + .12 * fbm(q, 9., 1.)))
    X, Y = np.meshgrid(np.linspace(-110, 70, 300), np.linspace(-70, 70, 220), indexing="ij"); q = np.stack([X, Y, 0 * X], -1); r = np.hypot(X, Y); H = 8 * np.exp(-((r - 25) / 13) ** 2) * (1 + .25 * X / np.maximum(r, 1)); foot = d.heap("Collar", X, Y, H * (1 + .20 * fbm(q, 40.) + .06 * fbm(q, 9., 1.)))
    vary(side, "location", lambda t: float(S.pchip(S.RUN_X, clock(t))), n, 0, 0); side.location.y = S.BASE[1]; vary(side, "scale", lambda t: max(.001, float(S.ridge(clock(t)))), n, 0, 2)
    foot.location = (*S.BASE, 0); vary(foot, "scale", lambda t: max(.001, float(S.collar(clock(t)))), n, 0, 2)

    near = Dust(S.near, lo=(-60, -14, 0), hi=(9, 15, 10), wind=(-S.V, 0, 0), lap=S.T, eye=lambda t: S.camera(t)[0], veil=S.veil, clump=.5, grains=.10, **d.dust)
    far = Dust(S.far, lo=(-260, 14, 0), hi=(150, 262, 125), cell=2.2, scale=8, wind=(-S.V, 0, 0), clump=.7, grains=0, fade=((40, 40), (12, 40), (0, 30)), **d.dust); each_frame(lambda t: (near.at(clock(t)), far.at(clock(t))))

    def cam(t):
        at_, to, angle = S.camera(clock(t)); return dict(at=at_, to=to, lens=18 / math.tan(radians(angle) / 2), focus=float(np.linalg.norm(at_ - np.array([0, -.9, .7]))))
    return cam
