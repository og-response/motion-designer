#!/usr/bin/env bash
# film.sh scene | tick | check [folder] | look 40,300 [scale] [samples] | draft | render [first:last] [samples] | sheet <folder> <frames> | finish <name>
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1; mkdir -p cache out
B="${BLENDER:-}"; if [ -z "$B" ]; then for p in "$(command -v blender || true)" "/c/Program Files/Blender Foundation/"*/blender.exe /Applications/Blender.app/Contents/MacOS/Blender; do if [ -x "$p" ]; then B="$p"; fi; done; fi
[ -n "$B" ] || { echo "no Blender found: set BLENDER to its path" >&2; exit 1; }
PY="$(command -v python3 || command -v python)"; if ! "$PY" -c 1 2>/dev/null; then PY=python; fi
blend() { "$B" -b --disable-autoexec "$@" > cache/last.log 2>&1 || { tail -20 cache/last.log >&2; exit 1; }; if grep -qE "^(Traceback|Error: Python)" cache/last.log; then tail -20 cache/last.log >&2; exit 1; fi; grep -E "^frame|^DONE|saved" cache/last.log | tail -40 || true; }
N="$(cd src && "$PY" -B -c 'import clock; print(clock.N)' | tr -d '\r')"
sheet() { FRAMES="$1" "$PY" src/sheet.py "$2" "$3"; }
shoot() { blend cache/watch.blend -P src/shoot.py -- "$@"; }
case "${1:-}" in
  scene) [ -e cache/tex/stripes.png ] || "$PY" src/textures.py cache/tex; "$PY" src/shapes.py cache/shapes.npz > /dev/null; "$PY" src/escape.py cache/escape.npz | head -1; blend --factory-startup -P src/watch.py ;;
  tick) "$PY" src/escape.py cache/escape.npz; cp cache/t.jpg out/look.jpg; echo out/look.jpg ;;
  check) FRAMES="${2:-frames}" "$PY" src/check.py ;;
  look) rm -rf cache/look; shoot frames "$2," "${3:-.4}" "${4:-48}" cache/look; sheet cache/look "$2" out/look.jpg ;;
  draft) rm -rf cache/draft; shoot frames "0:$N" .3 40 cache/draft; "$PY" src/sound.py out/sound.wav; FRAMES=cache/draft "$PY" src/grade.py film out/sound.wav out/draft.mp4; echo out/draft.mp4 ;;
  render) shoot frames "${2:-0:$N}" 1. "${3:-160}" frames ;;
  sheet) sheet "$2" "$3" out/look.jpg ;;
  finish) command -v ffmpeg > /dev/null || { echo "finish needs ffmpeg" >&2; exit 1; }; "$PY" src/sound.py out/sound.wav; "$PY" src/grade.py film out/sound.wav "out/${2:-film}.mp4"; echo "out/${2:-film}.mp4" ;;
  *) sed -n 2p "${BASH_SOURCE[0]}"; exit 2 ;;
esac
