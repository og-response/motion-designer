#!/usr/bin/env bash
# film.sh scene | check | look 42,71 [scale] [samples] | draft | render [first:last] [samples] | sheet <folder> <frames> | finish <name>
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1; mkdir -p cache out
B="${BLENDER:-}"; if [ -z "$B" ]; then for p in "$(command -v blender || true)" "/c/Program Files/Blender Foundation/"*/blender.exe /Applications/Blender.app/Contents/MacOS/Blender; do if [ -x "$p" ]; then B="$p"; fi; done; fi
[ -n "$B" ] || { echo "no Blender found: set BLENDER to its path" >&2; exit 1; }
PY="$(command -v python3 || command -v python)"; if ! "$PY" -c 1 2>/dev/null; then PY=python; fi
blend() { "$B" -b --disable-autoexec "$@" > cache/last.log 2>&1 || { tail -20 cache/last.log >&2; exit 1; }; if grep -qE "^(Traceback|Error: Python)" cache/last.log; then tail -20 cache/last.log >&2; exit 1; fi; grep -E "^frame|^DONE|saved|^NEAREST|^BEAT" cache/last.log | tail -40 || true; }
N="$(cd src && "$PY" -B -c 'import beat; print(beat.N)' | tr -d '\r')"
sheet() { FRAMES="$1" "$PY" src/sheet.py "$2" "$3"; }
case "${1:-}" in
  scene) [ -e cache/tex/height.png ] || "$PY" src/textures.py cache/tex; "$PY" src/screen.py cache/tex/screen.png "$(sed -n "s/^BRAND.* = '\([^']*\)'.*/\1/p" src/station.py)"; blend --factory-startup -P src/station.py -- save ;;
  check) "$PY" src/fly.py; blend cache/station.blend -P src/clear.py ;;
  look) rm -rf cache/look; blend cache/station.blend -P src/station.py -- frames "$2," "${3:-.5}" "${4:-40}" cache/look; sheet cache/look "$2" out/look.jpg ;;
  draft) rm -rf cache/draft; blend cache/station.blend -P src/station.py -- frames "0:$N" .25 12 cache/draft; "$PY" src/sound.py out/sound.wav; FRAMES=cache/draft "$PY" src/grade.py film out/sound.wav out/draft.mp4; echo out/draft.mp4 ;;
  render) blend cache/station.blend -P src/station.py -- frames "${2:-0:$N}" 1. "${3:-128}" frames ;;
  sheet) sheet "$2" "$3" out/look.jpg ;;
  finish) command -v ffmpeg > /dev/null || { echo "finish needs ffmpeg" >&2; exit 1; }; "$PY" src/sound.py out/sound.wav; "$PY" src/grade.py film out/sound.wav "out/${2:-film}.mp4"; echo "out/${2:-film}.mp4" ;;
  *) sed -n 2p "${BASH_SOURCE[0]}"; exit 2 ;;
esac
