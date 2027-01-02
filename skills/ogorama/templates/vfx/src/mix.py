"""mix.py out.wav [voice]: the breakdown's sound: the film's own under the film, a thud on every step, one voice over the steps."""
import sys
import numpy as np
from scipy.io import wavfile
import split as C
from sound import SR, bp, file

L = int(C.TOTAL / C.fps * SR); out = np.zeros((2, L)); R = np.random.default_rng(1); film = wavfile.read("cache/mix.wav")[1].T.astype(float); at = {p[0]: int(s * SR) for p, s in zip(C.PARTS, C.STARTS)}; out += bp(R.standard_normal(L), 90, 260) * .012
def lay(x, i, g=1.): m = min(x.shape[-1], L - i); out[:, i:i + m] += x[..., :m] * g
lay(film, at["film"])
for name in list(at)[2:]: k = np.arange(int(.5 * SR)) / SR; lay(np.sin(2 * np.pi * (58 * k + 5 * (1 - np.exp(-k * 30)))) * np.exp(-k * 9), at[name], .4)
if len(sys.argv) > 2:
    v = file(sys.argv[2]) * .15
    if at["track"] + len(v) > L: sys.exit(f"the voice takes {len(v) / SR:.1f} s, the steps {(L - at['track']) / SR:.1f} s")
    lay(v, at["track"])
wavfile.write(sys.argv[1], SR, np.float32(np.tanh(out.T)))
