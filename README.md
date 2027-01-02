# ogorama

Describe a video in one line and get the finished file. Ogorama is an agent skill for Claude Code and Codex that
makes videos on its own, by code: cinematic 3D reels of things nobody could film, launch films and trailers for apps
and games, titles, kinetic type, explainers, data and music videos, VFX in footage you filmed, graphics over it, covers and thumbnails.
It directs the film, models what is in it, makes the pictures it is missing, writes the music and the sounds, times
every move to them, checks every frame in code and renders to MP4.

<a href="examples/behind-you/preview.mp4"><img src="examples/behind-you/poster.jpg" width="340" alt="Behind You: a car, a desert after sunset, and what stands up out of the sand"></a> <a href="examples/look-up/preview.mp4"><img src="examples/look-up/poster.jpg" width="340" alt="Look Up: a black car on a wet street at night, and a shark between the houses above it"></a>

[Behind You](examples/behind-you), directed in a few chat messages, and [Look Up](examples/look-up), which began as one line.
Both are seamless loops, and all of it is computed: the cars, the worm, the shark, the town, the dust, the rain, the light and
the sound. No downloaded models, no footage, no generated video.

<a href="examples/ogo-24/preview.mp4"><img src="examples/ogo-24/poster.jpg" width="340" alt="OGO 24: a black car at a night filling station, its pink lamps on the concrete"></a> <a href="examples/one-day/preview.mp4"><img src="examples/one-day/poster.jpg" width="340" alt="One Day: a lit house by a lake at blue hour and its reflection"></a> <a href="examples/eighteen-thousand/preview.mp4"><img src="examples/eighteen-thousand/poster.jpg" width="340" alt="Eighteen Thousand: a watch movement of brushed steel, gold wheels and rubies"></a> <a href="examples/nine-bars/preview.mp4"><img src="examples/nine-bars/poster.jpg" width="340" alt="Nine Bars: coffee running together under an open espresso basket"></a>

[OGO 24](examples/ogo-24): one flight round a car at night, a new detail on every beat. [One Day](examples/one-day): a
house by a lake from dawn to dawn, with the sun where it really stands at every hour.
[Eighteen Thousand](examples/eighteen-thousand): a watch that comes together in the air, starts to tick, and is seen forty
times slower, down to the one tooth that is let go. [Nine Bars](examples/nine-bars): an espresso in nine shots of one bar,
from falling beans to steam in the morning sun. All four are examples of the photoreal route.

Everything runs on what a developer's computer already has, a Mac, Windows or Linux: Chrome, Node and Python. No
video tools, no packages, no model downloads. Only the 3D films need one more program, Blender.

