# Blender that passes for a camera

For "make it look real", "like it was filmed", a real-looking car, house, room or thing in a real-looking place. Six films come ready in the kit: **drive**, five shots in 12 s, a coupe that starts cold in a snowy wood, growls, digs and leaves (exhaust, thrown snow, exhaust fire, engine sound); **walk**, one unbroken walk with a phone around a racing car; **night**, one unbroken flight close to a black coupe at a filling station, on the beat, a loop; **day**, a house by a lake from one dawn to the next in 16 s, six cuts, the sun crossing its rooms; **watch**, a movement that comes together part by part, starts to tick, and is seen forty times slower and twenty times faster; and **coffee**, an espresso in nine shots of one bar, from falling beans to steam in the morning sun. The method holds for any thing in any place. For a chase, a crowd or a stylised story take [blender](blender.md); for a creature at dusk [reel](reel.md).

Needs Blender 5 with a graphics chip that ray-traces, ffmpeg, Python with numpy, opencv and pillow; steam and the coffee also need torch with CUDA, the night torch of any kind; the day and the watch neither. The photographs (615 MB, free for any use) are not in the box and the night, the watch and the coffee do without them, the day needs only the fir (`python assets.py list fir`): `python assets.py list` prints them; show the list and fetch only after a yes. Films can share one copy: `PHOTOREAL_ASSETS=/path/to/assets`.

```bash
bash $SKILL_DIR/scripts/new_film.sh film photoreal && cd film
python assets.py list            # then, after a yes: python assets.py get
bash film.sh walk                # only for the walk; without it the kit is the drive
bash film.sh car                 # the hero, 10 s
bash film.sh scene               # everything together, a minute. Again after any change but camera, light and steam
bash film.sh flow rear 60:106    # that part of the air from the side in 15 seconds, no render: out/flow.jpg. Get its shape right here
bash film.sh air                 # exhaust, thrown snow for the whole film, three minutes. Again after a change in timing.py
bash film.sh look 50,118,240     # trial frames side by side: out/look.jpg, 3 s each
bash film.sh render              # in the background; goes on where it stopped. 7-8 s a frame at 1080x1920 on an RTX 5070 Ti
bash film.sh finish name         # sound, tone, words: out/name.mp4
```

| File | Holds |
|---|---|
| `timing.py` | the clock: length, cuts, engine speed `rev`, load `push`, metres driven `way`, wheel spin `slip`. Picture, steam and sound all read it |
| `shot.py` | sun, lamps, trees, where people walked, `SHOTS` (lens, stop, exposure, hand, path), what moves in `pose` |
| `coupe.py`, `racer.py` | the heroes, from numbers. Another hero is a module with `build()` |
| `nature.py`, `dusting.py` | snow with prints and ruts, trees, crumbs; snow and grains on the hero |
| `fluid.py`, `side.py`, `vdb.py` | vapour: air on the graphics chip, a look at it from the side, volumes for Blender |
| `spray.py`, `groundmap.py`, `lumps.py` | everything thrown: grain by grain with weight and air drag, the ground it lands on, crumbs off the body |
| `bake.py` | turns half a million instances into plain meshes: a frame takes half the time |
| `grade.py`, `sound.py` | the finish with its words (`HOOK`, `LAST`), every sound |

## Night: a flight on the beat

```bash
bash $SKILL_DIR/scripts/new_film.sh film photoreal && cd film && bash film.sh night
bash film.sh scene               # textures, car, station: half a minute
bash film.sh check               # how fast the lens turns, how near it comes to anything
bash film.sh look 42,114,226     # finished trial frames, 2 s each: out/look.jpg
bash film.sh draft               # the whole film, small, with sound: out/draft.mp4, 6 minutes
bash film.sh render              # in the background, 8 s a frame
bash film.sh finish name
```

| File | Holds |
|---|---|
| `beat.py` | the clock: frames in a beat, when every lamp comes on and goes off, the engine. Picture and sound read it |
| `fly.py` | `KEYS`: beat, place of the lens, what it looks at, roll, lens length. `v` is a place it only passes |
| `station.py` | the names, the lamps, the car's dress, the place in `make`, what changes with time in `pose` |
| `textures.py`, `screen.py` | concrete and carbon from noise, the display of a pump |
| `sound.py`, `grade.py`, `sheet.py` | the track with every noise, the finish, frames side by side |

