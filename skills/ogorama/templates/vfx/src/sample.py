"""sample.py out.mp4: footage to try the kit on: a dark room, a laptop, a lit picture on the wall, a hand that turns. Also cache/truth.npz."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
import shot as S

W, H, N = S.W, S.H, S.LAST; R = np.random.default_rng(2); os.makedirs("cache", exist_ok=True)
move = lambda h, p: cv2.perspectiveTransform(np.float64(p).reshape(1, -1, 2), np.float64(h))[0]
K = np.array([[S.LENS, 0, W / 2], [0, S.LENS, H / 2], [0, 0, 1]])


def turn(f):
    """The camera in frame f against the last frame: it turns to the picture and comes to rest."""
    k = 1 - (f - 1) / (N - 1); k = k ** 2.2 if f > 8 else 1 - (1 - (1 - 7 / (N - 1)) ** 2.2) * (f - 1) / 7; y, p, r = .50 * k, -.235 * k, .03 * k + .004 * np.sin(f * .5)
    cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), np.cos(r), np.sin(r)
    return K @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.linalg.inv(K)


# the room on a big sheet in the last frame's own pixels, moved by OFF
OFF = np.array([2400., 1000.]); BW, BH = 5200, 4200; y, x = np.mgrid[:BH, :BW].astype(np.float32); wall = S.PLANES["wall"]; lap = S.PLANES["screen"]
grey = .020 + .010 * (np.sin(x / 9) > .2) * (x < OFF[0] + 250) + .05 * np.exp(-np.hypot(x - OFF[0] - 900, y - OFF[1] - 350) / 700); noise = cv2.GaussianBlur(R.normal(size=(BH, BW)).astype(np.float32), (0, 0), 5) * .05; room = (grey * (1 + 2 * noise))[..., None] * np.float32((.95, .92, 1.))
def put(sheet, art, quad): h = cv2.getPerspectiveTransform(np.float32([[0, 0], [art.shape[1], 0], [art.shape[1], art.shape[0]], [0, art.shape[0]]]), np.float32(quad)); m = cv2.warpPerspective(np.ones(art.shape[:2], np.float32), h, (BW, BH), flags=cv2.INTER_AREA); return sheet * (1 - m[..., None]) + cv2.warpPerspective(art, h, (BW, BH)) * m[..., None]
pic = np.zeros((720, 1280, 3), np.float32) + (.30, .22, .10)
for _ in range(90): cv2.circle(pic, (int(R.integers(0, 1280)), int(R.integers(0, 720))), int(R.integers(15, 90)), tuple(float(v) for v in R.uniform(.12, .7, 3)), -1, cv2.LINE_AA)
ui = np.zeros((600, 900, 3), np.float32) + (.075, .068, .066); ui[:46] = .16
for u in (.16, .50, .84): cx, cy = int(u * 900), int(.30 * 600); cv2.rectangle(ui, (cx - 58, cy - 44), (cx + 58, cy + 40), (.85, .50, .12), -1); cv2.rectangle(ui, (cx - 58, cy - 26), (cx + 58, cy + 40), (.95, .78, .50), -1); cv2.putText(ui, "folder", (cx - 46, cy + 78), 0, .8, (.8, .8, .8), 2, cv2.LINE_AA)
for _ in range(60): p = (int(R.integers(20, 870)), int(R.integers(330, 580))); cv2.rectangle(ui, p, (p[0] + int(R.integers(6, 26)), p[1] + 5), (.13, .12, .12), -1)
room = put(room, pic, np.float64(wall["quad"]) + OFF); there = move(np.linalg.inv(turn(1)), lap["quad"]); room = put(room, ui, there + OFF)
T = np.array([[1, 0, -OFF[0]], [0, 1, -OFF[1]], [0, 0, 1.]]); truth = dict(screen=[], wall=[])
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(S.FPS), "-i", "-", "-pix_fmt", "yuv420p", "-crf", "12", sys.argv[1]], stdin=subprocess.PIPE)
def shoot(f):
    a = np.zeros((H, W, 3), np.float32); r = np.random.default_rng(f)
    for s in (0., .17, .33, .5): a += cv2.warpPerspective(room, turn(max(f - s, 1)) @ T, (W, H)) / 4
    return np.uint8(np.clip(a + r.standard_normal(a.shape, np.float32) * .0012, 0, 1) ** (1 / 2.2) * 255).tobytes()
with ThreadPoolExecutor(6) as pool:
    for f, a in enumerate(pool.map(shoot, range(1, N + 1)), 1): ff.stdin.write(a); g = turn(max(f - .25, 1)); truth["wall"].append(move(g, wall["quad"])); truth["screen"].append(move(g, there))
ff.stdin.close(); ff.wait(); np.savez("cache/truth.npz", **truth); print("SAMPLE", N, "frames:", sys.argv[1])
