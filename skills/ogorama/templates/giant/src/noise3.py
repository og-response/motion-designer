"""Noise for many points at once."""
import numpy as np

_r = np.random.default_rng(11); _L = _r.uniform(-1, 1, (64, 64, 64)).astype(np.float32); _J = _r.uniform(.1, .9, (64, 64, 64, 3)).astype(np.float32)


def value(p):
    i = np.floor(p).astype(np.int32); f = np.float32(p - i); f = f * f * f * (f * (f * 6 - 15) + 10); i &= 63; j = (i + 1) & 63; x, y, z = f.T; out = 0
    for a, wx in ((i, 1 - x), (j, x)):
        for b, wy in ((i, 1 - y), (j, y)): out = out + wx * wy * (_L[a[:, 0], b[:, 1], i[:, 2]] * (1 - z) + _L[a[:, 0], b[:, 1], j[:, 2]] * z)
    return out


def fbm(p, n=5, rough=.5, ridged=False):
    out, a, s = 0, 1., 0.
    for k in range(n): v = value(p * 2.03 ** k + 17.3 * k); out = out + a * ((1 - 2 * np.abs(v)) if ridged else v); s += a; a *= rough
    return out / s


def cells(p):
    """To the nearest seed, and how much further the next one is: bumps and the seams between them."""
    i = np.floor(p).astype(np.int32); f = np.float32(p - i); a = np.full(len(p), 9., np.float32); b = a.copy()
    for d in np.ndindex(3, 3, 3): o = np.array(d) - 1; k = (i + o) & 63; r = ((_J[k[:, 0], k[:, 1], k[:, 2]] + o - f) ** 2).sum(1); b = np.where(r < a, a, np.minimum(b, r)); a = np.minimum(a, r)
    return np.sqrt(a), np.sqrt(b) - np.sqrt(a)
