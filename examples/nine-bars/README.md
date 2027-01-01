# Nine Bars

An espresso, from the first light on the machine to the steam over the cup. Nine bars of pressure, so nine bars of music,
and every shot is one bar long. 18 seconds, 1080 × 1920, 30 fps.

<a href="preview.mp4"><img src="poster.jpg" width="340" alt="Nine Bars"></a>

The liquids are worked out, not drawn. Coffee hangs under the open basket as a thin film: surface tension pulls it into
beads, its weight pulls them to the middle, and the one that hangs too low lets go. A strand gets thinner as it falls
faster. A drop sends out rings in which every wavelength has its own speed. The beans are 620 bodies that fall, hit and
roll, and the steam is solved as warm air. Three things are set by hand: the strand never gets thinner than what
keeps it whole, and the layers in the glass and the pressed coffee are drawn. Machine, kitchen and crema are the skill's own code. No models, no
photographs, no footage, no generated video, no recorded sound. The name on the machine is this project's; the machine is made up.

It is the `coffee` of the skill's `photoreal` starter, so this makes the same picture on your computer, with the sound
the kit writes by itself:

```bash
S=../../skills/ogorama/scripts
bash $S/new_film.sh film photoreal && cd film && bash film.sh coffee
bash film.sh scene && bash film.sh render && bash film.sh finish nine-bars
```

About an hour on an RTX 5070 Ti. [photoreal.md](../../skills/ogorama/reference/photoreal.md) has the order of work.

The sound in this preview is played by [blood-sound](https://github.com/anomalyco/blood-sound), a free synthesizer that
is installed separately. [cues.py](sound/cues.py) says what plays and when: 304 cues in 21 parts, from the electric piano
to every bean. [mix.py](sound/mix.py) sets the levels, adds the kitchen around the noises and slows the last drop like its
picture. It needs ffmpeg and numpy:

```bash
bash ../../skills/ogorama/scripts/install.sh blood-sound      # once; its last line says where `lab` is
lab=~/.cache/ogorama/blood-sound/lab
python sound/cues.py cues.json
"$lab" render-cues cues.json raw.wav --stems stems --fps 30 --raw
python sound/mix.py stems sound.wav
```

| Bar | Speed of time | What happens |
|---|---|---|
| 1 | 240 times faster | the sun crosses the kitchen, a switch, a lamp |
| 2 | 6 times slower | beans fall on a heap |
| 3 | real | the tamper presses the grounds and lifts |
| 4 | 1.6 times faster | the needle climbs to nine |
| 5 | real | beads under the basket, the first one lets go |
| 6 | 2 times slower | one strand falls into the glass |
| 7 | 5 times faster | the glass fills, foam over dark coffee |
| 8 | 20 times slower | the last drop |
| 9 | real | the cup in the sun, and steam |
