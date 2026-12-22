"""People for the film. A figure is moved by saying where its hips, hands and feet are and what it looks at; the joints follow.
Faces never show: helmets with dark visors, goggles, caps, hoods, backs. Kinds: "mechanic" and "driver" (overalls and a helmet: also pilots, riders, crews),
"marshal" (bright work clothes with silver bands: also builders, rescuers), "fan" (street clothes, everyone different: any crowd or passer-by).

    m = Man("jack", "mechanic", at=K.at(3, 1, 0, 90))      # at: world Matrix, or a function t -> Matrix for somebody who walks; x forward, y left, z up, origin on the ground between the feet
    m.key(0.0, hip=(0, 0, .95), lean=(10, 0, 0), rhand=(.4, -.2, 1.1))      # a pose at a time in seconds; what is not named keeps the value of the key before
    m.key(0.5, rhand=(.5, -.1, .4), lean=(45, 0, 0))
    m.follow("rhand", lambda t: some_world_point(t), .5, 1.2)      # the hand stays on a point of the world from .5 s to 1.2 s
    m.bake(0, 40)                                              # once, after all keys

Channels, all in the figure's own space, metres and degrees:
    hip (x, y, z)            pelvis; standing .95, half crouch .75, deep crouch .50, kneeling on one knee .52
    lean (pitch, roll, yaw)  of the chest; pitch > 0 bends forward, yaw > 0 turns left; the pelvis follows by about 40 %
    lhand, rhand (x, y, z)   wrists; l is +y
    lfoot, rfoot (x, y, z, yaw, pitch)   z = 0: the sole is on the ground; pitch > 0: heel up, toes down (kneeling: 60-75)
    look (x, y, z)           the point the head turns to
    lelbow, relbow, lknee, rknee (x, y, z)   directions the joint points to; leave them alone unless a limb bends the wrong way
    laim, raim (x, y, z)     direction of the fingers; default: along the forearm
    lgrip, rgrip             the fingers: 0 flat open hand, .8 closed round a handle, 1 fist (numbers, may be keyed like the rest)
    lroll, rroll             degrees the hand turns about the forearm; > 0 thumb outwards, < 0 thumb inwards
m.palm["l"], m.palm["r"]: empties in the fists (x along the fingers, z out of the back of the hand, y through the fist like a handle): parent tools, flags, bottles to them.
Ready motions, all write keys: cheer, pump, clap, run (see below).

Look, given to Man(...) as further arguments, all optional:
    suit, trim, helmet = (r, g, b)      main colour, second colour, helmet
    hands="grip" | "fist" | "open" | "relaxed", or a pair (left, right)      how the hands are until lgrip / rgrip are keyed
    head="helmet" | "goggles" | "cap" | "hood" | "hair" | "beanie"           goggles: open crash helmet over a balaclava
    chest="WORD", back="WORD"                                                print on the clothes of a mechanic, driver or marshal
    lod=1      a very cheap figure for far away (900 faces instead of 2500 to 10000)"""
import bpy, math, random, zlib
import numpy as np
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector, Matrix, Quaternion
import kit as K
W = K                      # shapes, materials and noise all come from kit.py

FPS = K.FPS
UPPER, FORE, THIGH, SHIN, ANKLE = .285, .255, .44, .43, .085
REST = dict(hip=(0, 0, .95), lean=(0, 0, 0), lhand=(.05, .50, 1.00), rhand=(.05, -.50, 1.00), lfoot=(0, .12, 0, 4, 0), rfoot=(0, -.12, 0, -4, 0), look=(4, 0, 1.62), lelbow=(0, 0, 0), relbow=(0, 0, 0), lknee=(0, 0, 0), rknee=(0, 0, 0), laim=(0, 0, 0), raim=(0, 0, 0), lgrip=(0,), rgrip=(0,), lroll=(0,), rroll=(0,))
STAND = dict(REST, lhand=(.10, .27, .92), rhand=(.10, -.27, .92), lgrip=(.8,), rgrip=(.8,))
HANDS = dict(open=.06, relaxed=.38, grip=.80, fist=1.0)
Z = Vector((0, 0, 1)); X = Vector((1, 0, 0))


def turn(pitch, roll, yaw): return Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "Y") @ Matrix.Rotation(roll, 3, "X")


def frame(head, tail, front):
    """A bone's matrix: y along it, z towards front."""
    y = (tail - head).normalized(); z = front - y * front.dot(y); z = z.normalized() if z.length > 1e-5 else y.orthogonal().normalized(); x = y.cross(z)
    return Matrix(((x.x, y.x, z.x, head.x), (x.y, y.y, z.y, head.y), (x.z, y.z, z.z, head.z), (0, 0, 0, 1)))


def bend(a, b, l1, l2, pole):
    d = b - a; dist = max(1e-4, d.length); n = d / dist; dist = max(abs(l1 - l2) + .02, min(dist, (l1 + l2) * .998)); u = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    p = pole - n * pole.dot(n); p = p.normalized() if p.length > 1e-4 else n.orthogonal().normalized()
    return a + n * u + p * sqrt(max(0, l1 * l1 - u * u)), a + n * dist, p


def _core(q):
    B = {}; hip = Vector(q["hip"]); pitch, roll, yaw = (radians(v) for v in q["lean"])
    Rp, Rb, Rc = turn(pitch * .35, roll * .4, yaw * .4), turn(pitch * .70, roll * .7, yaw * .7), turn(pitch, roll, yaw)
    b0 = hip + Rp @ Vector((0, 0, .07)); c0 = b0 + Rb @ Vector((0, 0, .15)); n0 = c0 + Rc @ Vector((0, 0, .30))
    B["pelvis"], B["belly"], B["chest"] = frame(hip, b0, Rp @ X), frame(b0, c0, Rb @ X), frame(c0, n0, Rc @ X)
    d = Rc.transposed() @ (Vector(q["look"]) - n0); a = max(-1.25, min(1.25, math.atan2(d.y, max(.05, d.x) if abs(d.y) < 1e-6 else d.x))); e = max(-.85, min(.75, math.atan2(-d.z, max(.05, math.hypot(d.x, d.y)))))
    Rh, Rn = Rc @ turn(e, 0, a), Rc @ turn(e * .4, 0, a * .4); h0 = n0 + Rn @ Vector((.012, 0, .09)); B["neck"], B["head"] = frame(n0, h0, Rn @ X), frame(h0, h0 + Rh @ Vector((0, 0, .22)), Rh @ X)
    for s, k in (("l", 1), ("r", -1)):
        w = Vector(q[s + "hand"]); s0 = c0 + Rc @ Vector((-.01, k * .185, .235)); e = Rc.transposed() @ (w - s0); up = K.smooth(.5 + e.z / .75); fw = K.smooth(e.x / .5)
        sh = s0 + Rc @ Vector((.045 * fw, -.02 * fw * k - .03 * k * max(0, up - .5), .075 * max(0, up - .35)))
        own = Vector(q[s + "elbow"]); pole = own if own.length > .01 else Rc @ Vector((-.45, k * .55, -.70)).lerp(Vector((-.05, k * 1.0, -.12)), up)
        el, wr, p = bend(sh, w, UPPER, FORE, pole); aim = Vector(q[s + "aim"]); f = aim.normalized() if aim.length > .01 else (wr - el).normalized(); ro = q[s + "roll"][0]
        B["clav." + s] = frame(c0 + Rc @ Vector((0, k * .03, .25)), sh, Rc @ X); B["upper." + s], B["fore." + s], B["hand." + s] = frame(sh, el, p), frame(el, wr, p), frame(wr, wr + f * .17, Matrix.Rotation(radians(-ro * k), 3, f) @ p if ro else p)
        ft = q[s + "foot"]; yw, pt = radians(ft[3]), radians(ft[4]); Rf = turn(pt, 0, yw); an = Vector((ft[0], ft[1], ft[2] + ANKLE)); own = Vector(q[s + "knee"])
        hj = hip + Rp @ Vector((0, k * .095, -.02)); kn, an, p = bend(hj, an, THIGH, SHIN, own if own.length > .01 else Vector((cos(yw), sin(yw) + .10 * k, 0)))
        toe = an + Rf @ Vector((.135, 0, -.055)); B["thigh." + s], B["shin." + s], B["foot." + s], B["toe." + s] = frame(hj, kn, p), frame(kn, an, p), frame(an, toe, Z), frame(toe, toe + Matrix.Rotation(yw, 3, "Z") @ Matrix.Rotation(pt * .25, 3, "Y") @ Vector((.09, 0, 0)), Z)
    return B


_B0 = _core(REST); _RI = {n: m.to_3x3().transposed() for n, m in _B0.items()}; _A0 = {s: _B0["upper." + s].col[1].to_3d() for s in "lr"}
KNUCKLE, JOINT2, THUMB = (0, .092, .022), (0, .043, 0), (.034, .028, .002)
_TH = {s: Vector((k * .60, .74, -.22)).rotation_difference(Vector((-k * .40, .72, -.56))) for s, k in (("l", 1), ("r", -1))}


def _more(B, q):
    """Bones nobody keys: they stand half-way in a bend or a twist, so that the skin goes round a joint instead of folding flat."""
    D = lambda n: (B[n].to_3x3() @ _RI[n]).to_quaternion()
    def put(n, r, p): B[n] = Matrix.Translation(p) @ r.to_matrix().to_4x4()
    C, P = D("chest"), D("pelvis")
    for s, k in (("l", 1), ("r", -1)):
        up, fo, th, sn = (B[n + s] for n in ("upper.", "fore.", "thigh.", "shin.")); U, F, T, G = D("upper." + s), D("fore." + s), D("thigh." + s), D("shin." + s)
        S = (C @ _A0[s]).rotation_difference(up.col[1].to_3d()) @ C      # the arm swung from the shoulder without its twist
        put("sho." + s, C.slerp(S, .5), up.translation); put("upa." + s, S, up.translation); put("upb." + s, S.slerp(U, .5), up.translation); put("elb." + s, U.slerp(F, .5), fo.translation)
        put("hipj." + s, P.slerp(T, .5), th.translation); put("kne." + s, T.slerp(G, .5), sn.translation)
    return B


def fingers(B, q):
    """What hangs on the hands, worked out last, so that whoever turns a hand after solve() takes the fingers and the sleeve along."""
    for s, k in (("l", 1), ("r", -1)):
        H, fo = B["hand." + s], B["fore." + s]; g = q[s + "grip"][0]; a = Matrix.Translation(KNUCKLE) @ Matrix.Rotation(-radians(84) * g, 4, "X"); b = a @ Matrix.Translation(JOINT2) @ Matrix.Rotation(-radians(102) * g, 4, "X")
        B["fing." + s], B["fin2." + s], B["thum." + s] = H @ a, H @ b, H @ Matrix.Translation((k * THUMB[0], THUMB[1], THUMB[2])) @ Quaternion().slerp(_TH[s], K.smooth(g)).to_matrix().to_4x4()
        F = (fo.to_3x3() @ _RI["fore." + s]).to_quaternion(); R = (H.to_3x3() @ _RI["hand." + s]).to_quaternion() @ F.inverted(); d = fo.col[1].to_3d(); w = Vector((R.x, R.y, R.z)).dot(d); T = Quaternion((R.w, *(d * w)))
        T = T.normalized() if T.magnitude > 1e-4 else Quaternion(); T = -T if T.w < 0 else T; full = T @ F      # the turn of the hand about the forearm, spread along the sleeve
        for n, r in (("fora.", F.slerp(full, .5)), ("forc.", full)): B[n + s] = Matrix.Translation(fo.translation) @ r.to_matrix().to_4x4()
    return B


def solve(q):
    """Pose -> {bone: matrix}, in the figure's space. The rest pose goes through here too, so mesh and movement agree."""
    return _more(_core(q), q)


REST_POSE = lambda: fingers(solve(REST), REST)


LENGTH = {n: 0 for n in REST_POSE()}
for _n in LENGTH: LENGTH[_n] = .30 if _n == "chest" else .15 if _n == "belly" else .07 if _n == "pelvis" else .09 if _n in ("neck", "toe.l", "toe.r") else .22 if _n == "head" else {"clav": .16, "upper": UPPER, "fore": FORE, "hand": .17, "thigh": THIGH, "shin": SHIN, "foot": .146}.get(_n.split(".")[0], .06)


