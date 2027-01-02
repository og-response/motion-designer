# A giant in real footage

The user has a clip of a quiet place: a frozen lake, a square, a field. The ground cracks, a claw comes through, and a beast climbs out towards the camera. The kit solves the camera in 3D from the picture alone, breaks the ground into solid blocks, moves the beast, lets it throw them, blows the snow, and lights it all with the light of the clip. One shot, as long as the clip: 5 to 8 seconds.

Needs Blender 5, ffmpeg, Python with numpy, opencv, scipy and pillow, and a graphics card: about 4 s a frame on an RTX 5070 Ti and 4 GB of its memory. If something else holds the card, `CPU=1` before a command keeps off it: the same picture, some thirty times slower. A render that stopped goes on with `film.sh render 140 156`.

**The clip to ask for**: 5 to 10 s, the camera moves sideways by a few metres (a walk, not a turn on the spot: without a real step there is no depth to solve), flat ground with some pattern in front, sun or even light, nobody between the camera and the place where it happens, no zoom.

```bash
bash $SKILL_DIR/scripts/new_film.sh film giant && cd film
bash film.sh take clip.mov       # frames in ordinary colour; out/take.jpg. No clip yet: film.sh sample renders a lake to try it on
bash film.sh solve               # the camera, half a minute: out/solve.jpg. The grid has to lie on the ground, the posts have to stand still
bash film.sh beast 128           # sculpts the beast and shows one frame of it from four sides: out/model
bash film.sh move                # the beast, the ice, the snow and the water; about two and a half minutes for 6 s
bash film.sh look 24,80,140      # finished trial frames side by side: out/look.jpg
bash film.sh render              # all frames, ten to fifteen minutes; render 60 90 only those
bash film.sh finish name         # out/name.mp4 with sound
bash film.sh split name-how voice.wav    # how it was done: clip, film, camera, ice, creature, snow, a card
```

| File | Holds |
|---|---|
| `shot.py` | everything about this shot: size, length, `LENS`, `HEIGHT`, `GROUND`, `BURST`, `SUN`, `WHITE`, the ice, the blows, what the camera does, words. Start here |
| `solve.py`, `light.py` | the camera; the light of the clip |
| `rig.py` | the performance: a table of keys for body, head, jaw, hands and feet; hands and feet find their places by themselves |
| `beast.py`, `skin.py`, `noise3.py` | the sculpture, its hide. Another creature is another `beast.py` and the colliders in `rig.py` |
| `ice.py` | the cut and the solid bodies |
| `spray.py`, `shower.py` | air, powder, drops, crumbs, waves; how they come into the picture |
| `scene.py`, `comp.py` | the render; the finished frame |
| `sound.py`, `split.py`, `mix.py` | the sounds from the same numbers; the breakdown and its sound |

## The order of work

1. **Fill in `shot.py`** from `out/take.jpg`: an outline of flat ground in one frame, the place it comes out, the height of the camera above that ground (it sets how big everything is), where the sun stands, one white thing that lies flat in the sun.
2. **Solve, and look.** A point may miss by 0.3 px, no more. If the grid slides, the outline holds something that is not flat, or moves.
3. **Time it.** `BLOWS` are the knocks from below, the keys in `rig.py` the rest. `film.sh move` prints what cannot be: an arm that is too short (`SHORT`), a joint that jumps (`JUMPS`), a limb faster than about 25 m/s (`FASTEST`), pieces that move before the first blow, pieces sunk into the ice. A spike that stands above whole ice before the first blow is not printed: look at the frame of the blow.
4. **Trial frames**, then the whole render, then the sound.

## What makes it believable

- **Slow is big.** What weighs fifty tons starts and stops slowly; only what it throws is quick. If it looks like a toy, lengthen the keys before touching the model.
- **Cause before effect.** Cracks, then powder out of the cracks, then a claw. Nothing flies faster than what struck it.
- **The pieces fit.** They are cut from one sheet, and their tops carry the filmed ice, so the hole has the picture the clip had.
- **The light is the clip's.** Shadows take their colour from the sky: under a blue one they are blue. The beast is never darker than the darkest rock nearby, and never sharper than the phone.
- **Snow is air.** It hangs, curls and settles at a third of a metre a second. What comes out of water drips; it does not smoke.
- **The hand is startled.** `JOLTS` knock the camera after the blow, never before it.

## Say what is true

The sample lake is a render, not footage: its breakdown says so. A breakdown of the user's clip says "filmed" only when it was. "No AI video" is true of this kit as long as no generated clip is put into it. People in the clip stay as they are. The clip stays in the film's folder; never put it into a public repository without a yes.
