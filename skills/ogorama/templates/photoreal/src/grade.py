"""Finish: tone, glow round the lamps, sharpening, a little grain, two lines of text, and the powder that hits the lens at the end.
python grade.py still <frame no> <out.jpg> | python grade.py film <sound.wav> <out.mp4> [first:last]"""
import sys, os, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); SRC = os.environ.get('FRAMES', os.path.join(ROOT, 'frames')); sys.path.insert(0, HERE); from timing import *
rng = np.random.default_rng(4); NOISE = [cv2.GaussianBlur(rng.normal(0, 1, (1920, 1080)).astype('f4'), (0, 0), .7) for _ in range(6)]
x = np.array([0, .02, .10, .25, .45, .65, .80, .92, 1.]); y = np.array([.003, .012, .080, .245, .485, .715, .865, .955, 1.]); CURVE = np.interp(np.linspace(0, 1, 4096), x, y).astype('f4')
yy, xx = np.mgrid[0:1920, 0:1080].astype('f4'); VIG = 1 - .20 * np.clip((((xx - 540) / 760) ** 2 + ((yy - 960) / 1250) ** 2), 0, 1.4)[..., None] ** 1.3
CLOUD = sum(cv2.resize(rng.random((a * 2, a)).astype('f4'), (1080, 1920), interpolation=cv2.INTER_CUBIC) * w for a, w in ((4, .5), (9, .3), (22, .2)))


def real(a, i=0):
    a = a.astype('f4') / 255; w = np.array([.114, .587, .299], 'f4'); a = np.clip(a * 1.06, 0, 1); l = np.clip(a @ w, .004, 1)[..., None]; a = .2 * CURVE[(a * 4095).astype('i4')] + .8 * a * (CURVE[(l * 4095).astype('i4')] / l)   # mostly on the light: channel by channel an orange turns red
    l = (a @ w)[..., None]; a = l + (a - l) * np.array([.92, .92, .98], 'f4')
    s = cv2.resize(a, (270, 480), interpolation=cv2.INTER_AREA); h = np.clip(s - .82, 0, 1) * 1.5; red = np.clip(s[..., 2:] - s[..., 1:2] * 1.6 - .52, 0, 1); h = h + red * np.array([.04, .10, .70], 'f4'); g = cv2.GaussianBlur(h, (0, 0), 5) * .30 + cv2.GaussianBlur(h, (0, 0), 22) * .24; a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(cv2.resize(g, (1080, 1920)), 0, 1))
    a = a + (a - cv2.GaussianBlur(a, (0, 0), 1.3)) * .50; a = a * VIG; l = a.mean(2, keepdims=True); return a + NOISE[i % 6][..., None] * (.006 + .010 * (1 - np.clip(l, 0, 1)))


def font(size, bold=900):
    """The heaviest plain face this machine has: Segoe on Windows, Avenir or Helvetica on a Mac, DejaVu or Liberation elsewhere."""
    for p in (['C:/Windows/Fonts/seguibl.ttf'] if bold > 800 else []) + ['C:/Windows/Fonts/segoeuib.ttf', '/System/Library/Fonts/Avenir Next.ttc', '/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def words(lines, y):
    im = Image.new('L', (1080, 1920)); d = ImageDraw.Draw(im)
    for text, size, weight, gap in lines: f = font(size, weight); d.text(((1080 - d.textlength(text, font=f)) / 2, y), text, font=f, fill=255); y += gap
    m = np.asarray(im).astype('f4') / 255; return m[..., None], np.clip(cv2.GaussianBlur(m, (0, 0), 9) * .55 + cv2.GaussianBlur(m, (0, 0), 34) * 1.1, 0, .72)[..., None]
HOOK, LAST = words([('−24°C', 190, 900, 218), ('6 a.m. Everyone’s asleep.', 62, 700, 0)], 290), words([('Good morning.', 128, 900, 0)], 820)


CARD = 33                                                            # the last words stay on for this many frames after the picture


def frame(i):
    a = cv2.imread(f'{SRC}/{min(i, N - 1):04d}.png'); a = a if a.shape[1] == 1080 else cv2.resize(a, (1080, 1920), interpolation=cv2.INTER_CUBIC); a = real(a, i); t = i / FPS
    if i < CUTS[1]: e = np.clip((t - .10) / .30, 0, 1); e = 1 - (1 - e) ** 3; m, s = HOOK; a = a * (1 - s * e); a = a * (1 - m * e) + m * e
    f = i - CUTS[1]
    if 0 <= f < 3: a = a + (1 - a) * np.array([.75, .88, 1.], 'f4') * (.22, .10, .04)[f]
    k = np.clip((t - 11.59) / .30, 0, 1)                             # the rear tyre passes the lens at 11.55, and only then its snow covers the glass, in lumps
    if k > 0: w = np.clip((k * 1.9 - CLOUD) * 2.6, 0, 1)[..., None]; w = np.maximum(w, k ** 3); a = a * (1 - w) + np.array([.965, .945, .925], 'f4') * w; e = np.clip((t - 11.76) / .10, 0, 1); a = a * (1 - LAST[0] * e) + np.array([.13, .09, .07], 'f4') * LAST[0] * e
    return (np.clip(a, 0, 1) * 255 + .5).astype('u1')


if __name__ == '__main__':
    if sys.argv[1] == 'still': cv2.imwrite(sys.argv[3], frame(int(sys.argv[2])), [1, 94])
    else:
        from concurrent.futures import ThreadPoolExecutor
        a, b = [int(q) for q in sys.argv[4].split(':')] if len(sys.argv) > 4 else (0, N + CARD); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-ss', str(a / FPS), '-i', sys.argv[2], '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '14M', '-bufsize', '22M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', sys.argv[3]], stdin=subprocess.PIPE)
        with ThreadPoolExecutor(6) as e:
            for q in range(a, b, 24):
                for im in e.map(frame, range(q, min(b, q + 24))): p.stdin.write(im.tobytes())
        p.stdin.close(); p.wait(); print('FILM', p.returncode)