- **The lens hangs on a detail, then snaps to the next and arrives on the beat.** A tenth of the way is spent hanging, so it never stands still. Half of a beat moves, half looks.
- **Close.** 15 to 40 cm from the metal with a fisheye of 17 to 25 mm; the detail fills the frame, the place bends around it. Wide views only at the start, in the middle and at the end.
- **Look at the hero all the way round.** A path that crosses straight over it turns the lens by 100 degrees in one frame, and that is a cut, not a move. Go round a corner: under 30 degrees a frame.
- **Dark.** The mean of a finished frame is 20 to 40 out of 255. Colour burns only where the rest is quiet: bring the place down before you turn a lamp up.
- **Small strong lamps** draw points on lacquer; big soft ones turn black paint grey.
- **Light tells the story.** It wakes and falls asleep in the dark, so the last frame is the first. Every switch has its noise on the same frame.
- The hero stands: nothing turns, smokes or flies. What moves has a cause: the shell leans when the engine revs.

Another place or thing: keep `beat.py`, `fly.py`, `sound.py` and `grade.py`; write its `make`, then new `KEYS` for its own details. A house whose rooms light up one by one, a watch from inside, a shoe, headphones: a list of eight things worth coming close to is the film.

## Day: a house, and the sun as the actor

```bash
bash $SKILL_DIR/scripts/new_film.sh film photoreal && cd film && bash film.sh day
python assets.py list fir        # then, after a yes: python assets.py get fir
bash film.sh scene               # wood and concrete, house, rooms, lake, wood, then the light of every shot is measured: two minutes
bash film.sh look 40,120,300     # finished trial frames, 1 to 2 s each: out/look.jpg
bash film.sh draft               # the whole film, small, with sound: out/draft.mp4, 8 minutes
bash film.sh check cache/draft   # flicker, jumps, the seam
bash film.sh render              # in the background, 5 to 7 s a frame
bash film.sh finish name
```

| File | Holds |
|---|---|
| `day.py` | `SHOTS`: name, beats, the hours that pass in each; latitude, date, which way the house looks; when every lamp comes on and goes off |
| `place.py` | materials, `house`, `rooms` (chair, sofa, shelf, lamps, curtains, plant), `ground` with water, grass, reeds and trees |
| `shoot.py` | `lens` for every shot, sky with clouds and stars, mist, `KEY` (how light a shot is), the meter |
| `textures.py`, `sound.py`, `grade.py`, `check.py` | boards and concrete from noise; the track; the finish; what the eye would trip over |

- **The sun is the only thing that moves fast, so give it something to cross.** Slats, a chair, window bars, a rug: shadows with a name. A bare wall wastes the hour.
- **Stripes move less than a quarter of their pitch a frame**, or they flash and seem to run backwards: a shot with slats gets 40 minutes, a shot with one big shadow can have three hours.
- **A cloud across the sun is a flash at this speed.** Keep clouds thin around the disc.
- **First and last shot are one shot**: the same lens on one path, one exposure curve, and clouds, water and mist that go on counting past midnight. The hours slow down before the seam.
- **Take the sun from latitude, date and hour**, never by hand: then the light on the façade, the stripes in the room and the glow behind the house agree, and people believe the day.
- **Real units.** The sky, the sun and the lamps keep their true strengths; a lamp is lost at noon and owns the picture 20 minutes after sunset, by itself.
- **Meter, do not guess.** From noon to night the light falls ten thousand times. `film.sh meter` renders each shot tiny through its hours and keeps the exposure it needs. Again after a change of lens, hours or lamps. Night aims darker than day.
- **Buildings stand straight.** Keep the lens level and slide the picture with `shift`; a tilted lens makes walls lean.
- **Every shot is another hour, another room and another distance.** Two views of one sofa read as a mistake.
- **Blue hour is the climax**: the sky still has colour, lamps come on one by one, each with its note. Let it take a third of the film.
- Fast hours smooth water and pull stars into arcs. Mist lies on the lake before the sun and is gone an hour after it.
- Air: far trees take the colour of the sky (`haze`), or a forest 200 m away looks like a model.

## Watch: a thing with works inside, and time as the actor

```bash
bash $SKILL_DIR/scripts/new_film.sh film photoreal && cd film && bash film.sh watch
bash film.sh scene               # finish of the metal, outlines, the tick worked out, 300 parts: 20 seconds
bash film.sh tick                # tooth against ruby, step by step, no render: out/look.jpg
bash film.sh look 96,277,440     # finished trial frames, half a second each: out/look.jpg
bash film.sh draft               # the whole film, small, with sound: out/draft.mp4, 3 minutes
bash film.sh check cache/draft   # flicker and jumps
bash film.sh render              # in the background, 3 s a frame
bash film.sh finish name
```

