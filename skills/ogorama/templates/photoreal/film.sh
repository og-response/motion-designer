#!/usr/bin/env bash
# film.sh walk | night | day | watch | coffee | car | scene | flow rear 60:106 | air [first:last] | look 90,180 [scale] [samples] | shape 90 | render [first:last] [samples] | finish <name> | cloud first:last
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1; mkdir -p cache out
B="${BLENDER:-}"; if [ -z "$B" ]; then for p in "$(command -v blender || true)" "/c/Program Files/Blender Foundation/"*/blender.exe /Applications/Blender.app/Contents/MacOS/Blender; do if [ -x "$p" ]; then B="$p"; fi; done; fi
[ -n "$B" ] || { echo "no Blender found: set BLENDER to its path" >&2; exit 1; }
PY="$(command -v python3 || command -v python)"; if ! "$PY" -c 1 2>/dev/null; then PY=python; fi
blend() { "$B" -b --disable-autoexec "$@" > cache/last.log 2>&1 || { tail -20 cache/last.log >&2; exit 1; }; if grep -qE "^(Traceback|Error: Python)" cache/last.log; then tail -20 cache/last.log >&2; exit 1; fi; grep -E "^frame|^DONE|saved|clay done|^OK|^VDB|^baked" cache/last.log | tail -40 || true; }
read -r N CUT <<< "$(cd src && "$PY" -B -c 'import timing as t; print(t.N, getattr(t, "CUT", 0))' | tr -d '\r')"
AIR="$(grep -c "'Steam '" src/shot.py || true)"
case "${1:-}" in
  walk) [ ! -e cache/wood.blend ] || { echo "a film is already built here: start the walk in a fresh copy" >&2; exit 1; }; cp walk/*.py src/; echo "src/ is now a walk around a standing car" ;;
  night) [ ! -e cache/wood.blend ] || { echo "a film is already built here: start the night in a fresh copy" >&2; exit 1; }; cp night/src/*.py src/; cp night/film.sh film.sh; echo "film.sh and src/ are now a night flight round a standing car. Next: bash film.sh scene"; exit 0 ;;
  day) [ ! -e cache/wood.blend ] || { echo "a film is already built here: start the day in a fresh copy" >&2; exit 1; }; cp day/src/*.py src/; cp day/film.sh film.sh; echo "film.sh and src/ are now a day of a house by a lake. Next: bash film.sh scene"; exit 0 ;;
  watch) [ ! -e cache/wood.blend ] || { echo "a film is already built here: start the watch in a fresh copy" >&2; exit 1; }; cp watch/src/*.py src/; cp watch/film.sh film.sh; echo "film.sh and src/ are now a watch, put together and running. Next: bash film.sh scene"; exit 0 ;;
  coffee) [ ! -e cache/wood.blend ] || { echo "a film is already built here: start the coffee in a fresh copy" >&2; exit 1; }; cp coffee/src/*.py src/; cp coffee/film.sh film.sh; echo "film.sh and src/ are now an espresso, from the beans to the cup. Next: bash film.sh scene"; exit 0 ;;
  car) blend -P src/makecar.py -- "${2:-1.}" ;;
  scene) blend -P src/wood.py -- save; blend cache/wood.blend -P src/bake.py -- cache/wood-fast.blend ;;
  flow) rm -rf cache/flow; "$PY" src/fluid.py "$2" cache/flow ${3:-} | tail -1; "$PY" src/side.py cache/flow "$2" out/flow.jpg ;;
  air) [ "$AIR" != 0 ] || { echo "this film has no steam"; exit 0; }
    "$PY" src/lumps.py cache/lumps; blend cache/wood-fast.blend -P src/groundmap.py; "$PY" src/spray.py cache/spray ${2:-} | tail -1; for k in rear over run; do "$PY" src/fluid.py "$k" cache/raw ${2:-} | tail -1; done
    blend --factory-startup -P src/vdb.py -- cache/raw cache/steam ;;
  look) rm -rf cache/look; blend cache/wood-fast.blend -P src/wood.py -- frames "$2," "${3:-.5}" "${4:-48}" cache/look
    "$PY" -c "
import cv2, glob, numpy as np
L = [cv2.imread(p) for p in sorted(glob.glob('cache/look/*.png'))]; h = min(900, L[0].shape[0]); cv2.imwrite('out/look.jpg', np.hstack([cv2.resize(l, (round(l.shape[1] * h / l.shape[0]), h), interpolation=cv2.INTER_AREA) for l in L]), [1, 92])"; echo out/look.jpg ;;
  shape) blend cache/wood-fast.blend -P src/wood.py -- clay "$2," ;;
  render) blend cache/wood-fast.blend -P src/wood.py -- frames "${2:-$CUT:$N}" 1. "${3:-72}" frames; if [ "$CUT" != 0 ]; then blend cache/wood-fast.blend -P src/wood.py -- clay "0:$CUT"; fi ;;
  finish) command -v ffmpeg > /dev/null || { echo "finish needs ffmpeg" >&2; exit 1; }; "$PY" src/sound.py out/sound.wav; "$PY" src/grade.py film out/sound.wav "out/${2:-film}.mp4"; echo "out/${2:-film}.mp4" ;;
  cloud) "$PY" cloud.py "$2" ;;
  *) sed -n 2p "${BASH_SOURCE[0]}"; exit 2 ;;
esac
