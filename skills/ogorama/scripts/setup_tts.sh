#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
venv="$(setting TTS_VENV)"; venv="${venv:-$home/chatterbox}"
has uv || { echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2; exit 1; }
uv venv "$venv" --python 3.11
VIRTUAL_ENV="$venv" uv pip install chatterbox-tts "setuptools<81"
"$(venv_python "$venv")" -c "import chatterbox, perth; assert perth.PerthImplicitWatermarker is not None; print('Chatterbox ready:', '$venv')"
echo "Point voiceover.py at it with OGORAMA_TTS_PYTHON=$(venv_python "$venv") if it is not the default path."