| File | Holds |
|---|---|
| `clock.py` | teeth, places, `LAND` (the beat each part is home), `SHOTS`, `watch` (how fast time runs in each), the swing of the balance |
| `escape.py` | how a tooth is let go, worked out from the contact of two outlines |
| `shapes.py` | bridges, wheels and lever as distances joined smoothly, kept as loops |
| `watch.py` | metals, `solid` (outline, raised, with a polished bevel), the movement, dial, case, strap |
| `shoot.py` | how parts come down and screws turn, `lens`, `boxes` (light for every shot), the open shutter |

- **Work the mechanism out, do not draw it.** Tooth counts give the ratios, the ratios give the hands: here the fourth wheel turns once a minute and the centre wheel once an hour, by themselves. Where two parts touch, let the outlines decide: turn one until it hits the other. The first drawing of this tooth jammed on the ruby, and only that check knew.
- **Then look for parts that stand in each other.** From below, with the plate taken away, a post through a ruby shows at once.
- **Tempo from the thing.** 18 000 beats an hour at 75 a minute puts every tick on a sixteenth, so the watch is the drummer.
- **Change the speed of time.** Real, forty times slower for the one contact that matters, twenty times faster for the wheels too slow to see. Each speed has its own sound: ticks, one deep stroke in three parts, a hum.
- **A part lands on a beat with the noise of its size.** Before that it waits above its place, and the ones below go first. A screw goes in a quarter of a millimetre a turn.
- **Polished metal shows only what stands around it.** A black room and four or five soft boxes, each brighter in its middle: a flat face then has a gradient. A black face means there is nothing in its mirror; put a box there. A white face means the box is too strong.
- **Every edge has a polished bevel** a tenth of a millimetre wide. That line of light is what makes a part look made.
- **Fine finish is a height map** a few thousandths deep: stripes, pearls, a sunburst. Too deep and stripes turn to bricks, brushed gold to wood; finer than the sheet can hold, and rays break into ripples near the middle.
- **The shutter needs steps.** What turns many degrees in a frame gets 17 to 65 keys inside the open shutter, or the blur shows a few ghosts.
- **The small thing the shot is about needs its own colour.** A blue hand on a blue dial was not there; a red one is seen at once.
- Units are millimetres, so the opening of the lens is set in millimetres too: half a millimetre here. More, and the part melts.

Another thing with works inside (a lock, a camera shutter, a music box, a gearbox): keep `shoot.py`, `sound.py` and `solid`, `turned`, `screw`; write its clock and its parts.

## Coffee: liquids, and time in nine speeds

```bash
bash $SKILL_DIR/scripts/new_film.sh film photoreal && cd film && bash film.sh coffee
bash film.sh scene               # wood, tiles, crema, the coffee under the basket, machine and kitchen, 620 beans, steam: four minutes
bash film.sh look 255,290,400    # finished trial frames, half a second each: out/look.jpg
bash film.sh draft               # the whole film, small, with sound: out/draft.mp4, 5 minutes
bash film.sh check cache/draft   # flicker and jumps
bash film.sh render              # in the background, 5 to 7 s a frame
bash film.sh finish name
```

`bash film.sh liquid` works out the coffee under the basket again, after a change in `film.py`.

| File | Holds |
|---|---|
| `bars.py` | nine shots of one bar each, `SPEED` (how fast time runs in each), where the cup stands |
| `film.py` | the thin film under an open basket: beads, how they meet, where one lets go |
| `liquid.py` | those heights as one skin, strands and drops in the air, `waves`, the glass filled by volume, the coffee's colour |
| `crema.py` | foam marbled by a slow stir, bubbles and all |
| `air.py`, `beans.py` | steam over a cup; beans as bodies that fall, hit and roll |
| `kitchen.py`, `textures.py` | the machine, the room, the garden behind the window; walnut, tiles, linen |
| `shoot.py` | sun and exposure of every shot, `lens`, what moves |

