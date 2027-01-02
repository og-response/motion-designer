# Films made of letters

`new_film.sh <dir> letters` starts one: a page of text whose letters leave their lines and dress a solid shape. Its engine, `device.js`, draws up to some 150,000 letters a frame on the graphics chip, with depth, focus, glow and a film curve. [breach](../../../examples/breach) is a whole film made with it.

## The idea first

The pleasure is in the turn: **a thing that is plainly text becomes a thing that is plainly alive**, and the viewer can still read it. So:

- **Say something true with the letters.** The film's own source, the product's code, the letter it was founded on, the names of the people. Not lorem ipsum, not falling green digits. `assets.py src/assets.js --text code=src/scenes.js` packs a file; it is `ASSETS.text.code` in the film.
- **One subject, one event.** An orca leaps; a flower opens; a hand closes. A shape that only turns is a screensaver.
- **Start from the plain page** and end on it, letter for letter: the loop closes by itself and people watch twice.
- **Let the letters behave like the material**: a sea swells, spray falls on parabolas, skin stretches. That, and not the number of letters, is what looks expensive.

## How it is built

```js
const world = letterWorld({ font: "Mono", weight: 700, glow: 0.3 });   // in build()
stage.append(world.canvas);
world.sky("vec3 sky(vec3 dir) { … }");
world.solid({ data, index, uniforms, glsl: { spot: "vec3 spot() { … }", paint: "vec3 paint(vec3 at, vec3 n) { … }" } });
world.letters({ data, uniforms, glsl: "Letter place() { … }" });
world.draw({ eye, pitch, yaw, roll, fov, focus, aperture, exposure, values: { … } });   // in apply(t)
```

- `data` is what a letter is born with (its place on the page, its place on the thing, its colour, its random number); `values` is what changes with `t`. `place()` answers where the letter is now: centre `p`, right `r`, up `u`, `size`, `ch`, light `col`, `a`. Mix two places by a number of time, each letter with its own delay.
- **Letters are light and add up; `solid` is what makes a body.** Without a dark mesh just under the letters, the far side shines through and the thing is a cloud. Give the mesh the same bend as the letters, pushed in by a centimetre.
- `curve(points)` draws a profile (a back, a belly, a petal) from a few numbers; `gridIndex(rows, cols)` makes the triangles; `inked(source)` gives lines of `[character, kind]` for colours.
- Lines run along the shape: `r` is the direction of reading, `u = cross(n, r)`. Check on a still that a word can be read; mirrored text is `r` the wrong way round.
- Smaller letters where the body is thin, fewer lines there: equal letters everywhere make fins and noses into noise.

## What makes it beautiful

- **One light**, warm, low and behind (a moon, a window), against a cool dark: rims, glints and spray all answer to it. Let two or three letters out of a hundred catch it fully.
- **The thing is dark and light in its own pattern** (an orca's white belly, a petal's edge). Tone carries the shape at phone size, long before the outline does.
- **Real letter sizes**: big ones close to the lens, soft from focus (`aperture` 0.015–0.03), readable ones in the middle, dust far away.
- **Slow the world, not the film**: a `curve` from film time to world time lets the leap hang for two seconds while everything keeps falling correctly.
- **White is the last thing to use.** Many letters on one spot burn out to a flat patch; lower the light of each until letters show inside the splash.

## Traps

- Every motion is closed-form: a parabola from birth time, waves as sums of sines. There is no simulation to step.
- The top-level names of `device.js` (`letterWorld`, `inked`, `curve`, `gridIndex`, `KEYWORDS`, `GLYPH_…`) are taken; a film that declares one again shows up as "build is not defined".
- A thing seen against the page needs a hole in the text or a shadow, not more brightness.
- At the horizon thousands of letters share a pixel: fade them with distance, leave out every second line far away, and let the mesh take over.
- The letters' canvas is the lowest layer of the stage, and the render takes it straight from the graphics chip (`data-behind`). Captions go over it; nothing in the page can go under it. For a canvas between two layers of the page there is `data-own` ([effects](effects.md#pictures-and-depth)).
- `--final` draws every frame at 8 moments and four times the pixels. Several Chromes share the work (`--jobs`): `breach`, 960 frames, takes half a minute on a fast desktop. Look at stills first all the same. Add `--cinema` when the picture is dark: without it a night sky changes its tint.