Until version 3 it was called motion-designer; [what that changes](#update).

[![Lights Out, a night race in one minute](examples/lights-out/poster.jpg)](examples/lights-out/preview.mp4)

Lights Out: a whole night race in one minute, every car, spark and engine note made by code in Blender and Python.
What it taught is now the skill's 3D route. [How it was made](examples/lights-out).

[![Breach, an orca made of its own source code](examples/breach/poster.jpg)](examples/breach/preview.mp4)

Breach: a page of code turns out to be the sea, and an orca written in the same code leaps out of it. Every letter on
screen is the film's own source. It is the example of the letters route. [How it was made](examples/breach).

[![The skill's launch film](docs/launch-film/poster.jpg)](docs/launch-film/preview.mp4)

The skill's own launch film, made with it in one Claude Code session under its first name. The music was generated
on the same Mac with ACE-Step and the voice with Chatterbox. [How it was made](docs/launch-film).

[![The skill's showreel](docs/showreel/poster.jpg)](docs/showreel/preview.mp4)

And its showreel: 45 seconds of motion design, how the skill works and three films made with it, cut to an
original track made on the same Mac. [How it was made](docs/showreel).

<a href="docs/films"><img src="docs/films/glasshouse.jpg" height="200" alt="Glasshouse: ferns, a stone fountain and a lily pond under an iron dome"></a> <a href="docs/films"><img src="docs/films/robot.jpg" height="200" alt="Robot: a robot on a snowy lot at night"></a> <a href="docs/films"><img src="docs/films/winter-wood.jpg" height="200" alt="Winter Wood: a black racing car in the snow"></a> <a href="docs/films"><img src="docs/films/coil.jpg" height="200" alt="Coil: a gold snake that is a shop"></a>

Seventeen more films, from a glasshouse traced by our own renderer to a robot that folds into a car, are in
[the gallery](docs/films), each ready to download.

Most of the films and how it works are also on the site: [designer.ostinos.com](https://designer.ostinos.com).

## Examples

| | | |
|:---:|:---:|:---:|
| [![Rolyn](examples/rolyn/poster.jpg)](examples/rolyn/preview.mp4) | [![Oryn](examples/oryn/poster.jpg)](examples/oryn/preview.mp4) | [![Story](examples/story/poster.jpg)](examples/story/preview.mp4) |
| [Rolyn](examples/rolyn): iOS, personal finance | [Oryn](examples/oryn): desktop file manager | [Story](examples/story): a story ad with a character |

Click a poster to watch with sound. Each folder has the film's beat map and how it was made. Rolyn and Oryn
carry their sources; the story film is the demo in the story template.

Also in the folder: [Oryn showreel](examples/oryn-reel), a 60 s cut created with the ogorama skill in a Claude Code session.
The [Lomi showreel](examples/lomi-reel) is a 30 s cut of the Lomi desktop app, made in a Claude Code session with
[HyperFrames](https://github.com/heygen-com/hyperframes) rather than the skill.

## Ovid

[Ovid](ovid) is the other way to a film, for when it has to be there in seconds: a native program written in Blood, with
its own rasterizer, H.264 and AAC encoders and MP4 writer. It takes a name, a claim, some facts and a track, or a short
story in JSON, and lays the shots on the track's beats. A vertical film of 20 seconds, 1080 × 1920 at 60 frames a second,
takes about two seconds with an NVIDIA card and about seven without. It is a program and a skill of its own, built from
[its folder](ovid): the commands below install ogorama only.

## Install

As a skill, where the command is `/ogorama`:

```bash
npx skills add og-response/motion-designer
```

As a Claude Code plugin from this repository's marketplace. Plugin commands carry the plugin's name, so there
the command is `/ogorama:ogorama`:

```
/plugin marketplace add og-response/motion-designer
/plugin install ogorama@motion-designer
```

For Codex, the same skill goes into its skills folder, where `$ogorama` calls it:

```bash
npx skills add og-response/motion-designer -g -a codex
```

From a clone you can link the skill folder instead:
`ln -s "$PWD/skills/ogorama" ~/.claude/skills/ogorama` (or `~/.codex/skills/ogorama`).
The skill names the few things that differ between agents (planning, helpers, looking at images) in
[harness](skills/ogorama/reference/harness.md).

It needs Node 22+, Chrome and Python 3.9+, and installs nothing by itself: anything optional (a voice or a music
model) is offered with its command and size, and installed only after a yes.

## Update

New versions land on `main`; nothing updates by itself. Pick the line for how you installed it:

```bash
npx skills update ogorama
```

As a Claude Code plugin, run `/plugin marketplace update motion-designer` in Claude Code, then restart it.
From a clone, `git pull` in the clone and link the folder again: it is `skills/ogorama` now.

**Coming from motion-designer.** The command is `/ogorama` now. The plugin moves over by itself with the update above; the
marketplace keeps its name. With `npx skills`, add it once more and remove `motion-designer`. Settings called
`MOTION_DESIGNER_…` and everything installed in `~/.cache/motion-designer` go on working, and so does every film
folder, which carries its own engine.

## Use it

Type `/ogorama` and say what you need; for a film of your app, in its repository:

- "A black car in the desert at dusk, and a giant worm comes out of the sand behind it. Vertical, a loop."
- "Here is a reel I like. Make one of that quality, but at sea, with a shark."
- "Make a 30-second launch film of this iOS app for our website."
- "We launch the desktop app next week. Make a film of the real UI, with the transfer finishing on the drop."
- "Make a 30-second story ad: the problem, our app, three features, and a sign-up button at the end."
- "Here's the track. Cut it so the drop lands when the dashboard appears."
- "Add an English voiceover and captions."
- "Make a 25-second trailer of my game, vertical, no voice."
- "A one-minute night race with everything that happens in one, in Blender."
- "Here is a clip from my phone. Let the folders fly off the laptop onto the wall, and show how it was made."
- "I need a thumbnail for this video."

A prompt that describes the video is enough: it says its plan in a few lines and works to the end alone. For a film
about your product it starts with a one-page brief: the idea, the world it lives in, and a shot list on beats with
numbers instead of adjectives.

| Part | What it does |
|---|---|
| direction | three ideas, one choice; a shot list; a look taken from one physical world, not from a preset of effects |
| pictures | `image.mjs` makes a set of pictures in one style through Codex (ChatGPT) or Gemini, or in your signed-in browser, cuts subjects out and lays them in depth |
| music | `score.mjs` writes an original score from a page of JSON in seconds; with blood-sound installed, modelled instruments play it; or your track is cut to the bar and the frame; or ACE-Step makes a recorded-sounding one. Small synthesised sounds sit on the actions |
| reels | two finished cinematic films to change with a prompt, a desert after sunset and a street in the rain; deserts, seas and towns at five hours of the day, a car, a worm, a shark, sand, spray and rain, and sound from the same numbers as the picture |
| 3D | with Blender 5 on the computer: shots modelled, moved and lit in code; a flat draft of the whole cut within minutes, smoke, sparks, cloth and figures with a skeleton, and a check for missing and odd frames |
| vfx | your own clip, tracked: screens cleaned and replaced, 3D things that fly through the room, water that pours out of a picture and floods it, each lit by the others; and a second video that shows how it was done |
| giant | your own clip, its camera solved in 3D from the picture alone: the ground breaks into solid blocks that fall, float and pile up, an armoured beast climbs out of it, snow is carried by the air it moves and water runs off it |
| finish | one pass on the graphics chip: grade, halation, grain, light, and transitions through the camera, all functions of time |
| voiceover | lines on the timeline in a local voice (Kokoro or Chatterbox, `say` for drafts), mixed at −16 LUFS over ducked music |
| checks | every frame is drawn and read by a program before anyone looks at a picture |
| covers | a thumbnail with the sizes a feed shows it at |

## How it works

A film is one web page, and every frame is a function of time, `seek(t)`. There are no timers and no random
numbers, so any frame can be rendered on its own, a render is exact to the frame and the film loops cleanly.

Screens are rebuilt in HTML from the app's code and screenshots. A mobile app stays inside the iPhone for the
whole film. A desktop app stays in its window, and the pointer moves only when it shows something. For Tauri,
Electron and web apps the real frontend can be captured instead, which is how [Oryn](examples/oryn) was made.

`check.mjs` draws the whole film in 5 to 15 seconds and reads it: text that is cut off, tiny, covered, faint or gone
too soon, one-frame flashes, empty gaps, freezes, cuts off the beat, a loop that does not close, frames that depend on
the order they are drawn in. It answers in a few lines of text, so the agent looks at far fewer pictures.

`render.mjs` draws the page straight into a canvas in headless Chrome, averages subframes in linear light for motion
blur, runs the finish and hands the frame to Chrome's own hardware encoder. A 1080p frame takes 10 to 30 ms, and
40 to 90 ms with 2× supersampling and motion blur. The MP4 file is written by 200 lines of JavaScript in this repository.

## Looks

A look starts from a physical world the subject belongs to and fills in one sheet: ground, ink, accent, type, light,
springs, camera, cuts. [Eight worked examples](skills/ogorama/reference/styles.md) show how, from painted
cinema for games to an app's own colours. The skill also carries a list of things it never does unless a brand already
does them: small items floating in a dark void, purple gradients, everything fading up from below, typed headlines.

## What's inside

```
skills/ogorama/
  SKILL.md       the film workflow, the rules, and where each part lives
  reference/     brief, types, look, motion, effects, letters, pictures, music, voiceover, phone, desktop, capture, checking, unique, rights, setup, vfx, giant
  templates/     the shared engine and starters: reel, street, photoreal, vfx, giant, blender, blank, mobile, desktop, story, letters, overlay, cover
  scripts/       new_film, check, blender, render, score, band, image, beats, music_edit, sfx, voiceover, assets, symbols, unique, build_single, doctor
.claude-plugin/  plugin.json and marketplace.json, so this repository is also the plugin
tests/           end-to-end tests of every script and template
evals/           behaviour evals for claude plugin eval
examples/        OGO 24, One Day, Eighteen Thousand, Breach, Behind You, Lights Out, Rolyn, Oryn, a story film, the skill-made Oryn showreel and the Lomi showreel
docs/launch-film the skill's own film
docs/showreel    the skill's showreel
ovid/            Ovid: films natively, in Blood, with a skill and an MCP server of its own
site/            the site, published to designer.ostinos.com by .github/workflows/pages.yml
```

## Requirements

`bash skills/ogorama/scripts/doctor.sh` shows what this machine has. `install.sh <tool>` next to it
installs one thing the usual way for the system: Homebrew on macOS, the package manager on Linux, winget on
Windows.

| For | Needs |
|---|---|
| films, checks, renders, music, sounds | Node 22+ and Chrome, Chromium or Chrome for Testing (`CHROME=/path` picks one) |
| cutting a track, voiceover, single file | Python 3.9+ with the standard library |
| 3D films | Blender (`install.sh blender` after your yes, or [blender.org](https://www.blender.org/download/)) |
| comparing a film with other videos (`unique.py`) | ffmpeg and numpy |
| pictures | `codex` or `agy` signed in to your own account, or the browser; they spend that subscription's limits |
| SF Symbols, cutting a subject out | Swift, on macOS |
| music played by modelled instruments (optional) | [blood-sound](https://github.com/anomalyco/blood-sound) (`install.sh blood-sound`, 150 MB to download, 25 MB kept; built with Clang) |
| recorded-sounding music (optional) | ACE-Step 1.5 (`install.sh acestep`, about 11 GB), or an ACE-Step server on a GPU machine (`OGORAMA_ACESTEP_URL`) |
| voiceover | macOS `say` for drafts; Chatterbox (`install.sh chatterbox`, about 4 GB, 8 GB with the Turbo sample) or Kokoro (`install.sh kokoro`, about 0.6 GB), each in its own environment |

`OGORAMA_HOME`, `~/.cache/ogorama` by default, holds Chrome for Testing, the Chatterbox and
Kokoro environments and ACE-Step.

## Music

The repository has no music files. Without a track of yours, `score.mjs` writes one for the film: chords, layers and
hits on the beats of the shot list, synthesised note by note, so it is original and exactly as long as the film.
ACE-Step 1.5 (MIT) is there for a more recorded sound. The example videos carry their soundtracks as the licences
allow, and each example says which track it uses and where to get it. There is also a list of
[places to get music you may use](skills/ogorama/reference/music-sources.md) and what their licences allow.

## Tests

```bash
python3 tests/test_plugin.py -v
claude plugin eval . --runs 1 --allow-tools Bash Write Edit --scaffold
```

The tests build and check every template, render video with sound and compare it with stills, recover a
synthetic track's tempo, downbeat and sections, cut and mix audio, pack fonts and SF Symbols, prove that
single-file builds match their sources, and make sure the checks catch random numbers, loop seams, CSS
transitions, broken frames and a frame that never finishes. Tools a machine doesn't have are skipped, with the
reason.

## License

MIT for the skill, Ovid, the templates and the example films' code. Rolyn, Oryn and Lomi are real apps by the author;
Appname in the story film, the race in Lights Out, the car and the beast in Behind You and the car and the station in OGO 24 are made up. Brand logos in
the Rolyn example belong to their owners. Music: "Digital Clouds" by Alejandro Magaña (Mixkit License) in Rolyn, "Ethereal Pulse" by Surf House Productions (CC BY 4.0) in
Oryn, and original ACE-Step tracks in the story film, the skill's own film and its showreel. The Lomi showreel has an original
score synthesized in code; the sound of Behind You and Lights Out, with its radio voices, is computed too. Voices made
with Chatterbox carry Resemble AI's inaudible watermark.
