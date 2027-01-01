"""Outlines of the bridges and wheels, drawn with distances and smooth unions, kept as loops. python shapes.py <out.npz>"""
import sys, numpy as np
try: import cv2                                                     # Blender reads only the screws from here
except ImportError: cv2 = None
from clock import *
circ = lambda c, r: lambda p: np.hypot(p[0] - c[0], p[1] - c[1]) - r
def cap(a, b, r0, r1=None):
    a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; d = b - a
    def f(p): h = np.clip(((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d @ d), 0, 1); return np.hypot(p[0] - a[0] - h * d[0], p[1] - a[1] - h * d[1]) - (r0 + (r1 - r0) * h)
    return f
def arc(c, r, a0, a1, w):
    m, h = math.radians((a0 + a1) / 2), math.radians(abs(a1 - a0) / 2)
    def f(p): x, y = p[0] - c[0], p[1] - c[1]; t = np.angle(np.exp(1j * (np.arctan2(y, x) - m))); q = np.hypot(x, y); e = np.minimum(np.hypot(x - c0[0], y - c0[1]), np.hypot(x - c1[0], y - c1[1])); return np.where(np.abs(t) < h, np.abs(q - r), e) - w
    c0, c1 = (r * math.cos(m - h), r * math.sin(m - h)), (r * math.cos(m + h), r * math.sin(m + h)); return f
def join(k, *F):
    def f(p):
        v = F[0](p)
        for g in F[1:]: w = g(p); h = np.clip(k - np.abs(v - w), 0, None) / k; v = np.minimum(v, w) - h * h * k / 4
        return v
    return f
def cut(k, a, *B):
    def f(p):
        v = a(p)
        for g in B: w = -g(p); h = np.clip(k - np.abs(v - w), 0, None) / k; v = np.maximum(v, w) + h * h * k / 4
        return v
    return f


def loops(f, lo=-17., hi=17., n=2400, step=.07, least=.25):
    g = np.linspace(lo, hi, n); x, y = np.meshgrid(g, g); v = f((x, y)); C, _ = cv2.findContours((v < 0).astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for c in C:
        p = c[:, 0].astype(float) * (hi - lo) / (n - 1) + lo; q = np.vstack([p, p[:1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        if s[-1] < least * TAU: continue
        m = max(12, int(s[-1] / step)); u = np.linspace(0, s[-1], m, endpoint=False); p = np.stack([np.interp(u, s, q[:, i]) for i in (0, 1)], 1)
        for _ in range(3): p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        for _ in range(5): e = .004; d = f((p[:, 0], p[:, 1])); gx = (f((p[:, 0] + e, p[:, 1])) - f((p[:, 0] - e, p[:, 1]))) / 2 / e; gy = (f((p[:, 0], p[:, 1] + e)) - f((p[:, 0], p[:, 1] - e))) / 2 / e; k = np.clip(d / np.maximum(gx * gx + gy * gy, .2), -.03, .03); p = p - np.stack([gx * k, gy * k], 1)
        out.append(p)
    return out


def spokes(r, hub, rim, n, w, turn=0.):
    """What is left of a wheel between its hub and its rim, with n arms."""
    ring = lambda p: np.maximum(np.hypot(*p) - (r - rim), hub - np.hypot(*p)); A = [cap((0, 0), (r * math.cos(turn + i * TAU / n), r * math.sin(turn + i * TAU / n)), w * 1.25, w * .8) for i in range(n)]; return cut(.35, ring, *A)


FOOT = pt((0, 0), 12.75, 163); EDGE = circ((0, 0), 14.9); ESC_A, FOUR_A, THIRD_A = pt((0, 0), 12.9, -112), pt((0, 0), 12.9, -76), pt((0, 0), 12.9, -38)
SCREW = dict(train=[pt((0, 0), 12.9, -98), pt((0, 0), 12.9, -57)], barrel=[pt((0, 0), 12.9, 128), pt((0, 0), 12.9, -8), pt((0, 0), 13.1, 22)], cock=[FOOT], pallet=[pt(PALLET, 2.6, LINE - 85), pt(PALLET, 2.6, LINE + 85)])
if __name__ == '__main__':
    G = {}
    train = join(1.3, arc((0, 0), 12.9, -114, -36, 1.55), cap(ESC_A, ESCAPE, 1.15, .80), cap(FOUR_A, FOURTH, 1.25, .90), cap(THIRD_A, THIRD, 1.25, .90)); G['train'] = loops(lambda p: np.maximum(train(p), EDGE(p)))
    feet = lambda p: np.maximum(arc((0, 0), 12.9, -114, -36, 1.55)(p), EDGE(p)); G['train_foot'] = loops(feet)
    # the barrel bridge: a broad half moon with a window over the spring, an arm to the middle
    top = lambda p: np.maximum(EDGE(p), circ(BARREL * .94, 9.6)(p)); arm = join(1.6, top, cap(BARREL * .55, CENTRE, 2.6, 1.05), cap(pt((0, 0), 12.9, -8), BARREL, 1.6, 2.5), cap(pt((0, 0), 12.6, 128), BARREL, 1.7, 3.)); body = cut(.9, arm, circ(FOOT, 3.0), circ(BALANCE, 6.0)); win = lambda p: np.maximum(circ(BARREL, 5.35)(p), -circ(BARREL, 3.05)(p)); bars = [cap(BARREL, pt(BARREL, 6, a), .62) for a in (60 + 180, 60 + 60, 60 - 60)]; G['barrel_bridge'] = loops(lambda p: np.maximum(cut(.45, body, cut(.5, win, *bars))(p), EDGE(p)))
    G['barrel_foot'] = loops(lambda p: np.maximum.reduce([body(p), EDGE(p), -circ(BARREL, 7.15)(p), -circ(CENTRE, 5.6)(p), -circ(THIRD, 4.6)(p)]), least=.6)
    # the balance cock, the bridge of the lever
    d = (BALANCE - FOOT) / np.linalg.norm(BALANCE - FOOT); q = np.array([-d[1], d[0]]); mid = FOOT + d * 4.6 + q * 1.1; G['cock'] = loops(lambda p: np.maximum(join(1.2, circ(FOOT, 1.95), cap(FOOT, mid, 1.55, .95), cap(mid, BALANCE, .95, .80), circ(BALANCE, 1.25))(p), EDGE(p))); G['cock_foot'] = loops(lambda p: np.maximum(circ(FOOT, 1.95)(p), EDGE(p)))
    G['pallet_bridge'] = loops(join(.8, cap(PALLET, SCREW['pallet'][0], .62, .72), cap(PALLET, SCREW['pallet'][1], .62, .72)), step=.05)
    for n, r, hub, rim, k, w in (('centre', 5.2, .95, .62, 5, .30), ('third', 4.125, .85, .52, 5, .26), ('fourth', 3.325, .78, .45, 4, .22), ('escape', 1.72, .42, .26, 3, .13), ('balance', BR, .85, .42, 3, .24)): G[n + '_win'] = loops(spokes(r, hub, rim, k, w), -r - .2, r + .2, 1600, .045, .08)
    G['barrel_win'] = loops(cut(.4, lambda p: np.maximum(np.hypot(*p) - 5.3, 1.5 - np.hypot(*p)), *[cap((0, 0), pt((0, 0), 6, a), .42) for a in (90, 210, 330)]), -7, 7, 1600, .06)
    # the lever: two arms with slots for the stones, a slim shank, the fork with its horns. Origin at its pivot, escape wheel below
    P0 = np.array([ER * .5 + .15, -ER * .28868 + .26]); arms = join(.22, circ((0, .02), .29), cap((0, .04), P0, .17, .20), cap((0, .04), P0 * [-1, 1], .17, .20), cap((0, 0), (0, 2.0), .20, .15), cap((0, 1.95), (.30, 2.42), .13, .10), cap((0, 1.95), (-.30, 2.42), .13, .10)); G['lever'] = loops(cut(.05, arms, cap((0, 2.36), (0, 2.8), .115)), -3.2, 3.2, 2200, .03)
    flat = {}
    for k, v in G.items():
        flat[k + '#'] = len(v)
        for i, p in enumerate(v): flat['%s#%d' % (k, i)] = p
    np.savez_compressed(sys.argv[1], **flat); print({k: [len(p) for p in v] for k, v in G.items()})
    im = np.zeros((1200, 1200, 3), 'u1') + 20; T = lambda p, c=(0, 0): ((np.asarray(p) + c) * [1, -1] * 36 + 600).astype(int)
    for k, col, c in (('barrel_foot', (60, 60, 60), (0, 0)), ('train_foot', (60, 60, 60), (0, 0)), ('barrel_bridge', (200, 200, 200), (0, 0)), ('train', (120, 220, 120), (0, 0)), ('cock', (120, 160, 255), (0, 0)), ('pallet_bridge', (255, 160, 120), (0, 0)), ('centre_win', (90, 200, 230), CENTRE), ('third_win', (90, 200, 230), THIRD), ('fourth_win', (90, 200, 230), FOURTH), ('escape_win', (90, 200, 230), ESCAPE), ('balance_win', (90, 200, 230), BALANCE), ('barrel_win', (90, 120, 230), BARREL)): [cv2.polylines(im, [T(p, c)], True, col, 1, cv2.LINE_AA) for p in G[k]]
    for r_, c in ((15.5, (0, 0)), (6.63, BARREL), (5.2, CENTRE), (4.125, THIRD), (3.33, FOURTH), (2.3, ESCAPE), (4.2, BALANCE)): cv2.circle(im, tuple(T(c)), int(r_ * 36), (90, 90, 60), 1, cv2.LINE_AA)
    c_, s_ = math.cos(math.radians(LINE - 90)), math.sin(math.radians(LINE - 90)); [cv2.polylines(im, [T(p @ np.array([[c_, s_], [-s_, c_]]), PALLET)], True, (255, 255, 255), 1, cv2.LINE_AA) for p in G['lever']]
    for v in SCREW.values(): [cv2.circle(im, tuple(T(p)), 22, (255, 80, 80), 1, cv2.LINE_AA) for p in v]
    cv2.imwrite('cache/t.jpg', im)