def curves(o, path, first, rows):
    """Writes a whole animation at once: rows[frame][component]."""
    rows = np.asarray(rows, float); o.animation_data or o.animation_data_create(); a = o.animation_data.action
    if a is None: a = bpy.data.actions.new(o.name); o.animation_data.action = a
    fr = np.arange(first, first + len(rows), dtype=float)
    for i in range(rows.shape[1]):
        c = a.fcurve_ensure_for_datablock(o, path, index=i); c.keyframe_points.clear(); c.keyframe_points.add(len(rows)); co = np.empty(2 * len(rows)); co[0::2] = fr; co[1::2] = rows[:, i]
        c.keyframe_points.foreach_set("co", co); c.keyframe_points.foreach_set("interpolation", [1] * len(rows)); c.update()


def spline(keys, t):
    """Flows through the keys without overshooting them; stands still before the first and after the last."""
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= t); (t0, a), (t1, b) = keys[i], keys[i + 1]; h = t1 - t0; u = (t - t0) / h; out = []
    def slope(j, c):
        if j <= 0 or j >= len(keys) - 1: return 0.0
        (p, x), (q, y), (r, z) = keys[j - 1], keys[j], keys[j + 1]; m, n = (y[c] - x[c]) / (q - p), (z[c] - y[c]) / (r - q)
        return 0.0 if m * n <= 0 else 2 * m * n / (m + n)
    for c in range(len(a)): m0, m1 = slope(i, c) * h, slope(i + 1, c) * h; out.append((2 * u**3 - 3 * u * u + 1) * a[c] + (u**3 - 2 * u * u + u) * m0 + (3 * u * u - 2 * u**3) * b[c] + (u**3 - u * u) * m1)
    return tuple(out)


class Man:
    def __init__(s, name, kind="mechanic", at=None, seed=None, height=1.78, alive=1.0, **look):
        """look: options of the outfit, for example suit=(r, g, b), trim=(r, g, b), helmet=(r, g, b). alive: how much the body moves by itself (0: a statue)."""
        s.name, s.kind, s.at, s.alive, s.size = name, kind, at if at is not None else Matrix(), alive, height / 1.78; s.seed = seed if seed is not None else zlib.crc32(name.encode()) % 997
        col = bpy.context.scene.collection; s.root = bpy.data.objects.new(name, None); col.objects.link(s.root); s.keys = {k: [(0.0, tuple(v))] for k, v in STAND.items()}; s.first = {}; s.follows = []
        h = look.get("hands", {"mechanic": "grip", "driver": "fist", "marshal": "grip"}.get(kind) or random.Random(s.seed + 5).choice(("open", "relaxed", "fist", "open"))); h = (h, h) if isinstance(h, (str, int, float)) else h
        for k, v in zip(("lgrip", "rgrip"), h): s.keys[k] = [(0.0, (HANDS.get(v, v),))]
        ad = bpy.data.armatures.new(name); s.rig = bpy.data.objects.new(name + "_rig", ad); col.objects.link(s.rig); s.rig.parent = s.root; s.rest = REST_POSE(); vl = bpy.context.view_layer; vl.objects.active = s.rig; bpy.ops.object.mode_set(mode="EDIT")
        for n, m in s.rest.items(): b = ad.edit_bones.new(n); b.head = m.translation; b.tail = m.translation + m.col[1].to_3d() * LENGTH[n]; b.align_roll(m.col[2].to_3d())
        bpy.ops.object.mode_set(mode="OBJECT"); s.rig.hide_render = False
        for p in s.rig.pose.bones: p.rotation_mode = "QUATERNION"
        s.palm = {}
        for k in "lr": e = bpy.data.objects.new(f"{name}_palm.{k}", None); col.objects.link(e); e.parent = s.root; e.rotation_mode = "QUATERNION"; s.palm[k] = e
        s.parts = outfit(s, kind, random.Random(s.seed), look)

    def matrix(s, t):
        m = s.at(t) if callable(s.at) else s.at
        return m @ Matrix.Scale(s.size, 4)

    def key(s, t, **pose):
        for k, v in pose.items():
            v = tuple(v) if hasattr(v, "__iter__") else (v,); v = v + tuple(REST[k][len(v):]) if len(v) < len(REST[k]) else v; L = s.keys[k]
            if k not in s.first: L.clear(); s.first[k] = True
            L[:] = sorted([q for q in L if abs(q[0] - t) > 1e-6] + [(t, v)])
        for k, L in s.keys.items():      # a channel left out holds what it had
            if k not in pose and k in s.first and L[-1][0] < t: L.append((t, L[-1][1]))
        return s

    def follow(s, channel, fn, t0, t1, blend=.12): s.follows.append((channel, fn, t0, t1, blend)); return s

    def pose(s, t):
        q = {k: spline(L, t) for k, L in s.keys.items()}; w = lambda i, r, a: a * s.alive * K.wob(t, s.seed + i, r)
        q["hip"] = tuple(a + b for a, b in zip(q["hip"], (w(1, .7, .008), w(2, .6, .010), w(3, 1.1, .004)))); q["lean"] = tuple(a + b for a, b in zip(q["lean"], (w(4, .8, 1.6), w(5, .7, 1.1), w(6, .6, 1.8))))
        for i, k in enumerate(("lhand", "rhand")): q[k] = tuple(a + w(10 + 3 * i + j, 1.4, .009) for j, a in enumerate(q[k]))
        q["look"] = tuple(a + w(20 + j, .9, .10) for j, a in enumerate(q["look"])); inv = None
        for ch, fn, t0, t1, bl in s.follows:
            g = min(K.smooth((t - t0 + bl) / bl), K.smooth((t1 + bl - t) / bl))
            if g > 0: inv = inv or s.matrix(t).inverted(); p = inv @ Vector(fn(t)); q[ch] = tuple(K.lerp(a, b, g) for a, b in zip(q[ch][:3], p)) + tuple(q[ch][3:])
        return q

    def bake(s, f0, f1):
        fr = range(f0 - 2, f1 + 3); rows = {n: ([], []) for n in s.rest}; palms = {k: ([], []) for k in "lr"}; inv = {n: m.inverted() for n, m in s.rest.items()}; roots = ([], []); last = {}
        def put(rec, key, m):
            p, q, _ = m.decompose()
            if key in last and q.dot(last[key]) < 0: q.negate()
            last[key] = q; rec[0].append(tuple(p)); rec[1].append(tuple(q))
        for f in fr:
            q = s.pose(f / FPS); B = fingers(solve(q), q)
            for n, m in B.items(): put(rows[n], n, inv[n] @ m)
            for k in "lr": m = B["hand." + k]; ax = m.to_3x3(); g = Matrix((ax.col[1], ax.col[0], ax.col[2])).transposed(); g.col[1] = g.col[2].cross(g.col[0]); put(palms[k], "p" + k, Matrix.Translation(m.translation + ax.col[1] * .085) @ g.to_4x4())
            if callable(s.at): put(roots, "root", s.at(f / FPS))
        for n, (p, q) in rows.items(): curves(s.rig, f'pose.bones["{n}"].location', f0 - 2, p); curves(s.rig, f'pose.bones["{n}"].rotation_quaternion', f0 - 2, q)
        for k, (p, q) in palms.items(): curves(s.palm[k], "location", f0 - 2, p); curves(s.palm[k], "rotation_quaternion", f0 - 2, q)
        s.root.scale = (s.size,) * 3; s.root.rotation_mode = "QUATERNION"
        if callable(s.at): curves(s.root, "location", f0 - 2, roots[0]); curves(s.root, "rotation_quaternion", f0 - 2, roots[1])
        else: p, q, _ = s.at.decompose(); s.root.location, s.root.rotation_quaternion = p, q
        for o in s.parts: o.cycles.use_motion_blur = True; o.cycles.use_deform_motion = True; o.cycles.motion_steps = 3
        return s


# ---------- ready motions
def cheer(m, t0, t1, energy=1.0, beat=144 / 60, phase=0.0):
    """Jumps up and down with the arms in the air, a jump to each beat."""
    r = random.Random(m.seed); T = 1 / beat; t = t0 - phase * T; i = 0; side = r.choice((-1, 1))
    while t < t1 + T:
        up = energy * r.uniform(.6, 1.1); a = r.uniform(-8, 8); h = lambda k, z: (r.uniform(.02, .20), k * r.uniform(.22, .42), z + r.uniform(-.06, .06))
        m.key(t, hip=(0, 0, .86), lean=(12, a * .3, a), lhand=h(1, 1.62), rhand=h(-1, 1.62), lfoot=(0, .13, 0, 6, 0), rfoot=(0, -.13, 0, -6, 0), look=(4, 0, 2.0))
        m.key(t + T * .42, hip=(0, 0, .95 + .20 * up), lean=(-4, -a * .3, a), lhand=h(1, 2.05 + .10 * up), rhand=h(-1, 2.05 + .10 * up), lfoot=(-.05, .13, .17 * up, 6, 35 * up), rfoot=(-.03, -.13, .17 * up, -6, 35 * up)); t += T; i += 1
    return m


def pump(m, t0, t1, hand="r", beat=144 / 60, phase=0.0):
    """One fist punches the air."""
    T = 1 / beat; k = 1 if hand == "l" else -1; t = t0 - phase * T; ch = hand + "hand"
    while t < t1 + T: m.key(t, **{ch: (.28, k * .30, 1.42)}, lean=(6, 0, -10 * k)); m.key(t + T * .38, **{ch: (.16, k * .24, 2.02)}, lean=(-5, 0, 12 * k)); t += T
    return m


def clap(m, t0, t1, high=1.35, beat=2 * 144 / 60, phase=0.0):
    T = 1 / beat; t = t0 - phase * T
    for k in ("lgrip", "rgrip"):
        if k not in m.first: m.keys[k] = [(0.0, (.10,))]
    while t < t1 + T: m.key(t, lhand=(.36, .045, high), rhand=(.36, -.045, high)); m.key(t + T * .5, lhand=(.32, .20, high - .03), rhand=(.32, -.20, high - .03)); t += T
    return m


def run(m, t0, t1, stride=1.5, rate=3.0):
    """Legs and arms of somebody running; the way itself comes from at(t), which should cover stride * rate metres a second."""
    T = 1 / rate; t = t0; k = 1
    while t < t1 + T:
        for u, (fx, fz, fp, bx, bz, bp, hz) in ((0, (.34, .02, -12, -.36, .10, 55, .88)), (.5, (.0, 0, 0, -.10, .34, 70, .92))):
            a, b = ("l", "r") if k > 0 else ("r", "l"); y = {"l": .09, "r": -.09}
            m.key(t + u * T, hip=(0, 0, hz), lean=(16, 0, -9 * k * (1 - 2 * u)), **{a + "foot": (fx, y[a], fz, 0, fp), b + "foot": (bx, y[b], bz, 0, bp), b + "hand": (.34 - .30 * u, y[b] * 2.6, 1.22 - .20 * u), a + "hand": (-.12 + .16 * u, y[a] * 3.2, 1.0)}, look=(6, 0, 1.45))
        t += T; k = -k
    return m


# ---------- the look: one skin from collar to ankle, grown from volumes in the rest pose; gloves, boots and what sits on the head are put on it
RB = REST_POSE(); BONES = list(RB); BI = {n: i for i, n in enumerate(BONES)}; VOX, MODEL = {}, {}
_j = lambda n: np.array(RB[n].translation, float)
NK, SH, EL, WR, HJ, KN, AN = np.array((0, .045, 1.435)), _j("upper.l"), _j("fore.l"), _j("hand.l"), _j("thigh.l"), _j("shin.l"), _j("foot.l"); HC = np.array((.020, 0, 1.678))
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
bell = lambda x, c, w: np.exp(-((x - c) / w) ** 2)


def curve(t, tab):
    """A smooth curve through the rows of a table: where, then the values there."""
    tab = np.asarray(tab, float); x, y = tab[:, 0], tab[:, 1:]; m = np.gradient(y, x, axis=0); t = np.clip(t, x[0], x[-1]); i = np.clip(np.searchsorted(x, t) - 1, 0, len(x) - 2)
    h = (x[i + 1] - x[i])[..., None]; u = ((t - x[i]) / h[..., 0])[..., None]
    return (2 * u**3 - 3 * u * u + 1) * y[i] + (u**3 - 2 * u * u + u) * h * m[i] + (3 * u * u - 2 * u**3) * y[i + 1] + (u**3 - u * u) * h * m[i + 1]


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def tube(P, a, b, tab):
    """Distance to an oval tube from a to b, and the place along it. Rows: metres along, half width, front, back, shift to the front."""
    y = unit(b - a); x = unit(np.cross(y, (1, 0, 0))); z = np.cross(x, y); q = P - a; t = q @ y; c = curve(t, tab); u = q @ x; w = q @ z - c[:, 3]; r = c[:, :3].min(1); over = np.maximum(np.maximum(tab[0][0] - t, t - tab[-1][0]), 0)
    return (np.sqrt((u / c[:, 0]) ** 2 + (w / np.where(w > 0, c[:, 1], c[:, 2])) ** 2 + (over / r) ** 2) - 1) * r, t, u, w


