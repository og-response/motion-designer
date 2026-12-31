# OGO 24

A black car sleeps under the roof of a night filling station. Its eyes wake, the roof lights up row by row, and one lens
flies round it without a cut, from detail to detail, a new one on every beat. Then the lamps go out and it sleeps again.
11.2 seconds, 1080 × 1920, 30 fps, a seamless loop.

<a href="preview.mp4"><img src="poster.jpg" width="340" alt="OGO 24"></a>

Everything in it is computed by the skill's own code: the car and its mark, the carbon, the concrete with its oil and
cracks, the pumps, the shop, the light, the track and every switch, gust and engine note. No downloaded models, no
photographs, no footage, no generated video, no samples.

It is the `night` of the skill's `photoreal` starter, so this makes the same film on your computer:

```bash
S=../../skills/ogorama/scripts
bash $S/new_film.sh film photoreal && cd film && bash film.sh night
bash film.sh scene && bash film.sh render && bash film.sh finish ogo-24
```

About 45 minutes on an RTX 5070 Ti. `fly.py` is the flight, a list of beats and places; `beat.py` says when every lamp
comes on and goes off, and the picture and the sound both read it.
[photoreal.md](../../skills/ogorama/reference/photoreal.md) has the order of work.

| Beat | What happens |
|---|---|
| 0.25 | the eyes wake |
| 1, 1.5, 2 | the roof, row by row |
| 4 to 9 | mark, eye, bonnet, wheel, gill, mirror |
| 10 | round the rear wing and down behind the tail |
| 16 to 20 | tail lamp, name, pipes, wheel, sill |
| 22.5 to 23.55 | the roof goes out, then the eyes |
