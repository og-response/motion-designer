"""take.py video: the footage as plate/0001.png and on, in ordinary colour, and what there is to know about it."""
import json, os, subprocess, sys
import cv2, numpy as np
import shot as S

video = sys.argv[1]
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", video], capture_output=True, text=True, check=True).stdout)["streams"][0]
# a phone films in HDR; cut down to 8 bits as it is, it comes out grey
hdr = info.get("color_transfer") in ("arib-std-b67", "smpte2084")
tone = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=full," if hdr else ""
os.makedirs("plate", exist_ok=True); os.makedirs("out", exist_ok=True); os.makedirs("cache", exist_ok=True)
for old in os.listdir("plate"): os.remove(os.path.join("plate", old))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-map", "0:v:0", "-vf", f"{tone}fps={S.FPS},scale={S.W}:{S.H}:force_original_aspect_ratio=increase,crop={S.W}:{S.H},format=rgb24", "plate/%04d.png"], check=True)
for old in ("cache/held.npy", "cache/room.wav"):
    if os.path.exists(old): os.remove(old)
subprocess.run(["ffmpeg", "-v", "quiet", "-y", "-i", video, "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", "cache/room.wav"])     # no sound in it: no file
names = sorted(os.listdir("plate")); small = []; said = []
for n in names:
    a = cv2.imread("plate/" + n); small.append(cv2.resize(a, (270, round(270 * S.H / S.W)), interpolation=cv2.INTER_AREA))
g = [np.float32(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)) for a in small]; k = S.W / 270
sharp = [cv2.Laplacian(a, cv2.CV_32F).var() for a in g]; step = [0] + [float(np.hypot(*cv2.phaseCorrelate(a, b)[0])) * k for a, b in zip(g, g[1:])]
jump = [0] + [float(np.abs(b - a).mean()) for a, b in zip(g, g[1:])]
print(f"TAKE {len(names)} frames at {S.FPS}, {info['width']}x{info['height']}{', HDR' if hdr else ''}")
print("fastest: frame", int(np.argmax(step)) + 1, f"{max(step):.0f} px a frame; softest: frame", int(np.argmin(sharp)) + 1, "; sharpest:", int(np.argmax(sharp)) + 1)
for i in range(2, len(jump)):
    if jump[i] > 2.5 * max(jump[i - 1], 1) and jump[i] > 6: print("something changes at once in frame", i + 1)
pick = np.unique(np.linspace(0, len(names) - 1, 12).round().astype(int)); cells = [cv2.putText(small[i].copy(), str(i + 1), (10, 34), 0, 1, (90, 255, 120), 2, cv2.LINE_AA) for i in pick]
cells += [np.zeros_like(cells[0])] * (-len(cells) % 6)
cv2.imwrite("out/take.jpg", np.vstack([np.hstack(cells[i:i + 6]) for i in range(0, len(cells), 6)])); print("out/take.jpg")
