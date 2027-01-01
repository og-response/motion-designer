#!/usr/bin/env bash
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
json=0
[ "${1:-}" = "--json" ] && json=1
rows=()
missing_required=()

add() {
  rows+=("$1|$2|$3|$4|$5")
  if [ "$2" != ok ] && [ "$4" = required ]; then missing_required+=("$1"); fi
}

if has node; then
  v=$(node -p 'process.versions.node')
  if [ "${v%%.*}" -ge 22 ]; then add node ok "$v" required "headless Chrome driver, renders, checks"
  else add node old "$v" required "Node 22 or newer (built-in WebSocket and fetch)"; fi
else
  add node missing "" required "headless Chrome driver, renders, checks (Node 22+)"
fi

chrome=""
if has node; then
  chrome=$(node "$here/cdp.mjs" where 2>/dev/null || true)
fi
if [ -n "$chrome" ]; then add chrome ok "${chrome%%|*}" required "draws every frame: ${chrome#*|}"
else add chrome missing "" required "draws every frame (Chrome, Chromium or Chrome for Testing)"; fi

if [ -n "$python" ]; then
  as=""; [ "$python" = python3 ] || as="; here it is called $python"
  add python3 ok "$("$python" -c 'import platform; print(platform.python_version())' | tr -d '\r')" required "music analysis, cuts, voiceover, single-file build$as"
else
  add python3 missing "" required "music analysis, cuts, voiceover, single-file build (Python 3.9+)"
fi

for tool in codex agy; do
  what="pictures through ChatGPT"; [ "$tool" = agy ] && what="pictures through Gemini"
  if has "$tool"; then add "$tool" ok "installed" optional "$what"; else add "$tool" missing "" optional "$what (or make them in the browser)"; fi
done

if [ "$(uname -s)" = Darwin ]; then
  if has swift; then add swift ok "$(swift --version 2>&1 | head -1 | sed -E 's/.*version ([0-9.]+).*/\1/')" optional "SF Symbols, cutting a subject out of a picture"
  else add swift missing "" optional "SF Symbols, cutting a subject out of a picture"; fi
  if has say; then add say ok "macOS" optional "voiceover drafts"; else add say missing "" optional "voiceover drafts"; fi
fi

blender=""
if has node; then blender=$(node "$here/blender.mjs" where 2>/dev/null | sed -n 's/^\(.*\)  \([0-9.]*\)$/\2|\1/p'); fi
if [ -z "$blender" ]; then add blender missing "" optional "films modelled and moved in 3D (about 0.9 GB)"
elif [ "${blender%%.*}" -ge 5 ]; then add blender ok "${blender%%|*}" optional "films modelled and moved in 3D: ${blender#*|}"
else add blender old "${blender%%|*}" optional "films modelled and moved in 3D (Blender 5 or newer)"; fi

tts="$(setting TTS_PYTHON)"; tts="${tts:-$(venv_python "$home/chatterbox")}"
if [ -x "$tts" ]; then add chatterbox ok "installed" optional "natural voiceover: $tts"
else add chatterbox missing "" optional "natural voiceover (local, about 4 GB)"; fi

kokoro="$(setting KOKORO_PYTHON)"; kokoro="${kokoro:-$(venv_python "$home/kokoro")}"
if [ -x "$kokoro" ]; then add kokoro ok "installed" optional "light voiceover: $kokoro"
else add kokoro missing "" optional "light voiceover, preset voices (local, about 0.6 GB)"; fi

band="${OGORAMA_BLOOD_SOUND:-}"; [ -f "$band" ] || band="$home/blood-sound/lab"; [ -f "$band.exe" ] && band="$band.exe"
if [ -x "$band" ]; then add blood-sound ok "installed" optional "music and noises from modelled instruments (band.mjs): $band"
else add blood-sound missing "" optional "music and noises from modelled instruments (band.mjs; downloads 150 MB, keeps 25); score.mjs needs nothing"; fi

ace="$(setting ACESTEP)"; ace="${ace:-$home/ACE-Step-1.5}"; server="$(setting ACESTEP_URL)"
if [ -n "$server" ]; then
  if curl -fsS -m 5 "$server/health" >/dev/null 2>&1; then add acestep ok "server" optional "original music on $server"
  else add acestep missing "" optional "original music: no answer from $server"; fi
elif [ -x "$(venv_python "$ace/.venv")" ] && [ -d "$ace/checkpoints/acestep-v15-turbo" ]; then add acestep ok "installed" optional "original music: $ace"
else add acestep missing "" optional "recorded-sounding music, made locally (about 11 GB); score.mjs needs nothing"; fi

if [ "$json" = 1 ]; then
  printf '['
  for i in "${!rows[@]}"; do
    IFS='|' read -r name status version need what <<< "${rows[$i]}"
    fix=""
    [ "$status" != ok ] && [[ "$name" != codex && "$name" != agy ]] && fix="bash $here/install.sh $name"
    [ "$i" -gt 0 ] && printf ','
    what="${what//\\//}"
    printf '{"name":"%s","status":"%s","version":"%s","need":"%s","for":"%s","install":"%s"}' "$name" "$status" "$version" "$need" "$what" "$fix"
  done
  printf ']\n'
else
  echo "ogorama doctor"
  for row in "${rows[@]}"; do
    IFS='|' read -r name status version need what <<< "$row"
    mark="✓"; [ "$status" != ok ] && mark="✗"
    line=$(printf '  %s %-11s %-12s %-16s %s' "$mark" "$name" "$need" "${version:0:16}" "$what")
    [ "$status" != ok ] && [ "$need" = required ] && line="$line  →  ask, then: bash $here/install.sh $name"
    echo "$line"
  done
  if [ ${#missing_required[@]} -eq 0 ]; then echo "everything required is here"
  else echo "missing (required): ${missing_required[*]}"; fi
fi
[ ${#missing_required[@]} -eq 0 ]
