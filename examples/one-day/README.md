# One Day

A house by a lake from one dawn to the next. Mist lifts, the sun crosses the rooms, six lamps come on one by one, stars
turn over the roof, and it is dawn again. 16 seconds, 1080 × 1920, 30 fps, a seamless loop.

<a href="preview.mp4"><img src="poster.jpg" width="340" alt="One Day"></a>

The sun stands where it would on that day at that hour, so the light on the façade, the stripes in the study and the glow
behind the wood agree. The house, its furniture, the boards, the concrete, the lake, the sky and the track are made by the
skill's own code. The firs are one free model (CC0) from Poly Haven. No footage, no generated video, no samples.

It is the `day` of the skill's `photoreal` starter, so this makes the same film on your computer:

```bash
S=../../skills/ogorama/scripts
bash $S/new_film.sh film photoreal && cd film && bash film.sh day
python assets.py get fir
bash film.sh scene && bash film.sh render && bash film.sh finish one-day
```

About an hour on an RTX 5070 Ti. `day.py` holds the shots, the hours that pass in each, the latitude, the date and the
lamps; the picture and the sound both read it. [photoreal.md](../../skills/ogorama/reference/photoreal.md) has the order
of work.

| Beat | Hour | What happens |
|---|---|---|
| 0 | 4:27 | mist on the lake, the first sun reaches the tower |
| 4 | 8:03 | stripes of the slats creep over a chair |
| 6 | 9:48 | from straight above, shadows turn like hands of a clock |
| 8 | 14:54 | the bars of the windows cross the living room |
| 11 | 17:21 | the sun goes down behind the chair |
| 13 | 18:36 | blue hour; from beat 14 a lamp and a note on every half beat |
| 17.75 | 22:51 | the lamps go out, the stars turn, the sky pales |
