"""The photographs this kit stands on: a snowy wood all around (HDRI), snow, bark, mud and one fir. Free for any use (CC0), from Poly Haven.
python assets.py list    what would be fetched and how big it is: show this to the user and wait for a yes
python assets.py list fir | get fir    only one of them (the day needs nothing but the fir)
python assets.py get     fetch what is missing, check it, and make the small copies of the sky"""
import json, os, sys, hashlib, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); TO = os.path.join(HERE, 'assets'); UA = {'User-Agent': 'asset-lister'}
def info(k): return json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + k, headers=UA), timeout=60))
def wanted():
    for k in ('snow_02', 'bark_brown_02', 'brown_mud_leaves_01'):
        d = info(k)
        for m in ('Diffuse', 'nor_gl', 'Rough', 'Displacement'): f = d[m]['4k']['jpg']; yield f, f'{k}/{os.path.basename(f["url"])}'
    f = info('fir_sapling_medium')['blend']['2k']['blend']; yield f, 'fir/' + os.path.basename(f['url'])
    for n, i in f['include'].items():
        if '..' in n or os.path.isabs(n): raise SystemExit('refusing a path that leaves the folder: ' + n)
        yield i, 'fir/' + n
    f = info('snowy_forest_path_01')['hdri']['16k']['hdr']; yield f, 'forest/' + os.path.basename(f['url'])
def main(what, only=()):
    all_ = [w for w in wanted() if not only or w[1].split('/')[0] in only]; print('%d files, %.0f MB, from polyhaven.com (CC0)' % (len(all_), sum(f['size'] for f, _ in all_) / 1e6))
    if what != 'get': [print('%8.1f MB  %s' % (f['size'] / 1e6, n)) for f, n in all_]; return
    for f, n in all_:
        p = os.path.join(TO, *n.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and os.path.getsize(p) == f['size']: print('have', n); continue
        h = hashlib.md5()
        with urllib.request.urlopen(urllib.request.Request(f['url'], headers=UA), timeout=120) as r, open(p + '.part', 'wb') as o:
            while b := r.read(1 << 20): o.write(b); h.update(b)
        if h.hexdigest() != f['md5']: os.remove(p + '.part'); raise SystemExit('damaged on the way: ' + n)
        os.replace(p + '.part', p); print('got', n, flush=True)
    if only and 'forest' not in only: return
    os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(1 << 34); import cv2
    big = None
    for name, w in (('forest_8k', 8192), ('forest_4k', 4096)):
        p = os.path.join(TO, 'forest', name + '.hdr')
        if os.path.exists(p): continue
        if big is None: big = cv2.imread(os.path.join(TO, 'forest', 'snowy_forest_path_01_16k.hdr'), cv2.IMREAD_UNCHANGED)
        cv2.imwrite(p, cv2.resize(big, (w, w // 2), interpolation=cv2.INTER_AREA)); print('made', name)
main(sys.argv[1] if len(sys.argv) > 1 else 'list', sys.argv[2:])
