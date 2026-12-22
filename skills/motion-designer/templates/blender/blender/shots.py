"""The shots of the film, one function each. kit.py says what there is to use."""
from kit import *

H, D, WIDE, GAP = 1.0, .17, .52, .46      # a domino, ten times its real size: height, thickness, width, and from one to the next
COUNT, PACE = 60, .055                    # how many, and seconds from one to the next
TOUCH, REST = asin((GAP - D) / H), acos(D / GAP)
R, START, HIT = .62, .96, .11             # the ball: its radius, where it lies, and when the last domino meets it, on the dominoes' clock


def path(s):
    """The line they stand on, s metres before its end: a point and a heading. Straight for the last three metres, then a long bend."""
    if s < 3: return Vector((-s, 0, 0)), 0
    a = (s - 3) / 9; return Vector((-3 - 9 * sin(a), 9 * (1 - cos(a)), 0)), -a


def ball_at(t):
    """Pushed off, it rolls out and slows down."""
    return START + 6.4 * (1 - exp(-max(0, t - HIT) * 1.05))


def against(x):
    """How far the last domino can fall while the ball, x metres away, is in its way."""
    return pi if x > 1.5 else acos(R / sqrt(x * x + R * R)) - atan2(R, x)


def angles(t):
    """How far each has fallen at time t (0: the last one is touched). Exact: each leans on the one in front of it, so nothing sinks into anything."""
    out, ahead = [0] * COUNT, None
    for i in range(COUNT):                # 0 is the last of the line
        u = (t + i * PACE) / PACE
        if u <= 0: continue
        if ahead is None or not ahead:    # the front of the wave falls freely until it touches
            a = min(TOUCH, TOUCH * u ** 1.5) if i else min(pi / 2, .42 * (t / HIT) ** 1.8, against(ball_at(t)))
        else: a = ahead + asin(max(-1, min(1, (GAP * cos(ahead) - D) / H)))
        out[i] = ahead = a
    return out


