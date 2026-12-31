"""The solved air from the side, before any render. side.py <raw dir> <kind> <out.jpg> [how many]"""
import glob, sys
import cv2
import numpy as np

raw, kind, out = sys.argv[1:4]; many = int(sys.argv[4]) if len(sys.argv) > 4 else 12
L = sorted(glob.glob(f'{raw}/{kind}-*.npz'))
if not L: sys.exit(f'no {kind} in {raw}: nothing blows in these frames')
L = [L[i] for i in np.unique(np.linspace(0, len(L) - 1, many).round().astype(int))]; S = []
for p in L:
    z = np.load(p); h = float(z['h']); d = z['d'].astype('f4'); S.append((p[-8:-4], round(float(z['lo'][0]) / h), round(float(z['lo'][2]) / h), 1 - np.exp(-d.sum(1) * h * 9)))   # frame, x, z, how much light it stops
x0 = min(s[1] for s in S); x1 = max(s[1] + s[3].shape[1] for s in S); z0 = min(s[2] for s in S); z1 = max(s[2] + s[3].shape[0] for s in S); k = 480 / (x1 - x0); T = []
for f, x, y, a in S:
    c = np.zeros((z1 - z0, x1 - x0)); c[y - z0:y - z0 + a.shape[0], x - x0:x - x0 + a.shape[1]] = a
    t = cv2.resize((c[::-1] * 235 + 10).astype('u1'), (480, max(24, round((z1 - z0) * k))), interpolation=cv2.INTER_LINEAR); cv2.putText(t, f, (8, 20), 0, .55, 160, 1, cv2.LINE_AA); T.append(t)
T += [T[-1] * 0] * (-len(T) % 4); cv2.imwrite(out, np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]), [1, 92]); print(out)
