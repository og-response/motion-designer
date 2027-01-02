"""What the footage says about its own light: cache/light.json. How strong and what colour the sun and the sky are, and what is seen in a mirror."""
import json, os
import cv2, numpy as np
import shot as S
from solve import Camera

lin = lambda a: np.float32(a / 255.) ** 2.2


def main():
    cam = Camera(); f, x, y = S.WHITE; a = lin(cv2.imread(f"plate/{f:04d}.png"))[..., ::-1]; white = np.percentile(a[y - 40:y + 40, x - 60:x + 60].reshape(-1, 3), 70, 0); el = np.radians(S.SUN[1])
    # the frame's colours by how high they stand: the sky's own, and the ground's for what looks down
    v, u = np.mgrid[20:S.H - 20:24, 20:S.W - 20:24]; r = np.c_[(u.ravel() - S.W / 2) / cam.lens, (v.ravel() - S.H / 2) / cam.lens, np.ones(u.size)] @ cam.R[f - 1]; up = np.degrees(np.arcsin(r[:, 2] / np.linalg.norm(r, axis=1))); c = a[v.ravel(), u.ravel()]; rows = []
    for h in range(-90, 91, 5): w = np.exp(-.5 * ((up - np.clip(h, up.min() + 2, up.max() - 2)) / 4) ** 2); rows.append((c * w[:, None]).sum(0) / w.sum())
    rows = np.array(rows); e = np.radians(np.arange(-90, 91, 5)); k = np.cos(e) * np.maximum(np.sin(e), 0); sky = np.pi * (rows * k[:, None]).sum(0) / k.sum(); need = white * np.pi / .82; sun = np.maximum(need - sky, need * .25) / np.sin(el)
    os.makedirs("cache", exist_ok=True); json.dump(dict(rows=rows.tolist(), sky=sky.tolist(), sun=sun.tolist(), flat=(sky + sun * np.sin(el)).tolist()), open("cache/light.json", "w")); print("LIGHT sun", sun.round(2), "sky", sky.round(2))


if __name__ == "__main__": main()
