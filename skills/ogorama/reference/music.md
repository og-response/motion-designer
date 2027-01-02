# Music and sound

Contents: [what it should do](#what-it-should-do) · [write it](#write-it) · [played by instruments](#played-by-instruments) · [the user's track](#a-track-the-user-has) · [a recorded sound](#a-recorded-sound) · [sounds for actions](#sounds-for-actions) · [check](#check)

The film's clock is the music's. Decide what the music does before making it, in one or two sentences of the brief.

## What it should do

- **Lead** in a teaser, a trailer, a product film, a montage: it builds, stops, and lands with the biggest picture. **Support** under words, a voice or an interface: few instruments, no melody over the text, low.
- **Tempo is the pace**: 84–100 calm, 100–112 weighty, 118–128 quick. The beat is the gap between actions, the bar a small scene.
- **An arc by shot**: start with one or two layers, add one at each new scene, and take everything away for a bar before the largest picture. Silence is the strongest sound.
- **Instruments from the world of the film**: earth and creatures: drone, taiko, ostinato; light apps: keys, pluck, shaker; technical: arp, tick, sub; brave brands: kick, clap, bass. A reference track gives tempo and role, never its melody or audio.

## Write it

```json
{ "bpm": 108, "beats": 52, "loop": false, "chords": ["Dm", "Dm", "Bb", "C"],
  "parts": [ { "at": 1,  "play": { "drone": 0.6, "heartbeat": 0.7, "tick": 0.4 } },
             { "at": 9,  "play": { "drone": 0.6, "ostinato": 0.5, "sub": 0.45 } },
             { "at": 25, "play": { "ostinato": 1, "strings": 0.9, "taiko": 0.9, "sub": 0.8 } },
             { "at": 41, "play": {} },
             { "at": 45, "play": { "strings": 1.2, "pad": 1, "taiko": 0.7, "sub": 0.7 }, "chords": ["Dm", "Bb"] } ],
  "hits": [ [1, "boom", 1, 0.6], [25, "riser", 4], [25, "braam", 4], [41, "boom"], [45, "reverse", 3], [45, "braam", 6], [49, "bell"] ] }
```

```bash
node $SKILL_DIR/scripts/score.mjs score.json audio/edit      # audio/edit.wav and .m4a, −16 LUFS, in a few seconds
```

- It is synthesised here, note by note: original, nothing to credit, exactly the film's length. It prints the `film({ BPM, BEATS })` line to use.
- `parts`: from beat `at`, these layers at these levels (1 is full); an empty `play` is silence with the tails ringing. `hits`: `[beat, sound, length in beats, level]`; `riser` and `reverse` END on their beat.
- Layers: `drone pad strings keys pluck arp ostinato bass sub kick taiko snare clap hat shaker tick heartbeat`. Hits: `boom braam riser reverse drop stab bell`. Chords: a letter, `#` or `b`, then nothing, `m 5 sus2 sus4 7 m7 maj7 dim add9 madd9`; one a bar, or `"bars": 2`.
- Three to five layers at a time. Put hits on the pictures that earn them, not on every cut.
- It sounds like a good synthesiser, not a band. Say so when the user expects acoustic music, and offer the ways below.

## Played by instruments

[blood-sound](https://github.com/anomalyco/blood-sound) models instruments and noises in code: no recordings, no account, nothing to credit in a film. `band.mjs` hands it the same `score.json`, so a film keeps its clock and only the players change.

```bash
bash $SKILL_DIR/scripts/install.sh blood-sound            # once, after the user's yes: downloads about 150 MB, builds for a minute, keeps 25 MB
node $SKILL_DIR/scripts/band.mjs score.json audio/edit    # audio/edit.wav and .m4a, −16 LUFS, about ten seconds
node $SKILL_DIR/scripts/band.mjs list                     # all 209 instruments with what each sounds like, 16 drum kits, 240 noises: search it, do not read it
```

It is built with Clang: on a Mac the Xcode command line tools have it (Apple silicon), on Linux `clang` and `lld`, on Windows LLVM and the Visual Studio Build Tools. The script checks first and says what is missing. Where it cannot be built, `score.mjs` plays the same file.

Three keys more than `score.mjs` knows, which it leaves alone:

```json
"players": { "keys": "felt_upright", "bass": "upright_bass", "lead": "muted_trumpet" }, "kit": "jazz_brush",
"lead": [ [9, "E5", 1.5], [10.5, "D5", 0.5], [11, "C5", 2, 0.8] ],
"sfx": [ [13, "steam_hiss", -6, 2], [17, "glass_clink"] ]
```

- `players`: an instrument for a layer, for `lead`, `stab`, `bell`. Without it: cello, tape strings, chamber strings, Rhodes, nylon guitar, harp, electric bass, taiko, vibraphone. A name it does not know is answered with the nearest ones. `kit`: `studio_tight`; also `jazz_brush` (brushes and a ride), `lofi_dusty`, `punchy_funk`, `cinematic`, `orchestral`.
- `lead`: `[beat, note, beats, level]`, a melody. Leave it out under words or a voice. `sfx`: `[beat, noise, dB, beats]`, on the picture.
- Every part is set to its loudness after it is played, so a level means the same for every instrument.
- To place hundreds of noises by the picture, write the cue sheet yourself, as [Nine Bars](https://github.com/og-response/motion-designer/tree/main/examples/nine-bars) does; `--cues` shows what one looks like.

## A track the user has

```bash
python3 $SKILL_DIR/scripts/beats.py audio/source/track.mp3 --json audio/grid.json
python3 $SKILL_DIR/scripts/music_edit.py audio/source/track.mp3 audio/grid.json --from-bar 4 --bars 25 --out audio/edit
```

- `beats.py` prints the tempo, where bar 1 starts, and a row per bar: loudness with `drop` and `breakdown`, `hits` a beat, `bright`, `fill` (a bed stays under 30 %), `crest`. If the downbeat is `uncertain` or a section starts a beat off the bar lines in the table, move `bar1` in the JSON by one beat. `--beats-per-bar 3` for a waltz. `--bpm 96` when the tempo is known: soft music without drums can be misheard, and a score of your own says it itself.
- The reveal sits on a downbeat of the film (1, 5, 9 …): start bar = drop bar − (reveal beat − 1) / 4. Begin and end on phrase edges.
- `music_edit.py` cuts whole bars to whole frames and prints `BPM`, `BEATS` and the film beat of each drop. Cut only on bar lines; never stretch, re-pitch or splice inside a bar. If the story needs more time, change the holds.
- Keep the original in `audio/source/` and write `audio/SOURCE.md`: title, artist, address, licence, bars used.
- Finding one: [music sources](music-sources.md), three candidates with licence and link; a download needs the user's yes.

## A recorded sound

ACE-Step 1.5 makes a track with real-sounding instruments from a caption, on this computer. It is 11 GB, so only when `doctor.sh` already lists `acestep` or the user agreed to install it.

```json
{ "bpm": 104, "key": "D major", "seconds": 64, "takes": { "rhodes": { "seed": 17, "caption": "A calm lo-fi instrumental with warm Rhodes chords, soft drums and a round bass. Minimal, for a friendly product video. No vocals." } } }
```

```bash
python3 $SKILL_DIR/scripts/music_gen.py music.json --plan-only     # plans each take and says how it will sound (20 s)
python3 $SKILL_DIR/scripts/music_gen.py music.json rhodes          # renders the one that fits: audio/source/ace-rhodes.wav
python3 $SKILL_DIR/scripts/music_gen.py --hear reference.mp3       # describes any track in words
```

Drop plans that drift from the caption before rendering, make 16–32 bars more than the film needs, then cut as above. `OGORAMA_ACESTEP_URL` uses a server on another machine.

## Sounds for actions

`cues()` in `scenes.js` returns `[sound, time, { note, gain, pan }]` with the times `apply()` uses: `note` is a step of the key's five-note scale (0 the key, 5 an octave up), `gain` in dB (−6 is half), `pan` −1 left to 1 right.

| | |
|---|---|
| `whoosh` | a camera move, a scene pushed in |
| `thud` | something heavy lands |
| `click` `tick` `pop` | a tap; a counter's step; a small thing appearing |
| `swish` `blip` `hop` `chime` | a line drawn; an item added; a jump; the end |

```bash
node $SKILL_DIR/scripts/render.mjs cues src/index.html audio/cues.json
python3 $SKILL_DIR/scripts/sfx.py audio/cues.json --key "D minor" --music audio/edit.wav --music-gain 0.9 --out audio/mix
```

`--music-gain`: 0.9 when the music leads, 0.32 when it supports. One sound for each action that matters, on the frame it happens. Render with `--audio audio/mix.wav`; a voiceover goes on top with `"music": "audio/mix.wav"`.

## Check

`audio.mjs lufs audio/edit.wav` is −16 ± 0.5. `check.mjs` prints the beats the cuts fall on. Look for the arc in the bar table of `beats.py --bpm <the score's>`: the loudest bar is the picture you built the film for. You cannot hear it, so say that to the user and invite their ear.
