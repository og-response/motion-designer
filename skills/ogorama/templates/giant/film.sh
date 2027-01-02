#!/usr/bin/env bash
# film.sh sample | take <video> | solve | beast [frame] | move | look 24,80,140 | render [first last] | finish <name> | split <name> [voice.wav]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src; mkdir -p cache out
B="${BLENDER:-}"; if [ -z "$B" ]; then for p in "$(command -v blender || true)" "/c/Program Files/Blender Foundation/"*/blender.exe /Applications/Blender.app/Contents/MacOS/Blender; do if [ -x "$p" ]; then B="$p"; fi; done; fi
PY="$(command -v python3 || command -v python)"; if ! "$PY" -c 1 2>/dev/null; then PY=python; fi
need() { command -v ffmpeg > /dev/null || { echo "this step needs ffmpeg" >&2; exit 1; }; }
have() { for f in "$@"; do [ -e "$f" ] || { echo "$f is missing: run the step before this one" >&2; exit 1; }; done; }
blend() { local log="cache/blend$$.log"; [ -n "$B" ] || { echo "no Blender found: set BLENDER to its path" >&2; exit 1; }; "$B" -b --factory-startup "$@" > "$log" 2>&1 || { tail -20 "$log" >&2; exit 1; }; if grep -qE "^(Traceback|Error: Python)" "$log"; then tail -20 "$log" >&2; exit 1; fi; grep -E "^DONE" "$log" || true; rm -f "$log"; }
get() { "$PY" -c "import shot as S; print($1)" | tr -d '\r'; }
many() { # many <script> <first> <last> [1 if the last belongs to the next part]: a few processes side by side
  local n="${JOBS:-$(( $(nproc 2>/dev/null || sysctl -n hw.ncpu) / 2 ))}" a="$2" b="$3" pids=() i; n=$((n < 1 ? 1 : n > b - a + 1 ? b - a + 1 : n)); for ((i = 0; i < n; i++)); do THREADS=2 "$PY" "$1" $((a + (b - a + 1) * i / n)) $((a + (b - a + 1) * (i + 1) / n - ${4:-1})) > "cache/part$i.log" 2>&1 & pids+=($!); done
  for i in "${!pids[@]}"; do wait "${pids[$i]}" || { tail -5 "cache/part$i.log" >&2; exit 1; }; done; }
beast() { if [ ! -e cache/beast.blend ] || [ src/beast.py -nt cache/beast.blend ] || [ src/noise3.py -nt cache/beast.blend ]; then blend -P src/beast.py; fi; }
pack() { # pack <folder> <sound> <out>: sound to -15 LUFS, colours marked as what they are
  local m; m="$(ffmpeg -hide_banner -i "$2" -af loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | "$PY" -c "import json,sys; s=sys.stdin.read(); d=json.loads(s[s.rindex('{'):s.rindex('}')+1]); print('measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}'.format(**d))" | tr -d '\r')"
  ffmpeg -v error -y -framerate "$(get S.FPS)" -i "$1/%04d.png" -i "$2" -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p" -af "loudnorm=I=-15:TP=-1.5:LRA=11:$m" -ar 48000 -c:v libx264 -preset slow -crf "${CRF:-17}" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -shortest -movflags +faststart "$3"; echo "$3"; }
side() { "$PY" -c "
import cv2, sys, numpy as np
L = [cv2.imread(f'{sys.argv[1]}/{int(f):04d}.png') for f in sys.argv[2].split(',')]; h = min(1100, L[0].shape[0]); cv2.imwrite('out/look.jpg', np.hstack([cv2.resize(l, (round(l.shape[1] * h / l.shape[0]), h), interpolation=cv2.INTER_AREA) for l in L]), [1, 92])" "$1" "$2"; echo out/look.jpg; }
case "${1:-}" in
  sample) need; rm -rf cache/sample; blend -P src/sample.py; ffmpeg -v error -y -framerate "$(get S.FPS)" -i cache/sample/%04d.png -vf "noise=alls=5:allf=t" -pix_fmt yuv420p -crf 15 cache/sample.mp4; "$PY" src/take.py cache/sample.mp4 ;;
  take) need; rm -f cache/camera.json cache/truth.json; "$PY" src/take.py "$2" ;;
  solve) have plate/0001.png; "$PY" src/solve.py; if [ -e cache/truth.json ]; then "$PY" src/solve.py check; fi; "$PY" src/light.py ;;
  beast) beast; "$PY" src/rig.py; blend -P src/model.py -- "${2:-128}"; echo "out/model" ;;
  move) beast; "$PY" src/rig.py; "$PY" src/ice.py; "$PY" src/spray.py ;;
  look) have cache/camera.json cache/sea.npy; for f in ${2//,/ }; do blend -P src/scene.py -- "$f" "$f" 1 48 > /dev/null; done; "$PY" src/comp.py only "$2"; side frames "$2" ;;
  render) have cache/camera.json cache/sea.npy; blend -P src/scene.py -- "${2:-1}" "${3:-$(get S.LAST)}" 1 "${SAMPLES:-96}" ;;
  finish) need; many src/comp.py 1 "$(get S.LAST)"; "$PY" src/sound.py cache/mix.wav; pack frames cache/mix.wav "out/${2:-film}.mp4" ;;
  split) need; have frames/0001.png cache/mix.wav; "$PY" src/split.py layers | tr -d '\r' | while read -r name a b; do LAYER="$name" blend -P src/scene.py -- "$a" "$b" 1 32 < /dev/null; done
    rm -rf split; mkdir split; many src/split.py 0 "$("$PY" -c 'import split; print(split.TOTAL - 1)' | tr -d '\r')" 0; "$PY" src/mix.py cache/split.wav ${3:+"$3"}; pack split cache/split.wav "out/${2:-split}.mp4" ;;
  *) sed -n 2p "${BASH_SOURCE[0]}"; exit 2 ;;
esac