def fit(arm=1.0, leg=1.0, body=1.0, coat=0.0):
    """The cut of the clothes: tables of cross-sections. coat: thickness of a jacket over torso and arms."""
    s = lambda k, add, T: [(r[0], r[1] * k + add, r[2] * k + add, r[3] * k + add, r[4]) for r in T]
    torso = [(.835, .150, .085, .105, 0), (.88, .170, .098, .130, 0), (.93, .180, .106, .134, 0), (1.00, .171, .108, .112, 0), (1.06, .156, .105, .097, 0), (1.12, .157, .108, .100, 0), (1.20, .167, .118, .110, 0), (1.28, .178, .130, .121, 0), (1.345, .180, .130, .123, -.002), (1.40, .166, .112, .115, -.006), (1.45, .126, .084, .094, -.010), (1.495, .078, .062, .072, -.010)]
    T = s(body, 0, torso)
    if coat: T = [(z, a + coat * f, b + coat * f, c + coat * f, d) for z, a, b, c, d in T for f in [float(ease((z - .86) / .04)) * float(1 - .6 * ease((z - 1.40) / .1))]]
    return dict(torso=T, clav=s(body, coat * .6, [(0, .058, .060, .064, -.004), (.08, .055, .058, .062, -.004), (.155, .052, .056, .058, 0)]),
                upper=s(arm, coat * .7, [(-.03, .050, .056, .056, 0), (.03, .060, .063, .063, 0), (.11, .058, .060, .058, 0), (.20, .051, .053, .053, 0), (.285, .047, .049, .050, 0)]), fore=s(arm, coat * .6, [(0, .047, .050, .049, 0), (.07, .050, .051, .050, 0), (.16, .044, .045, .045, 0), (.245, .037, .039, .039, 0)]),
                thigh=s(leg, 0, [(-.02, .086, .096, .102, 0), (.08, .090, .097, .100, 0), (.22, .081, .086, .086, 0), (.36, .068, .072, .071, 0), (.44, .063, .068, .066, 0)]), shin=s(leg, 0, [(0, .063, .068, .065, 0), (.06, .060, .062, .068, -.002), (.14, .060, .058, .074, -.004), (.26, .054, .053, .060, -.002), (.34, .051, .053, .053, 0), (.392, .054, .057, .056, 0)]), coat=coat)


def where(P, g, creases=1.0):
    """Distance of points to the skin and what part of the body they belong to. Left and right are mirror images, so only one side is worked out."""
    Q = np.stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]], 1); z = Q[:, 2]; T = g["torso"]; c = curve(z, T); dx = Q[:, 0] - c[:, 3]; dep = np.where(dx > 0, c[:, 1], c[:, 2]); r = c[:, :3].min(1); over = np.maximum(np.maximum(T[0][0] - z, z - T[-1][0]), 0)
    m = ((Q[:, 1] / c[:, 0]) ** 2.3 + (np.abs(dx) / dep) ** 2.3) ** (1 / 2.3); tor = (np.sqrt(m * m + (over / r) ** 2) - 1) * r
    cl = tube(Q, NK, SH, g["clav"])[0]; tor = smin(tor, cl, .05) - creases * .0035 * bell(z, 1.055, .06) * np.cos(2 * pi * (z + .02 * np.sin(9 * P[:, 1] + 1)) / .062)
    ua, tu, au, aw = tube(Q, SH, EL, g["upper"]); fa, tf, bu, bw = tube(Q, EL, WR, g["fore"]); th, tt, cu, cw = tube(Q, HJ, KN, g["thigh"]); si, ts, du, dw = tube(Q, KN, AN, g["shin"])
    e = ease(((Q - EL) @ unit(unit(EL - SH) + unit(WR - EL)) + .03) / .06); k = ease(((Q - KN) @ unit(unit(KN - HJ) + unit(AN - KN)) + .03) / .06)
    mix = lambda a, b, s: a + (b - a) * s
    la, xa, ya = mix(tu, tf + UPPER, e), mix(au, bu, e), mix(aw, bw, e); ll, xl, yl = mix(tt, ts + THIGH, k), mix(cu, du, k), mix(cw, dw, k)
    arm = smin(ua, fa, .015) - creases * (.0040 * bell(la, UPPER, .07) + .0030 * bell(la, .47, .05)) * np.cos(2 * pi * (la + .35 * ya) / .060); leg = smin(th, si, .02) - creases * (.0045 * bell(ll, THIGH, .08) + .0055 * bell(ll, .80, .07)) * np.cos(2 * pi * (ll - .35 * yl) / .066)
    A = ease(.5 + (tor - arm) / .10) * ease(((Q - SH) @ unit((-.03, .86, -.50)) + .065) / .13); L = ease(((Q - HJ) @ unit((0, .5, -1)) + .075) / .15)
    return dict(d=smin(smin(tor, arm, .045), leg, .05), Q=Q, A=A, L=L * (z < 1.1), la=la, xa=xa, ya=ya, ll=ll, xl=xl, yl=yl, dx=dx, c=c, side=np.where(P[:, 1] >= 0, 1.0, -1.0), y=P[:, 1])


def weights(P, g):
    """How much each bone has to say at a point; the same for the skin and for whatever is worn on it."""
    w = where(P, g, 0); Q, A, L = w["Q"], w["A"], w["L"]; z = Q[:, 2]; O = np.zeros((len(P), len(BONES))); left = {"arm": (P[:, 1] >= 0) * 1.0, "leg": ease((P[:, 1] + .02) / .04)}
    three = lambda x: ((1 - x) ** 2, 2 * x * (1 - x), x * x); x = lambda v: np.clip(v, 0, 1)
    pe, h1, th = three(L); bo = 1 - A; s1, s2, s3 = ease((z - .97) / .10), ease((z - 1.10) / .14), ease((z - 1.45) / .08); ta, h2, ar = three(A)
    be = s1 * (1 - s2) * pe; ch = s1 * s2 * (1 - s3) * pe; ne = s1 * s2 * s3 * pe; pv = (1 - s1) * pe; cl = ch * ease((Q[:, 1] - .05) / .11) * ease((z - 1.27) / .12) * .8
    for n, v in (("pelvis", pv), ("belly", be), ("chest", ch - cl), ("neck", ne)): O[:, BI[n]] += v * ta
    e = x(((Q - EL) @ unit(unit(EL - SH) + unit(WR - EL)) + .055) / .11); u1, el, fo = three(e); t1, t2, t3 = three(x((w["la"] - .03) / .20)); wr = x((w["la"] - UPPER - FORE + .02) / .04); f1, f2, f3 = three(x((w["la"] - UPPER - .03) / .19)); ow = ar * fo * (1 - wr)
    kn = three(x(((Q - KN) @ unit(unit(KN - HJ) + unit(AN - KN)) + .07) / .14))
    for s in "lr":
        a = left["arm"] if s == "l" else 1 - left["arm"]; b = left["leg"] if s == "l" else 1 - left["leg"]
        for n, v in (("clav", cl * ta), ("sho", h2), ("upa", ar * u1 * t1), ("upb", ar * u1 * t2), ("upper", ar * u1 * t3), ("elb", ar * el), ("fore", ow * f1), ("fora", ow * f2), ("forc", ow * f3), ("hand", ar * fo * wr)): O[:, BI[f"{n}.{s}"]] += v * a
        for n, v in (("hipj", h1), ("thigh", th * kn[0]), ("kne", th * kn[1]), ("shin", th * kn[2])): O[:, BI[f"{n}.{s}"]] += v * b * bo
    return tidy(O)


def tidy(O, most=4):
    if O.shape[1] > most: O = np.where(O < np.sort(O, 1)[:, -most][:, None], 0, O)
    O[O < .004] = 0; return O / np.maximum(1e-9, O.sum(1, keepdims=True))


def nets(f, lo, hi, h):
    """The skin of the volume f < 0: a point in every cell the surface passes, squares between them."""
    n = [int(np.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi)]; ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]; D = f(np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)).reshape(n); S = D < 0
    m = tuple(q - 1 for q in n); acc = np.zeros(m + (3,)); cnt = np.zeros(m); part = lambda a, c: a[c[0]:c[0] + m[0], c[1]:c[1] + m[1], c[2]:c[2] + m[2]]
    for p in [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]:
        for a in range(3):
            if p[a]: continue
            q = list(p); q[a] = 1; da, db = part(D, p), part(D, q); on = part(S, p) != part(S, q); t = np.where(on, da / np.where(on, da - db, 1), 0)
            for i in range(3): acc[..., i] += on * (p[i] + (t if i == a else 0))
            cnt += on
    on = cnt > 0; idx = np.full(m, -1); idx[on] = np.arange(on.sum()); V = np.asarray(lo) + h * (np.argwhere(on) + acc[on] / cnt[on][:, None]); F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; sl = [slice(None)] * 3; sl[a] = slice(0, -1); s2 = [slice(None)] * 3; s2[a] = slice(1, None); s0, s1 = S[tuple(sl)], S[tuple(s2)]; g = np.argwhere(s0 != s1); g = g[(g[:, b] > 0) & (g[:, c] > 0) & (g[:, b] < n[b] - 1) & (g[:, c] < n[c] - 1)]
        def cell(db, dc): q = g.copy(); q[:, b] += db; q[:, c] += dc; return idx[tuple(q.T)]
        quad = np.stack([cell(-1, -1), cell(0, -1), cell(0, 0), cell(-1, 0)], 1); out = s0[tuple(g.T)]; F.append(np.where(out[:, None], quad, quad[:, ::-1]))
    return V, np.concatenate(F)


def relax(V, F, f, rounds=5):
    """Evens the net out along the surface and puts it back onto it."""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = np.unique(np.sort(e, 1), axis=0); i, j = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); n = np.bincount(i, minlength=len(V)); h = .004
    for _ in range(rounds):
        avg = np.stack([np.bincount(i, V[j, a], len(V)) for a in range(3)], 1) / n[:, None]; G = np.stack([f(V + h * np.eye(3)[a]) - f(V - h * np.eye(3)[a]) for a in range(3)], 1) / (2 * h); L = np.linalg.norm(G, axis=1, keepdims=True) + 1e-9; N = G / L; d = avg - V; V = V + .6 * (d - N * (d * N).sum(1, keepdims=True))
        V = V - N * np.clip(f(V)[:, None] / np.maximum(L, .3), -.01, .01)
    return V


def body(name, g, h, creases=1.0):
    """Net, weights and places of a body, worked out once."""
    if name not in VOX: f = lambda P: where(P, g, creases)["d"]; V, F = nets(f, (-.20, -.60, .10), (.21, .60, 1.56), h); V = relax(V, F, f); VOX[name] = (V, F, weights(V, g), where(V, g, creases))
    return VOX[name]


# ---------- pieces
class Skin:
    """The parts of a figure on their way to one mesh. cut = (second colour where > 0, third colour where > 0, depth of the folds); seg = (height on the torso, way down the arm, way down the leg); fold = where in the pattern of folds."""
    def __init__(s): s.V, s.F, s.M, s.O, s.cut, s.seg, s.fold, s.n, s.mats = [], [], [], [], [], [], [], 0, []

    def add(s, V, F, mat, bone, one=-1.0, two=-1.0, amt=.25, seg=None, fold=None):
        """bone: a name, or weights for each point."""
        V = np.asarray(V, float); n = len(V); mats = mat if isinstance(mat, list) else [mat]*1; F = F.tolist() if isinstance(F, np.ndarray) else F
        if isinstance(bone, str): O = np.zeros((n, len(BONES))); O[:, BI[bone]] = 1
        elif isinstance(bone, dict): O = np.zeros((n, len(BONES))); [O.__setitem__((slice(None), BI[b]), v) for b, v in bone.items()]; O = tidy(O)
        else: O = bone
        k = s.mats.index(mat) if mat in s.mats else s.mats.append(mat) or len(s.mats) - 1
        s.V.append(V); s.F += [tuple(i + s.n for i in f) for f in F]; s.M += [k] * len(F); s.O.append(O); s.cut.append(np.stack([np.broadcast_to(np.asarray(v, float), n) for v in (one, two, amt)], 1)); s.seg.append(np.broadcast_to((-1.0, -1.0, -1.0), (n, 3)) if seg is None else seg); s.fold.append(V if fold is None else fold); s.n += n
        return s

    def mesh(s, name):
        V = np.concatenate(s.V); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], s.F); me.polygons.foreach_set("material_index", s.M); me.polygons.foreach_set("use_smooth", [True] * len(s.F))
        for m in s.mats: me.materials.append(m)
        for n, a in (("rest", V), ("cut", np.concatenate(s.cut)), ("seg", np.concatenate(s.seg)), ("fold", np.concatenate(s.fold))): me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(a, np.float32).ravel())
        me.set_sharp_from_angle(angle=radians(52)); o = bpy.data.objects.new(name, me); O = np.round(np.concatenate(s.O) * 200).astype(int)
        for i, b in enumerate(BONES):
            if not O[:, i].any(): continue
            g = o.vertex_groups.new(name=b)
            for v in np.unique(O[:, i]):
                if v: g.add(np.flatnonzero(O[:, i] == v).tolist(), v / 200, "REPLACE")
        bpy.data.objects.remove(o); return me


