# motion-designer

An agent skill for Claude Code and Codex that makes short videos on its own, from the idea to the finished file:
launch films and trailers for apps and games, titles, kinetic type, explainers, data videos, music videos, graphics
over footage, covers and thumbnails, and, with Blender, action films modelled and animated in 3D. It directs the
film, makes the pictures it is missing with ChatGPT or Gemini, writes the music, times every move to it, checks
every frame in code and renders to MP4.

Everything runs on what a developer's computer already has, a Mac, Windows or Linux: Chrome, Node and Python. No video tools, no packages, no
model downloads. Only the 3D films need one more program, Blender.

[![Lights Out, a night race in one minute](examples/lights-out/poster.jpg)](examples/lights-out/preview.mp4)

Lights Out: a whole night race in one minute, every car, spark and engine note made by code in Blender and Python.
What it taught is now the skill's 3D route. [How it was made](examples/lights-out).

[![The motion-designer launch film](docs/launch-film/poster.jpg)](docs/launch-film/preview.mp4)

This is the skill's own launch film, made with the skill in one Claude Code session. The music was generated
on the same Mac with ACE-Step and the voice with Chatterbox. [How it was made](docs/launch-film).

[![The motion-designer showreel](docs/showreel/poster.jpg)](docs/showreel/preview.mp4)

And its showreel: 45 seconds of motion design, how the skill works and three films made with it, cut to an
original track made on the same Mac. [How it was made](docs/showreel).

