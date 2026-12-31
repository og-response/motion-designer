"""Finish: what a phone does to a picture (tone, bloom, sharpening, a little noise), the hook over the grey model, and the cut.
python grade.py still <png> <out> | python grade.py film <sound.wav> <out.mp4>"""
import sys, os, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, HERE); from timing import FPS, N, CUT
rng = np.random.default_rng(4); NOISE = [cv2.GaussianBlur(rng.normal(0, 1, (1920, 1080)).astype('f4'), (0, 0), .7) for _ in range(6)]
x = np.array([0, .02, .10, .25, .45, .65, .80, .92, 1.]); y = np.array([.004, .014, .072, .215, .455, .705, .862, .955, 1.]); CURVE = np.interp(np.linspace(0, 1, 4096), x, y).astype('f4')
yy, xx = np.mgrid[0:1920, 0:1080].astype('f4'); VIG = 1 - .16 * np.clip((((xx - 540) / 760) ** 2 + ((yy - 960) / 1250) ** 2), 0, 1.4)[..., None] ** 1.3

def real(a, i=0):
    a = a.astype('f4') / 255; a = CURVE[(np.clip(a * 1.03, 0, 1) * 4095).astype('i4')]; l = (a @ np.array([.114, .587, .299], 'f4'))[..., None]; a = l + (a - l) * np.array([.56, .80, 1.0], 'f4')                      # blue shadows calm down, red lights stay
    s = cv2.resize(a, (270, 480), interpolation=cv2.INTER_AREA); h = np.clip(s - .80, 0, 1) * 1.6; red = np.clip(s[..., 2:] - s[..., :1] - .35, 0, 1); h = h + red * np.array([.10, .16, .9], 'f4'); g = cv2.GaussianBlur(h, (0, 0), 5) * .30 + cv2.GaussianBlur(h, (0, 0), 20) * .22; a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(cv2.resize(g, (1080, 1920)), 0, 1))
    a = a + (a - cv2.GaussianBlur(a, (0, 0), 1.3)) * .55; a = a * VIG; l = a.mean(2, keepdims=True); a = a + NOISE[i % 6][..., None] * (.007 + .010 * (1 - np.clip(l, 0, 1))); return (np.clip(a, 0, 1) * 255 + .5).astype('u1')

def font(size, bold=900):
    """The heaviest plain face this machine has: Segoe on Windows, Avenir or Helvetica on a Mac, DejaVu or Liberation elsewhere."""
    for p in (['C:/Windows/Fonts/seguibl.ttf'] if bold > 800 else []) + ['C:/Windows/Fonts/segoeuib.ttf', '/System/Library/Fonts/Avenir Next.ttc', '/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def words(text, size, y, sub=None):
    im = Image.new('RGBA', (1080, 1920)); d = ImageDraw.Draw(im); f = font(size)
    for k, t in enumerate(text.split('\n')):
        w = d.textlength(t, font=f); d.text(((1080 - w) / 2, y + k * size * 1.08), t, font=f, fill=(255, 255, 255, 255))
    a = np.asarray(im).astype('f4') / 255; sh = cv2.GaussianBlur(a[..., 3], (0, 0), 14)[..., None] * .55; return a[..., 2::-1], a[..., 3:], sh

HOOK = words('“Blender always\nlooks fake.”', 112, 330)
def put(a, t, k):
    c, m, s = t; a = a.astype('f4') / 255; e = min(1, k / 7); e = 1 - (1 - e) ** 3; z = .90 + .10 * e; M = cv2.getRotationMatrix2D((540, 440), 0, z); m = cv2.warpAffine(m, M, (1080, 1920))[..., None] * e; s = cv2.warpAffine(s, M, (1080, 1920))[..., None] * e; a = a * (1 - s); a = a * (1 - m) + m; return (np.clip(a, 0, 1) * 255 + .5).astype('u1')

def frame(i):
    if i < CUT: return put(cv2.imread(f'{ROOT}/clay2/{i:04d}.png'), HOOK, i + 1)
    a = real(cv2.imread(f'{ROOT}/frames2/{i:04d}.png'), i); f = i - CUT; return a if f > 3 else np.clip(a.astype('f4') + (255 - a) * [.55, .30, .14, .05][f], 0, 255).astype('u1')

if sys.argv[1] == 'still': cv2.imwrite(sys.argv[3], real(cv2.imread(sys.argv[2])), [1, 94])
else:
    from concurrent.futures import ThreadPoolExecutor
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', sys.argv[2], '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '12M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[3]], stdin=subprocess.PIPE)
    with ThreadPoolExecutor(6) as e:
        for a in range(0, N, 24):
            for im in e.map(frame, range(a, min(N, a + 24))): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); print('done', p.returncode)
