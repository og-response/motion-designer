# Breach

A page of code that turns out to be the sea. A shape passes under the lines, the page becomes water, and an orca leaps
out of it past a written moon. 16 seconds, vertical, 60 fps, a loop without a seam.

[![Breach](poster.jpg)](preview.mp4)

Every letter in it is its own source: the page, the waves, the skin of the orca, the spray and the moon are the text of
[scenes.js](src/scenes.js), packed by [build.sh](build.sh). Change the code and the film shows the change. The orca is
two dozen numbers, its leap is one parabola, and nothing is simulated: each frame is a function of time.

No model, no footage, no generated picture. The music is written by `score.mjs` from [score.json](score.json) and the
sounds are computed by `sfx.py`. The typeface is JetBrains Mono, under the [Open Font License](art/JetBrainsMono-OFL.txt).

```bash
bash build.sh
S=../../skills/ogorama/scripts
node $S/score.mjs score.json audio/edit && node $S/render.mjs cues src/index.html audio/cues.json
python3 $S/sfx.py audio/cues.json --key "D minor" --music audio/edit.wav --music-gain 0.9 --out audio/mix
node $S/check.mjs src/index.html --copy
node $S/render.mjs video src/index.html out/breach.mp4 --audio audio/mix.wav --final --cinema
```

The parts any film can use are now the skill's letters route: `new_film.sh <dir> letters`, with
[letters.md](../../skills/ogorama/reference/letters.md) for the way of working.
