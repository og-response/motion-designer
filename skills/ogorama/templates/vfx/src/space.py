"""Where everything is in every frame of the film, the held end included."""
import json, os
import cv2, numpy as np
import shot as S

_t = np.load("cache/track.npz"); Q = {k: _t[k].copy() for k in _t.files}; STEADY = bool(os.environ.get("STEADY"))
move = lambda h, p: cv2.perspectiveTransform(np.float64(p).reshape(1, -1, 2), np.float64(h))[0]


def smooth(q, s=1.):
    """Takes the tremble out of a track, not the hand."""
    k = np.exp(-.5 * (np.arange(-3, 4) / s) ** 2); k /= k.sum(); p = np.pad(q.reshape(len(q), -1), ((3, 3), (0, 0)), mode="reflect", reflect_type="odd"); return np.stack([np.convolve(c, k, "valid") for c in p.T], 1).reshape(q.shape)


Q = {k: smooth(q) for k, q in Q.items()}; N = len(next(iter(Q.values()))); _lead = Q[S.PICTURE or next(iter(Q))]
_v = (_lead[-1] - _lead[max(N - 7, 0)]).mean(0) / min(6, N - 1)


def drift(f):
    """After the last filmed frame the hand slows down and goes on breathing."""
    if f <= N or STEADY: return np.zeros(2)
    t = (f - N) / S.FPS; s = np.sin(t * 1.15); return _v * S.FPS * 1.1 * (1 - np.exp(-t / 1.1)) + np.array([7 * s * abs(s), 5 * (1 - np.cos(t * .9))]) * min(t, 1)


def quad(name, f): return Q[name][int(np.clip(f, 1, N)) - 1] + drift(f)
def unit(name, f, between=0.):
    """From (0..1, 0..1) on the plane to pixels. between: that much of the way back to the frame before, for blur."""
    q = quad(name, f) * (1 - between) + quad(name, max(f - 1, 1)) * between; return cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(q))


def aspect(name):
    q = Q[name][min(S.PLANES[name]["at"], N) - 1]; return float(np.hypot(*(q[1] - q[0])) / np.hypot(*(q[3] - q[0])))


def travellers(f):
    """Each thing on its way: centre and width in pixels, turns in radians, how far it is open. Both ends move with the camera, so the path does."""
    out = {}
    for i, t in enumerate(S.TRAVEL):
        if not t["leave"] <= f <= t["land"]: continue
        e = (f - t["leave"]) / (t["land"] - t["leave"]); s = e ** 2 / (e ** 2 + (1 - e) ** 1.4); g = np.sin(np.pi * e); hero = t is max(S.TRAVEL, key=lambda x: x["size"][1])
        a, b = move(unit(t["a"], f), [t["p"]])[0], move(unit(t["b"], f), [t["q"]])[0]; p = a * (1 - s) + b * s + np.array(t["arc"]) * g ** 1.5; k = np.clip((e - .12) / .8, 0, 1); k = k * k * (3 - 2 * k); z = t["size"]
        out[i] = dict(p=p.tolist(), size=float(z[0] * (1 - s) + z[2] * s + (z[1] - z[0]) * g ** 1.7), roll=float(g * .55 * np.sin(i * 2.1 + e * 5)), pitch=float(g * .6 * np.sin(i * 1.3 + e * 6)), yaw=float(g * .75 * np.sin(e * 7) if hero else 2 * np.pi * k * (1 if i % 2 else -1)), open=float(g ** .7 * (.95 if hero else .55)))
    return out


if __name__ == "__main__":
    os.makedirs("cache", exist_ok=True); json.dump({f: travellers(f) for f in range(1, S.END + 1) if travellers(f)}, open("cache/travel.json", "w")); print("TRAVEL", len(S.TRAVEL), "things")
    if S.WATER and S.PICTURE:                                           # where the water comes over, in the resting frame
        q = Q[S.PICTURE][-1]; json.dump(dict(sill=float(q[2:, 1].mean()), left=float(max(q[3, 0], -S.W * .3)), right=float(min(q[2, 0], S.W * 1.9))), open("cache/sill.json", "w"))
