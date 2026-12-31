"""Writes cloud.ipynb: this film's own source in a notebook that builds the scene and renders it on a rented card (Colab and the like).
python cloud.py <first:end> [cards]      cards: "RTX PRO 6000, L4" stops at once on any other card, "" takes whatever comes
What it does on the machine: fetches Blender and the photographs, adds the ray-tracing library if the container lacks it, builds, renders, shows three frames, zips them, lets the machine go."""
import ast, base64, io, json, os, sys, textwrap, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); FR = sys.argv[1]; CARDS = sys.argv[2] if len(sys.argv) > 2 else 'RTX PRO 6000, L4'; z = io.BytesIO()
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as f:
    for n in sorted(os.listdir(HERE + '/src')):
        if n.endswith('.py'): f.write(f'{HERE}/src/{n}', f'src/{n}')
    for n in ('assets.py', 'film.sh', 'cache/letters.npz'):
        if os.path.exists(f'{HERE}/{n}'): f.write(f'{HERE}/{n}', n)
SRC = '\n'.join(textwrap.wrap(base64.b64encode(z.getvalue()).decode(), 4000))
def md(s): return {'cell_type': 'markdown', 'metadata': {}, 'source': s.splitlines(True)}
def code(title, s): s = '#@title ' + title + '\n' + s.strip('\n') + '\n'; ast.parse(s); return {'cell_type': 'code', 'execution_count': None, 'metadata': {'cellView': 'form'}, 'outputs': [], 'source': s.splitlines(True)}
C = [md('# Render on a rented card\n\nRuntime, Change runtime type: a card with ray-tracing cores (G4 is the fast one, L4 works; A100 and H100 have none and are slower). Then Run all. The machine lets itself go at the end.'),
code('1. Settings', f'''
FRAMES = '{FR}'  #@param {{type:"string"}}
CARDS = '{CARDS}'  #@param {{type:"string"}}
STOP_AT_THE_END = True  #@param {{type:"boolean"}}
import os, subprocess, time, hashlib
START = time.time(); F = '/content/film'; OUT = F + '/frames'
def sh(c, **k): return subprocess.run(c, shell=True, capture_output=True, text=True, **k)
def let_go():
    from google.colab import runtime
    time.sleep(4); runtime.unassign()
CARD = sh('nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader').stdout.strip(); print(CARD or 'NO CARD', '|', sh('nproc').stdout.strip(), 'CPU')
if CARDS and not any(q.strip() in CARD for q in CARDS.split(',')): print('Not the card asked for: letting the machine go'); let_go(); raise SystemExit
'''),
code('2. Blender', """
T = time.time(); V = '5.2.1'; SUM = 'a31f524fa99a527d3d52b7f5aaa68c34e1a19d5a1c9473f79c5cc610fd5b10e9'; B = f'/content/blender-{V}-linux-x64/blender'
if not os.path.exists(B):
    sh('apt-get -qq update; apt-get -qq install -y libxi6 libxkbcommon0 libsm6 libgl1 libegl1 libxxf86vm1 libxfixes3 libxrender1')
    sh(f'curl -sSfL -o /content/b.tar.xz https://download.blender.org/release/Blender{V[:3]}/blender-{V}-linux-x64.tar.xz', check=True)
    assert hashlib.sha256(open('/content/b.tar.xz', 'rb').read()).hexdigest() == SUM, 'the Blender archive is damaged'
    sh('tar -xJf /content/b.tar.xz -C /content', check=True)
print(sh(f'{B} --version').stdout.split('\\n')[0], '| %.0f s' % (time.time() - T))
"""),
code('3. Ray tracing (OptiX)', """
# It belongs to the driver, and a container often comes without it. Then take the same libraries from the official package of exactly this driver version.
T = time.time(); LIB = '/usr/lib/x86_64-linux-gnu'
def has(): return sh('ldconfig -p | grep -q libnvoptix.so.1').returncode == 0
if not has():
    v = sh('nvidia-smi --query-gpu=driver_version --format=csv,noheader').stdout.split('\\n')[0].strip()
    for u in (f'tesla/{v}', f'XFree86/Linux-x86_64/{v}'):
        if sh(f'curl -sSfL -o /content/d.run https://us.download.nvidia.com/{u}/NVIDIA-Linux-x86_64-{v}.run').returncode == 0: break
    if os.path.exists('/content/d.run') and sh('rm -rf /content/drv; sh /content/d.run -x --target /content/drv').returncode == 0:
        os.makedirs('/usr/share/nvidia', exist_ok=True)
        sh(f'cd /content/drv && for l in libnvoptix.so.{v} libnvidia-rtcore.so.{v} libnvidia-ptxjitcompiler.so.{v}; do [ -e {LIB}/$l ] || cp $l {LIB}/; done; cp -n nvoptix.bin /usr/share/nvidia/; ln -sf libnvoptix.so.{v} {LIB}/libnvoptix.so.1; ldconfig')
print('OptiX is on' if has() else 'no OptiX: slower, through CUDA', '| %.0f s' % (time.time() - T))
"""),
code('4. Build the scene', '''
import base64, io, zipfile, sys
SRC = """
''' + SRC + '''
"""
zipfile.ZipFile(io.BytesIO(base64.b64decode(SRC))).extractall(F); os.environ['BLENDER'] = B
def step(name, c):
    t = time.time(); r = sh(f'cd {F} && ' + c); print(name, '| %.0f s' % (time.time() - t), '' if not r.returncode else '| FAILED\\n' + (r.stdout + r.stderr)[-3000:], flush=True); assert not r.returncode
if not os.path.exists(F + '/cache/wood-fast.blend'): step('photographs', f'{sys.executable} assets.py get'); step('hero', 'bash film.sh car'); step('wood', 'bash film.sh scene'); step('air', f'bash film.sh air {FRAMES}')
'''),
code('5. Render', """
OK = False; tail = []; T = time.time(); p = subprocess.Popen(f'cd {F} && {B} -b --disable-autoexec cache/wood-fast.blend -P src/wood.py -- frames {FRAMES} 1. 72 frames', shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for l in p.stdout:
    tail = (tail + [l])[-40:]
    if l.startswith(('CARD', 'frame', 'DONE')) or 'rror' in l: print(l.rstrip(), flush=True); OK = OK or l.startswith('DONE')
p.wait()
if not OK: print(''.join(tail))
print('render %.1f min, %.1f min since the start' % ((time.time() - T) / 60, (time.time() - START) / 60))
"""),
code('6. Look, take the frames, let the machine go', """
import cv2, glob, numpy as np
from IPython.display import Image, display
from google.colab import files
L = sorted(glob.glob(OUT + '/*.png')); print(len(L), 'frames')
S = [L[int(i)] for i in np.linspace(0, len(L) - 1, min(3, len(L)))] if L else []
if S: display(Image(cv2.imencode('.jpg', np.hstack([cv2.resize(cv2.imread(q), (405, 720), interpolation=cv2.INTER_AREA) for q in S]), [1, 88])[1].tobytes()))
if OK and len(L) > 40: sh(f'cd {OUT} && zip -0 -q /content/frames.zip *.png'); files.download('/content/frames.zip'); STOP_AT_THE_END = False; print('Let the machine go by hand once frames.zip has arrived')
if STOP_AT_THE_END and OK: let_go()
""")]
p = os.path.join(HERE, 'cloud.ipynb'); json.dump({'nbformat': 4, 'nbformat_minor': 0, 'metadata': {'colab': {'name': 'cloud.ipynb', 'provenance': [], 'gpuType': 'G4'}, 'accelerator': 'GPU', 'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'language_info': {'name': 'python'}}, 'cells': C}, open(p, 'w', encoding='utf8'), ensure_ascii=False, indent=1); print(p, os.path.getsize(p) // 1024, 'KB')
