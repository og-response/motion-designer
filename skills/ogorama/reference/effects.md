# Effects

In every film: `fx.js` (functions of `t`) and `look.js` (one pass over the finished picture). Read this list, not the files. Call them from `apply(t)`; *markup* goes into `build(stage)`, last in the stage so it lies on top. Randomness is `hash(i, seed)`, never `Math.random`.

## Pictures and depth

| Call | Gives |
|---|---|
| `plane(key, src, { bleed, at, css })` *markup* + `planes({ far: 0.35, hero: 1, front: 1.3 }, { x, y, s, r })` | one camera over flat pictures at different depths: ground 0.05–0.3, rear 0.4, subject 1, front 1.2–1.4. `bleed` is how much larger than the frame the picture is; an error says how much a move needs |
| `motesLayer(key)` *markup* + `motes($.key, t, { n, color, size, rise, sway, wind, alpha, camera })` | dust, embers, spores, bubbles in the air of a picture; `rise` below 0 falls |
| `clipLayer(key, src)` *markup* + `clip($.key, t, { from, rate })` | a video file inside the film, exact to the frame |
| `<canvas data-own>` *markup*, a direct child of the stage | a canvas you draw yourself with WebGL (a swarm, sparks, water) between the layers of the page: what comes before it in the stage lies under it, what comes after lies over it, and there may be several. Inside the page a live WebGL canvas stops Chrome dead after some hundred frames. Ask for `preserveDrawingBuffer: true`, never call `gl.finish()` (Chrome then keeps every picture it was handed, some 11 GB of card memory instead of 2), and hide or fade the canvas with its own inline style; CSS transforms on it are not seen |
| `kenBurns(el, t, t0, t1, from, to)` | a slow push over one photo |
| `moveCamera(el, { x, y, s, r })`, `shake(t, t0, dur, amp)`, `handheld(t, amp)` | move a layer; a hit that settles; a constant small drift. The last two return `{ x, y, r }` |

## The finish

Define `post(t)` in `scenes.js` and return values; it runs on the graphics chip after the page is drawn, in renders and in the preview.

```js
function post(t) {
  return blend({ contrast: 0.2, vignette: 0.3, grain: 0.045, halation: 0.1 },      // the film's grade
    { black: 1 - prog(t, 0, 0.4) }, warpCut(t, B(9), "zoom", 0.6));                // moments
}
```

`exposure contrast saturation warmth lift` (0 leaves the picture alone, −0.3 to 0.3) · `bloom bloomFrom halation` · `vignette grain fringe` · `zoom cx cy` · `blurX blurY` · `ripple rippleP` · `warp seed` · `split slices` · `flash black scale dx dy`.
`warpCut(t, at, kind, dur)` hides a cut: `zoom whip whipUp warp ripple flash glitch dip`.

## Text

| Call | Effect |
|---|---|
| `rise(el, p)`, `sink(el, p)` | up from below its `.mask`, out above it |
| `split(el, "char" or "word", masked)` | its letters or words as an array, for `stagger` |
| `countUp(t, t0, dur, from, to, fmt)` | a number counting to its value; set `tabular-nums` |
| `sweep(el, p, color, width)` | a shine through the letters |
| `typewriter(text, t, t0, cps)` with `caret(t)`, `scramble(text, t, t0, dur)` | only where something is really typed or decoded |

## Shapes, joins, texture

| Call | Effect |
|---|---|
| `drawPath(path, p)`, `wipe(el, p, from)`, `iris(el, p, x, y)` | an SVG line drawn along its length; a reveal from a side; from a point of the element (`x`, `y` in its pixels, or `"50%"`) |
| `sequence(t, [{ k, t0 }, { k, t0, join: ["push", 0.6, { dir: "left" }] }])` | full-frame layers in turn with `cut dissolve push cover zoom whip wipe iris`; the join owns the layer's transform |
| `stagger(t, t0, i, gap, dur)`, `noise(x, seed)`, `stepOf(t, rate)` | one item's turn in a group; smooth −1 … 1; stepped time |
| `confetti(layer, t, t0, { n, x, y, colors })`, `glitch(el, t, t0, dur, amount)` | a burst; a broken moment |
| `grainLayer` + `grain(t)`, `vignetteLayer`, `scanLayer` + `scan(t)`, `leakLayer` + `leak(t)` | the same textures as page layers, for overlays; otherwise use `post` |

Flat, diagram and poster films are drawn as SVG inside the markup: it stays sharp at any zoom, and `apply(t)` sets its attributes and transforms like any other element's.

One signature effect a film, chosen because of the subject and used at most twice. Effects mark moments; none hides words. The interface of an app gets none. Write a new one in `scenes.js` as a function of `t`.
