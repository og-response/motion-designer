"""What the eye would trip over, measured on finished frames: flicker, jumps, the seam. FRAMES=folder python check.py"""
import os, sys, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from clock import *
D = os.environ.get('FRAMES', 'frames'); L = [i for i in range(N) if os.path.exists(f'{D}/{i:04d}.png')]; T = {i: cv2.resize(cv2.imread(f'{D}/{i:04d}.png'), (108, 192), interpolation=cv2.INTER_AREA).astype('f4') for i in L}; m = np.array([T[i].mean() for i in L]); cuts = {int(s[1] * BEAT) for s in SHOTS}
print('frames', len(L), 'light by beat', [round(float(m[L.index(i)])) for i in range(0, N, BEAT) if i in T])
e = [(abs(2 * m[k] - m[k - 1] - m[k + 1]), L[k]) for k in range(1, len(L) - 1) if L[k] not in cuts and L[k] + 1 not in cuts]; print('FLICKER worst %s' % [(f, round(float(v), 2), shot(f / BEAT)[1]) for v, f in sorted(e, reverse=True)[:8]])
j = [(float(np.abs(T[i] - T[i - 1]).mean()), i) for i in L if i - 1 in T and i not in cuts]; print('JUMP worst %s' % [(f, round(v, 1), shot(f / BEAT)[1]) for v, f in sorted(j, reverse=True)[:8]])
if 0 in T and N - 1 in T: print('SEAM %.2f, a usual step there %.2f' % (np.abs(T[0] - T[N - 1]).mean(), np.abs(T[1] - T[0]).mean()))
