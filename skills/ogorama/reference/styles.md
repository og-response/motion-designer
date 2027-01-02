# Look

A look is one physical world, not a list of effects. Choose the medium first, then take every decision from it: what light does there, what the surface is, how things move, what a cut is.

**How to choose.** Start from the product: its art, its material, the place it is used. If the brand has a look, that is the look, and the film only dresses the stage around it. Otherwise name three media that could belong to nobody else, for example: wet soil and amber light; a printed timetable; a projector on a wall; cut paper on a light table; brushed steel under a work lamp; a night drive through signs. Pick one and write it in numbers.

```css
/* the sheet every look fills in, in film.css and post(t) */
--bg --ink --ink2 --accent        /* 1 ground, 1–2 inks, 1 accent with one meaning; 60 / 30 / 10 of the frame */
--sans or --display               /* one family with character, two weights; sizes 1 : 3 or more apart */
light: where from, how hard       post: contrast, warmth, grain, vignette, halation
motion: spring response/damping   camera: locked, drifting, hand-held, or on rails
cut: hard, through an object, a swipe of the material     one signature move, used twice at most
```

| World | Ground, ink, accent | Type | Motion and light |
|---|---|---|---|
| Brand-native | the app's tokens | the app's font, larger | the app's own springs; its most recognisable shape carries the cuts |
| Painted cinema (games, stories) | from the art: near-black of its shadows, warm white, its light | heavy condensed or geometric sans | slow pushes with parallax, hand-held drift, dust; contrast 0.2, halation 0.1, vignette 0.3, grain 0.045 |
| Daylight product (`examples/rolyn`) | #F5F6F2, #151A16, #2F7D32 | rounded sans, large numbers | springs 0.45 / 0.82, soft shadows, no grade |
| Workshop (`examples/oryn`) | #E7E7E4, #141416, the app's accent | tight grotesque | firm springs 0.5 / 0.88, straight camera moves |
| Poster (type-led) | one saturated ground, black or white ink | one very heavy face at 25–60 % of the height | hard cuts, words land whole, scale jumps of 3× |
| Colour block (consumer, social) | three flat brand colours that change on bar lines | heavy sans | springs 0.4 / 0.72, hard offset shadows, wipes led by the object |
| Signal (developer, data) | black, white, one signal colour | a mono for data only, a sans for words | lines draw, numbers roll, no glow; cuts on the grid |
| Archive (history, documentary) | the photos' own greys | a narrow serif or typewriter face | planes on photos, slow, grain 0.07, dip to black |

**Type.** macOS already has faces with character: Futura Condensed ExtraBold, Avenir Next Condensed, Helvetica Neue Condensed Black, DIN Condensed, Rockwell, Didot, Bodoni 72, American Typewriter. Windows has: Bahnschrift (one file from light to bold; `font-stretch: 75%` makes it condensed), Segoe UI Variable, Franklin Gothic Medium, Arial Black, Impact, Georgia, Constantia, Sitka, Palatino Linotype, Cascadia Mono. On Linux look with `fc-list : family`. Name the face you chose and one for the other systems after it, and look at a still: a missing font is replaced without a word. Use the brand's own first. For a film that will be shared as HTML, pack the font with `assets.py --font` only if its licence allows; a rendered video needs nothing.

**Grade.** `post(t)` makes pictures from different sources one film: start from the row above, never past 0.3 on any value. Leave app interfaces ungraded.
