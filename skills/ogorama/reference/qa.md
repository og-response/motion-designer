# Checking a film

Code finds what is broken, eyes find what is dull. In that order, once each.

## 1. The check

```bash
node $SKILL_DIR/scripts/check.mjs film/src/index.html --copy        # 5–15 s; add --no-loop, --size 1080x1920, --dist one.html
```

It draws every frame and fails on: clocks, timers, randomness or CSS animation in the sources; a frame that throws; a loop that does not close; frames that depend on the order they are drawn in; text cut off, off the frame, lying on other text or melting into the picture behind it; stray one-frame flashes and empty gaps. It warns about the template's own text, small text (under 2.6 % of the short side), words shown too briefly, low contrast, words under a phone app's buttons, cuts off the beat, stretches with no movement, equal shot lengths. Against frames from `draft/` contrast is only a warning: check again when they are rendered. It prints how much each beat moves and, with `--copy`, every line of text with its time and size: proofread that, not frames.

Fix each line or mark it as meant: `data-ok="size hold overlap cut contrast safe"` on the element; `data-ui` on a drawn interface, whose small print is not copy. Never mark something to make it pass.

## 2. One look

```bash
node $SKILL_DIR/scripts/render.mjs sheet film/src/index.html out/all.png 0 28 0.8 --fresh 7 --width 384     # the whole film, near-repeats left out; --width 256 for a vertical film
node $SKILL_DIR/scripts/render.mjs sheet film/src/index.html out/cut.png 4.0 4.8 0.08                      # across one warped cut
node $SKILL_DIR/scripts/render.mjs stills film/src/index.html out/st 3.6,14.9,27                          # full size, only if unclear
```

Ask, in this order: Would I stop scrolling at the first tile? Can I tell what it is and for whom? Is each shot's subject large, clear, and not under words? Do neighbouring shots differ in size, angle and colour? Is there one picture I will remember? Does it look like one world?

Write down what a viewer would notice, worst first, and fix those. **P0**: wrong, unreadable or broken. **P1**: weak picture, dead stretch, wrong emphasis. Leave the rest. Check again in code, look only at the stretches you changed. A second round only for an open P0. No marks out of ten: they always end at eight.

| You see | Do |
|---|---|
| words over a face or a bright area | move the picture, not the words; a gradient of the shadow colour |
| everything the same size | one thing at 40–70 % of the frame, the rest a third of it |
| a still with a caption | planes, motes, a closer crop, or cut it |
| the subject shows twice behind its cutout | blur the picture behind by 30 px or more, darken it |
| soft picture | less zoom, or a closer second picture |
| an app's phone or window lost in a close-up | keep both its sides in frame |
| a result gone too soon | a hold after it |
| something fast shows several times over, at 24 or 30 frames a second | more steps of motion blur: `--final --blur 40`, slower to render |
| it feels long | cut the weakest shot; do not speed up the rest |

## 3. Render and prove

```bash
node $SKILL_DIR/scripts/render.mjs video film/src/index.html out/name.mp4 --audio audio/edit.wav --final    # in the background
node $SKILL_DIR/scripts/render.mjs verify film/src/index.html out/name.mp4 --final
```

`--final` is drawn at 2× with motion blur. `verify` compares frames, size, length and a picture from the middle with the film, and reports the sound. Then, on request:

- `render.mjs mute in.mp4 out-loop.mp4`: a silent copy for autoplay; `render.mjs mux in.mp4 mix.m4a out.mp4`: another soundtrack; neither renders again.
- `--size 1080x1920`: another format (check it first); `--out-scale 2`: 4K; `--codec hevc`, `--quality 26`: smaller files.
- `render.mjs cover <page> out/poster.png <t>`: a poster. On a feed that shows frame 0, make sure frame 0 is a finished picture.
- `python3 $SKILL_DIR/scripts/build_single.py film/src/index.html dist/name.html`, then `check.mjs … --dist dist/name.html`: one self-contained page.

## A second pair of eyes

For a film over a minute, or when the user asks for a review: one helper with a clean context gets the sheet's path, the shot list and this file's "One look", and returns at most ten lines, `time · what a viewer sees · fix`. Not one helper per stretch.
