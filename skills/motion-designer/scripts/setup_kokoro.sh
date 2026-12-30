#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
venv="$(setting KOKORO_VENV)"; venv="${venv:-$home/kokoro}"
models="$(setting KOKORO_MODELS)"; models="${models:-$venv/models}"
has uv || { echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2; exit 1; }
uv venv "$venv" --python 3.12
VIRTUAL_ENV="$venv" uv pip install kokoro-onnx soundfile
mkdir -p "$models"
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for file in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "$models/$file" ] || curl -fL --retry 3 -o "$models/$file" "$base/$file"
done
"$(venv_python "$venv")" -c "from kokoro_onnx import Kokoro; k = Kokoro('$models/kokoro-v1.0.onnx', '$models/voices-v1.0.bin'); print('Kokoro ready:', len(k.get_voices()), 'voices in', '$venv')"
echo "Point voiceover.py at it with OGORAMA_KOKORO_PYTHON=$(venv_python "$venv") (and OGORAMA_KOKORO_MODELS=$models) if it is not the default path."