- **Each liquid has its own cheapest true model.** Hanging on a plate: a height map with surface tension and weight. Falling: a strand whose radius follows from its flow and speed, so it thins on the way down. In a glass: a level from the volume. Struck: rings, every wavelength at its own speed. A particle solver for all of it is slower and looks like jelly.
- **Say which parts are set by hand.** Here the main strand never gets thinner than what keeps it whole, and the layers in the glass are drawn. The rest is worked out.
- **A strand is followed, not found again in every frame.** When two beads merge, the lowest point jumps to the neighbour and the strand breaks in the picture. One path, eased over a few frames, from the first drop to the cut.
- **The same moment on both sides of a cut.** Beads, stream and glass read one clock, so the stream leaves one shot and enters the next at the same width.
- **Choose the speed of time for the thing.** Beans at a sixth, a drop at a twentieth, the glass filling five times faster, the sun 240 times. Nobody notices the change, everybody sees the detail.
- **A dished plate brings the beads to its middle.** On a flat one they stay where they are and no stream forms.
- **Dark liquid is seen by what it mirrors.** Give it a window and one big soft lamp low in front; without them beads are black holes.
- **Coffee is red where it is thin and black where it is deep; foam lets light in a little.** Too much light inside turns crema pink.
- **Light from behind shows a strand and steam**, and a blurred green plant makes the brown warm.
- **Steam over a cup needs a steady source with patches.** A source that pulses gives puffs that look like a chimney. It starts a second before the cut.
- **Stir foam gently and few times**: over-stirred crema is an even beige.
- Units are centimetres; gravity is 981. Set the opening of the lens in centimetres too.

Another liquid (honey, milk, paint, rain on a window, a perfume): change thickness, surface tension and colour in `film.py` and `liquid.py`, keep the order: solve, look at the heights, then light.

## What makes it look filmed, strongest first

1. **A photograph lights it.** One 16k HDRI of a real place gives the light and all reflections; the same picture stands behind the scene on a dome that only the lens sees.
2. **Own things between the hero and the photograph.** Trunks at 5–15 m that cross each other as the lens moves. Without them the background is a poster.
3. **The ground is geometry.** A 10 mm grid, prints over prints, ruts with tread; `_settle` slides down what is steeper than snow can hold. Light goes 4.5 mm into the snow, not 10: deeper and the prints vanish.
4. **A low warm sun behind, blue shade in front.** It rakes over the ground towards the lens, and it is what makes steam visible: steam lit from the front is a grey smear.
5. **The hero has been standing there.** A broken crust, hundreds of thousands of grains on faces that look up. The eye believes this first when the lens is close.
6. **Weight.** The shell rolls on its springs against the engine, the nose lifts at the launch, the tyres turn faster than the car moves.
7. **The camera is a person**: 27–44 mm, f/2.4–5, sway of a hand, more shake when the engine is loud, focus on the nearest part of the hero.
8. **White balance**: snow photographs are far too blue. Compare numbers with a real picture, not by eye.
9. **The finish is a phone's**: a tone curve, a little bloom, sharpening, fine noise.

## Physics before looks

A viewer forgives a plain picture and never forgives wrong physics. For everything white, grey or bright in the frame write down what it is, what made it, how heavy it is and where it ends up. If there is no answer, it goes.

- **A tyre on snow doesn't smoke.** Smoke needs hot rubber, and snow keeps it cold. It throws grains and clods, and so do sand, gravel and mud. A volume there is wrong however good it looks: use `spray.py`.
- **A cold engine doesn't steam.** Seconds after a cold start the bonnet is as cold as the air. The white cloud is the exhaust, because its water freezes; it leaves the pipes, rises, and leans with the wind.
- Under load the gas leaves hotter: it turns white later and thinner. Keep it at a tenth beside a digging wheel (`STEAM` in `shot.py`): two white things that touch read as one, and then the tyre seems to smoke after all.
- Rubber on snow doesn't screech either. It hisses, and clods drum on the arches.

## What is thrown

`spray.py` follows every grain by itself, about a million and a half in the air, in seconds.

- It leaves the tread along the tangent, at 0.2 to 0.9 of the tyre's speed, in bites (`gust`), never as an even stream.
- The air stops small ones first: a grain of 1 mm falls at 3 m/s, dust at 1, a clod at 14. That alone sorts the plume into a veil, streaks and arcs.
- The body is in the way. What hits the bumper drops; the rest leaves under it and past its side.
- It lands on the real height of the ground and stays, so a heap grows behind the wheel.
- A clod is a bunch of grains that turns, not a ball. Light comes through a grain: half translucent.
- **Nothing moves before it is touched.** The front throws snow only where the lip or a tyre already meets it, slower than the car goes, so never ahead of the nose; none while it stands, more with speed. The same for the lens: it is covered when the wheel that throws has passed it, not before. Print the time each axle passes the lens and cut to that.

## Steam

