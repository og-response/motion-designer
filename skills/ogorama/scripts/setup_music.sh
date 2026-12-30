#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
dir="$(setting ACESTEP)"; dir="${dir:-$home/ACE-Step-1.5}"
rev=ca1e85fe9430179831e6bc6be790c332190a3866
has uv || { echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2; exit 1; }
if [ ! -d "$dir/.git" ]; then
  git clone https://github.com/ace-step/ACE-Step-1.5.git "$dir"
  git -C "$dir" checkout -q "$rev"
fi
(cd "$dir" && uv sync && uv run acestep-download)
"$(venv_python "$dir/.venv")" -c "import acestep; print('ACE-Step ready:', '$dir')"
echo "Point music_gen.py at it with OGORAMA_ACESTEP=$dir if it is not the default path."
