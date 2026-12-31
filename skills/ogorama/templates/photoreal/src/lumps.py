"""Snow shaken off the edges of the body by every blip. From the third shot on, and for all that the tyres throw, see spray.py. python lumps.py <out dir>"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from timing import *
FX, RX, SUB = 1.45, -1.40, 3
def feed(r, t):
    x0 = float(way(t)); o = []; f = 1 / SUB
    j = max(0., float(rev(t) - rev(t - .10))) * (t > FIRE)
    if j > .04 and t < 4.9: n = int(2600 * j * f); g = r.choice([-1, 1], n); o.append(np.column_stack([r.uniform(-1.9, 2.1, n) + x0, g * r.uniform(.86, .97, n), r.uniform(.55, .92, n), r.normal(0, .15, n), g * r.uniform(.05, .5, n), r.uniform(-.2, .3, n), .0010 + .0050 * r.random(n) ** 4]))
    return o
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); r = np.random.default_rng(7); L = np.zeros((0, 7)); dt = 1 / FPS / SUB
    for f in range(N):
        for k in range(SUB): L = np.concatenate([L] + feed(r, (f - 1 + (k + 1) / SUB) / FPS)); L[:, 3:6] += (np.array([0, 0, -9.8]) - L[:, 3:6] * (.0015 / np.maximum(L[:, 6:7], .001))) * dt; L[:, :3] += L[:, 3:6] * dt; L = L[(L[:, 2] > .045) & (np.abs(L[:, 1]) < 9)]
        np.save('%s/%04d.npy' % (out, f), L.astype('f4'))
    print('LUMPS OK', len(L))