def loft(rings, cap0=False, cap1=False, close=True):
    n = len(rings[0]); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n if close else n - 1)]
    if cap0: F.append(tuple(range(n))[::-1])
    if cap1: F.append(tuple((len(rings) - 1) * n + i for i in range(n)))
    return np.concatenate([np.asarray(r, float) for r in rings]), F


def oval(c, a, b, n=14, p=2.0, turn=0.0):
    """A ring: centre, the two half axes as vectors; p > 2 makes it boxier."""
    t = 2 * pi * np.arange(n) / n + turn; f = lambda v: np.sign(v) * np.abs(v) ** (2 / p); return np.asarray(c, float) + f(np.cos(t))[:, None] * np.asarray(a, float) + f(np.sin(t))[:, None] * np.asarray(b, float)


def grid(P, close=False):
    """Squares over a (rows, columns, 3) field of points."""
    r, c = P.shape[:2]; return P.reshape(-1, 3), [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(r - 1) for j in range(c if close else c - 1)]


def knob(p, n, r, h, k=14, bevel=.75):
    n = unit(n); a = unit(np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0))); b = np.cross(n, a); p = np.asarray(p, float)
    return loft([oval(p - n * .004, a * r, b * r, k), oval(p + n * h * .7, a * r, b * r, k), oval(p + n * h, a * r * bevel, b * r * bevel, k)], False, True)


SHELL = [(0, .126, -.126, -.098, -.108, .088), (1, .146, -.108, -.117, -.088, .106), (2, .156, -.080, -.131, -.054, .115), (3, .153, -.046, -.140, -.015, .120), (4, .147, -.010, -.144, .020, .1225), (5, .138, .028, -.142, .050, .121), (6, .123, .062, -.132, .078, .114), (7, .099, .092, -.111, .102, .099), (8, .066, .114, -.079, .119, .074), (9, .031, .125, -.041, .127, .041), (10, -.004, .1295, -.0045, .1295, .001)]
HEAD = [(0, .050, -.112, -.040, -.090, .044), (1, .086, -.104, -.058, -.064, .055), (2, .092, -.070, -.074, -.034, .064), (3, .090, -.036, -.087, -.002, .070), (4, .086, 0, -.095, .020, .0745), (5, .092, .026, -.098, .040, .0765), (6, .087, .060, -.093, .064, .073), (7, .066, .090, -.075, .090, .060), (8, .034, .108, -.044, .108, .036), (9, -.004, .114, -.0045, .114, .001)]


def shell(th, v, tab=SHELL, off=0.0, p=2.15):
    """A point on a helmet or head: th round it (0 = front, + = left), v from the lower edge up. off: metres outside it."""
    th, v = np.broadcast_arrays(np.asarray(th, float), np.asarray(v, float))
    def at(th, v): c = curve(v.ravel(), tab).reshape(v.shape + (5,)); f = lambda q: np.sign(q) * np.abs(q) ** (2 / p); u = (f(np.cos(th)) + 1) / 2; return np.stack([c[..., 2] + (c[..., 0] - c[..., 2]) * u, c[..., 4] * f(np.sin(th)), c[..., 3] + (c[..., 1] - c[..., 3]) * u], -1)
    P = at(th, v)
    if np.any(off):
        e = .02; n = np.cross(at(th + e, v) - at(th - e, v), at(th, np.minimum(v + e, tab[-1][0])) - at(th, v - e)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; P = P + n * np.asarray(off)[..., None]
    return HC + P


# ---------- materials, each made once
def _mat(name, color, rough=.7, metal=0.0, coat=0.0):
    m = bpy.data.materials.get(name)
    if m is None: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    return m


tag = lambda *cs: "_".join("%02x%02x%02x" % tuple(int(255 * min(1, v)) for v in c) if c else "-" for c in cs)
attr = lambda q, n: q.n("ShaderNodeAttribute", attribute_name=n).outputs["Vector"]


def split(q, v): s = q.n("ShaderNodeSeparateXYZ"); q.link(v, s.inputs[0]); return s.outputs


WORDS = {}


def word(text):
    """A word as a picture, white on black, for the print on clothes."""
    if text in WORDS and WORDS[text].name in bpy.data.images: return WORDS[text]
    if "word" not in W.M: W.mat("word", (.8, .8, .8))
    me = W.word_mesh(text, 1.0, 9, "word"); me.calc_loop_triangles(); co = np.array([v.co[:2] for v in me.vertices]); tr = np.array([t.vertices for t in me.loop_triangles]); lo, hi = co.min(0) - .01, co.max(0) + .01; w = 768; h = int(np.ceil(w * (hi - lo)[1] / (hi - lo)[0])); q = (co - lo) / (hi - lo)[0] * w; im = np.zeros((h, w), np.float32)
    for a, b, c in q[tr]:
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int); X, Y = np.meshgrid(np.arange(max(0, x0), min(w, x1 + 1)) + .5, np.arange(max(0, y0), min(h, y1 + 1)) + .5); e = lambda p, r: (r[0] - p[0]) * (Y - p[1]) - (r[1] - p[1]) * (X - p[0]); u = np.stack([e(a, b), e(b, c), e(c, a)]); on = (u >= -.01).all(0) | (u <= .01).all(0); im[max(0, y0):min(h, y1 + 1), max(0, x0):min(w, x1 + 1)][on] = 1
    g = bpy.data.images.new("word_" + text, w, h, is_data=True); g.pixels.foreach_set(np.repeat(im.ravel()[:, None], 4, 1).ravel()); g.pack(); bpy.data.meshes.remove(me); WORDS[text] = g; return g


