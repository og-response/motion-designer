# Sourced by the shell scripts here: where things are, and what they are called on this system.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
windows=0
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) windows=1; here="$(cygpath -m "$here")" ;; esac
has() { command -v "$1" >/dev/null 2>&1; }

# A setting by its name. Until version 3 the skill had another name: what was set or installed under that one still counts.
setting() { local now="OGORAMA_$1" before="MOTION_DESIGNER_$1"; printf '%s' "${!now:-${!before:-}}"; }
home="$(setting HOME)"
if [ -z "$home" ]; then
  home="$HOME/.cache/ogorama"
  [ ! -d "$home" ] && [ -d "$HOME/.cache/motion-designer" ] && home="$HOME/.cache/motion-designer"
fi
[ "$windows" = 1 ] && home="$(cygpath -m "$home")"

venv_python() { if [ "$windows" = 1 ]; then echo "$1/Scripts/python.exe"; else echo "$1/bin/python"; fi; }

# Windows has a python3 that only opens the Store, so a Python counts once it has answered.
python=""
for name in python3 python; do
  if has "$name" && "$name" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then python="$name"; break; fi
done
