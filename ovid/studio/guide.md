# How to tell Ovid a film

**A promo, a release or an announcement needs none of this.** Call `ovid_film`
(or `ovid film BRIEF.json OUT.mp4`) with a name, a claim, some facts and
pictures; Ovid writes the story, renders it and shows moments of it. This guide
is for every other film, and for changing the story it wrote: NAME.story.json
beside the film.

A story is JSON. Ovid lays its shots on the beats of a track, sets the type for
the frame's shape, draws every frame and writes an MP4 with sound. You choose
the words, the order and the pictures; Ovid does the timing.

## The way to work

The tools and the program do the same: `ovid_look` is `ovid look STORY.json
OUT.png`, `ovid_make` is `ovid make STORY.json OUT.mp4`, `ovid_listen` is `ovid
listen TRACK`.

1. `ovid_listen` to the track, if there is one. It tells the tempo and where the
   music opens up.
2. Write the story and call `ovid_look`. You get moments of every shot on one
   picture, the beats and seconds of each, and a list of what to put right.
3. Look at the picture. Change the story until the list is empty and every
   frame is one you would show.
4. `ovid_make` it. A film of 20 s takes 2 to 3 seconds with an NVIDIA card,
   which is used by itself, and 5 to 10 without; the answer says which it was.
   `draft` is for a quick check of the motion.

## The story

```json
{
  "size": "9:16",
  "music": "C:/music/track.mp3",
  "colors": { "dark": "#0D0D0F", "light": "#EFEBE3", "accent": "#FF4A1C" },
  "shots": [
    { "kind": "words", "text": "Your code makes *the video*" },
    { "kind": "slam", "drop": true, "items": ["Write", "Cut", "Drop", "Done"] },
    { "kind": "count", "from": 0, "to": 60, "unit": "fps", "text": "frames every second" },
    { "kind": "image", "image": "C:/shots/app.png", "text": "The real *app*" },
    { "kind": "ring" },
    { "kind": "wall", "text": "All at *once*" },
    { "kind": "name", "text": "Ovid", "small": "Films from code" }
  ]
}
```

| Field | |
|---|---|
| `size` | `9:16` (phones, the default), `16:9`, `1:1`, `4:5` |
| `resolution` | `1080p` (the default), `1440p` or `4k`: the shorter side. 4K takes about three times as long, 1 to 3 GB of memory while it renders, and a file about twice as large |
| `music` | a sound or video file; anything but WAV needs ffmpeg on the machine. Without it the film is silent |
| `start` | seconds into the track. Leave it out: Ovid puts the film's drop on the track's strongest drop that fits |
| `bpm` | the pace of a film without music, 60 to 200 |
| `colors` | `dark`, `light`, `accent` as `#RRGGBB` |
| `quality` | 10 best to 40; 21 is usual, 26 about halves the file |
| `shots` | 1 to 40, and 90 seconds at most |

Paths are whole, or beside the story's file.

## The shots

Every shot takes `kind`, and may take:

- `beats`: how long it is. Leave it out unless the timing must be other; the
  kinds know what they need, in whole bars of four beats. A shot with words is
  given bars until there are 0.5 s and 0.3 s for every word: if it comes out too
  long, take words away.
- `drop`: true on the one shot that begins on the music's drop. Without it, the
  second shot does. The shot before it falls into the screen on four half beats
  and ends in a quarter beat of black.
- `ground`: `dark`, `light` or `accent`.

Words between `*stars*` stand out in the accent colour.

| Kind | What it is | Its fields |
|---|---|---|
| `words` | a sentence, one word a beat, as large as it fits | `text`, `small` (a line below) |
| `slam` | one word at a time over the whole frame. The best shot for a drop | `items`, 2 to 8 of one word each: the longer the word, the smaller it is |
| `count` | a number climbs on the beats and fills the frame | `from`, `to`, `digits` (after the point), `unit`, `text` (a label) |
| `list` | rows that come in one after another | `items`, 2 to 7 of up to four words |
| `image` | a picture. Alone it fills the frame and the camera moves over it, and one that lies across the frame's shape is shown whole with two parts of it from nearby; with `text` it is a card beside the words, in a tall frame a window that moves over the picture | `image`, `text` |
| `code` | code in which a value changes on every beat; in a tall frame each value stands large under its name | `items` (lines), `edits` (`line` from 0, `to`: what stands after the last `= ` from then on), `figure` |
| `ring` | a solid ring turns, cracks and bursts | none |
| `wall` | the camera pulls back: all shots before it run side by side; words over them | `text` |
| `name` | the last shot: the name, a line below, stillness. A name that begins with O gets the ring for it | `text`, `small` |

A `code` shot wants as many `edits` as it has beats, or half as many: four make
a bar.

`"figure": "petals"` on a `code` shot draws circles from the lines whose names
are `size`, `far`, `many` and `turn`, live, as their values change: `many`
circles of radius `size`, `far` from the middle, turned by `turn`. Only the
proportion of `size` to `far` matters, the figure is fitted to its place: 130
and 290 with `many` 12 make a flower. The value `t` is the time, and turns it.

## What makes it good

- Open with the strongest claim or picture, not with a logo. The shots before
  the drop raise a question; the drop answers it.
- Few words. A shot of `words` has three to six. Say one thing in it.
- 12 to 25 seconds, 5 to 8 shots, no kind twice in a row, `ring` and `wall` at
  most once each.
- End on `name`.
- Say only what is true: real numbers, real pictures of the real thing.
- Text may be in Latin or Cyrillic letters. Emoji are not drawn.

## Music and rights

Use a track the user has the right to use. Its licence is mostly in a text file
beside it or on the page it came from; if that asks for a credit, pass it on. Ovid does not find or make music.
