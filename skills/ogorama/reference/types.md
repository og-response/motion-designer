# Film types

| Type | Length | Start from | Shape |
|---|---|---|---|
| Teaser or trailer: a game, a launch, an event | 15–40 s | `blank` | a face or a question → the world → what you do → who is against you → silence → the prize → the name |
| Product film: the app at work | 20–60 s | `mobile`, `desktop` | the result first, then three real flows that grow out of each other, the best on the drop, the name |
| Story: a point of view | 25–45 s | `story` | what is wrong (6 s), the product arrives, three or four things it changes, the ask |
| Explainer | 30–90 s with a [voice](voiceover.md), 10–20 s without | `blank` | one question, one picture per step, the answer; the picture shows what the voice does not say. Without a voice: at most six words a step, and the answer is the last frame |
| Data video | 8–30 s | `blank` | one number or one line of a chart, what moved it, what it means; axis and source stay visible |
| Kinetic type, lyric video | 10–40 s | `blank` | a line per phrase, set in space before it moves; sizes differ by three times or more |
| Photo montage | 15–60 s | `blank` | `planes()` on each photo, cuts on the music, three lengths of shot |
| Action in 3D: a race, a chase, a machine at work | 15–60 s | `blender` | [blender](blender.md): real events cut on beats, 1–3 s a shot, one slow-motion moment, the winner, the name |
| Made of letters: a creature, an object, a sea of code | 10–20 s | `letters` | [letters](letters.md): a page anyone would scroll past → something moves under it → the thing, whole → back to the page, as a loop |
| Titles or sting | 3–8 s | `blank` | one idea, one hit, the name; `loop: true` if it repeats |
| Graphics over footage | the footage's | `overlay` | captions, names, callouts; `--under footage.mp4` on every render command |
| VFX: a giant in real footage | 5–8 s, one shot | `giant` | [giant](giant.md): the quiet place → cracks → one claw → the hands come down → it stands and roars; then, on request, how it was done |
| VFX: something impossible in real footage | 5–15 s | `vfx` | [vfx](vfx.md): the ordinary room → one thing breaks the rule → it gets bigger than the screen; then, on request, how it was done |
| Cover, thumbnail | one frame | `cover` | [pictures](pictures.md#covers) |

**A shot list that works** (a 28 s teaser, 52 beats at 108 BPM). Lengths differ, density rises, and one bar is silent:

| Beat | Picture | Move | Words |
|---|---|---|---|
| 1 | a soldier's face in the dark | slow push, light comes up | It starts with six workers. |
| 9 | through the face into the nest | the camera falls two floors | They dig. / They farm. |
| 17 | flood, a worker with a larva | drift with the water | When it floods, they carry their young to dry ground. |
| 25 | the queen, on the braam | quick pull back, settle | Queen Aurelia wants the throne. |
| 29 | the whole map | straight down into the middle | 45 hexes. Three rivals. |
| 33, 34, 35 | three castes, one a beat | each lands with a hit | Soldier beats spitters … |
| 37, 39, 40 | the clash, three crops | hard cuts, shake | none |
| 41 | the empty throne, music gone | almost still | The throne opens after 48 hours. |
| 45 | the name | lands on the last hit, holds 4 s | Ant Dominion |

**Asked for "something like this"?** Name the technique, not the video, and say which way it can be made here:

| What was shown | Way |
|---|---|
| letters, code or symbols that build a flower, an animal, a face | `letters`, here, in minutes |
| a machine or a building that puts itself together, a car on a road that loops, a small world on a plinth | `blender`: the steps of the assembly as a list, `[part, from where, when]`, each part a clear ghost before it is solid |
| a product turning in light, a brand's shapes in motion | `blender` for the product, `blank` for the shapes |
| a giant that breaks out of the ice, a street that bursts, a thing that stands on filmed ground while the camera walks | `giant`, here: the camera is solved in 3D, the pieces are solid bodies |
| particles, captions or drawings over filmed footage | `overlay`: they stay on the glass. To stand in the room and move with it: `vfx` |
| things that fly out of a filmed screen, another picture on a filmed wall, water that pours out of it | `vfx`, here: the camera is tracked, the rest is modelled, solved and lit |
| a filmed car that turns into a robot, a creature walking through a real street | a video generator: paid. Say the price and wait for a yes; the titles, the cut and the sound are made here |

**By place.** Social feeds: 1080 × 1920 or 1080 × 1350, understood without sound, the strongest picture in the first second; words and faces between y 288 and 1248 and x 120 and 888 at 1080 × 1920, where no app covers them (`check.mjs` warns only where a button surely lies). YouTube and sites: 1920 × 1080. Square 1440 × 1440 for posts. One film, other formats: `--size 1080x1920` and lay out from `FILM.W` and `V` (true on a vertical frame); check each format.

**App films.** Use the app's real screens and data shapes. One action per beat, a result held 1–2 s, scenes joined by the app's own shapes (a row opens into the window, a card lifts into a sheet). In a story film the interface appears as large real components, each doing one thing.

**Overlays.** Draw only what goes on top; words sit on a plate or a darkened band. Preview with `render.mjs stills … --under footage.mp4`. The footage's sound is kept unless `--audio` replaces it.