def cloth(a, b, pipe=None, bands=False, rough=.80, sheen=.25, folds=1.0, words=(), seams=False):
    """Cloth in two colours with a thin line where they meet; the cut comes from the figure's own values, so every edge is sharp however coarse the mesh. bands: silver strips that shine back. words: (text, 1 front or -1 back, y, z, width, colour)."""
    name = f"cloth_{tag(a, b, pipe)}_{int(bands)}{int(seams)}_{int(100 * folds)}_" + "".join(f"{t}{d}{int(1000 * w_)}" for t, d, _, _, w_, _ in words)
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = _mat(name, a, rough); q = W.Net(m); cut = split(q, attr(q, "cut")); rest = attr(q, "rest"); fold = attr(q, "fold"); t = cut[0]; col = q.mix(q.ramp(t, -.0008, .0008, 0, 1), a, b) if a != b else q.mix(0.0, a, b)
    if pipe: col = q.mix(q.ramp(q.math("ABSOLUTE", t), .0026, .0038, 1, 0), col, pipe)
    r = split(q, rest); seg = split(q, attr(q, "seg")); times = lambda *v: v[0] if len(v) == 1 else q.math("MULTIPLY", v[0], times(*v[1:])); top = lambda *v: v[0] if len(v) == 1 else q.math("MAXIMUM", v[0], top(*v[1:]))
    # folds: long soft ridges across the limb with finer ones on them, deepest where the body bends
    big = q.noise(7.0, 1.5, fold); mid = q.noise(15.5, 2, fold); fine = q.noise(34, 2, fold); weave = q.noise(260, 1, rest)
    crest = lambda n, k: q.math("SUBTRACT", 1, q.math("MULTIPLY", q.math("ABSOLUTE", q.math("SUBTRACT", n, .5)), k)); h = times(q.math("ADD", q.math("ADD", crest(big, 4.0), q.math("MULTIPLY", crest(mid, 4.0), .42)), q.math("MULTIPLY", fine, .30)), cut[2])
    line = None
    if seams:
        L = lambda v, at, w_: q.ramp(q.math("ABSOLUTE", q.math("SUBTRACT", v, at)), w_ * .4, w_, 1, 0); front = times(q.math("GREATER_THAN", r[0], 0), q.math("LESS_THAN", seg[0], 1.475), q.math("GREATER_THAN", seg[0], .905))
        line = top(times(L(r[1], 0, .0030), front), times(L(r[1], .013, .0016), front, ), L(seg[1], -.13, .0040), L(seg[1], .222, .0026), L(seg[1], .350, .0026), L(seg[2], .335, .0026), L(seg[2], .555, .0026), L(seg[2], -.10, .0035)); h = q.math("SUBTRACT", h, q.math("MULTIPLY", line, .22))
    shade = q.ramp(q.math("ADD", q.math("MULTIPLY", big, .55), q.math("MULTIPLY", weave, .45)), .3, .7, .76, 1.12)
    if line: shade = q.math("MULTIPLY", shade, q.ramp(line, 0, 1, 1, .45))
    for text, d, y0, z0, wd, c in words:
        g = word(text); u = q.math("ADD", q.math("MULTIPLY", q.math("SUBTRACT", r[1], y0), d / wd), .5); v = q.math("ADD", q.math("MULTIPLY", q.math("SUBTRACT", seg[0], z0), g.size[0] / g.size[1] / wd), .5); vec = q.n("ShaderNodeCombineXYZ"); q.link(u, vec.inputs[0]); q.link(v, vec.inputs[1]); im = q.n("ShaderNodeTexImage", image=g, extension="CLIP"); q.link(vec.outputs[0], im.inputs[0])
        col = q.mix(times(im.outputs["Color"], q.math("GREATER_THAN", q.math("MULTIPLY", r[0], d), .01)), col, c)
    def dim(c0, f): mul = q.n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); c = [i for i in mul.inputs if i.type == "RGBA"]; mul.inputs[0].default_value = 1; q.link(c0, c[0]); cb = q.n("ShaderNodeCombineXYZ"); [q.link(f, i) for i in cb.inputs]; q.link(cb.outputs[0], c[1]); return [o for o in mul.outputs if o.type == "RGBA"][0]
    col = dim(col, shade); bp = q.n("ShaderNodeBump"); bp.inputs["Distance"].default_value = .013 * folds; bp.inputs["Strength"].default_value = 1.0; q.link(q.math("ADD", h, q.math("MULTIPLY", weave, .025)), bp.inputs["Height"]); q.link(bp.outputs["Normal"], q.b.inputs["Normal"])
    q.b.inputs["Sheen Weight"].default_value = sheen; q.b.inputs["Sheen Roughness"].default_value = .45
    if bands:
        strip = lambda v, at, half: q.math("LESS_THAN", q.math("ABSOLUTE", q.math("SUBTRACT", v, at)), half); on = top(*[strip(seg[0], at, .026) for at in (1.115, 1.235)], *[strip(seg[1], at, .024) for at in (.150, .405)], *[strip(seg[2], at, .026) for at in (.510, .640)], times(strip(q.math("ABSOLUTE", r[1]), .098, .024), q.math("GREATER_THAN", seg[0], 1.235), q.math("LESS_THAN", seg[0], 1.62)))
        col = q.mix(on, col, (.62, .64, .66)); q.link(q.ramp(on, 0, 1, rough, .34), q.b.inputs["Roughness"]); q.link(q.math("MULTIPLY", on, .55), q.b.inputs["Metallic"]); lw = q.n("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .35
        q.b.inputs["Emission Color"].default_value = (.86, .92, 1, 1); q.link(q.math("MULTIPLY", on, q.ramp(lw.outputs["Facing"], 0, .8, .55, .05)), q.b.inputs["Emission Strength"])
    q.link(col, q.b.inputs["Base Color"]); return m


def lacquer(a, b, c, rough=.30):
    """Helmet paint in three colours: the second where cut.x > 0, the third as a line that runs along that edge and where cut.y > 0."""
    name = "lacquer_" + tag(a, b, c)
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = _mat(name, a, rough, 0, 1.0); q = W.Net(m); cut = split(q, attr(q, "cut")); col = q.mix(q.ramp(cut[0], -.0005, .0005, 0, 1), a, b); line = q.ramp(q.math("ABSOLUTE", q.math("ADD", cut[0], .0135)), .0050, .0058, 1, 0)
    q.link(q.mix(q.math("MAXIMUM", line, q.ramp(cut[1], -.0005, .0005, 0, 1)), col, c), q.b.inputs["Base Color"]); q.b.inputs["Coat Roughness"].default_value = .04; return m


def glass(tint=(.05, .02, .06), strip=None):
    """A dark visor: black glass with a coloured shine; strip: the band along its upper edge."""
    name = "visor_" + tag(tint, strip)
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = _mat(name, (.006, .007, .010), .10, 0, 1.0); q = W.Net(m); q.b.inputs["Coat Roughness"].default_value = .02; q.b.inputs["Specular Tint"].default_value = (*[min(1, .35 + 6 * v) for v in tint], 1); q.b.inputs["Specular IOR Level"].default_value = .9
    if strip: q.link(q.mix(q.ramp(split(q, attr(q, "cut"))[0], -.0004, .0004, 0, 1), (.006, .007, .010), strip), q.b.inputs["Base Color"])
    return m


BLACK, RUBBER, GREY = (.012, .012, .014), (.018, .018, .019), (.07, .072, .078)
nomex = lambda: cloth((.020, .020, .023), (.020, .020, .023), folds=.5)
soft = lambda: _mat("lining", (.010, .010, .012), .9)
hard = lambda c=BLACK, r=.38: _mat("plastic_" + tag(c), c, r, 0, .3)
sole = lambda c=RUBBER: _mat("sole_" + tag(c), c, .75)


# ---------- what is worn
def helmet(k, base, one, two, style, strip, ears=False, tintc=(.05, .02, .06)):
    """Full racing helmet: shell with chin bar, vents and a small wing at the back, dark visor on two pivots."""
    paint = lacquer(base, one, two); vs = np.array([0, .35, .8, 1.3, 1.8, 2.3, 2.8, 3.3, 3.8, 4.3, 4.8, 5.3, 5.8, 6.3, 6.8, 7.3, 7.8, 8.3, 8.8, 9.3, 9.75]); n = 36; th = 2 * pi * np.arange(n) / n; T, Vv = np.meshgrid(th, vs); T = np.where(T > pi, T - 2 * pi, T)
    tail = .013 * bell(Vv, 5.55, .55) * ease((np.abs(T) - 1.9) / .6); P = shell(T, Vv, off=tail); p = P.reshape(-1, 3) - HC; x, y, z = p.T; ay = np.abs(y); f1, f2 = pattern(style, x, y, z)
    V, F = grid(P, True); F.append(tuple((len(vs) - 1) * n + i for i in range(n))); k.add(V, F, paint, "head", f1, f2)
    k.add(*loft([shell(th, 0 * th), HC + (shell(th, 0 * th) - HC) * (.80, .80, .94), HC + (shell(th, 0 * th) - HC) * (.62, .66, .70)]), soft(), "head")
    # visor
    rim = lambda t, grow=0.0: (np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .55 * (1.66 + grow * .9), 4.22 - .10 * np.cos(2 * t) + np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .62 * (1.52 + grow * 1.0 + 0 * t) * (1 - .0 * t))
    na, nb = 25, 9; a = np.sin(np.linspace(-1, 1, na) * pi / 2 * .97) / sin(pi / 2 * .97); b = np.concatenate([[-1, -.93], np.linspace(-.72, .72, nb - 4), [.93, 1]]); half = 1.52 * np.maximum(0, 1 - np.abs(a) ** 7) ** .42 * (1 - .10 * a * a); half = np.maximum(half, .55)
    vv = 4.22 + .18 * a[None, :] ** 2 + b[:, None] * half[None, :]; tt = np.broadcast_to(a * 1.68, vv.shape); edge = np.minimum(1 - np.abs(b)[:, None] * np.ones(na)[None, :], (1 - np.abs(a))[None, :] * np.ones(nb)[:, None]); off = np.where(edge < .01, -.002, .0052)
    P = shell(tt, vv, off=off); top = (b[:, None] * half[None, :] - .86) * .032; k.add(*grid(P), glass(tintc, strip), "head", top.ravel() if strip else -1)
    ring = [(i, 0) for i in range(nb)][::-1] + [(0, j) for j in range(1, na)] + [(i, na - 1) for i in range(1, nb)] + [(nb - 1, j) for j in range(na - 2, 0, -1)]; tr, vr = np.array([tt[i] for i in ring]), np.array([vv[i] for i in ring]); g = 1.0 + .0
    out = lambda e: shell(tr * (1 + .030 * e), 4.3 + (vr - 4.3) * (1 + .10 * e), off=np.full(len(ring), .0035)); k.add(*loft([out(-.3), out(.9), shell(tr * 1.034, 4.3 + (vr - 4.3) * 1.13, off=np.full(len(ring), -.002))]), hard(), "head")
    for s in (1, -1):
        c, o = shell(s * 1.60, 4.30), shell(s * 1.60, 4.30, off=.01); k.add(*knob(c, o - c, .019, .0115), hard(GREY, .3), "head"); k.add(*knob(c + (o - c) * 1.1, o - c, .009, .004, 8), hard(), "head")
        for t0, t1, v0, v1, m in ((.05, .40, 1.10, 1.62, hard()), (.62, .90, .95, 1.75, hard()), (.16, .42, 6.85, 7.25, hard())):      # vents
            tt, vv = np.meshgrid(s * np.linspace(t0, t1, 7), np.linspace(v0, v1, 5)); e = np.maximum(np.abs(np.linspace(-1, 1, 7))[None] * np.ones((5, 1)), np.abs(np.linspace(-1, 1, 5))[:, None] * np.ones(7)); q = shell(tt, vv + .12 * np.abs(tt), off=np.where(e > .99, -.003, .0042)); k.add(*grid(q), m, "head")
        if ears: earcup(k, s, 3.35)
    if ears: boom(k)


def pattern(style, x, y, z):
    """Where the second and the third colour of a helmet go; positive = inside, metres. The third also follows the edge of the second, 13 mm outside it."""
    ay = np.abs(y); no = np.full_like(x, -1.0)
    if style == 0: return .034 + .10 * np.maximum(0, -x) - ay, no                                                   # stripe from the brow to the neck, wider at the back
    if style == 1: return z - .012 + .62 * x, no                                                                      # wedge sweeping up from the chin to the crown
    if style == 2: return z - .074 - .012 * np.cos(4 * np.arctan2(y, x)), .012 - ay                                   # crown with points and a keel
    if style == 3: return -(x + .030) - .45 * np.abs(z - .01), no                                                     # arrow from the back
    if style == 4: return np.maximum(-z - .055 - .10 * np.maximum(0, -x), -1.0), np.where(x < .07, .014 - ay, -.02)      # chin bar and a keel over the top
    if style == 5: return y * .8 + z * .35 + .012, no                                                                # half and half
    return no, no


def earcup(k, s, v, r=.045):
    c, o = shell(s * 1.62, v), shell(s * 1.62, v, off=.01); n = unit(o - c); k.add(*knob(c - n * .004, n, r, .030, 18, .80), hard((.03, .031, .035), .42), "head"); k.add(*knob(c + n * .024, n, r * .52, .0045, 14), hard(GREY, .3), "head")


def boom(k, s=1):
    """The microphone of the radio."""
    p = [shell(s * t, v, off=o) for t, v, o in ((1.55, 2.6, .022), (1.20, 1.7, .026), (.75, 1.45, .024), (.28, 1.9, .020))]; k.add(*rod(p, .0042, 6), hard(), "head"); k.add(*knob(p[-1], (0, -s, .1), .010, .020, 8), soft(), "head")


def rod(pts, r, n=6, ends=True):
    """A round bar through points."""
    pts = [np.asarray(p, float) for p in pts]; R = []; r = r if hasattr(r, "__len__") else [r] * len(pts)
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); a = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))); R.append(oval(p, a * r[i], np.cross(d, a) * r[i], n))
    return loft(R, ends, ends)


def goggled(k, base, one, two, style, ears=True, lens=(.09, .035, .0)):
    """Open crash helmet over a balaclava, with wide dark goggles."""
    k.add(*skull(True, .010), nomex(), "head", amt=.5); paint = lacquer(base, one, two); n = 40; th = 2 * pi * np.arange(n) / n; T = np.where(th > pi, th - 2 * pi, th); low = 1.0 + 4.9 * (1 - ease((np.abs(T) - .92) / .42)); rows = np.linspace(0, 1, 13)
    vv = low[None, :] + (9.75 - low[None, :]) * rows[:, None]; tt = np.broadcast_to(T, vv.shape); P = shell(tt, vv, off=.004 + .014 * bell(vv, 5.9, .35) * (np.abs(tt) < 1.0)); p = P.reshape(-1, 3) - HC; f1, f2 = pattern(style, *p.T); strap = .017 - np.abs(p[:, 2] - .006 - .10 * np.maximum(0, p[:, 0] - .05)); V, F = grid(P, True); F.append(tuple(12 * n + i for i in range(n))); k.add(V, F, paint, "head", f1, f2)
    k.add(*loft([shell(T, low, off=.0075), shell(T, low - .16, off=.0085), shell(T, low - .20, off=-.002), shell(T, low + .2, off=-.012)]), hard(), "head")
    band = np.linspace(.95, 2 * pi - .95, 26); band = np.where(band > pi, band - 2 * pi, band); k.add(*loft([shell(band, 4.15 + 0 * band, off=.0062), shell(band, 4.2 + 0 * band, off=.0085), shell(band, 5.05 + 0 * band, off=.0085), shell(band, 5.1 + 0 * band, off=.0062)], close=False), hard((.03, .03, .034), .6), "head")
    a = np.linspace(-1, 1, 19); b = np.array([-1, -.86, -.45, 0, .45, .86, 1]); half = 1.02 * np.maximum(.25, (1 - np.abs(a) ** 6)) ** .5 - .28 * np.exp(-(a / .16) ** 2) * 0; vv = 4.55 + b[:, None] * half[None, :] - .50 * (b[:, None] < 0) * (b[:, None]) * 0; tt = np.broadcast_to(a * 1.02, vv.shape); nose = .9 * np.exp(-(a / .17) ** 2)[None, :] * np.maximum(0, -b[:, None]) ** 2; e = np.minimum(1 - np.abs(b)[:, None] * np.ones(19), (1 - np.abs(a))[None, :] * np.ones(7)[:, None])
    k.add(*grid(shell(tt, vv + nose, off=np.where(e < .01, .001, .010))), glass(lens), "head"); ring = [(i, 0) for i in range(7)][::-1] + [(0, j) for j in range(1, 19)] + [(i, 18) for i in range(1, 7)] + [(6, j) for j in range(17, 0, -1)]; tr, vr = np.array([tt[i] for i in ring]), np.array([(vv + nose)[i] for i in ring])
    o = lambda g, d: shell(tr * (1 + g * .05), 4.55 + (vr - 4.55) * (1 + g * .16), off=np.full(len(ring), d)); k.add(*loft([o(-.6, .008), o(-.3, .0145), o(1.0, .0125), o(1.2, -.012)]), hard((.025, .025, .028), .5), "head")
    if ears: [earcup(k, s, 3.1) for s in (1, -1)]; boom(k)
    else:
        for s in (1, -1): k.add(*rod([shell(s * 1.15, 1.6, off=.004), shell(s * .75, .75, HEAD, .006), shell(s * .25, .35, HEAD, .006)], .0055, 5), hard(), "head")


def skull(fine=True, nose=.019, ears=False):
    """A plain head: brow, sockets, nose, chin as soft shapes; no eyes, no mouth."""
    h = np.array([0, .11, .24, .42, .66, .98, 1.4, 1.9, 2.5]) if fine else np.array([0, .13, .32, .62, 1.1, 1.75, 2.45]); T = np.concatenate([h, [pi], -h[:0:-1]]); v = np.array([0, .7, 1.4, 2.0, 2.55, 3.05, 3.55, 4.1, 4.7, 5.5, 6.5, 7.6, 8.5, 8.92]) if fine else np.array([0, 1.0, 2.0, 2.7, 3.4, 4.1, 4.9, 6.2, 7.6, 8.9]); n = len(T); TT, V = np.meshgrid(T, v); P = shell(TT, V, HEAD, p=2.05); a = np.abs(TT)
    P[..., 0] += nose * np.exp(-(a / (.10 + .05 * bell(V, 2.7, .5))) ** 2) * (bell(V, 2.9, .55) + .55 * bell(V, 3.7, .7)) - .0095 * np.exp(-((a - .36) / .17) ** 2) * bell(V, 4.0, .5) + .004 * np.exp(-(a / .5) ** 2) * bell(V, 4.85, .4) - .005 * np.exp(-(a / .3) ** 2) * bell(V, 2.2, .3) + .006 * np.exp(-(a / .25) ** 2) * bell(V, 1.2, .5)
    V, F = grid(P, True); F.append(tuple((len(v) - 1) * n + i for i in range(n))); return V, F


