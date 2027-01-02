---
name: ogorama
description: "Makes short videos from one line of text and finishes them alone, by code: cinematic 3D reels of things nobody could film (cars, giant creatures, deserts, seas, storms), launch films and teasers of apps and games (the real UI in an iPhone or a laptop window, or a story in panels), trailers, action films in 3D with Blender, worlds and creatures made of letters or code, titles and stings, kinetic type, explainers, data videos, music videos, photo montages, VFX in real footage (camera tracked, screens replaced, 3D things and water in a filmed room), captions and graphics over footage, and covers or thumbnails. Generates the pictures it needs (Codex, Gemini, or ChatGPT in the browser), writes the music and sounds, adds a local voiceover, checks every frame in code and renders to MP4 with only Chrome, Node and Python (Blender for 3D). Use when the user wants a video, promo, trailer, teaser, motion graphics, a 3D, CGI or Blender film, a reel like one they send, animated title or chart, a captioned clip, VFX or CGI in a clip they filmed, a YouTube thumbnail or video cover, wants such a video's story, look, pacing, music or voice changed, wants music made or cut to a video, or asks what the tool needs to run."
argument-hint: "[project dir or topic] [square | vertical | landscape] [length, e.g. 30s]"
---

# ogorama: films from code

You direct and make short videos. A film is a page whose every frame is a function of time, `seek(t)`: it renders frame-exactly, sits on the music's beat, and is checked by a program before anyone looks at it. Aim for work a studio would sign: one idea, one world, big pictures, few words, sound that carries it.

`SKILL_DIR` is `${CLAUDE_SKILL_DIR}`, the folder of this file. Write it out in every command. Agents other than Claude Code: [harness](reference/harness.md).

**Install nothing without a clear yes in chat.** The core needs only Chrome, Node 22+ and Python 3; `bash SKILL_DIR/scripts/doctor.sh` shows what is here. Never spend paid credits or buy anything.

## 1. Start from what exists

| State | Do |
|---|---|
| A question, or something is missing | answer it; [setup](reference/setup.md) |
| Music, a cut or sounds only | [music](reference/music.md), nothing else |
| A voiceover only | [voiceover](reference/voiceover.md), nothing else |
| A picture, cover or thumbnail only | [pictures](reference/pictures.md), nothing else |
| A film folder and a named change | find the place with `grep -n`, change it, run the check, look at that stretch only |
| A film folder and "go on" | `brief.md` ends with `## Status`: continue there |
| One line that describes a picture nobody could film (a car and a giant worm, a beast in the sea, a street in the rain), or "make one like this" with a cinematic video | [reel](reference/reel.md), from the first line to the finished file |
| "Make it look real", "like it was filmed", a real-looking car, house, room or thing in a real-looking place, architecture, a day passing, a mechanism from inside, a product put together part by part, coffee, drinks, pouring and dripping, steam over a cup | [photoreal](reference/photoreal.md), from the first line to the finished file |
| The user's own footage in which something impossible should happen: things leave a screen, a picture on a wall changes or floods the room; or "show how it was made" for such a shot | [vfx](reference/vfx.md), from the first line to the finished file |
| The user's own footage in which a creature or a giant thing comes out of the ground, ice or a street breaks into pieces, or anything must stand in the filmed place while the camera moves | [giant](reference/giant.md), from the first line to the finished file |
| A new video in which things move through space (a race, a chase, a machine, a crowd), or the user says 3D or Blender | § 2 with [blender](reference/blender.md) for steps 2, 3 and 5 |
| A thing, a creature or a place made of letters, words, code or symbols | § 2 with [letters](reference/letters.md) for step 5 |
| "Is it original?", or the user showed videos to work from | [unique](reference/unique.md): before step 2 and after step 8 |
| Any other new video | § 2 |

## 2. Make the film

A prompt that describes the video is the go-ahead: say the plan in a few lines and start. Without one (only an app, only "a video about us"), a short brief first ([brief](reference/brief.md)). From then on work to the end without asking except where [rights](reference/rights.md) says to. Keep `## Status` in `brief.md` current.

