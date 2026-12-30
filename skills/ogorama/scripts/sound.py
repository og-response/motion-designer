"""The Python scripts' way into audio.mjs: Node does the sound work, Chrome decodes and encodes compressed files."""
import array
import json
import subprocess
import tempfile
from pathlib import Path

import settings

TOOL = Path(__file__).resolve().parent / "audio.mjs"


def audio(*args):
    p = subprocess.run(["node", str(TOOL), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"audio.mjs {' '.join(map(str, args))}\n{p.stderr.strip()[-600:]}")
    return p.stdout


def samples(path, rate):
    """The sound as mono floats."""
    with tempfile.TemporaryDirectory() as t:
        audio("convert", path, f"{t}/x.f32", "--mono", "--rate", rate)
        x = array.array("f")
        x.frombytes(Path(t, "x.f32").read_bytes())
        return x


def mix(spec, base):
    """Runs an audio.mjs mix; paths in the spec are relative to `base`."""
    with tempfile.TemporaryDirectory() as t:
        path = Path(t, "mix.json")
        path.write_text(json.dumps(spec), "utf-8")
        return audio("mix", path, "--base", base)
