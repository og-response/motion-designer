# New things in real footage

The user has a clip, and something happens in it that did not: folders fly off a laptop onto the wall, the picture on the wall is another one, its water comes over the edge and floods the room. The kit tracks the camera, cleans what was there, brings the new things in and lights everything with everything. What it does well: **flat things** (screens, walls, pictures, tables, signs), things that **fly** between them, and **water** out of a picture. A camera that walks through a place, a creature on the ground, things that break: [giant](giant.md). What neither does: people and animals that change, a thing that walks behind a moving crowd; for these say so, and name a video generator with its price.

Needs Blender 5 (for flying things and water), ffmpeg, Python with numpy, opencv, scipy and pillow.

```bash
bash $SKILL_DIR/scripts/new_film.sh film vfx && cd film
bash film.sh take clip.mov       # frames in ordinary colour, phone HDR too; prints fast and soft frames; out/take.jpg
                                 # no clip yet: film.sh sample makes a room, a laptop and a lit wall to try it on
bash film.sh track               # follows the planes of src/shot.py: out/track.jpg. The grids have to lie still
bash film.sh things              # what flies, a few seconds a frame
bash film.sh look 9,24,48,90     # finished trial frames side by side: out/look.jpg
bash film.sh water               # only with WATER: the liquid, half a minute at detail 72, half an hour or more at 184; clears the water rendered before it
bash film.sh wet 110 110         # one frame of it in the room; without numbers all of it, 3 s a frame on an RTX 5070 Ti
bash film.sh render && bash film.sh finish name      # out/name.mp4 with sound
bash film.sh split name-how voice.wav                # how it was done: filmed, film, every layer, a card
```

| File | Holds |
|---|---|
| `shot.py` | everything about this shot: size, length, `LENS`, `PLANES`, `TRAVEL`, the new `picture`, `WATER`, voice, words of the breakdown. Start here, usually stop here |
| `track.py`, `space.py` | the planes frame by frame; where a traveller is, the hand that goes on after the footage ends |
| `comp.py` | the finished frame in linear light, seven steps in order |
| `things.py` | what flies: `make()` is a folder, write your own |
| `water.py`, `wet.py`, `bobj.py` | the liquid; its look, pool, spray and mist; its files |
| `sound.py`, `split.py`, `mix.py` | the sounds from the same numbers; the breakdown and its sound |

## The order of work

1. **Look at the clip** (`out/take.jpg`). Which flat things stay in sight, where is it sharp, where does the camera rest? The biggest event goes where it rests. Use the last sharp frame as `LAST`; up to `END` the room is held and the hand goes on moving.
2. **Mark the planes** in the frame where each is sharpest, corners to the pixel, outside the frame too. A lit picture with its own content gets `edges=True`: its sides are measured, not its content. Track, then look at the grids.
3. **Clean.** `hide` is what a traveller leaves behind; the surface is filled from round it.
4. **Fly.** Paths hang on both planes, so they move with the camera. One hero passes close to the lens, the rest are small.
5. **The picture**: `picture(t, u, v)`, or frames of any film in `film/0001.png` and on.
6. **Water** last, when the rest is right. First `detail=72` and a few frames, then 160 to 190.

## What makes it believable

- **Light goes both ways.** The new picture lights ceiling, wall and water; the old one's light is taken out. Without it the best model looks glued on.
- **As soft as the lens.** The new picture gets the blur of the old one's own edge, the motion of the hand, and the camera's noise on top. A picture sharper than the room is the first thing people see.
- **What is nearer stays nearer.** The laptop, a head, a cloth cover the new things: `below` for a thing that goes on under its plane, `FRONT` for outlines.
- **Falling water is not a curtain.** It speeds up, so its threads get longer and thinner on the way down; it is clear at the lip and white with air below; it tears, drops leave it, mist stands over the place where it strikes. A flat grey sheet with even stripes reads as plastic.
- **Water is what it mirrors.** In a dark room it needs something bright to glint with: narrow lights only the fall can see. The pool mirrors the picture; a broad light in it shows as a white blob.
- **Cause before effect.** Nothing splashes before the first drop is down, the level rises only as fast as it pours, a thing that lands makes a ring and a sound on that frame.

## Rights and people

A film, a series or a song that plays in the clip belongs to somebody else: replace the picture, put it in `BLUR` for the breakdown, and leave `ROOM = 0` so that its sound is gone. Look for names, addresses and messages on screens. Do not change real people: not their faces, bodies, clothes or what they do. The clip stays in the film's folder; never put it into a public repository without a yes.
