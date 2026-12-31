"""Finish: tone, glow round the lamps, the edge of a wide lens, sharpening, a little grain.
python grade.py still <frame> <out.png> | python grade.py film <sound.wav> <out.mp4> [times round] ; FRAMES=dir to grade another folder"""
import sys, os, subprocess, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from beat import *
SRC = os.environ.get('FRAMES', os.path.join(HERE, '..', 'frames')); W, H = 1080, 1920; rng = np.random.default_rng(4)
NOISE = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype('f4'), (0, 0), .65) for _ in range(7)]
x = np.array([0, .015, .06, .16, .34, .55, .75, .90, 1.]); y = np.array([.004, .012, .055, .162, .372, .625, .838, .955, 1.]); CURVE = np.interp(np.linspace(0, 1, 4096), x, y).astype('f4')
yy, xx = np.mgrid[0:H, 0:W].astype('f4'); rad = np.sqrt(((xx - W / 2) / (H / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2); VIG = (1 - .26 * np.clip(rad, 0, 1.2) ** 2.4)[..., None]
SPLIT = [((xx - W / 2) * k + W / 2, (yy - H / 2) * k + H / 2) for k in (1.0011, 1., .9989)]                     # blue, green and red part a little towards the edge


def real(a, i):
    w = np.array([.114, .587, .299], 'f4'); l = np.clip(a @ w, .002, 1)[..., None]; c = CURVE[(l * 4095).astype('i4')]; a = .25 * CURVE[(np.clip(a, 0, 1) * 4095).astype('i4')] + .75 * a * (c / l)     # mostly on the light, so the pink stays pink
    l = (a @ w)[..., None]; dark = np.clip(1 - l / .30, 0, 1) ** 1.5; a = l + (a - l) * 1.12; a = a * (1 + dark * np.array([.10, .01, -.06], 'f4'))                                                       # cool in the shade, richer colour
    s = cv2.resize(np.clip(a, 0, 1.5), (W // 4, H // 4), interpolation=cv2.INTER_AREA); h = np.clip(s - .80, 0, 1) * 1.6; sat = s.max(2, keepdims=True) - s.min(2, keepdims=True); h = h + s * np.clip(sat - .42, 0, 1) * .75; g = cv2.GaussianBlur(h, (0, 0), 3) * .22 + cv2.GaussianBlur(h, (0, 0), 12) * .17 + cv2.GaussianBlur(h, (0, 0), 46) * .16; a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC), 0, 1))
    a = np.stack([cv2.remap(a[..., k], *SPLIT[k], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for k in range(3)], -1); a = a + (a - cv2.GaussianBlur(a, (0, 0), 1.1)) * .45; a = a * VIG; l = a.mean(2, keepdims=True); return a + NOISE[i % 7][..., None] * (.007 + .010 * np.clip(1 - 2 * l, 0, 1))


def frame(i):
    a = cv2.imread(f'{SRC}/{i % N:04d}.png', -1); a = a[..., :3].astype('f4') / (65535 if a.dtype == np.uint16 else 255); a = a if a.shape[1] == W else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC); return (np.clip(real(a, i), 0, 1) * 255 + .5).astype('u1')


if __name__ == '__main__':
    if sys.argv[1] == 'still': cv2.imwrite(sys.argv[3], frame(int(sys.argv[2])))
    else:
        from concurrent.futures import ThreadPoolExecutor
        turns = int(sys.argv[4]) if len(sys.argv) > 4 else 1; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-stream_loop', str(turns - 1), '-i', sys.argv[2], '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '17M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '320k', '-t', f'{turns * N / FPS:.4f}', '-movflags', '+faststart', sys.argv[3]], stdin=subprocess.PIPE)
        cv2.setNumThreads(2)
        with ThreadPoolExecutor(8) as e:
            for k in range(0, N * turns, 24): [p.stdin.write(b_.tobytes()) for b_ in e.map(frame, range(k, min(k + 24, N * turns)))]
        p.stdin.close(); print('FILM', p.wait())
