# A cinematic reel from one line

For "make a video like this one", "a car chased by a giant worm", "a shark over the sea at night": one strong picture of things that do not exist, filmed as if they did. 8–20 seconds, usually vertical, usually a loop. Everything is made here, by code: models, world, dust, light, camera, sound. No downloaded models, no footage, no names to credit.

**The request is the go-ahead.** Say the plan in five lines (idea, world and hour, what happens when, length and size, how long the render takes) and work to the end. Stop only for something to install, to pay for, or a right you do not have.

```bash
bash $SKILL_DIR/scripts/new_film.sh film reel|street       # a finished film to change: story.py (what happens when), shots.py (the things), sound.py, scenes.js (the cut)
node $SKILL_DIR/scripts/blender.mjs model film car         # a model from four sides: car, worm, shark, or a module of your own with build()
node $SKILL_DIR/scripts/blender.mjs try film chase 17,60,150,230,300,385,440,478 --scale 45 --spp 24 --cols 4       # the whole story on one sheet, half a minute
node $SKILL_DIR/scripts/blender.mjs sound film             # audio/mix.wav from the story's own numbers
node $SKILL_DIR/scripts/blender.mjs finish film name       # in the background: every frame, the sound, the checks, out/name.mp4 and a sheet of it, out/name.png
node $SKILL_DIR/scripts/render.mjs sheet film/out/name.mp4 out.png 4,4.2,4.4       # any moments of the finished file
```

Start from the nearer of the two and change it: **reel** is open country (a desert after sunset, a car, something huge on the horizon, the joint of the loop buried in dust); **street** is a town in the rain at night, filmed by hand from the car ahead (shops, signs, wires, people, a shark overhead, an exact loop without a joint).

## What is in the box

| | |
|---|---|
| Worlds | `desert.py`, `sea.py`, `city.py` (a wet street, `Rain`) with `town.py` (what makes it a street somebody lives in; signs in the language of the place); any other on `air.py`, which has the sky, its light and the haze. Hours: `afterglow`, `dusk`, `day`, `night`, `rain` |
| Heroes | `car.py` (text, paint, rims, wing), `worm.py`, `shark.py`; `people.py`; your own with `surf.py` (surfaces from curves) and `mats.py` |
| Air | `dust.py`: dust, sand, spray, snow; `scale=8` for what a tower throws up |
| Sound | `foley.py`: engine, tyres, wind, grinding, a boom, falling sand, a roar, a rush, rain, a drone |

What is missing, build: a new hero is one module with `build()`, a new world one class on `World`. Their docstrings are the manual; read the top of a file, not all of it.

## What makes it look filmed

This is where such films fail. Measured against a reel with 893,000 likes, ours looked like a game until these were right:

1. **The sun is not in the picture.** `hour="afterglow"`: the sun is down, the light has no direction, the hero is almost a silhouette and the eye fills in what it cannot see. A white disc, hard shadows and orange everywhere are what gives computer pictures away.
2. **Quiet colours.** Sky saturation 5–35 %, never 60; nothing is pure white but a lamp, nothing pure black. The ground is a tenth as bright as the horizon and nearly grey. When the user sends a video, measure it: median colour of a dozen rows, theirs beside yours, and bring yours there.
3. **Dust is one soft wall** that thins out into the air (`clump=.5, grains=.1`). Torn clouds and black specks all over the sky look like particles, because they are.
4. **Huge things are far away.** A beast 37 m thick stands 170 m off, half lost in haze (`d.fog(m, .0042, 1.2, .46)` on every one of its materials), behind a small sharp hero close to the lens. The same model 15 m away is a toy. It moves slowly: seconds to rise, a second to hang.
5. **The camera hardly moves.** The height of a man, the horizon level and near the middle, one slow drift round the hero in the whole film. It shakes twice: when the ground breaks and when something lands.
6. **Show little.** First a mound that keeps pace, then dust, then the shape, the mouth last. Two seconds of clear view are enough.
7. **Lamps are small.** A thin red line, a narrow light on the ground. If a lamp floods the picture with its colour, cut its power to a third.
8. **Machines have gaps**: doors, seals, glass you can see through, a driver, discs behind the spokes. One smooth shell is a toy.

