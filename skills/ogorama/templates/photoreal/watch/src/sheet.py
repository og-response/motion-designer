"""Finished frames side by side, each with its beat. FRAMES=folder python sheet.py 42,71 | 0:336 | 0:336:7 <out.jpg>"""
import sys, os, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import grade; from clock import BEAT
from concurrent.futures import ThreadPoolExecutor
a = sys.argv[1]; ix = list(range(*map(int, a.split(':')))) if ':' in a else [int(q) for q in a.split(',') if q]; ix = [i for i in ix if os.path.exists('%s/%04d.png' % (grade.SRC, i))]
if not ix: sys.exit('none of these frames is in ' + grade.SRC)
c = len(ix) if len(ix) < 5 else min(12, (len(ix) + 1) // 2); w = min(620, 2480 // c) // 2 * 2


def one(i): b = cv2.resize(grade.frame(i), (w, w * 16 // 9), interpolation=cv2.INTER_AREA); cv2.putText(b, '%.2f' % (i / BEAT), (6, 20), 0, .5, (0, 255, 255), 1); return b


with ThreadPoolExecutor(8) as e: L = list(e.map(one, ix))
L += [np.zeros_like(L[0])] * (-len(L) % c); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(L[k:k + c]) for k in range(0, len(L), c)]), [1, 91]); print(sys.argv[2])
