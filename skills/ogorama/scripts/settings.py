"""Where things are, and what a setting is called. Until version 3 the skill had another name: what was set or installed under that one still counts."""
import os
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):      # a pipe on Windows is not UTF-8 by itself, and an arrow would stop the script
    stream.reconfigure(encoding="utf-8")


def setting(name, default=""):
    return os.environ.get(f"OGORAMA_{name}") or os.environ.get(f"MOTION_DESIGNER_{name}") or default


def _home():
    now, before = (Path.home() / ".cache" / n for n in ("ogorama", "motion-designer"))
    return Path(setting("HOME", before if before.exists() and not now.exists() else now))


HOME = _home()


def venv_python(folder):
    return Path(folder) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
