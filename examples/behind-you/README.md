# Behind You

A car crosses a desert after sunset. Something under the sand keeps pace with it, then stands up. 16 seconds, 1080 × 1920,
30 fps, a seamless loop.

<a href="preview.mp4"><img src="poster.jpg" width="340" alt="Behind You"></a>

It was directed in a few chat messages: a look to match, another hero, letters on the door, softer light and dust.
Everything in it is computed by the skill's own code in Blender: the coupe and its driver, the worm with its
teeth, the sand, the dust, the sky and the sound of the engine. No downloaded models, no footage, no generated video, no samples.

It is the skill's `reel` starter, so this makes the same film on your computer:

```bash
S=../../skills/motion-designer/scripts
bash $S/new_film.sh film reel
node $S/blender.mjs finish film behind-you --spp 40
```

About 45 minutes on an RTX 5070 Ti. `story.py` says what happens when, in numbers that the picture and the sound both
read: move the times, swap the hero, change the hour, and it is another film. [reel.md](../../skills/motion-designer/reference/reel.md)
has the order of work and what made the first version look like a game.

| Time | What happens |
|---|---|
| 0.0 | the dust of the end clears round the car |
| 2 | a mound under the far sand keeps pace |
| 8.3 | the sand bursts, the camera shakes |
| 9.5 | the worm rises, leans over and opens its mouth |
| 13.6 | it falls; the wall of dust runs over the lens, and the film begins again |
