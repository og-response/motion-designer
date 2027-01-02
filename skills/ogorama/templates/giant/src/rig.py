"""The beast's bones and everything they do: one matrix for every part in every frame. cache/pose.npz
   Lengths are in its own units: shot.SIZE makes metres of them. Every part runs along its own +Y, its back is +Z.
   KEYS is the performance. rig.py prints what would look wrong: a foot that slides, a limb that is pulled out of its joint."""
import os
import numpy as np
import shot as S

N, SIZE = S.LAST, S.SIZE
ARM, FORE, HAND, THIGH, SHIN = 3.3, 3.7, 4.6, 3.6, 5.0
BIG = 1.5                                                               # the head's parts are sculpted at 1 and put on this much bigger
SHOULDER, HIPS = (2.7, 2.5, -.5), ((3.1, .9, -.8), (3.2, -.9, -.8), (2.8, -2.5, -.8))
# frame: values. Hands and feet are points of the world, the body is its middle; z = 0 is the top of the ice.
KEYS = {
    "body": {1: (0, 1.2, -7.5), 14: (0, 1.2, -7.3), 21: (0, 1.1, -6.4), 28: (0, 1.2, -6.5), 35: (0, 1.1, -5.2), 42: (.2, 1.1, -4.7), 56: (.4, 1.1, -3.5), 68: (.5, 1.2, -3.7), 82: (.5, 1.1, -2.9), 96: (-.1, .9, -1.5), 103: (-.1, .8, -1.2), 124: (0, .4, 2.2), 134: (0, .5, 2.7), 156: (.1, .1, 3.0)},
    "turn": {1: (0, 20, 0), 42: (-6, 28, 4), 66: (-12, 30, 8), 86: (8, 34, -7), 103: (3, 30, -3), 120: (-3, 16, 4), 130: (0, 24, 0), 156: (2, 20, -2)},          # yaw, pitch (up), roll
    "head": {1: (0, -20), 96: (0, -34), 112: (-14, -24), 121: (12, -4), 131: (4, 14), 150: (-6, 11), 156: (-4, 8)},                                         # yaw, pitch
    "jaw": {1: (4,), 108: (5,), 120: (9,), 130: (40,), 149: (44,), 156: (30,)},
    "right": {1: (1.6, .4, -6.5), 30: (1.8, .2, -5.0), 54: (2.5, -.8, 1.9), 62: (2.9, -1.3, 2.6), 75: (4.9, -3.8, 1.0), 78: (5.0, -4.0, .55), 117: (5.0, -4.0, .55), 136: (5.5, -2.6, 5.6), 156: (5.7, -2.7, 6.2)},
    "left": {1: (-1.8, .6, -6.5), 50: (-2.1, .3, -4.8), 74: (-3.4, -.8, 2.1), 81: (-4.0, -1.5, 2.7), 94: (-5.1, -3.5, .9), 97: (-5.2, -3.7, .55), 156: (-5.2, -3.7, .55)},
    "right_way": {1: (0, .1, 1), 50: (0, -.25, 1), 62: (.1, -.6, .8), 78: (.35, -1, -.22), 117: (.35, -1, -.22), 138: (-.25, -.6, .8), 156: (-.3, -.7, .7)},
    "left_way": {1: (0, .1, 1), 70: (-.1, -.3, 1), 81: (-.2, -.7, .7), 97: (-.35, -1, -.22), 156: (-.35, -1, -.22)},
    "right_grip": {1: (2,), 44: (4,), 60: (38,), 72: (30,), 79: (10,), 115: (8,), 134: (46,), 150: (40,), 154: (8,), 156: (4,)},
    "left_grip": {1: (2,), 66: (6,), 80: (36,), 98: (12,), 156: (9,)},
    "r0": {1: (3.4, 1.4, -6), 84: (4.4, 1.2, -4.6), 99: (6.3, .7, -.2), 108: (6.9, .5, 1.9), 117: (6.4, .5, 0), 156: (6.4, .5, 0)}, "l0": {1: (-3.4, 1.4, -6), 92: (-4.4, 1.2, -4.4), 107: (-6.3, .9, .2), 116: (-6.9, .8, 2.1), 125: (-6.4, .8, 0), 156: (-6.4, .8, 0)},
    "r1": {1: (3.6, 3, -6), 98: (4.4, 3.0, -4.0), 113: (6.3, 3.2, .4), 122: (7.0, 3.3, 2.1), 131: (6.5, 3.4, 0), 156: (6.5, 3.4, 0)}, "l1": {1: (-3.6, 3, -6), 106: (-4.4, 3.0, -3.6), 121: (-6.3, 3.2, .6), 130: (-7.0, 3.4, 2.1), 139: (-6.5, 3.5, 0), 156: (-6.5, 3.5, 0)},
    "r2": {1: (4.0, 5.0, -7.0), 80: (4.6, 5.2, -6.0), 156: (4.8, 5.2, -3.6)}, "l2": {1: (-4.0, 5.0, -7.0), 80: (-4.6, 5.2, -6.0), 156: (-4.8, 5.2, -3.6)},
}
HITS = (78, 97)                 # the frames a hand comes down with all its weight
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def turn(axis, deg): a = np.radians(deg); x, y, z = axis; c, s = np.cos(a), np.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def at(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m
def along(d, up): y = unit(d); x = unit(np.cross(y, up)); return np.stack([x, y, np.cross(x, y)], 1)


class Steady:
    """Which way a joint bends and a bone is rolled. Near the line of the limb itself that is undefined and would jump, so it is carried from frame to frame and turns only so fast."""
    def __init__(s, rate=8): s.held, s.rate = {}, np.radians(rate)
    def __call__(s, key, way, line):
        u = unit(np.asarray(line, float)); way = np.asarray(way, float); flat = way - u * (way @ u); sure = np.linalg.norm(flat) / np.linalg.norm(way)
        if key not in s.held: s.held[key] = unit(flat); return s.held[key]
        p = s.held[key]; p = unit(p - u * (p @ u)); turn_ = np.arctan2(np.cross(p, flat) @ u, p @ flat); a = np.clip(turn_, -1, 1) * .35 * min(sure * 2, 1); a = np.clip(a, -s.rate, s.rate); s.held[key] = unit(p * np.cos(a) + np.cross(u, p) * np.sin(a)); return s.held[key]


def reach(a, b, l0, l1, pole):
    """Two bones from a to b, the joint towards pole. A point out of reach is pointed at; how far short it falls is returned."""
    d = np.asarray(b, float) - a; L = np.linalg.norm(d); M = min(L, (l0 + l1) * .995); u = d / L; x = (l0 ** 2 - l1 ** 2 + M * M) / (2 * M); p = np.asarray(pole, float); p = unit(p - u * (p @ u)); k = a + u * x + p * np.sqrt(max(l0 ** 2 - x * x, 0)); return k, a + u * M, L - M


def spring(x, hz, damp):
    """What hangs on the body follows late and swings past."""
    y, v, w, out = x[0].copy(), np.zeros_like(x[0]), 2 * np.pi * hz, []
    for q in x:
        for _ in range(8): v += (w * w * (q - y) - 2 * damp * w * v) / S.FPS / 8; y = y + v / S.FPS / 8
        out.append(y.copy())
    return np.array(out)


def perform():
    from scipy.interpolate import PchipInterpolator                     # Blender has no scipy and reads only the lengths above
    k = lambda n: PchipInterpolator(list(KEYS[n]), np.array(list(KEYS[n].values()), float))(np.clip(np.arange(1, N + 1), 1, max(KEYS[n]))); c = {n: k(n) for n in KEYS}; t = np.arange(N) / S.FPS
    R = np.random.default_rng(3); wob = lambda hz: sum(R.normal(size=3)[None] * np.sin(2 * np.pi * hz * m * t[:, None] + R.uniform(0, 6, 3)) / m for m in (1, 1.7, 2.9)) / 2
    up = np.clip((c["body"][:, 2:] + 2) / 4, 0, 1); roar = np.clip((c["jaw"] - 15) / 20, 0, 1)
    c["body"] = c["body"] + up * wob(.45) * (.06, .04, .07) + up * np.sin(2 * np.pi * .55 * t)[:, None] * (0, 0, .07); c["turn"] = c["turn"] + up * wob(.5) * (1.2, .9, 1.4)
    for f in HITS:                                             # the weight comes down on a hand: the body dips and comes back
        q = t - (f - 1) / S.FPS; c["body"][:, 2] -= np.where(q > 0, .22 * np.exp(-q * 4) * np.sin(q * 13), 0)
    c["head"] = spring(c["head"], 2.2, .45) + wob(.7)[:, :2] * 1.6 * up + roar * np.stack([np.sin(t * 2 * np.pi * 3.1) * 5, np.sin(t * 2 * np.pi * 7.3) * 1.3], 1); c["jaw"] = c["jaw"] + roar * np.sin(t * 2 * np.pi * 8.6)[:, None] * 1.6; c["lag"] = c["turn"] - spring(c["turn"], 1.6, .4)
    return c


def pose():
    """Every part in every frame, in metres of the world, and the faults found on the way."""
    calm = Steady()
    c = perform(); out = {}; faults = {}; W = np.eye(4); W[:3, :3] = turn((0, 0, 1), 180 - S.FACES) ; G = turn((0, 0, 1), -S.FACES)
    for i in range(N):
        def put(n, m): q = m.copy(); q[:3] *= SIZE; out.setdefault(n, []).append(q)
        yaw, pitch, roll = c["turn"][i]; B = at(W[:3, :3] @ turn((0, 0, 1), yaw) @ turn((1, 0, 0), pitch) @ turn((0, 1, 0), roll), G @ c["body"][i]); on = lambda p: (B @ np.append(p, 1))[:3]; put("shield", B)
        hy, hp = c["head"][i]; Hd = B @ at(turn((0, 0, 1), hy) @ turn((1, 0, 0), hp), (0, 3.0, .05)); put("head", Hd); put("jaw", Hd @ at(turn((1, 0, 0), -c["jaw"][i][0]), (0, .55 * BIG, -.62 * BIG)))
        for s in (-1, 1): put("fang" + "lr"[s > 0], Hd @ at(turn((0, 0, 1), -s * (4 + c["jaw"][i][0] * .8)), (s * .95 * BIG, 1.5 * BIG, -.55 * BIG)))
        T = B; lag = c["lag"][i]
        for n in range(3): T = T @ at(turn((1, 0, 0), -11 + lag[1] * .5) @ turn((0, 0, 1), lag[0] * .5), (0, -3.5, .1) if n == 0 else (0, -1.7, 0)); put(f"tail{n}", T)
        for side, s in (("right", -1), ("left", 1)):                     # it looks at us: its left is our right, so what is on the right of the frame hangs on its -x
            a = on((s * SHOULDER[0], *SHOULDER[1:])); way = unit(G @ c[side + "_way"][i]); wrist = G @ c[side][i]; out_ = B[:3, 0] * s
            k, w, short = reach(a, wrist, ARM, FORE, calm(side + 'elbow', out_ * .9 + np.array([0, 0, 1.]) + B[:3, 1] * -.3, wrist - a)); back = unit(np.array([0, 0, 1.]) * .8 + out_ * .5 - way * .3 + G @ np.array([0, 1., 0]) * .5)
            put(side + "_arm", at(along(k - a, calm(side + 'arm', out_ + np.array([0, 0, .5]), k - a)), a)); put(side + "_fore", at(along(w - k, calm(side + 'fore', back, w - k)), k)); Hm = at(along(way, calm(side + 'hand', back, way)), w); put(side + "_hand", Hm); put(side + "_thumb", Hm @ at(turn((1, 0, 0), c[side + "_grip"][i][0]), (0, 1.55, .52)))
            if short > .02 and wrist[2] > -1: faults.setdefault(side, []).append((i + 1, round(short, 2)))
            for n in range(3):
                h = on((s * HIPS[n][0], *HIPS[n][1:])); foot = G @ c[("r" if s < 0 else "l") + str(n)][i]; k, w, short = reach(h, foot, THIGH, SHIN, calm(f'{side}knee{n}', out_ * .35 + np.array([0, 0, 1.2]), foot - h)); put(f"{side}_thigh{n}", at(along(k - h, calm(f'{side}thigh{n}', np.array([0, 0, 1.]) + .01 * out_, k - h)), h)); put(f"{side}_shin{n}", at(along(w - k, calm(f'{side}shin{n}', out_ + np.array([0, 0, .2]), w - k)), k))
                if short > .02 and foot[2] > -1: faults.setdefault(f"{side} leg {n}", []).append((i + 1, round(short, 2)))
    return {n: np.array(v) for n, v in out.items()}, faults


# what the ice feels of every part: round cones from a to b, in the part's own units
LIMB = lambda l, a, b: [((0, 0, 0), (0, l, 0), a, b)]
SOLID = dict(shield=[((-2.4, -1.8, .3), (2.4, -1.8, .3), 1.7, 1.7), ((-2.5, .6, .4), (2.5, .6, .4), 1.9, 1.9), ((0, -2.6, .6), (0, 2.2, .9), 1.9, 1.8)], head=LIMB(3.3, 1.6, 1.0), jaw=LIMB(2.5, .7, .45), tail0=LIMB(-1.7, 1.9, 1.6), tail1=LIMB(-1.7, 1.6, 1.2), tail2=LIMB(-1.7, 1.2, .7))
for _s in ("right", "left"):
    SOLID |= {_s + "_arm": LIMB(ARM, .7, .62), _s + "_fore": LIMB(FORE, .62, .85), _s + "_hand": [((0, .2, 0), (0, 1.7, .05), .7, 1.0), ((0, 1.7, -.35), (0, 4.5, -.2), .6, .14)], _s + "_thumb": LIMB(2.9, .5, .12)}
    for _n in range(3): SOLID |= {f"{_s}_thigh{_n}": LIMB(THIGH, .55, .42), f"{_s}_shin{_n}": LIMB(SHIN, .42, .08)}


if __name__ == "__main__":
    P, bad = pose(); os.makedirs("cache", exist_ok=True); np.savez("cache/pose.npz", **P); print(f"RIG {len(P)} parts, {N} frames")
    for n, l in bad.items(): print(f"SHORT {n}: cannot reach in frames {l[0][0]} to {l[-1][0]}, by {max(v for _, v in l)}")
    for n, k in (("right_hand", "right"), ("left_hand", "left")): v = np.linalg.norm(np.diff(P[n][:, :3, 3], axis=0), axis=1) * S.FPS; print(f"{n}: at most {v.max():.0f} m/s, in frame {v.argmax() + 1}")
    fast = {}
    for n, cones in SOLID.items():
        if n in P: m = P[n]; fast[n] = max(np.linalg.norm(np.diff(m[:, :3, :3] @ np.array(e) * SIZE + m[:, :3, 3], axis=0), axis=1).max() * S.FPS for c in cones for e in c[:2]); M = m[:, :3, :3]; a = np.degrees(np.arccos(np.clip((np.einsum("fij,fij->f", M[1:], M[:-1]) / (M[0] ** 2).sum() * 3 - 1) / 2, -1, 1))); a.max() > 25 and print(f"JUMPS {n}: {a.max():.0f} degrees in frame {a.argmax() + 2}")
    print("FASTEST", ", ".join(f"{n} {v:.0f} m/s" for n, v in sorted(fast.items(), key=lambda q: -q[1])[:3]))
    print(f"HEIGHT {P['shield'][-20, 2, 3] + 2.6 * SIZE:.1f} m")
