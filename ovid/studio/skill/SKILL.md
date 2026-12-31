---
name: ovid
description: Makes finished short videos from a name, a claim and a few facts, or from a short JSON story, natively on this machine, in two to ten seconds - vertical 9:16 for TikTok, Reels and Shorts, or 16:9, 1:1 and 4:5, up to 4K - with every cut, word and hit on the beats of a track. Finds the drop of any music file by itself, sets Russian and English type, has kinetic words, counters, lists, screenshots, code that changes, a 3D ring, a wall of shots and an end card. Use when the user wants a promo, teaser, launch clip, reel, short, motion graphics, kinetic type or any video cut to music (phonk and the like), names Ovid, or wants such a video in another size. Not for filmed or generated footage, talking heads, voiceovers or captions on a video.
---

# Ovid: a video from a few facts, or from a story

`OVID` below is `SKILL_DIR/ovid.exe`, SKILL_DIR being the folder of this file.
If the tools `ovid_film`, `ovid_guide`, `ovid_listen`, `ovid_look` and
`ovid_make` are there, use them in place of the commands: they do the same.

First know the subject. Take the words, numbers and pictures from the product
itself; claim nothing you have not seen. Music is the user's own track, or one
they name: without one, say so and offer a silent film; do not download music
unasked.

## A promo, a release, an announcement: one call

Write `NAME.json` in the user's folder and run `OVID film NAME.json NAME.mp4`:

```json
{ "film": "promo", "name": "Ovid", "claim": "Your code makes *the video*", "line": "Films from code",
  "facts": ["60 fps in every film", "No browser", "Any size"], "images": ["app.png"], "music": "track.mp3" }
```

- `film`: `promo`, `release` (opens on the name; give it with the version) or
  `announcement` (short).
- `claim`: 3 to 7 words. `*stars*` mark what stands out.
- `facts`: up to 8 of 1 to 4 words; one that begins with a number climbs to it.
- `images`: up to 4, the strongest first: it comes on the drop.
- `size` (`9:16`, `16:9`, `1:1`, `4:5`), `resolution` (`1080p`, `1440p`, `4k`)
  and `colors` (`dark`, `light`, `accent`) if they should be others.

It writes the film, moments of it as `NAME.look.png` and its story as
`NAME.story.json`. Look at the picture once. If a word is wrong, change the
brief and run it again with `--replace`.

## Any other film

1. `OVID guide` once: the fields of a story and the kinds of shots. To change
   one shot of a film made from a brief, start from its `NAME.story.json`.
2. `OVID listen TRACK` tells a track's tempo and drops.
3. Write the story to `NAME.json`. 5 to 8 shots, 12 to 25 seconds, few words.
   Leave out `beats` and `start`: Ovid times it.
4. `OVID look NAME.json NAME.png`, then look at the picture. Put right all it
   lists and all you would not show, and look again.
5. `OVID make NAME.json NAME.mp4`. It never writes over a file unless told
   `--replace`. `--draft` is a rough one in a second. An NVIDIA card draws and
   encodes the film by itself; `--no-card` is for a file that has to be the
   same on every machine.

## Then

Give the user the video, say what happens in it, and pass on the credit the
track's licence asks for: look for a text file beside the track, or ask where
it is from. Another size of the same film is the same brief or story with
another `size`: look at it again, the type is set anew.