Bright sun (`dusk`, `day`) is right when the user asks for it; then the model is seen in full and has to carry it.

## Order of work

1. **Watch what they sent**: a sheet of 12–18 frames, its colours in numbers, its length and loop, what moves and what does not. Take its light, pace and framing. Never its people, names, brands or characters.
2. **Write `story.py` first**: positions, times and the camera as tables of numbers. Picture and sound both read it.
3. **One sheet of the whole story**, small and rough. Fix framing and timing here; it costs a minute.
4. **One frame large**, beside the reference. Light, colour, dust, then the model.
5. **The whole film small** (`render film --scale 30 --spp 12`), and watch it: jumps, flicker, the loop. Then `finish … --again` for the real one.
6. **Look at the finished file**, not at the frames: the sheet `finish` leaves beside it.

## The loop

The hero stays at the origin and the world slides past, so nothing has to come back. The joint lies where something fills the lens (`S.veil`). `CUT` plays the shot twice: from a clear frame to the joint, then from frame 0 with a `melt` of 10 frames. What is born before the joint must still be in the air after it: `Dust(lap=T)`.

Or there is no joint at all: everything in the film repeats after T. The drive is a whole number of `BLOCK`s, `Rain(loop=T)`, `Dust(lap=T)`, and the hand that holds the camera shakes in whole waves (`wave` in the street's `story.py`; the `shake` of `kit.camera` does not repeat).

## At night in the rain

- **The sky is not black**: hour `rain`, a low cloud lit by the town, a little brighter near the roofs. Towers and beasts fade into it (`c.haze(m)` for every material you add).
- **The light is on the ground**: lamps, shop windows and signs matter for what they do to wet asphalt and paint. `wet=.7`, dark paint, a camera low enough to see the reflections.
- **A phone filmed it**: a wide lens, small quick shakes, the tilt comes late when something appears overhead.
- **What passes over takes the rain with it**: the drops stop, a low pressure rises, water runs off it.

## Modelling

**Shapes are curves.** Eight to twelve lengthwise curves (sill, waist, shoulder, roof) as `(x, value)` keys, `loft`ed into one surface: clean highlights that pushing points never gives. Change a curve, not a vertex.

**Cut, do not add.** Doors, glass and lamps are regions of that surface: `panel(P, N, field)`, `field` a signed distance, negative inside; `np.maximum` is and, `np.minimum` is or, minus is not.

**Size is detail.** A beast is a tube with displacement in three sizes at once and hundreds of small parts, no two the same. Colour follows the same height, so grooves are dark by themselves.

**Bodies follow a path.** `follow(rig, spine, bones, n, size=5)`: bones without parents, each put onto the path. Parts on a hinge are built by a function of `open` and played through shape keys.

## Traps

| You see | It is |
|---|---|
| a box of light or a straight edge in the sky | a volume's glow without its density, or a cloud that reaches the side of its box: `lo`, `hi`, `fade` |
| dust like black smoke | too little light in it: `light`, more `scatter` |
| the ground looks like planks | its pattern is too regular along the drive |
| skin that swims when the body bends | noise fed with the moved position: use the `rest` attribute |
| a slit that does not cut | it is narrower than the mesh: split into two panels there |
| the sky shines through a mouth | close the far end of the tube |
| a grey sky that turns purple for two seconds in the MP4 | the graphics chip's encoder: `--cinema`, which `finish` uses; `verify` measures it |
| red specks round a lamp | bloom counted per channel: `grade="dusk"` counts brightness |
| cars that float | wheels turn by distance ÷ radius, and there is a shadow or dust where they touch |

A frame of 1080×1920 takes 4–12 s on a good graphics chip, 20 s and more from inside a cloud (`effort`). Say the time from what `try` prints before you start `finish`.