- Solve the air, don't scatter particles: particles read as fog, a solved jet rolls up, hits the cold air and climbs. `fluid.py` does 8 million cells in 0.2 s a frame.
- The car is a solid in the flow and drags the air with it.
- **No jet leaves its pipe smooth.** A clean source in still air grows into a white ball. `cloudy` noise tears the source, its speed and the air around it, and the first breath is a sharp burst (about 10 m/s, gone in a tenth of a second).
- When the start of a jet isn't the point of the shot, start it half a second before the cut.
- Swirl 2.2; over 3 the cloud turns to combed fibres. Arrays for `copyFromArray` must be contiguous (`np.ascontiguousarray`), or the cloud comes out striped.
- Steam takes the colour of every lamp near it. Tail lights at a tenth of what looks right without steam.
- Close to a wide-open lens steam melts away: f/5 for the exhaust shot.
- Each frame is a file, so any frame can be drawn alone and the render can stop and go on.

## The engine

`sound.py` builds it from its firing order: every cylinder is a burst down its own pipe, two banks a little out of step. The limp in the beat is the growl. Then tearing at full load, air noise that follows the bursts, a bark when it catches, pops where the throttle snaps shut at the same times as the fire in the pipes (`POPS`). The microphone moves with the cuts (`near`, `m`).

## Shots

- Quiet, the first breath, the face, the wheel, the leap: each shot has one thing to look at and the next one is louder.
- A detail fills two thirds of the width. A wheel needs its whole arch and what it throws.
- A car that comes at the lens passes a metre to the side, the lens turns with it, the white of the powder is the cut to the last words. Those stay a second.
- Neighbouring shots within a third of a stop of each other, or the cut looks like a mistake.
- **Walk**: one take, under 0.7 m a second, look points on the surface of the hero, two seconds of the grey model first, then the cut to the real picture on the same frame.

## Order of work

1. Hero alone, grey, from six sides, until it holds.
2. Scene; four trial frames at half size.
3. A frame from the start, middle and end of every shot. Faults hide in the shot nobody drew.
4. The whole film at a third of the size with 20 samples (5–8 minutes), finished with sound: `look` cannot show motion.
5. Render in the background, finish, look at the sheet of the finished file.

## A rented card

`bash film.sh cloud 0:360` writes `cloud.ipynb`: Blender, ray tracing, photographs, scene and steam are made on the machine in about seven minutes, then it renders and lets the machine go. Ask before it spends anything. Only cards with ray-tracing cores help: an L4 is slower than an RTX 5070 Ti at home (10.8 against 6.2 s a frame, and 32 against 9 where steam fills the picture). An A100 has no such cores. A machine often gets another card than the one chosen, so the notebook looks first and stops at once on a wrong one.

## Traps

| You see | It is |
|---|---|
| everything pink or purple | the pictures are not found: a scene file keeps their paths from its own folder, so build it where it stays |
| daylight through the body | a hole in a single skin: dark plates behind it. `scene.ray_cast` from the lens says where |
| a thin line broken into dashes | drawn on a grid coarser than itself: draw it as a tube |
| an oval patch in the paint | a lamp reflected: `visible_glossy = False` |
| black balls by the exhaust, one dark spot on white | dry leaves: keep them out of the foreground |
| everything pale around the steam | a lamp meant to be the sun is too strong: 30, not 400 |
| snow stands still on a car that drives | the baked grains lost their parent: `bake.py` keeps it |
| a wall of snow under the tyres of a moving car | the ground was pressed for a standing one: `Ground(pile=False)` and `track` |
| an orange or yellow body turns red after the grade | a contrast curve put on each channel: put most of it on the light, as `real` in `grade.py` |
| colours differ between the frames and the mp4 | OpenCV reads bt709 video with the wrong matrix: judge a frame taken out by ffmpeg with `scale=in_color_matrix=bt709` |
| sound over 0 dB in the mp4 only | AAC overshoots loud hits: 320k, and 2.5 dB of room in the wav |
| two renders at once crawl | the scene fills most of 16 GB: pause one, it goes on from the same frame |
| no cloud behind the roof | it is lower than the roof line: `film.sh flow over`, then more lift, less wind |
| shards round a wheel with sharp teeth | the bevel's inset folds at sharp corners: `solid(..., inset=False)` and a smaller bevel |
| a green cast in the mp4 | ffmpeg's quick conversion: `accurate_rnd+full_chroma_int` and the bt709 matrix, as in `grade.py` |

No real makes, plates, sponsors or places that can be recognised.