def neck(k, mat, r=.056): z = (1.455, 1.50, 1.545, 1.60); k.add(*loft([oval((-.006 + .014 * i / 3, 0, q), (r, 0, 0), (0, r, 0), 14) for i, q in enumerate(z)]), mat, dict(chest=np.repeat([.6, .2, 0, 0], 14), neck=np.repeat([.4, .8, .7, .3], 14), head=np.repeat([0, 0, .3, .7], 14)), amt=.6)


def collar(k, mat, g, high=.046, wide=0.0, one=-1.0):
    n = 24; t = 2 * pi * np.arange(n) / n; notch = .014 * np.exp(-((np.where(t > pi, t - 2 * pi, t)) / .28) ** 2); base = 1.462 + .020 * (1 - np.cos(t)) / 2
    def r(rad, z): return np.stack([-.006 + (rad + .002) * np.cos(t), rad * np.sin(t), z], 1)
    R = [r(.082 + wide, base - .010), r(.0775 + wide, base + .012), r(.0725 + wide, base + high - notch), r(.0660 + wide, base + high - notch - .001), r(.066 + wide, base)]; k.add(*loft(R), mat, dict(chest=.85, neck=.15), one, amt=.35)


def girdle(k, mat, g, z0, z1, out=.005, bones=None, n=32, one=-1.0, buckle=None):
    """A belt or a hem: a band that follows the body."""
    t = 2 * pi * np.arange(n) / n; f = lambda v: np.sign(v) * np.abs(v) ** (2 / 2.3); c = lambda z: curve(np.array([z]), g["torso"])[0]
    def r(z, o): a, b, d, s = c(z); x = f(np.cos(t)); return np.stack([s + np.where(x > 0, b + o, d + o) * x, (a + o) * f(np.sin(t)), np.full(n, z)], 1)
    V, F = loft([r(z0, -.006), r(z0 + .001, out), r((z0 + z1) / 2, out + .001), r(z1 - .001, out), r(z1, -.006)]); k.add(V, F, mat, weights(V, g), one, amt=.12)
    if buckle: a, b, d, s = c((z0 + z1) / 2); k.add(*box((s + b + out + .004, 0, (z0 + z1) / 2), (.010, .052, (z1 - z0) * .86)), buckle, "belly" if z0 > 1.03 else "pelvis")


def box(c, size, R=np.eye(3), bevel=.18):
    """A block with softened edges."""
    s = np.asarray(size, float) / 2; b = min(s) * 2 * bevel; k = [(1, 1), (-1, 1), (-1, -1), (1, -1)]; ring = lambda z, e: [(x * (s[0] - e), y * (s[1] - e), z) for x, y in k]; V, F = loft([ring(-s[2], b), ring(-s[2] + b, 0), ring(s[2] - b, 0), ring(s[2], b)], True, True); return np.asarray(c, float) + V @ np.asarray(R).T, F


def glove(k, mat, bones=True, bare=False, dark=None, wide=1.0):
    """Hands: palm, four fingers and a thumb on bones of their own; the wide cuff goes over the sleeve. wide: how much wider the sleeve is cut."""
    for s, sg in (("l", 1), ("r", -1)):
        M = np.array(RB["hand." + s]); put = lambda V: np.asarray(V) @ M[:3, :3].T + M[:3, 3]; ex, ez = np.array((1.0, 0, 0)), np.array((0, 0, 1.0)); names = [f"{n}.{s}" for n in ("hand", "fing", "fin2", "thum", "forc")]
        P = [(-.060, .0455 * wide, .0455 * wide, 0), (-.030, .0435 * wide, .0440 * wide, 0), (-.006, .034 * (1 + wide) / 2, .0325 * (1 + wide) / 2, .001), (.018, .0375, .0225, .006), (.045, .043, .0190, .013), (.072, .0455, .0175, .019), (.093, .0425, .0150, .023), (.100, .036, .010, .022)] if not bare else [(-.03, .030, .027, 0), (.0, .028, .022, .001), (.03, .036, .0165, .008), (.065, .041, .0150, .017), (.092, .039, .0130, .022), (.098, .033, .008, .022)]
        V, F = loft([oval((0, y, z), ex * a, ez * b, 14, 2.7) for y, a, b, z in P], False, True); fo = np.repeat([1 if y < -.02 else .5 if y < 0 else 0 for y, *_ in P], 14).astype(float); back = np.minimum(V[:, 2] - .012, V[:, 1] - .006); k.add(put(V), F, mat, {names[0]: 1 - fo, names[4]: fo}, back, amt=.35 if not bare else 0)
        for i, (x, y, l1, l2, r, sp) in enumerate(((.0325, .091, .041, .040, .0112, .07), (.0110, .095, .045, .043, .0115, .01), (-.0110, .093, .042, .041, .0110, -.05), (-.0320, .083, .035, .035, .0098, -.13))):
            d = unit((sg * sin(sp), cos(sp), 0)); a = np.array((sg * x, y, .0215)); q = lambda t: a + d * t; L = KNUCKLE[1] + JOINT2[1] - y; r = r * (.86 if bare else 1)
            st = [(-.012, r * 1.0), (.010, r * 1.05), (L - .010, r * .98), (L, r * 1.02), (L + .010, r * .97), (L + l2 - .012, r * .88), (L + l2 - .002, r * .52)]; V, F = loft([oval(q(t), ex * u, ez * u * .96, 7) for t, u in st], False, True); w = np.repeat([0, .75, 1, .5, 0, 0, 0], 7); b2 = np.repeat([0, 0, 0, .5, 1, 1, 1], 7); k.add(put(V), F, mat, {names[0]: 1 - w - b2, names[1]: w, names[2]: b2}, np.minimum(V[:, 2] - .030, .038 - np.abs(V[:, 1] - y - .02)) if not bare else -1, amt=.2 if not bare else 0)
        a = np.array((sg * THUMB[0], THUMB[1], THUMB[2])); d = unit((sg * .60, .74, -.22)); d2 = unit((sg * .30, .93, -.24)); r = .0132 if not bare else .0112; pts = [(a - d * .014, r * 1.05), (a + d * .010, r * 1.12), (a + d * .030, r), (a + d * .034 + d2 * .016, r * .92), (a + d * .034 + d2 * .030, r * .55)]
        V, F = loft([oval(p, unit(np.cross(d, ez)) * u, unit(np.cross(np.cross(d, ez), d)) * u, 7) for p, u in pts], True, True); w = np.repeat([.35, .9, 1, 1, 1], 7); k.add(put(V), F, mat, {names[0]: 1 - w, names[3]: w}, amt=.2 if not bare else 0)


def boot(k, mat, solemat, high=.19, bulk=1.0, lace=(.55, .55, .54), strap=None):
    for s, sg in (("l", 1), ("r", -1)):
        c, n = cos(radians(4)), sin(radians(4)) * sg; put = lambda V: (lambda V: np.stack([V[:, 0] * c - V[:, 1] * n, V[:, 0] * n + V[:, 1] * c + sg * .12, V[:, 2] + .012 * ease((V[:, 0] - .135) / .09)], 1))(np.asarray(V, float)); R = []; ST = ((.046, high, -.046, high, .043), (.047, .142, -.049, .138, .042), (.054, .114, -.060, .090, .0385), (.074, .100, -.068, .040, .037), (.104, .087, -.052, .014, .0385), (.134, .070, .050, .014, .044), (.166, .056, .130, .014, .049), (.198, .046, .182, .014, .046), (.216, .037, .208, .014, .036), (.225, .027, .222, .016, .022))
        for fx, fz, bx, bz, w in ST: f, b = np.array((fx, 0, fz)), np.array((bx, 0, bz)); R.append(oval((f + b) / 2, (f - b) / 2, (0, w * bulk, 0), 14, 2.35))
        V, F = loft(R, False, True); j = np.repeat(np.arange(len(ST)), 14); shin = np.select([j < 2, j == 2], [1.0, .55], 0.0); part = lambda V, sh=0.0: (lambda toe: {f"shin.{s}": sh, f"foot.{s}": (1 - sh) * (1 - toe), f"toe.{s}": (1 - sh) * toe})(ease((V[:, 0] - .120) / .035)); k.add(put(V), F, mat, part(V, shin), np.minimum(.014 - np.abs(V[:, 0] * .55 + V[:, 2] - .108), .10 - np.abs(V[:, 0] - .08)), amt=.35)
        if strap: V, F = loft([R[2] + (R[2] - R[2].mean(0)) * .10 + (.000, 0, .010), R[2] + (R[2] - R[2].mean(0)) * .13, R[3] * .5 + R[2] * .5 + (R[3] - R[3].mean(0)) * .13, R[3] * .55 + R[2] * .45 + (R[3] - R[3].mean(0)) * .05]); k.add(put(V), F, strap, part(V, .25), amt=.1)
        for i in range(4 if lace else 0): x = .088 + .015 * i; z = .0955 - .0098 * i; k.add(*(lambda V, F: (put(V), F))(*rod([(x - .004, -.021, z - .006), (x, 0, z), (x + .004, .021, z - .006)], .0028, 4)), _mat("lace_" + tag(lace), lace, .7), f"foot.{s}")
        out = [(-.074, .012), (-.066, .026), (-.045, .034), (.0, .035), (.05, .038), (.10, .045), (.15, .050), (.19, .046), (.215, .032), (.226, .012)]; loop = np.array([(x, y * bulk) for x, y in out] + [(x, -y * bulk) for x, y in out[::-1]]); r = lambda z, o: np.stack([.076 + (loop[:, 0] - .076) * (1 + o * 5), loop[:, 1] * (1 + o * 14), np.full(20, z)], 1)
        V, F = loft([r(0, -.004), r(.004, .002), r(.020, .003), r(.024, -.003)], True, True); k.add(put(V) - (0, 0, 0), F, solemat, part(V))


def straps(k, mat, g):
    """The loops on the shoulders of racing overalls."""
    for sg in (1, -1):
        a, b = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 5)); x = -.012 + b * (.019 - .003 * a); y = .070 + .098 * a; lo, hi = np.full(x.size, 1.36), np.full(x.size, 1.60); P = lambda z: np.stack([x.ravel(), sg * y.ravel(), z], 1)
        for _ in range(18): m = (lo + hi) / 2; inside = where(P(m), g, 0)["d"] < 0; lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        edge = np.maximum(np.abs(b), np.abs(2 * a - 1)).ravel() > .99; z = hi + np.where(edge, -.003, .0055); V = P(z); k.add(*(lambda V, F: (V, F))(*grid(V.reshape(5, 7, 3))), mat, weights(V, g), np.where(edge, .001, -.010) + .0, amt=.05)


def pads(k, mat, strap):
    """Hard caps on the knees, held by two straps."""
    for s, sg in (("l", 1), ("r", -1)):
        kn = KN * (1, sg, 1); a, b = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 7)); e = np.maximum(np.abs(a), np.abs(b)); r = .083 - .020 * (e > .99) + .006 * (np.abs(b) < .5) * (np.abs(a) < .7); an = a * .95 * (1 - .12 * b * b); P = np.stack([r * np.cos(an), r * np.sin(an) * .95, b * .088 * (1 - .12 * a * a)], -1); V, F = grid(P); k.add(kn + V + (0, 0, -.005), F, mat, {f"kne.{s}": .8, f"shin.{s}": .2})
        for dz, bone in ((.055, "thigh"), (-.070, "shin")): r0 = .077 if dz > 0 else .072; V, F = loft([oval(kn + (-.001, 0, dz + q), (r0 + o, 0, 0), (0, r0 + o - .003, 0), 16) for q, o in ((-.013, -.008), (-.012, 0), (.012, 0), (.013, -.008))]); k.add(V, F, strap, {f"{bone}.{s}": .7, f"kne.{s}": .3})


# ---------- people off the street
def round_(n=18): t = 2 * pi * np.arange(n) / n; return np.where(t > pi, t - 2 * pi, t)


