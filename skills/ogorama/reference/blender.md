# Films modelled in Blender

For a film whose subject has to move through a space: cars, machines, a crowd, a chase, a fall, a match, a product taken apart. Everything is modelled, lit and moved in code, headless. One cinematic shot or loop from a single line: [reel](reel.md) starts further along. Not for app screens, charts or type: the page does those better and in seconds.

Needs Blender 5 (`blender.mjs where`). If there is none, ask first: `install.sh blender`, about 0.9 GB. A Blender that belongs to another project is used as it is: run it, never change it.

```bash
bash $SKILL_DIR/scripts/new_film.sh film blender          # a small film that works: read its shots.py and scenes.js once, then write your own
node $SKILL_DIR/scripts/blender.mjs draft film            # the whole cut in flat shading, in seconds to a few minutes; the film's page plays it with music and words
node $SKILL_DIR/scripts/blender.mjs try film dive 0:47:4 --flat          # movement of one shot on a sheet, out/try-dive.png
node $SKILL_DIR/scripts/blender.mjs try film dive 0,16,32,47             # its light: at least the first, two middle and the last frame
node $SKILL_DIR/scripts/blender.mjs render film           # in the background; goes on where it stopped; --again after a shot changed
node $SKILL_DIR/scripts/blender.mjs check film            # missing, broken and odd frames
node $SKILL_DIR/scripts/blender.mjs finish film name      # or all that is left in one go: frames, sound, checks, out/name.mp4 and a sheet of it
```

`CUT` in `src/scenes.js` is the one place that says which shot plays for how many beats; the length of each shot follows from it. `src/blender/shots.py` holds the shots, `kit.py` the tools (its top and its docstrings are the manual), `people.py` figures with a skeleton. Words, tables and names belong to the page, over the picture: they stay sharp, and changing one costs seconds instead of a night. From there on it is a film like any other: `check.mjs`, `render.mjs video … --final --cinema` (`finish` does it so; without `--cinema` a grey sky can change its tint).

## Order of work

1. **Research the event, then list what happens in it.** A race is not "cars drive": it is a start, a locked wheel, a crash, a flag, a pit stop, a pass, a photo finish. Every shot gets one event that reads at a glance.
2. **Cut on beats**, before any modelling: shot, frames, what happens, what comes in at frame 0, what has changed by the last. At 24 frames a second 144 BPM makes a beat exactly 10 frames, 120 BPM 12. Most shots 1–3 s, a minute has 25–40.
3. **Draft the whole film flat with boxes** and the music under it. Judge it as a film now, while a change costs a minute. Do not light anything until it is exciting in grey.
4. **Model what the camera comes near to**, only as finely as it is seen. Then materials and light.
5. **Try, look, repair** shot by shot; then render everything. `@shot(keep=True)` holds the scene in memory between frames: the same picture, sooner (a calm sea 3.8 s a frame instead of 5.2); leave it out if memory runs short. Say how long it takes, from the seconds `try` prints: the sample's 144 frames took 15 minutes at 4–7 s each; a minute with a city, crowds and smoke, at 7–16 s a frame, took a night. Meanwhile write sound and graphics.
6. **Look at the finished frames in order**, a sheet per shot, every third frame. Render again only the frames that are wrong.

## What makes it move

- **Real motion, never a still with a zoom.** In every shot the subject itself does something, from the first frame: a shot begins in the middle of the action and is cut before it is over.
- **Everything is a function of time that obeys physics**: speed is continuous, things accelerate, a body leans against its acceleration, wheels turn by distance ÷ radius, nothing slides, nothing sinks into anything. Things face the way they go. Work the contact out with geometry, as `angles()` in the sample does, rather than by eye.
- **The camera is somebody**: on a car, on a shoulder, by the track. `shake` .3–.6; it arrives a little late and overshoots. Never a perfect glide past a still scene. Close to the ground and close to the subject is fast; high and far is slow.
- **Foreground**: something passes near the lens in most shots. The subject fills 40 % of the frame or more.
- **People** brace, reach and recoil; weight on one leg; hands really on the tool (`m.follow`); no two the same or in step.
- **One slow-motion moment** a minute, at the most important instant.

## What makes it look filmed

Light from behind and from the side, one warm and one cold source, dark on the camera's side. A floor that reflects. Lamps out of focus far behind. `fstop` 1.6–4 near, 5.6–8 wide. Bevelled edges, uneven roughness (`bump`). Motion blur is always on. One world for all shots: one `world()` that each of them calls.

## A phone over a shot

The film has the phone of the mobile template in `src/device.js` already ([phone](phone.md) explains it), so an app can lie over the world it changes:

```js
stage.innerHTML = `${cutLayer()}${deviceMarkup(app, "12:04")}`;      // in build(): app is the screen in HTML, 402 × 874 points; the second is its clock
placeDevice({ s: 1.58, x: 222, y: 498 }, FULL, 1, 1);               // in apply(t), beside show($.device, …): scale and place on a 1080 × 1920 stage
```

- The phone covers what stands behind it. Let the world change where it can still be seen: the phone low or to one side, or gone before the big moment.
- App text a viewer must read is at least 28 px on a 1080 stage: 18 points at `s` 1.58. Three things on the screen, not the whole app.
- What the finger does and what the world does share one clock: the same start, length and ease in `scenes.js` and `shots.py`.
- At 24 frames a second a phone that flies in shows its words several times over: render with `--final --blur 40`.

## Traps

| You see | It is |
|---|---|
| streaks broken in the middle | too few keys: `fine=4` in `move` for what turns fast |
| something spins the long way round for a frame | a quaternion changed sign; `move` handles it, your own keys must too |
| smoke in shells or cubes | its own motion blur (off in `smoke`), or cells too coarse: a tighter box before a higher `res` |
| smoke appears from nothing at frame 0 | start it earlier: `first=-24` |
| the camera stops dead, streaks end from one frame to the next | a `max`, `min` or `smooth` that ran out inside the shot: let the move go on past the cut |
| dim paint looks like cloth | too few samples there: `--spp 64` for that shot |
| black on black | a light behind the subject, not more exposure |
| a pop at the first or last frame | keys end inside the shot: bake from one frame before to one after |
| out of memory | two renders at once, or a second copy of a mesh where an instance would do |
| `mat` or `M["x"]` missing | made at the top of `shots.py`: build inside the shot, each starts from an empty file |
| a frame looks old | it is: `render film <shot> --again` |

`check` names frames unlike both neighbours. A flash or a fast pass is fine, a lamp that blinks is not: look at those only.

The computer belongs to its user: `render` takes one frame at a time with a rest after each. Do not start a second one, and do not stop programs you did not start.

No real teams, brands, sponsors, series or people: invent names, numbers and colours, and check that an invented word means nothing bad in the languages of the audience. All texts of one film, signs and radio voices included, are in one language: ask which when it is not clear.

For a film over 30 seconds helpers pay off here, unlike elsewhere: once kit, world and draft stand, each takes two or three shots in a file of its own (`from shots_pit import *` in `shots.py`), with the shot table, one lit reference frame and this page. One at a time on the graphics chip.
