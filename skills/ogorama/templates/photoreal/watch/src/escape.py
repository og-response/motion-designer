"""How the wheel is let go: for every lean of the lever it turns until a tooth meets a ruby. python escape.py cache/escape.npz draws it too, in cache/t.jpg"""
import sys, numpy as np
from clock import *
W = club(); W = np.concatenate([np.linspace(a, b, 14, endpoint=False) for a, b in zip(W, np.roll(W, -1, 0))]); rot = lambda p, a: p @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); CW = club(); D = ER / math.cos(math.radians(30))


def stones(lean): return [rot(rot(STONE, q) + c, lean) + (0, D) for c, q in SEAT]                  # the wheel's middle is the origin, the pallet stands above it
def inside(p, poly): e = np.roll(poly, -1, 0) - poly; return ((e[:, 0] * (p[:, None, 1] - poly[:, 1]) - e[:, 1] * (p[:, None, 0] - poly[:, 0])) > 1e-4).all(1)
def inwheel(p, a):
    v = rot(CW, a); w = np.roll(v, -1, 0); c = (v[:, 1] > p[:, None, 1]) != (w[:, 1] > p[:, None, 1]); x = v[:, 0] + (p[:, None, 1] - v[:, 1]) / np.where(w[:, 1] == v[:, 1], 1e-9, w[:, 1] - v[:, 1]) * (w[:, 0] - v[:, 0]); return (c & (p[:, None, 0] < x - 1e-4)).sum(1) % 2 == 1
def hit(a, S): p = rot(W, a); p = p[p[:, 1] > .8]; return any(inside(p, s).any() for s in S) or inwheel(np.concatenate([np.linspace(s[0], s[1], 12) for s in S]), a).any()
def rest(lean, a, most=math.radians(13), h=math.radians(.04)):
    """Turns on clockwise from a until something stops it; first back a little if the ruby pushes it back."""
    S = stones(lean); a0 = a
    while hit(a, S): a += h
    while a > a0 - most and not hit(a - h, S): a -= h
    return a


if __name__ == '__main__':
    PH = np.radians(np.arange(-40, 40.01, .25)); a = 0.
    S = stones(BANK)
    while hit(a, S): a -= math.radians(.1)
    a = rest(BANK, a); first = a; out = []; drop = []
    for s in (1, -1):
        row = [a]
        for phi in PH[1:]:
            goal = rest(fork(s * phi), row[-1]); v = 0 if len(row) < 2 else row[-1] - row[-2]; free = math.radians(.45); row.append(max(goal, min(row[-1], row[-1] + v) - free) if goal < row[-1] else goal)     # let go, it gathers speed
        out.append(-np.degrees(np.array(row) - row[0]) / 12); drop.append(-math.degrees(row[-1] - row[0])); a = row[-1]
    print('turn at a tick and at a tock %.2f %.2f degrees (12 each); pushed back at first by %.2f' % (*drop, -12 * min(o.min() for o in out))); out[1] = out[1] + (drop[0] / 12 - 1); print('from the ruby to the next', [(int(np.degrees(p)), round(float(e), 2), round(float(o), 2)) for p, e, o in zip(PH[::16], out[0][::16], out[1][::16])])
    turn = math.radians(LINE - 90); np.savez(sys.argv[1], phi=PH, even=out[0], odd=out[1], base=-math.degrees(first + turn) / 12)
    try: import cv2
    except ImportError: sys.exit()
    L = []
    for s, row in ((1, out[0]), (-1, out[1])):
        for deg in (-30, -14, 0, 14, 22, 30):
            k = int(np.argmin(abs(PH - math.radians(deg)))); w = first - math.radians(12) * (row[k] + (s < 0)); im = np.zeros((520, 640, 3), 'u1') + 18; T = lambda p: ((np.asarray(p) * [1, -1] * 175 + (320, 640)) * 16).astype(int); cv2.fillPoly(im, [T(rot(CW, w))], (150, 170, 190), cv2.LINE_AA, 4); [cv2.fillPoly(im, [T(q)], (70, 40, 220), cv2.LINE_AA, 4) for q in stones(fork(s * PH[k]))]; cv2.putText(im, '%s %d' % ('tick' if s > 0 else 'tock', deg), (8, 24), 0, .7, (0, 255, 255), 1); L.append(im)
    cv2.imwrite(sys.argv[1].replace('escape.npz', 't.jpg'), np.vstack([np.hstack(L[:6]), np.hstack(L[6:])]))
