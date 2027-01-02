#!/usr/bin/env bash
set -euo pipefail
if [ $# -lt 1 ]; then echo "usage: new_film.sh <dir> [mobile|desktop|story|blank|letters|blender|reel|street|photoreal|vfx|giant|overlay|cover]" >&2; exit 2; fi
dir="$1"
kind="${2:-mobile}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
shown="$(cygpath -m "$here" 2>/dev/null || echo "$here")"            # a path that every shell on Windows understands
case "$kind" in
  mobile | desktop | story | blank | letters | blender | reel | street | photoreal | vfx | giant | overlay | cover) ;;
  *) echo "kind must be mobile, desktop, story, blank, letters, blender, reel, street, photoreal, vfx, giant, overlay or cover, not $kind" >&2; exit 2 ;;
esac
if [ -d "$dir/src" ] && [ -n "$(ls -A "$dir/src")" ]; then
  echo "$dir/src is not empty; not overwriting it" >&2
  exit 1
fi
if [ "$kind" = photoreal ]; then                                    # a kit of its own: Blender draws every pixel, no page
  mkdir -p "$dir"
  cp -R "$here/../templates/photoreal/." "$dir/"
  printf 'assets/\ncache/\nframes/\nclay2/\nout/\ncloud.ipynb\n' > "$dir/.gitignore"
  echo "photoreal film started in $dir. Next: python $dir/assets.py list, then bash $dir/film.sh car"
  exit 0
fi
if [ "$kind" = vfx ]; then                                          # new things in real footage: no page either
  mkdir -p "$dir"
  cp -R "$here/../templates/vfx/." "$dir/"
  printf 'plate/\ncache/\nthings/\nbase/\nbare/\nwet/\nclay/\nframes/\nsplit/\nfilm/\nout/\n*.[mM][oO][vV]\n*.[mM][pP]4\n*.[mM]4[vV]\n*.[mM][kK][vV]\n*.[wW][eE][bB][mM]\n*.[aA][vV][iI]\n' > "$dir/.gitignore"
  echo "vfx shot started in $dir. Next: bash $dir/film.sh take <video>, or film.sh sample to try it without one"
  exit 0
fi
if [ "$kind" = giant ]; then                                        # a creature that breaks out of the ground of real footage
  mkdir -p "$dir/src"
  cp -R "$here/../templates/giant/." "$dir/"
  for f in take chip mix; do cp "$here/../templates/vfx/src/$f.py" "$dir/src/"; done
  printf 'plate/\ncache/\ncg/\nlayers/\nframes/\nsplit/\nout/\n*.[mM][oO][vV]\n*.[mM][pP]4\n*.[mM]4[vV]\n*.[mM][kK][vV]\n*.[wW][eE][bB][mM]\n*.[aA][vV][iI]\n' > "$dir/.gitignore"
  echo "giant shot started in $dir. Next: bash $dir/film.sh take <video>, or film.sh sample to try it without one"
  exit 0
fi
mkdir -p "$dir/src" "$dir/audio" "$dir/out" "$dir/dist"
cp -R "$here/../templates/shared/." "$dir/src/"
case "$kind" in blender | reel | street) threed=1 ;; *) threed= ;; esac
if [ -n "$threed" ]; then                                          # the 3D kit, with the phone at hand; finished scenes go on top
  cp -R "$here/../templates/blender/." "$dir/src/"
  cp "$here/../templates/mobile/device.js" "$dir/src/"
fi
cp -R "$here/../templates/$kind/." "$dir/src/"
printf 'out/\naudio/source/\n' > "$dir/.gitignore"
echo "$kind film started in $dir/src. Open $dir/src/index.html in Chrome, or run: node $shown/check.mjs $dir/src/index.html"
if [ -n "$threed" ]; then
  printf 'frames/\ndraft/\ncache/\n' >> "$dir/.gitignore"
  echo "its shots are $dir/src/blender/shots.py; see them move: node $shown/blender.mjs draft $dir"
fi