def cap(k, m1, m2, back=False):
    n = 18; T = round_(n); lo = 4.85 - .45 * ease((np.abs(T) - 1.2) / 1.2); rows = np.array((0, .06, .25, .5, .75, .92)); vv = lo[None] + (8.85 - lo[None]) * rows[:, None]; V, F = grid(shell(np.broadcast_to(T, vv.shape), vv, HEAD, (.011 + .012 * np.sin(pi * np.minimum(1, rows * 1.05 + .10)))[:, None] * np.ones(n)[None]), True); F.append(tuple(5 * n + i for i in range(n))); k.add(V, F, m1, "head", amt=.12); k.add(*knob(HC + (-.004, 0, .131), (0, 0, 1), .007, .005, 6), m2, "head")
    a = np.linspace(-1, 1, 9); e = shell(a * .98, 4.92 + 0 * a, HEAD, .011); tip = e + np.stack([.082 * np.sqrt(np.maximum(0, 1 - a**2)), 0 * a, -.018 - .012 * a * a], 1); mid = (e + tip) / 2 + (0, 0, .008); R = [e, mid, tip, tip - (0, 0, .004), mid - (0, 0, .005), e - (0, 0, .004)]
    if back: R = [(r - HC) * (-1, 1, 1) + HC + (0, 0, -.012) for r in R]
    k.add(*loft(R, close=False), m2, "head", amt=.05)


def hair(k, m, length=1.0, seed=0, top=8.85):
    """Hair over crown and neck; top: under a cap it ends there. Long hair falls onto the back."""
    n = 18; T = round_(n); a = np.abs(T); low = 5.75 - (3.3 + .7 * min(1, length)) * ease((a - .80) / .62) + .22 * np.sin(4 * T + seed) * (a < 1.2) + .12 * np.sin(9 * T + 2 * seed); low = np.minimum(low, top - .15); rows = np.linspace(0, 1, 7 if top > 8 else 4); vv = low[None] + (top - low[None]) * rows[:, None]
    V, F = grid(shell(np.broadcast_to(T, vv.shape), vv, HEAD, .014 * np.minimum(1, .25 + rows * (3.5 if top > 8 else 2))[:, None] + .0035 * np.sin(6 * T + 5 * vv + seed) * (rows > .1)[:, None]), True)
    if top > 8: F.append(tuple((len(rows) - 1) * n + i for i in range(n)))
    k.add(V, F, m, "head", amt=.7, fold=V * (3.2, 3.2, .5))
    if length > 1: a = np.linspace(-1.25, 1.25, 9); R = [np.stack([-.004 - (.100 - q * .030) * np.cos(a) - .012 * sin(3 * q), (.084 - q * .010) * np.sin(a), np.full(9, 1.665 - q * .24) - .02 * np.cos(3 * a + seed) * q], 1) for q in (0, .35, .7, 1)]; R += [r + (.020, 0, 0) for r in R[::-1]]; k.add(*loft(R, close=False), m, dict(head=np.repeat([1, .7, .35, .1, .1, .35, .7, 1], 9), neck=np.repeat([0, .2, .25, .1, .1, .25, .2, 0], 9), chest=np.repeat([0, .1, .4, .8, .8, .4, .1, 0], 9)), amt=.8, fold=np.concatenate(R) * (3, 3, .4))


def beanie(k, m1, m2):
    n = 18; T = round_(n); lo = 5.0 - .9 * ease((np.abs(T) - .8) / 1.0); V, F = grid(np.stack([shell(T, lo + (8.9 - lo) * q, HEAD, .014 + .014 * np.sin(pi * min(1, q * 1.1))) for q in (.10, .35, .6, .8, 1)]), True); F.append(tuple(4 * n + i for i in range(n))); k.add(V, F, m1, "head", amt=.4); k.add(*loft([shell(T, lo - .1, HEAD, .004), shell(T, lo - .02, HEAD, .020), shell(T, lo + .62, HEAD, .022), shell(T, lo + .70, HEAD, .010)]), m2, "head", amt=.3)


def hood(k, m, up=True):
    if up:      # a second skin round the head, open in front, a little pointed behind
        n = 22; T = round_(n); a = np.abs(T); lo = -.3 + 5.75 * (1 - ease((a - .72) / .42)); rows = np.linspace(0, 1, 9); vv = lo[None] + (8.85 - lo[None]) * rows[:, None]; tt = np.broadcast_to(T, vv.shape); P = shell(tt, vv, HEAD, .020 + .016 * ease((np.abs(tt) - .8) / 1.6) + .022 * np.exp(-((np.abs(tt) - pi) / .9) ** 2) * bell(vv, 6.6, 1.5)); P[..., 0] += .014 * bell(vv, 5.4, 1.0) * (np.abs(tt) < 1.2); V, F = grid(P, True); F.append(tuple(8 * n + i for i in range(n))); low = ease((1.63 - V[:, 2]) / .10); W1 = dict(head=1 - .75 * low, neck=.35 * low, chest=.4 * low); k.add(V, F, m, W1, amt=.7)
        R = [P[0], HC + (P[0] - HC) * (1, .97, .99) + (.007, 0, 0), HC + (P[0] - HC) * (.96, .90, .96) + (-.004, 0, 0)]; V, F = loft(R); low = ease((1.63 - V[:, 2]) / .10); k.add(V, F, m, dict(head=1 - .75 * low, neck=.35 * low, chest=.4 * low), amt=.4)
    t = 2 * pi * np.arange(16) / 16; R = []
    for j in range(7): q = 2 * pi * j / 6; r = .092 + .024 * np.cos(q); back = (1 - np.cos(t)) / 2; R.append(np.stack([-.012 + r * np.cos(t) * (1 + (.22 if not up else .05) * back), r * np.sin(t) * 1.02, 1.478 + .020 * back + (.018 + (.022 if not up else .008) * back) * np.sin(q)], 1))
    V, F = loft(R); k.add(V, F, m, dict(chest=.8, neck=.2), amt=.7)


def scarf(k, m, seed=0):
    t = 2 * pi * np.arange(16) / 16; R = []
    for j in range(8): q = 2 * pi * j / 7; r = .081 + .021 * np.cos(q); R.append(np.stack([.002 + r * np.cos(t) * 1.02, r * np.sin(t), 1.505 + .010 * np.sin(2 * t + seed) + .034 * np.sin(q)], 1))
    V, F = loft(R); k.add(V, F, m, dict(chest=.55, neck=.45), .011 - np.abs((np.arctan2(V[:, 1], V[:, 0]) * .1 + 9) % .06 - .03), amt=.7)
    for s, L in ((1, .30), (-1, .24)):
        z = np.linspace(0, 1, 5); P = []
        for q in z: c = np.array((.095 + .042 * ease(q * 2) - .006 * q, s * (.030 + .012 * q), 1.485 - L * q)); P.append([c + (0, -.030, 0), c + (.008, -.012, 0), c + (.009, .012, 0), c + (0, .030, 0), c + (-.010, 0, 0)])
        V, F = loft(P, True, True); k.add(V, F, m, "chest", .011 - np.abs((V[:, 2] + 9) % .06 - .03), amt=.4)


# ---------- the cut of a suit
def places(w):
    """seg and fold of a body's points, and how deep the folds are."""
    A, L, z, side = w["A"], w["L"], w["Q"][:, 2], w["side"]; seg = np.stack([z + A - L, w["la"] * A - .3 * (1 - A), w["ll"] * L - .3 * (1 - L)], 1)
    T = np.stack([w["y"] * .55, w["Q"][:, 0] * .5, z * 1.25 + .45 * w["Q"][:, 1]], 1); a = np.stack([side * (.23 + .5 * w["xa"]), w["ya"] * .5, w["la"] * 1.55 + .75 * w["xa"] + 1.1], 1); l = np.stack([side * (.17 + .5 * w["xl"]), w["yl"] * .5, w["ll"] * 1.45 + .6 * w["yl"] + .4], 1)
    fold = T + (l - T) * L[:, None]; fold = fold + (a - fold) * A[:, None]
    t = .46 + .55 * bell(z, 1.055, .06) + .40 * bell(z, 1.34, .07) * ease((w["Q"][:, 1] - .08) / .06) + .35 * bell(z, .90, .06); r = .48 + .70 * bell(w["la"], UPPER, .085) + .45 * bell(w["la"], .47, .05) + .30 * bell(w["la"], .05, .06); e = .46 + .70 * bell(w["ll"], THIGH, .10) + .70 * bell(w["ll"], .80, .08) + .40 * bell(w["ll"], .04, .08)
    amt = t + (e - t) * L; return seg, fold, amt + (r - amt) * A


def cut(w, style):
    """The second colour of the overalls: metres inside (> 0) or outside its edge."""
    A, L = w["A"], w["L"]; x, y, z = w["Q"].T; phi = np.abs(np.arctan2(w["dx"] / .11, np.maximum(1e-4, y) / .165)); wide = curve(z, [(.90, .036), (1.0, .040), (1.08, .041), (1.22, .054), (1.34, .066)])[:, 0]; side = wide - .15 * phi; yoke = (z - 1.482 + .56 * y) * .87
    arm = np.abs(np.arctan2(w["ya"], -w["xa"])); leg = np.abs(np.arctan2(w["yl"], -w["xl"])); a = np.maximum(.026 - .050 * arm, .080 - w["la"]); l = .036 - .010 * w["ll"] - .072 * leg
    if style == 1: yoke = np.where(w["dx"] > 0, z - 1.300 - .42 * y, z - 1.36 + .30 * y) * .9; a = .125 - w["la"]; side = side - .02; l = np.maximum(l, .0 + (w["ll"] - .62) * .9)
    if style == 2: s = w["y"]; yoke = .050 - np.abs((z - 1.24) - 1.05 * s) * .69; yoke = np.where(w["dx"] > 0, yoke, z - 1.40); side = side * 0 - .02; a = np.where(w["side"] > 0, .16 - w["la"], .026 - .050 * arm)
    t = np.maximum(side, yoke); t = t + (l - t) * L; return t + (a - t) * A


KINDS = {"mechanic": ((.016, .017, .022), (.72, .004, .055), (.72, .004, .055)), "driver": ((.72, .004, .055), (.016, .017, .022), (.78, .78, .78)), "marshal": ((.90, .22, .01), (.85, .85, .80), (.80, .80, .78))}
JACKETS = [(.45, .008, .025), (.020, .024, .034), (.010, .055, .30), (.30, .30, .30), (.055, .060, .070), (.42, .16, .012), (.012, .12, .10), (.24, .012, .10), (.10, .075, .05), (.55, .50, .42), (.16, .02, .02), (.02, .035, .085)]
TROUSERS = [(.018, .026, .055), (.012, .012, .015), (.05, .052, .058), (.030, .045, .085), (.09, .075, .055)]
SKINS = [(.30, .155, .095), (.22, .105, .062), (.095, .045, .027), (.34, .19, .125), (.050, .024, .016)]
HAIRS = [(.010, .007, .006), (.030, .014, .008), (.085, .045, .018), (.006, .006, .008), (.16, .10, .05)]


def crew(k, kind, suit, trim, helm, head, style, hstyle, look):
    """Mechanic, driver, marshal."""
    g = fit(*{"mechanic": (1.05, 1.05, 1.02), "driver": (1.0, 1.0, 1.0), "marshal": (1.13, 1.13, 1.06)}[kind]); V, F, O, w = body(kind, g, .0185); seg, fold, amt = places(w); white, dark = (.62, .62, .62), (.014, .014, .016); marshal = kind == "marshal"; lum = lambda c: .3 * c[0] + .6 * c[1] + .1 * c[2]
    pipe = None if marshal else white if lum(suit) < .25 and lum(trim) < .25 else dark; ink = dark if lum(suit) > .25 else white
    spots = {"driver": ((1, 0, 1.212, .225), (-1, 0, 1.262, .27)), "mechanic": ((1, .080, 1.302, .100), (-1, 0, 1.300, .265)), "marshal": ((1, 0, 1.175, .125), (-1, 0, 1.175, .235))}[kind]
    words = tuple((look[side], *spot, dark if marshal else ink) for side, spot in zip(("chest", "back"), spots) if look.get(side))
    main = cloth(suit, suit if marshal else trim, pipe, marshal, words=words, seams=True); k.add(V, F, main, O, -1.0 if marshal else cut(w, style), amt=amt, seg=seg, fold=fold)
    second = cloth(suit if marshal else trim, suit if marshal else trim); collar(k, second, g); neck(k, nomex())
    if kind == "driver": girdle(k, cloth(trim, trim, folds=.6), g, 1.028, 1.082, .0045); glove(k, cloth(dark, suit, folds=.5)); boot(k, cloth(trim, suit, folds=.3, rough=.55), sole(), strap=cloth(suit, suit, folds=.2)); straps(k, cloth(suit, white if lum(suit) < .3 else dark, folds=.2), g)
    elif marshal: girdle(k, hard((.02, .02, .022), .6), g, 1.040, 1.078, .006, buckle=hard((.25, .25, .26), .35)); glove(k, cloth(dark, (.05, .052, .056), folds=.6), wide=.80); boot(k, cloth(dark, dark, folds=.35, rough=.55), sole(), .17, 1.12, (.10, .10, .10)); radio(k, g)
    else: girdle(k, hard((.02, .02, .022), .6), g, 1.040, 1.076, .006, buckle=hard((.25, .25, .26), .35)); glove(k, cloth(dark, trim, folds=.5), wide=1.04); boot(k, cloth(dark, trim, folds=.35, rough=.55), sole(), .18, 1.06, (.25, .25, .25)); radio(k, g); straps(k, cloth(trim, white, folds=.2), g); pads(k, hard((.020, .021, .024), .42), cloth(dark, dark, folds=.3))
    gold, ice = (.75, .36, .015), (.55, .60, .66)
    one, two = {"driver": (suit, dark if hstyle % 2 else gold), "mechanic": (dark, white), "marshal": (suit, dark)}[kind]
    if lum(one) > .3 and lum(helm) > .3: one = dark
    tint = look.get("visor", {"driver": (.10, .03, .02) if hstyle % 2 else (.02, .05, .11), "mechanic": (.03, .04, .07), "marshal": (.03, .035, .05)}[kind])
    if head == "goggles": goggled(k, helm, one, two, hstyle if not marshal else 4, True)
    elif head == "helmet": helmet(k, helm, one, two, hstyle, one if kind == "driver" else None, kind != "driver", tint)
    else: covered(k, head, helm, suit, trim, (.05, .024, .016), dark, True)