All the films and how it works are also on the site: [designer.ostinos.com](https://designer.ostinos.com).

## Examples

| | | |
|:---:|:---:|:---:|
| [![Rolyn](examples/rolyn/poster.jpg)](examples/rolyn/preview.mp4) | [![Oryn](examples/oryn/poster.jpg)](examples/oryn/preview.mp4) | [![Story](examples/story/poster.jpg)](examples/story/preview.mp4) |
| [Rolyn](examples/rolyn): iOS, personal finance | [Oryn](examples/oryn): desktop file manager | [Story](examples/story): a story ad with a character |

Click a poster to watch with sound. Each folder has the film's beat map and how it was made. Rolyn and Oryn
carry their sources; the story film is the demo in the story template.

Also in the folder: [Oryn showreel](examples/oryn-reel), a 60 s cut created with the motion-designer skill in a Claude Code session.
The [Lomi showreel](examples/lomi-reel) is a 30 s cut of the Lomi desktop app, made in a Claude Code session with
[HyperFrames](https://github.com/heygen-com/hyperframes) rather than the skill.

## Install

As a skill, where the command is `/motion-designer`:

```bash
npx skills add og-response/motion-designer
```

As a Claude Code plugin from this repository's marketplace. Plugin commands carry the plugin's name, so there
the command is `/motion-designer:motion-designer`:

```
/plugin marketplace add og-response/motion-designer
/plugin install motion-designer@motion-designer
```

For Codex, the same skill goes into its skills folder, where `$motion-designer` calls it:

```bash
npx skills add og-response/motion-designer -g -a codex
```

From a clone you can link the skill folder instead:
`ln -s "$PWD/skills/motion-designer" ~/.claude/skills/motion-designer` (or `~/.codex/skills/motion-designer`).
The skill names the few things that differ between agents (planning, helpers, looking at images) in
[harness](skills/motion-designer/reference/harness.md).

It needs Node 22+, Chrome and Python 3.9+, and installs nothing by itself: anything optional (a voice or a music
model) is offered with its command and size, and installed only after a yes.

## Update

New versions land on `main`; nothing updates by itself. Pick the line for how you installed it:

```bash
npx skills update motion-designer
```

As a Claude Code plugin, run `/plugin marketplace update motion-designer` in Claude Code, then restart it.
From a clone, `git pull` in the clone; the linked skill folder follows it.

## Use it

Open your app's repository, type `/motion-designer` and say what you need:

- "Make a 30-second launch film of this iOS app for our website."
- "We launch the desktop app next week. Make a film of the real UI, with the transfer finishing on the drop."
- "Make a 30-second story ad: the problem, our app, three features, and a sign-up button at the end."
- "Here's the track. Cut it so the drop lands when the dashboard appears."
- "Add an English voiceover and captions."
- "Make a 25-second trailer of my game, vertical, no voice."
- "A one-minute night race with everything that happens in one, in Blender."
- "I need a thumbnail for this video."

It starts with a one-page brief: the idea, the world it lives in, and a shot list on beats with numbers instead of
adjectives. After a yes it works to the end alone.

| Part | What it does |
|---|---|
| direction | three ideas, one choice; a shot list; a look taken from one physical world, not from a preset of effects |
| pictures | `image.mjs` makes a set of pictures in one style through Codex (ChatGPT) or Gemini, or in your signed-in browser, cuts subjects out and lays them in depth |
| music | `score.mjs` writes an original score from a page of JSON in seconds; or your track is cut to the bar and the frame; or ACE-Step makes a recorded-sounding one. Small synthesised sounds sit on the actions |
| 3D | with Blender 5 on the computer: shots modelled, moved and lit in code; a flat draft of the whole cut within minutes, smoke, sparks, cloth and figures with a skeleton, and a check for missing and odd frames |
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
springs, camera, cuts. [Eight worked examples](skills/motion-designer/reference/styles.md) show how, from painted
cinema for games to an app's own colours. The skill also carries a list of things it never does unless a brand already
does them: small items floating in a dark void, purple gradients, everything fading up from below, typed headlines.

## What's inside

```
skills/motion-designer/
  SKILL.md       the film workflow, the rules, and where each part lives
  reference/     brief, types, look, motion, effects, pictures, music, voiceover, phone, desktop, capture, checking, rights, setup
  templates/     the shared engine and starters: blank, mobile, desktop, story, overlay, cover
  scripts/       new_film, check, render, score, image, beats, music_edit, sfx, voiceover, assets, symbols, build_single, doctor
.claude-plugin/  plugin.json and marketplace.json, so this repository is also the plugin
tests/           end-to-end tests of every script and template
evals/           behaviour evals for claude plugin eval
examples/        Lights Out, Rolyn, Oryn, a story film, the skill-made Oryn showreel and the Lomi showreel
docs/launch-film the skill's own film
docs/showreel    the skill's showreel
site/            the site, published to designer.ostinos.com by .github/workflows/pages.yml
```

## Requirements

`bash skills/motion-designer/scripts/doctor.sh` shows what this machine has. `install.sh <tool>` next to it
installs one thing the usual way for the system: Homebrew on macOS, the package manager on Linux, winget on
Windows.

| For | Needs |
|---|---|
| films, checks, renders, music, sounds | Node 22+ and Chrome, Chromium or Chrome for Testing (`CHROME=/path` picks one) |
| cutting a track, voiceover, single file | Python 3.9+ with the standard library |
| 3D films | Blender (`install.sh blender` after your yes, or [blender.org](https://www.blender.org/download/)) |
| pictures | `codex` or `agy` signed in to your own account, or the browser; they spend that subscription's limits |
| SF Symbols, cutting a subject out | Swift, on macOS |
| recorded-sounding music (optional) | ACE-Step 1.5 (`install.sh acestep`, about 11 GB), or an ACE-Step server on a GPU machine (`OGORAMA_ACESTEP_URL`) |
| voiceover | macOS `say` for drafts; Chatterbox (`install.sh chatterbox`, about 4 GB, 8 GB with the Turbo sample) or Kokoro (`install.sh kokoro`, about 0.6 GB), each in its own environment |

`OGORAMA_HOME`, `~/.cache/ogorama` by default, holds Chrome for Testing, the Chatterbox and
Kokoro environments and ACE-Step.

## Music

The repository has no music files. Without a track of yours, `score.mjs` writes one for the film: chords, layers and
hits on the beats of the shot list, synthesised note by note, so it is original and exactly as long as the film.
ACE-Step 1.5 (MIT) is there for a more recorded sound. The example videos carry their soundtracks as the licences
allow, and each example says which track it uses and where to get it. There is also a list of
[places to get music you may use](skills/motion-designer/reference/music-sources.md) and what their licences allow.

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

MIT for the skill, the templates and the example films' code. Rolyn, Oryn and Lomi are real apps by the author;
Appname in the story film and the race in Lights Out are made up. Brand logos in the Rolyn example belong to their owners. Music: "Digital
Clouds" by Alejandro Magaña (Mixkit License) in Rolyn, "Ethereal Pulse" by Surf House Productions (CC BY 4.0) in
Oryn, and original ACE-Step tracks in the story film, the skill's own film and its showreel. The Lomi showreel has an original
score synthesized in code, and so do Lights Out's music, sounds and radio voices. Voices made with Chatterbox carry Resemble AI's inaudible watermark.
