"""Finish: a soft tone, glow round the brightest places, sharpening, a little grain, the words at the end.
python grade.py still <frame> <out.png> | python grade.py film <sound.wav> <out.mp4> [times round] ; FRAMES=dir to grade another folder"""
import sys, os, subprocess, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from bars import *
SRC = os.environ.get('FRAMES', os.path.join(HERE, '..', 'frames')); W, H = 1080, 1920; rng = np.random.default_rng(4)
NOISE = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype('f4'), (0, 0), .65) for _ in range(7)]
x = np.array([0, .015, .06, .16, .34, .55, .75, .90, 1.]); y = np.array([.008, .018, .056, .152, .345, .580, .785, .920, 1.]); CURVE = np.interp(np.linspace(0, 1, 4096), x, y).astype('f4')
yy, xx = np.mgrid[0:H, 0:W].astype('f4'); rad = np.sqrt(((xx - W / 2) / (H / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2); VIG = (1 - .16 * np.clip(rad, 0, 1.2) ** 2.4)[..., None]
SPLIT = [((xx - W / 2) * k + W / 2, (yy - H / 2) * k + H / 2) for k in (1.0006, 1., .9994)]                     # blue, green and red part a little towards the edge


def real(a, i):
    w = np.array([.114, .587, .299], 'f4'); l = np.clip(a @ w, .002, 1)[..., None]; c = CURVE[(l * 4095).astype('i4')]; a = .25 * CURVE[(np.clip(a, 0, 1) * 4095).astype('i4')] + .75 * a * (c / l)     # mostly on the light, so colours stay
    l = (a @ w)[..., None]; dark = np.clip(1 - l / .30, 0, 1) ** 1.5; a = l + (a - l) * 1.10; a = a * (1 + dark * np.array([.05, .01, -.03], 'f4'))                                                       # a little cool in the shade
    s = cv2.resize(np.clip(a, 0, 1.5), (W // 4, H // 4), interpolation=cv2.INTER_AREA); h = np.clip(s - .86, 0, 1) * 2.0; g = cv2.GaussianBlur(h, (0, 0), 3) * .22 + cv2.GaussianBlur(h, (0, 0), 12) * .17 + cv2.GaussianBlur(h, (0, 0), 46) * .16; a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC), 0, 1))
    a = np.stack([cv2.remap(a[..., k], *SPLIT[k], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for k in range(3)], -1); a = a + (a - cv2.GaussianBlur(a, (0, 0), 1.1)) * .45; a = a * VIG; l = a.mean(2, keepdims=True); return a + NOISE[i % 7][..., None] * (.005 + .008 * np.clip(1 - 2 * l, 0, 1))


def words():
    """The last words as a soft white sheet each."""
    from PIL import Image, ImageDraw, ImageFont
    def face(names, size):
        for q in names:
            try: return ImageFont.truetype(q, size)
            except OSError: pass
        return ImageFont.load_default(size)
    out = []
    for body, names, size, y, gap in ((HOOK, ('georgia.ttf', 'Georgia.ttf', 'DejaVuSerif.ttf'), 132, .185, 0), (LAST, ('segoeui.ttf', 'Arial.ttf', 'DejaVuSans.ttf'), 46, .262, 5)):
        im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); f = face(names, size); wide = sum(d.textlength(c, f) + gap for c in body) - gap; x = (W - wide) / 2
        for c in body: d.text((x, y * H), c, 255, f, anchor='ls'); x += d.textlength(c, f) + gap
        out.append(np.asarray(im, 'f4') / 255)
    return out
HOOK, LAST, WORDS = 'Nine bars.', 'Good morning.', None


def frame(i):
    a = cv2.imread(f'{SRC}/{i % N:04d}.png', -1); a = a[..., :3].astype('f4') / (65535 if a.dtype == np.uint16 else 255); a = a if a.shape[1] == W else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC); a = real(a, i); b = i / BEAT - 32
    if b > .7:
        global WORDS; WORDS = WORDS or words(); veil = np.clip(1 - yy / (H * .46), 0, 1)[..., None] ** .8 * .42 * float(ease((b - .6) / .9)); a = a * (1 - veil)
        for w, at in zip(WORDS, (1., 2.)): k = float(ease((b - at + .12) / .5)); a = a * (1 - .5 * k * cv2.GaussianBlur(w, (0, 0), 14)[..., None]) if k > 0 else a; a = a + (np.array([.90, .965, 1.], 'f4') - a) * (w * k)[..., None]
    return (np.clip(a, 0, 1) * 255 + .5).astype('u1')


if __name__ == '__main__':
    if sys.argv[1] == 'still': cv2.imwrite(sys.argv[3], frame(int(sys.argv[2])))
    else:
        from concurrent.futures import ThreadPoolExecutor
        turns = int(sys.argv[4]) if len(sys.argv) > 4 else 1; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-stream_loop', str(turns - 1), '-i', sys.argv[2], '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '13M', '-bufsize', '18M', '-c:a', 'aac', '-b:a', '320k', '-t', f'{turns * N / FPS:.4f}', '-movflags', '+faststart', sys.argv[3]], stdin=subprocess.PIPE)
        cv2.setNumThreads(2)
        with ThreadPoolExecutor(8) as e:
            for k in range(0, N * turns, 24): [p.stdin.write(b_.tobytes()) for b_ in e.map(frame, range(k, min(k + 24, N * turns)))]
        p.stdin.close(); print('FILM', p.wait())
