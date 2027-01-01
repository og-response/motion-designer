#!/usr/bin/env bash
# blood-sound, the players for band.mjs: fetches a fixed compiler and a fixed revision, builds its one program, keeps only that.
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
dir="$home/blood-sound"; exe=""; [ "$windows" = 1 ] && exe=".exe"
rev=191652396808cd8d49eb4fd3f7093454f90cd577 version=0.0.30
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) file=macos-arm64.tar.gz sum=302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed clang="run: xcode-select --install" ;;
  Linux-x86_64) file=linux-x86_64.tar.gz sum=634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab clang="install clang (16 or newer) and lld with your package manager" ;;
  Linux-aarch64|Linux-arm64) file=linux-arm64.tar.gz sum=db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387 clang="install clang (18 or newer) and lld with your package manager" ;;
  MINGW*-x86_64|MSYS*-x86_64|CYGWIN*-x86_64) file=windows-x86_64.zip sum=cd2afe5aeeb4a63d72cf7800b27bb349a99b069ddbae7592852778dbf9fddbec clang="winget install LLVM.LLVM, and Visual Studio Build Tools with the C++ workload" ;;
  *) echo "blood-sound has no build for $(uname -s) $(uname -m). score.mjs writes music here without it." >&2; exit 1 ;;
esac

cc="${BLOOD_CC:-}"
[ -n "$cc" ] || cc="$(command -v clang || true)"
if [ -z "$cc" ] && [ "$windows" = 1 ]; then
  for c in "/c/Program Files/LLVM/bin/clang.exe" "/c/Program Files"*/"Microsoft Visual Studio"/*/*/VC/Tools/Llvm/x64/bin/clang.exe; do [ -x "$c" ] && { cc="$c"; break; }; done
fi
if [ -z "$cc" ]; then echo "blood-sound is built with Clang, which is not here: $clang. Then run this again. Until then score.mjs writes the music." >&2; exit 1; fi
if [ "$windows" = 1 ]; then cc="$(cygpath -w "$(cygpath -u "$cc")")"; fi

work="$dir/build"; rm -rf "$work"; mkdir -p "$work/blood"
trap 'rm -rf "$work"' EXIT
echo "Blood $version, about 130 MB"
curl -fsSL --retry 3 -o "$work/$file" "https://github.com/anomalyco/blood/releases/download/v$version/blood-$version-$file"
if has sha256sum; then got="$(sha256sum "$work/$file")"; else got="$(shasum -a 256 "$work/$file")"; fi
[ "${got%% *}" = "$sum" ] || { echo "The download is not the file it should be (SHA-256 ${got%% *}). Nothing was installed." >&2; exit 1; }
if [ "$windows" = 1 ]; then powershell.exe -NoProfile -Command "Expand-Archive -LiteralPath '$work/$file' -DestinationPath '$work/blood'"; else tar -xzf "$work/$file" -C "$work/blood"; fi
blood="$(find "$work/blood" -type f -name "blood$exe" -perm -u+x -print -quit)"
[ -n "$blood" ] || { echo "No compiler in $file." >&2; exit 1; }

git init -q "$work/src"
git -C "$work/src" -c core.autocrlf=false fetch -q --depth 1 https://github.com/anomalyco/blood-sound.git "$rev"
git -C "$work/src" -c core.autocrlf=false checkout -q FETCH_HEAD
echo "Building, about a minute"
(cd "$work/src" && mkdir -p target && BLOOD_CC="$cc" BLOOD_DB="$work/db" "$blood" build --opt 3 sounds_cli.lab.main -o "target/lab$exe") ||
  { echo "The build failed. It needs: $clang. Until it works score.mjs writes the music." >&2; exit 1; }
"$work/src/target/lab$exe" sfx single_drip "$work/try.wav" --seed 1 >/dev/null
cp "$work/src/target/lab$exe" "$work/src/LICENSE" "$work/src/THIRD-PARTY-NOTICES.md" "$dir/"
echo "blood-sound ready: $dir/lab$exe"