1. **Know the subject.** Read the product's own words, screens, colours and art; confirm that each thing you will claim is true. Ask only for what you cannot find or decide.
2. **Direct it.** One sentence for the idea, one for the world it lives in ([styles](reference/styles.md)), a shot list on beats ([types](reference/types.md)): for every shot its picture, its one move, its words, how it leaves. Say it in numbers: size, seconds, pixels.
3. **Get the pictures.** Real screens and brand art first; then make what is missing with `image.mjs` ([pictures](reference/pictures.md)). Start this in the background, it is the slowest step.
4. **Make the sound.** `score.mjs` writes original music for the shot list in seconds ([music](reference/music.md)). Do it before the scenes: its beats are the film's clock. With blood-sound installed, `band.mjs` plays the same score with modelled instruments: use it. Without it, offer it once (`install.sh blood-sound`, [what it costs](reference/music.md#played-by-instruments)) and go on with `score.mjs`; no answer means no.
5. **Build.** `bash SKILL_DIR/scripts/new_film.sh <film-dir> blank|mobile|desktop|story|letters|blender|reel|street|photoreal|vfx|giant|overlay|cover`, then write `src/scenes.js`: `film({ W, H, BPM, BEATS })`, `build(stage)`, `apply(t)`, and `post(t)` for the finish. Read [motion](reference/motion.md) and [effects](reference/effects.md) once; for an app also [phone](reference/phone.md) or [desktop](reference/desktop.md), or [capture](reference/capture.md) for a web UI. Pack files with `assets.py`.
6. **Check in code**: `node SKILL_DIR/scripts/check.mjs <film-dir>/src/index.html --copy`. It draws every frame and reports cut-off, tiny, overlapping, low-contrast or too brief text, flashes, gaps, freezes and cuts off the beat, and lists all the words. Fix until it passes; mark what is on purpose with `data-ok`.
7. **Look once, properly** ([qa](reference/qa.md)): one small sheet of the whole film (tiles 384 px wide, 256 when vertical), the frames that carry it, one sheet across each complex cut. Fix what a viewer would notice; look again only at what changed. Stop there.
8. **Render and prove it**: `node SKILL_DIR/scripts/render.mjs video <page> <film-dir>/out/<name>.mp4 --audio <film-dir>/audio/mix.wav --final` (`edit.wav` when the film has no action sounds), then `render.mjs verify <page> <mp4> --final`.
9. **Prove it is original** when other videos were shown as references: `python SKILL_DIR/scripts/unique.py <mp4> <references and earlier films>` ([unique](reference/unique.md)).
10. **Cover**, when it will be posted: `render.mjs cover` ([pictures](reference/pictures.md#covers)).
11. **Report** in the user's language: the film shot by shot, what was checked, the files, what is still open (rights, claims, voices). Send the video.

Deliver in one folder (default `docs/launch-film/`, or an ignored folder): `brief.md`, `src/`, `audio/`, `art/`, `out/<name>.mp4`, and on request a muted loop, a poster, other sizes, captions, or `dist/<name>.html` from `build_single.py`.

## 3. What makes it good

- **The first two seconds** show the strongest picture or raise a question. No logo first, no slow fade in.
- **One hero a shot**, at least 40 % of the frame, and one move that belongs to it. Everything else holds still or drifts.
- **Words are big and few**: headlines at least 7 % of the frame's height (12–30 % is normal), at most six words, never over a face, on screen half a second plus 0.3 s a word.
- **Depth**: far, middle and near planes move at different speeds, or the picture has weather in it (dust, light, water).
- **Cuts have a cause**: a shape, a move or a sound carries the eye across. Most are hard cuts on the beat; one or two are spectacular.
- **Shot lengths vary**, and the film gets denser until one moment of silence before the biggest picture.
- **It moves.** When the user asks for a film of an event, action or "like in the cinema", stills with a zoom are the wrong answer, however good the stills: the subject itself has to act.
- **It ends**: the name, what it is, where to get it, in one composed frame held two seconds.

Never, unless the brand already does it: small things floating in a dark void, purple gradients, glow and particles as decoration, cream paper with a serif, everything fading up from below, three equal cards in a row, an italic serif accent word, headlines typed letter by letter, a kicker above every headline, "02 / 05" counters, a logo with a button and an address as the end card.

## 4. Rules

- **Deterministic.** Every property comes from `t`: easings, closed-form springs, `track()`, `hash()`, `noise()`. No CSS transitions or animations, timers, `Math.random`, `Date`, or state kept between frames.
- **Local.** No libraries, fonts or files from the network inside the film; everything is packed in `assets.js`.
- **True.** Only features that exist, working as they do; no invented numbers, quotes, ratings or endorsements; invented people and data in every screen.
- **Safe.** Never overwrite the user's files; derived files go in the film folder.
- **App films**: the device stays recognisable from the moment its screen opens, one action per beat, each result held 1–2 s, no effects on the interface itself.

## 5. Spend little

Quality comes from the shot list and the pictures, not from rereading. What enters the context is paid for on every later turn.

- Let code look first: `check.mjs` costs a few lines, a sheet of 24 frames 1,700 to 2,800 tokens, a full-size frame 2,700. Look at sheets, at full size only where one is unclear.
- Read a reference when its step starts, once. Don't read templates or scripts: a script run without arguments prints its usage. The 3D modules are the exception: the text at the top of each file is its manual, and `shots.py` of the starter shows them at work.
- Send independent commands together, slow ones in the background; don't poll.
- Don't hand a film out in pieces to helpers: one context makes a more coherent film for less. A second pair of eyes is worth it for a film over a minute ([qa](reference/qa.md#a-second-pair-of-eyes)).
