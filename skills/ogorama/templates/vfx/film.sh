#!/usr/bin/env bash
# film.sh sample | take <video> | track | things [first last] | look 9,40,70 | water | wet [first last] | clay [first last] | render | finish <name> | split <name> [voice.wav]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src; mkdir -p cache out
B="${BLENDER:-}"; if [ -z "$B" ]; then for p in "$(command -v blender || true)" "/c/Program Files/Blender Foundation/"*/blender.exe /Applications/Blender.app/Contents/MacOS/Blender; do if [ -x "$p" ]; then B="$p"; fi; done; fi
PY="$(command -v python3 || command -v python)"; if ! "$PY" -c 1 2>/dev/null; then PY=python; fi
need() { command -v ffmpeg > /dev/null || { echo "this step needs ffmpeg" >&2; exit 1; }; }
blend() { [ -n "$B" ] || { echo "no Blender found: set BLENDER to its path" >&2; exit 1; }; "$B" -b --factory-startup "$@" > cache/last.log 2>&1 || { tail -20 cache/last.log >&2; exit 1; }; if grep -qE "^(Traceback|Error: Python)" cache/last.log; then tail -20 cache/last.log >&2; exit 1; fi; grep -E "^DONE" cache/last.log || true; }
get() { "$PY" -c "import shot as S; print($1)" | tr -d '\r'; }
many() { # many <script> <first> <last>: a few processes side by side
  local n="${JOBS:-$(( $(nproc 2>/dev/null || sysctl -n hw.ncpu) / 2 ))}" a="$2" b="$3" pids=() i; n=$((n < 1 ? 1 : n > b - a + 1 ? b - a + 1 : n)); for ((i = 0; i < n; i++)); do THREADS=2 "$PY" "$1" $((a + (b - a + 1) * i / n)) $((a + (b - a + 1) * (i + 1) / n - ${4:-1})) > "cache/part$i.log" 2>&1 & pids+=($!); done
  for i in "${!pids[@]}"; do wait "${pids[$i]}" || { tail -5 "cache/part$i.log" >&2; exit 1; }; done; }
pack() { # pack <folder> <sound> <out>: sound to -15 LUFS, colours marked as what they are
  local m; m="$(ffmpeg -hide_banner -i "$2" -af loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | "$PY" -c "import json,sys; s=sys.stdin.read(); d=json.loads(s[s.rindex('{'):s.rindex('}')+1]); print('measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}'.format(**d))" | tr -d '\r')"
  ffmpeg -v error -y -framerate "$(get S.FPS)" -i "$1/%04d.png" -i "$2" -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p" -af "loudnorm=I=-15:TP=-1.5:LRA=11:$m" -ar 48000 -c:v libx264 -preset slow -crf 16 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -shortest -movflags +faststart "$3"; echo "$3"; }
case "${1:-}" in
  sample) need; "$PY" src/sample.py cache/sample.mp4; "$PY" src/take.py cache/sample.mp4 ;;
  take) need; "$PY" src/take.py "$2" ;;
  track) rm -f cache/held.npy; "$PY" src/track.py; "$PY" src/space.py ;;
  things) "$PY" src/space.py; if [ "$(get 'len(S.TRAVEL)')" != 0 ]; then blend -P src/things.py -- "${2:-1}" "${3:-$(get S.END)}"; fi ;;
  look) "$PY" src/comp.py only ${2//,/ }; "$PY" -c "
import cv2, sys, numpy as np
L = [cv2.imread(f'frames/{int(f):04d}.png') for f in sys.argv[1].split(',')]; h = min(900, L[0].shape[0]); cv2.imwrite('out/look.jpg', np.hstack([cv2.resize(l, (round(l.shape[1] * h / l.shape[0]), h), interpolation=cv2.INTER_AREA) for l in L]), [1, 92])" "$2"; echo out/look.jpg ;;
  water) [ "$(get 'S.WATER is not None')" = True ] || { echo "WATER is None in src/shot.py" >&2; exit 1; }; "$PY" src/space.py; rm -rf wet clay; blend -P src/water.py ;;
  wet) "$PY" src/comp.py only "$(get "S.WATER['start']")" > /dev/null; STEADY=1 many src/comp.py "$(get "S.WATER['start']")" "$(get S.END)"; blend -P src/wet.py -- "${2:-1}" "${3:-$(get S.END)}" 1 ;;
  clay) blend -P src/wet.py -- "${2:-1}" "${3:-$(get S.END)}" 1 clay ;;
  render) "$PY" src/comp.py only 1; many src/comp.py 1 "$(get S.END)" ;;
  finish) need; "$PY" src/sound.py cache/mix.wav; pack frames cache/mix.wav "out/${2:-film}.mp4" ;;
  split) need; BARE=1 many src/comp.py 1 "$(get S.LAST)"; if [ "$(get 'S.WATER is not None')" = True ]; then a="$(get "min(S.WATER['start'] + 38, S.END)")"; rm -rf clay; blend -P src/wet.py -- "$a" "$(get "min($a + int(3.2 * S.FPS * .7) + 1, S.END)")" 1 clay; fi
    rm -rf split; mkdir split; many src/split.py 0 "$("$PY" -c 'import split; print(split.TOTAL - 1)' | tr -d '\r')" 0; [ -e cache/mix.wav ] || "$PY" src/sound.py cache/mix.wav; "$PY" src/mix.py cache/split.wav ${3:+"$3"}; pack split cache/split.wav "out/${2:-split}.mp4" ;;
  *) sed -n 2p "${BASH_SOURCE[0]}"; exit 2 ;;
esac
