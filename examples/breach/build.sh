#!/usr/bin/env bash
# Packs the font and the film's own source, which is the text on screen. Run it after every change to scenes.js.
cd "$(dirname "$0")"
for py in "${PYTHON:-python3}" python; do "$py" -c 1 2>/dev/null && break; done
"$py" ../../skills/ogorama/scripts/assets.py src/assets.js --font "Mono=art/JetBrainsMono-Variable.ttf" --text code=src/scenes.js