def world():
    mat("bone", (.62, .52, .38), .32, coat=.35, bump=.05, grain=30); mat("ink", (.012, .010, .009), .5); q = Net(mat("red", rough=.16, coat=1)); g = q.n("ShaderNodeSeparateXYZ"); q.link(q.pos(), g.inputs[0])
    q.link(q.mix(q.ramp(q.math("ABSOLUTE", q.math("ADD", g.outputs[1], .10)), .070, .076, 0, 1), (.72, .62, .46), (.62, .012, .008)), q.b.inputs["Base Color"])      # a pale band: it shows that the ball rolls
    m = mat("table", (.05, .02, .008), .34, coat=.25); q = Net(m); stretch = q.n("ShaderNodeMapping"); stretch.inputs["Scale"].default_value = (.12, 2.2, 1); q.link(q.pos(), stretch.inputs[0]); wood = q.noise(1.6, 8, stretch.outputs[0], .62)
    q.link(q.mix(q.ramp(wood, .35, .68, 0, 1), (.020, .007, .003), (.13, .052, .018)), q.b.inputs["Base Color"]); q.link(q.ramp(wood, .3, .7, .42, .22), q.b.inputs["Roughness"])
    mesh("table", [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [(0, 1, 2, 3)], "table")
    sky((.020, .016, .014), (.004, .005, .010)); lamp((-9, 9, 7), (-3, 0, 0), (5, 3), 3600, (1, .74, .44)); lamp((7, 7, 3), (0, 0, .5), (.6, 4), 900, (1, .60, .28)); lamp((2, -12, 9), (0, 0, 0), 7, 420, (.50, .66, 1))
    rnd = random.Random(3); far = [ball("far", .2, mat(f"far{i}", emit=c, power=26).name, n=8) for i, c in enumerate(((1, .55, .2), (1, .75, .4), (.5, .7, 1)))]
    for o in far: o.hide_render = True
    for i in range(90): a, d = rnd.uniform(-.2, 2 * pi), rnd.uniform(34, 60); put(bpy.data.objects.new("far", rnd.choice(far).data), (d * cos(a), d * sin(a), rnd.uniform(.5, 15)))      # lamps far off, soft discs behind the scene


def dominoes(n, begin):
    """begin: seconds on their clock when the shot starts."""
    b = Boxes(); b.add(Matrix.Translation((-D / 2, 0, H / 2)), (D, WIDE, H)); proto = bevel(mesh("domino", b.v, b.f, "bone"), .022); marks = {}
    for k in range(1, 7):                 # its dots, on both faces
        spots = [s for s, on in (((0, 0), k % 2), ((-1, -1), k > 1), ((1, 1), k > 1), ((-1, 1), k > 3), ((1, -1), k > 3), ((-1, 0), k == 6), ((1, 0), k == 6)) if on]; v, f = [], []
        for x in (.0015, -D - .0015):
            for y, z in spots: j = len(v); v += [(x, y * .14 + .042 * cos(2 * pi * i / 20), .72 + z * .14 + .042 * sin(2 * pi * i / 20)) for i in range(20)]; f.append(tuple(range(j, j + 20)))
        marks[k] = mesh("dots", v, f, "ink")
    frames = [angles(begin + (f - 1) / FPS) for f in range(n + 3)]; rnd = random.Random(8)
    for i in range(COUNT):
        p, h = path(i * GAP); o = put(bpy.data.objects.new("d", proto.data)); o.modifiers.new("bevel", "BEVEL").width = .022; o.modifiers["bevel"].segments = 3; d = put(bpy.data.objects.new("m", marks[rnd.randint(1, 6)].data)); d.parent = o; stand = Matrix.Translation(p) @ Matrix.Rotation(h + rnd.uniform(-.025, .025), 4, "Z")
        move(o, lambda t, i=i: stand @ Matrix.Rotation(frames[min(n + 2, max(0, round(t * FPS) + 1))][i], 4, "Y"), n)
    for o in (proto, *marks.values()): o.hide_render = True


def red_ball(n, begin):
    o = ball("ball", R, "red", n=48); tilt = Matrix.Rotation(.5, 4, "Z") @ Matrix.Rotation(.35, 4, "X")
    move(o, lambda t: Matrix.Translation((ball_at(begin + t), 0, R)) @ Matrix.Rotation(ball_at(begin + t) / R, 4, "Y") @ tilt, n)


@shot(fstop=1.6)
def run(n):
    """Beside the wave as it runs round the bend, low and close."""
    begin = -n / FPS - .10; world(); dominoes(n, begin); red_ball(n, begin)
    def cam(t):
        s = -(begin + t) / PACE * GAP; p, h = path(s + .5); q, _ = path(s - 1.6); k = smooth(t / 2); side = Matrix.Rotation(h, 3, "Z") @ Vector((0, 1, 0))
        return dict(at=p - side * lerp(1.9, 2.5, k) + Matrix.Rotation(h, 3, "Z") @ Vector((lerp(2.6, 3.4, k), 0, .55 + .35 * k)), to=q + Vector((0, 0, .52)) - Matrix.Rotation(h, 3, "Z") @ Vector((1.2, 0, 0)), lens=30, focus=p + Vector((0, 0, .7)), roll=-4 + 3 * k, shake=.5)
    return cam


@shot(fstop=2.0)
def hit(n):
    """The last one falls on the ball."""
    begin = HIT - 7 / FPS; world(); dominoes(n, begin); red_ball(n, begin)
    return lambda t: dict(at=(1.2 + 1.3 * t, -4.3 + .3 * t, .62), to=(.45 + 1.9 * smooth(t * 1.2), 0, .66), lens=38, focus=(ball_at(begin + t), -R * .8, R), roll=2, shake=.5 + 1.6 * exp(-((t - 7 / FPS) / .12) ** 2))


@shot(fstop=1.8)
def end(n):
    """It rolls to us and stops; the whole line lies behind it."""
    begin = HIT + .75; world(); dominoes(n, begin); red_ball(n, begin)
    return lambda t: dict(at=(10.6 - .5 * smooth(t / 3), -1.5, .50 + .12 * smooth(t / 3)), to=(4.0, .72, .98), lens=40, focus=(ball_at(begin + t) + R * .9, 0, R), shake=.3)
