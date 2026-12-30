# Motion

Everything is a function of `t` (seconds). `apply(t)` in `scenes.js` sets every property of every layer from `t` alone.

## The clock

```js
film({ W: 1920, H: 1080, BPM: 108, BEATS: 52, loop: false, holds: [[7.9, 2]] });   // first line of scenes.js
B(9)            // the time of beat 9, counted from 1; B(9.5) is half a beat later
```

- `BPM` and `BEATS` are what `score.mjs` or `music_edit.py` printed, unrounded. `loop: false` for a film that ends; without it the last frame has to meet the first (`loop(t, cycles)` gives motion that does).
- A hold `[at, len]` adds whole beats before every beat from `at` on: change the time a viewer gets without retiming the rest.
- Pictures change on beats 1, 5, 9 …; words and details in between. Not everything on the beat: small things land 0.05–0.1 s after it.

## Numbers

| What | Time and curve |
|---|---|
| A thing arrives | 0.35–0.5 s, `E.out`, or `spring(t, t0, 0.45, 0.85)`; overshoot (damping under 0.8) for toys and hits only |
| It leaves | 0.2–0.25 s, `E.in`; most things are simply cut away with the shot |
| Lines of a headline | 0.4 s each, a beat or half a beat apart; related items 0.02–0.06 s apart, unevenly |
| Interface changes | 0.25–0.35 s, `E.snappy`; a tap: finger 0.08 s before the beat, press on it, result 0.1 s after |
| Camera move | 0.8–1.4 s, `E.smooth`; or a drift through the whole shot, 5–15 % |
| A hit | full size on the beat, settled in 0.25 s; shake 0.3–0.5 s, 12–26 px |
| Landed titles | still. No breathing, no float |

One main move per shot. Two things never move at once unless one causes the other. Bigger things move slower. Keep the direction of travel across a cut.

## Leaving a shot

Mostly a hard cut on a beat, from motion into motion. For the few that carry the film:

| Cut | How |
|---|---|
| Through an object: an eye, a door, a button | push in (0.35 s, `E.in`) and `warpCut(t, at, "zoom", 0.6)` in `post(t)` |
| An object becomes the world | `mixRect` from its rect to the frame, 0.65 s, contents appear after |
| The camera is thrown | `warpCut(t, at, "whip" or "whipUp", 0.45)`, both shots drifting that way |
| A colour floods from what was touched | `iris(el, p, x, y)`, 0.4 s |
| Match | the same shape, place and size in both shots, hard cut |
| Silence | the music stops, one long still picture |

At most three warped cuts in 30 s, never two of a kind in a row. No crossfades, except time passing.

## Tools

| Call | Use |
|---|---|
| `prog(t, t0, dur, E.x)` | 0 → 1 with an easing: `out`, `in`, `smooth`, `inOut`, `snappy` |
| `spring(t, t0, response, damping)` | what lands; `clamp` it where overshoot would uncover something |
| `track(t, base, [{ t, to, d, e }, { t, to, spring }])` | a value with several moves in a row |
| `press`, `pulse(t, t0, dur)`, `loop(t, cycles)` | a tap; 0 → 1 → 0; motion that closes with the film |
| `rise(el, p)`, `sink(el, p)` | text in a `.mask` coming up or leaving |
| `roller(host, css)` + `roll(r, t, steps)` | a value that rolls to the next |
| `mixRect(a, b, p)` + `rectCss(el, r)` | one shape becoming another |
| `measure(text, size, weight, css)` | the real width of set text; `css` as in a style attribute. A line that fills 768 px: `size = 100 * 768 / measure("RED SLIPS", 100, 800, "font-family:Futura")` |
| `show(el, on)`, `setT(el, v)`, `sym(key, size, color)` | visibility, transform, an SF Symbol |

`$` holds every element with `data-k` after `collect(stage)`. The stage's own size is `FILM.W` × `FILM.H`; `V` is true when it is vertical.

## Traps

- Show a layer at the same `t` its motion starts, or it flashes in its end position.
- One owner for each property. Two scenes moving one layer: combine with `track()`.
- Text at rest sits on whole pixels: `Math.round` its resting place.
- A mask cuts descenders: height at least 1.2 × the font size.
- Spring overshoot on a sheet uncovers what is behind it: `clamp(spring(…))`.
