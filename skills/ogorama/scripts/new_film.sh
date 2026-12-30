#!/usr/bin/env bash
set -euo pipefail
if [ $# -lt 1 ]; then echo "usage: new_film.sh <dir> [mobile|desktop|story|blank|blender|reel|overlay|cover]" >&2; exit 2; fi
dir="$1"
kind="${2:-mobile}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "$kind" in
  mobile | desktop | story | blank | blender | reel | overlay | cover) ;;
  *) echo "kind must be mobile, desktop, story, blank, blender, reel, overlay or cover, not $kind" >&2; exit 2 ;;
esac
if [ -d "$dir/src" ] && [ -n "$(ls -A "$dir/src")" ]; then
  echo "$dir/src is not empty; not overwriting it" >&2
  exit 1
fi
mkdir -p "$dir/src" "$dir/audio" "$dir/out" "$dir/dist"
cp -R "$here/../templates/shared/." "$dir/src/"
if [ "$kind" = reel ]; then cp -R "$here/../templates/blender/." "$dir/src/"; fi
cp -R "$here/../templates/$kind/." "$dir/src/"
printf 'out/\naudio/source/\n' > "$dir/.gitignore"
echo "$kind film started in $dir/src. Open $dir/src/index.html in Chrome, or run: node $here/check.mjs $dir/src/index.html"
if [ "$kind" = blender ] || [ "$kind" = reel ]; then
  printf 'frames/\ndraft/\ncache/\n' >> "$dir/.gitignore"
  echo "its shots are $dir/src/blender/shots.py; see them move: node $here/blender.mjs draft $dir"
fi
