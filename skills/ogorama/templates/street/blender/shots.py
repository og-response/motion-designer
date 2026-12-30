"""One shot without a cut. What happens when stands in story.py; here are the things it happens to."""
from kit import *
import story as S, town
from car import Car
from shark import Shark
from city import City, Rain, BLOCK
from dust import Dust
eye = lambda t: S.camera(t)[0]


@shot(grade="dusk", keep=True, scatter=1, fstop=5.6, exposure=.22)
def street(n):
    run = lambda t: S.V * t; c = City(n, run=run, wet=.70, blocks=(-4, 3)); town.town(c); town.parked(c); town.passers(c, S.V, n); town.ripples(c.road, S.T, n)
    car = Car(text="", paint=(.0045, .005, .0055), wing=False); shark = Shark(gape=.25, wet=True); [c.haze(m) for m in shark.materials]
    for m in shark.materials:
        if m.name.startswith(("Gum", "Throat")): m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.030, .014, .013, 1)      # no red mouth in a dark street
    w = S.wave; move(car.root, lambda t: Matrix.Translation((0, w(t, (.10, 1, 1.), (.03, 3, .2)), w(t, (.004, 17, 0), (.003, 29, 1)))) @ Matrix.Rotation(w(t, (.006, 1, 2.6), (.003, 4, 1)), 4, "Z") @ Matrix.Rotation(w(t, (.003, 9, .4), (.002, 21, 2)), 4, "Y") @ Matrix.Rotation(w(t, (.004, 6, 1.3), (.002, 23, .5)), 4, "X"), n)
    car.roll(run, n); car.beams(700, (1, .86, .62)); shark.follow(S.spine, n, size=S.BIG)
    for m in {m for o in car.body for m in o.data.materials if m.name.startswith("Headlamp")}: q = m.node_tree.nodes["Principled BSDF"].inputs; q["Emission Color"].default_value = (1, .88, .70, 1); q["Emission Strength"].default_value = 7

    # what the street throws up at it: a soft patch over every lamp post, sliding along its belly
    for b in range(-4, 3):
        for x, y in ((12, -4), (36, 4), (60, -4)): lamp((b * BLOCK + x, y, 6.5), (b * BLOCK + x, 0, 16), (4, 1.2), 26, (1, .80, .62), only=shark.body, shine=True).parent = c.street

    rain = Rain(n, eye, run=run, count=36000, drift=1.5, loop=S.T); town.splashes(rain.m, eye, S.V, S.T); town.strings(rain.m, S.spine, S.BIG, S.V, S.T, eye)
    mist = Dust(S.near, lo=(-13, -4, 0), hi=(3, 4, 2.6), wind=(-S.V, 0, 0), lap=S.T, clump=.4, thick=.013, grains=2., fade=((5, .5), (1, 1), (0, 1)), shine=.35, grain=(.85, .90, .92), **c.dust); each_frame(mist.at)

    def cam(t):
        at_, to, angle = S.camera(t); return dict(at=at_, to=to, lens=18 / math.tan(radians(angle) / 2), focus=float(np.linalg.norm(at_ - np.array([1.2, -.5, .7]))), roll=S.roll(t))
    return cam
