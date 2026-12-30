# Look Up

Night, rain, a black car on a wet street, and a shark thirty metres long swimming between the houses above it. 12 seconds,
1080 × 1920, 24 fps, an exact loop: there is no joint to hide.

<a href="preview.mp4"><img src="poster.jpg" width="340" alt="Look Up"></a>

It began as a test of the skill: one line, "night, rain, a black car on a wet street, a giant shark swims between the houses
above it", given to a session that had the skill and nothing else. The street it built went into the skill, and this is that
starter as it stands:

```bash
S=../../skills/ogorama/scripts
bash $S/new_film.sh film street
node $S/blender.mjs finish film look-up --spp 40
```

About half an hour on an RTX 5070 Ti. Everything is computed: the town with its shops and signs, the car, the shark, every
drop, the haze that gives back the lamps, and the rain you hear stop while the body passes over. No downloaded models, no
footage, no generated video, no samples.

To make it another street, give `town(c, words=…)` signs in another language, change the hour, the hero or the beast;
`story.py` holds the times and the paths. [reel.md](../../skills/ogorama/reference/reel.md) says what makes rain at night look
filmed.