def radio(k, g):
    """The set on the belt, its aerial and the lead to the ear cups."""
    c = np.array((-.098, -.085, 1.05)); a = radians(-32); R = np.array(((cos(a), -sin(a), 0), (sin(a), cos(a), 0), (0, 0, 1))); W1 = weights(c[None], g); m = hard((.022, .023, .026), .45)
    V, F = box(c + R @ (-.018, 0, 0), (.034, .062, .108), R); k.add(V, F, m, np.repeat(W1, len(V), 0)); V, F = rod([c + R @ (-.02, .018, .05), c + R @ (-.021, .018, .145)], .0045, 6); k.add(V, F, m, np.repeat(W1, len(V), 0))


def curls(c): return cloth(c, c, folds=.55, rough=.5, sheen=.1)


def covered(k, head, hat, jacket, trim, skin, hairc, mask=False, long=False):
    """Heads without a helmet."""
    skin = tuple(.62 * v for v in skin); face = nomex() if mask else _mat("skin_" + tag(skin), skin, .55); V, F = skull(mask, .010 if mask else .019); k.add(V, F, face, "head", amt=.3 if mask else 0); neck(k, face)
    for s in (1, -1) if not mask and head != "hood" else (): c = shell(s * 1.66, 3.5, HEAD); k.add(*knob(c, (-.35, s, .05), .026, .013, 8, .7), face, "head")
    if head == "cap": hair(k, curls(hairc), .55, 1, 5.3); cap(k, cloth(hat, hat, folds=.3), cloth(trim, trim, folds=.3))
    elif head == "beanie": beanie(k, cloth(hat, hat, folds=.5), cloth(trim, trim, folds=.5))
    elif head == "hood": hood(k, cloth(jacket, jacket))
    else: hair(k, curls(hairc), 1.6 if long else .8, 7 * hairc[0])


def spectator(k, rnd, suit, trim, helm, head):
    """Somebody from the stands: jacket, trousers, shoes, a cap, hood or hair, perhaps a scarf."""
    g = fit(1.0, 1.02, 1.0, rnd.choice((.014, .020, .026))); name = "fan%.3f" % g["coat"]; V, F, O, w = body(name, g, .0405, 0); seg, fold, amt = places(w); hem = .905; t = (hem - w["Q"][:, 2]) * (1 - w["A"]) - .2 * w["A"]; jacket = cloth(suit, trim, folds=1.2, sheen=.15); k.add(V, F, jacket, O, t, amt=amt * 1.2, seg=seg, fold=fold)
    skin, hc = rnd.choice(SKINS), rnd.choice(HAIRS); accent = rnd.choice(JACKETS); girdle(k, cloth(suit, suit, folds=.5), g, hem - .012, hem + .035, .003, n=20); face = _mat("skin_" + tag(tuple(.62 * v for v in skin)), tuple(.62 * v for v in skin), .55); small_hands(k, face, cloth(suit, suit, folds=.5)); shoes(k, _mat("shoe_" + tag(accent), tuple(.5 * v + .02 for v in accent), .6), sole(rnd.choice(((.45, .45, .44), RUBBER))))
    covered(k, head, helm, suit, accent, skin, hc, long=rnd.random() < .4)
    if head != "hood":
        if rnd.random() < .45: scarf(k, cloth(accent, rnd.choice(((.60, .60, .58), (.02, .02, .03), (.60, .40, .02))), folds=.6), rnd.random() * 6)
        elif rnd.random() < .6: hood(k, cloth(suit, suit), False)
        else: collar(k, cloth(suit, suit), g, .040, .010)


def small_hands(k, skin, cuff):
    for s, sg in (("l", 1), ("r", -1)):
        M = np.array(RB["hand." + s]); put = lambda V: np.asarray(V) @ M[:3, :3].T + M[:3, 3]; ex, ez = np.array((1.0, 0, 0)), np.array((0, 0, 1.0)); nm = [f"{n}.{s}" for n in ("hand", "fing", "fin2", "thum", "forc")]
        P = [(-.03, .031, .028, 0), (.012, .029, .020, .004), (.050, .039, .0165, .014), (.090, .038, .0135, .022), (.099, .030, .007, .022)]; V, F = loft([oval((0, y, z), ex * a, ez * b, 8, 2.6) for y, a, b, z in P], False, True); fo = np.repeat([1, .3, 0, 0, 0], 8).astype(float); k.add(put(V), F, skin, {nm[0]: 1 - fo, nm[4]: fo}, amt=0)
        for x, y, l1, l2, r, sp in ((.029, .091, .041, .037, .0098, .07), (.0098, .094, .045, .040, .0100, .01), (-.0098, .092, .042, .038, .0096, -.05), (-.0285, .084, .035, .032, .0086, -.13)):
            d = unit((sg * sin(sp), cos(sp), 0)); a = np.array((sg * x, y, .0215)); L = KNUCKLE[1] + JOINT2[1] - y; V, F = loft([oval(a + d * t, ex * u, ez * u, 5) for t, u in ((-.010, r), (L * .5, r), (L, r), (L + l2 * .75, r * .9), (L + l2, r * .5))], False, True); w, b2 = np.repeat([.1, 1, .5, 0, 0], 5), np.repeat([0, 0, .5, 1, 1], 5); k.add(put(V), F, skin, {nm[0]: 1 - w - b2, nm[1]: w, nm[2]: b2}, amt=0)
        a = np.array((sg * THUMB[0], THUMB[1], THUMB[2])); d = unit((sg * .55, .78, -.22)); V, F = loft([oval(a + d * t, unit(np.cross(d, ez)) * u, unit(np.cross(np.cross(d, ez), d)) * u, 5) for t, u in ((-.014, .013), (.026, .0118), (.054, .0100), (.064, .005))], False, True); w = np.repeat([.4, 1, 1, 1], 5); k.add(put(V), F, skin, {nm[0]: 1 - w, nm[3]: w}, amt=0)
        V, F = loft([oval((0, y, 0), ex * r, ez * r, 10) for y, r in ((-.062, .046), (-.050, .047), (-.022, .0455), (-.020, .034))]); k.add(put(V), F, cuff, nm[4], amt=.3)


def shoes(k, mat, solemat, n=8):
    for s, sg in (("l", 1), ("r", -1)):
        put = lambda V: np.asarray(V) + (0, sg * .12, 0); R = []
        for fx, fz, bx, bz, w in ((.050, .125, -.052, .125, .044), (.064, .100, -.068, .070, .041), (.100, .082, -.060, .020, .042), (.155, .062, .120, .020, .049), (.200, .048, .190, .020, .044), (.218, .034, .214, .022, .028)): f, b = np.array((fx, 0, fz)), np.array((bx, 0, bz)); R.append(oval((f + b) / 2, (f - b) / 2, (0, w, 0), n, 2.4))
        V, F = loft(R, False, True); toe = ease((V[:, 0] - .12) / .035); sh = (V[:, 2] > .115) * 1.0; k.add(put(V), F, mat, {f"shin.{s}": sh, f"foot.{s}": (1 - sh) * (1 - toe), f"toe.{s}": (1 - sh) * toe}, amt=.1); t = 2 * pi * np.arange(12) / 12; r = lambda z, o: np.stack([.073 + (.150 + o) * np.cos(t), (.046 + o) * np.sin(t) * (1 + .08 * np.cos(t)), np.full(12, z)], 1); V, F = loft([r(0, -.004), r(.006, .001), r(.027, .001)], True, True); toe = ease((V[:, 0] - .12) / .035); k.add(put(V), F, solemat, {f"foot.{s}": 1 - toe, f"toe.{s}": toe})


def distant(k, kind, suit, trim, helm):
    """Very cheap, for far away."""
    g = fit(1.24, 1.10, 1.03); V, F, O, w = body("far", g, .056, 0); seg, fold, amt = places(w); fan = kind == "fan"; t = (.905 - w["Q"][:, 2]) * (1 - w["A"]) - .2 * w["A"] if fan else cut(w, 0) if kind != "marshal" else -1.0; k.add(V, F, cloth(suit, suit if kind == "marshal" else trim, None, kind == "marshal"), O, t, amt=amt, seg=seg, fold=fold)
    n = 12; th = 2 * pi * np.arange(n) / n; T, Vv = np.meshgrid(np.where(th > pi, th - 2 * pi, th), (0, 2.6, 4.2, 5.8, 7.6, 9.2)); P = shell(T, Vv, HEAD if fan else SHELL, .012 if fan else 0); Vh, Fh = grid(P, True); Fh.append(tuple(5 * n + i for i in range(n))); face = np.minimum(1.35 - np.abs(T), 1.7 - np.abs(Vv - 4.2)).ravel() * .03; k.add(Vh, Fh, lacquer(helm, (.012, .012, .014) if not fan else (.12, .06, .04), helm), "head", face)
    for s, sg in (("l", 1), ("r", -1)):
        M = np.array(RB["hand." + s]); R = [oval((0, y, z), (a, 0, 0), (0, 0, b), 6) @ M[:3, :3].T + M[:3, 3] for y, a, b, z in ((-.02, .036, .034, 0), (.05, .046, .030, .008), (.10, .038, .026, .006), (.125, .018, .012, 0))]; k.add(*loft(R, False, True), nomex() if not fan else _mat("skin_" + tag(SKINS[0]), SKINS[0], .55), "hand." + s)
        R = [oval((x, sg * .12, z / 2), (0, w, 0), (0, 0, z / 2), 6, 3) for x, w, z in ((-.07, .034, .11), (.03, .040, .12), (.13, .048, .07), (.21, .032, .04))]; V, F = loft(R, True, True); toe = ease((V[:, 0] - .11) / .06); k.add(V, F, sole(), {f"foot.{s}": 1 - toe, f"toe.{s}": toe})


def outfit(m, kind, rnd, look):
    """The figure's skin as one object on its joints. Figures that look the same share a mesh."""
    suit, trim, helm = KINDS.get(kind) or (rnd.choice(JACKETS), rnd.choice(TROUSERS), rnd.choice(JACKETS))
    suit, trim, helm = (tuple(look.get(n, v))[:3] for n, v in (("suit", suit), ("trim", trim), ("helmet", helm))); lod = look.get("lod", 0); k = Skin()
    head = look.get("head") or {"mechanic": ("helmet", "goggles")[m.seed % 2], "driver": "helmet", "marshal": "goggles"}.get(kind) or rnd.choice(("cap", "cap", "hair", "hair", "hood", "beanie")); style = look.get("cut", {"mechanic": 0, "driver": 1}.get(kind, 0)); hstyle = look.get("pattern", m.seed % 6); fan = kind not in KINDS
    recipe = (kind, lod, suit, trim, helm, head, style, hstyle, look.get("visor"), look.get("chest"), look.get("back")) + ((m.seed % 24,) if fan and not lod else ())
    if recipe not in MODEL:
        if lod: distant(k, kind, suit, trim, helm)
        elif fan: spectator(k, random.Random(m.seed % 24 + 100), suit, trim, helm, head)
        else: crew(k, kind, suit, trim, helm, head, style, hstyle, look)
        MODEL[recipe] = k.mesh(f"{kind}_{len(MODEL)}")
    o = bpy.data.objects.new(m.name + "_body", MODEL[recipe]); bpy.context.scene.collection.objects.link(o); o.parent = m.root; md = o.modifiers.new("rig", "ARMATURE"); md.object = m.rig; md.use_deform_preserve_volume = True; return [o]
