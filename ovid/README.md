# Ovid

Films from code, in Blood. A film is a function that
draws the picture at time `t`; Ovid draws every frame, blurs what moves, and
writes an MP4 with sound. The rasterizer, the H.264 and AAC encoders and the
MP4 writer are all in this package: one native program, nothing to install
next to it, no browser, and no GPU needed. If there is an NVIDIA card, `ovid`
has it draw, finish and encode the frames, with kernels in Blood too: the
processor only says what is where. A film of 20 seconds then takes about two.

```blood
struct Hello { font: ovid.Font }

impl ovid.Film for Hello {
    fn spec(f: Hello) -> ovid.Spec { ovid.Spec { length: 3.0, moments: 8 } }

    fn draw(f: Hello, mut c: ovid.Canvas, t: f32) {
        c.clear(ovid.hex(0x101014))
        let x = ovid.lerp(-300.0, 960.0, ovid.spring(t, 1.2, 0.6))
        c.fill(ovid.circle(x, 480.0, 180.0), ovid.flat(ovid.hex(0xFF5A36)))
        c.fade(ovid.ramp(t, 0.8, 1.2))
        c.text(f.font, "Hello", 960.0, 860.0, ovid.Type { size: 120.0, align: .Center }, ovid.flat(ovid.gray(1.0)))
    }
}
```

`draw` gets nothing but the time. Frames can therefore be drawn in any order
and on all cores, any moment can be looked at without playing up to it, and
the file is the same, byte for byte, whatever machine renders it. Only a film
made by a card is another: the same picture, but not the same bytes.

This is all of `hello/` but its `main`. Run it from here: it reads its font by
a relative path.

The package needs Blood 0.0.28, LLVM's `clang`, and Python for the scripts;
`ffmpeg` only for `proof/` and for music and pictures of other kinds. Built and
tried on Windows 11.

## A film's program

```blood
pub fn main() needs { std.sys.Fs, std.sys.Stdio, std.sys.Env } fails { std.sys.IoError } {
    let .Some(font) = ovid.Font.parse(std.sys.Fs.read("tour/fonts/Inter-Display.ttf")?) else { return }
    provide { std.tasks.PoolTasks } { ovid.run(Hello { font }, .None)? }
}
```

```
blood build ovid_hello.main --release --lto full -o hello.exe
hello out.mp4                   the film
hello out.mp4 --draft           a quick one: 30 frames a second, no blur
hello frame.png --at 2.5        one frame
hello sheet.png --sheet 16      sixteen frames on one picture
```

## A film without code

`studio/` is a program, `ovid`, that makes a film from a short story in JSON:
nine kinds of shots, laid on the beats of any track and set for any shape of
frame. It is one file with its fonts inside.

```
studio/install.sh                              build it, and install it as a skill of Claude Code
ovid listen track.mp3                          the tempo and the drops
ovid film brief.json film.mp4                  a film from a name, a claim and some facts
ovid look story.json look.png                  moments of every shot, and what to put right
ovid make story.json film.mp4                  the film
ovid speed story.json                          where the time of a frame goes, shot by shot
ovid guide                                     how a story is written
ovid mcp                                       the same for agents, over the Model Context Protocol
```

A brief is enough for a promo, a release or an announcement; Ovid picks the
shots and keeps the story it wrote beside the film:

```json
{ "film": "promo", "name": "Ovid", "claim": "Your code makes *the video*", "line": "Films from code",
  "facts": ["60 fps in every film", "No browser", "Any size"], "images": ["app.png"], "music": "track.mp3" }
```

`studio/stories/ovid.json` is a vertical film told shot by shot; `studio/client.py`
talks to the server as an agent's program does and checks its answers. After a
change to `guide.md`, `tools.json` or the fonts, `pack.py` packs them anew.

## What there is

| | |
|---|---|
| Shapes | `rect`, `round_rect`, `circle`, `ellipse`, `arc`, `line`, any `Path`; `Path.trim` for lines that draw themselves |
| Paint | flat colours, linear and radial gradients without bands, `Over`, `Add`, `Screen` and `Multiply` blending |
| Canvas | `save`/`restore`, `move_by`, `zoom`, `turn`, `around`, `fade`, `clip`; layers with `push`/`pop`, blurred, tinted or faded as one; `shadow` |
| Text | TrueType fonts with kerning, whole lines or letter by letter |
| Ring | `Canvas.ring`, a lit solid that turns, cracks and flies apart |
| Images | `ovid.png.read` and `Canvas.image`, at any size and angle; `Canvas.image_in` shows a part of one in any shape |
| Motion | `ramp`, eases, `spring`, `chance`, `wander`; `Vec3` for depth |
| Sound | `Mix`: anything that is a function of time, WAV files, echo; `part` and `fade` cut a track; written as AAC |
| Beat | `Mix.beats` listens to a track and finds its tempo, its bars and every stroke; `when`, `count`, `pulse` and `kick` put a film on them, `cut` keeps its cuts between frames; `Mix.drops` finds where the music opens up |
| Look | the finish of a frame, a function of time like the rest: glow, colours that part, tears, a flash, dark corners, grain |
| Film | size, rate, quality, and `moments`: the most instants of a frame that are mixed into its motion blur. Where fewer make the same picture, fewer are drawn |
| Card | `render_on` gives each frame as a `Sheet`, words that say what is where at every moment of it, to a graphics card that a layer of the service `ovid.Card` stands for, and falls back to the processor. `studio/nvidia.blood` and `studio/chip.blood` are such a layer, through the driver, on Windows; `chip/` has the kernels |
| Speed | `ovid.timed` tells how long drawing, the finish and encoding take |

## The tour

`tour/` is a film about Ovid made with it: 21.7 seconds, 1920 x 1080 at 60
frames a second, every event on a beat of its music. `ovid_tour.main beats`
prints what Ovid heard in the track.

```
python tour/music/cut.py TRACK.wav             the music, from the track SOURCE.md names
blood run ovid_tour.main --release -- tour.mp4
```

Its music is "KILLA KRUSHER!" by hary_, CC BY 4.0: whoever shows the
film has to name it, in the words of `tour/music/SOURCE.md`.

## Checks

`blood test` runs the package's own tests. `proof/proof.sh` checks the
encoders against ffmpeg: every pixel ffmpeg decodes must be the one the
encoder meant, from quality 4 to 51; the sound must come back close to what
went in; and PNG files of eight kinds must read as ffmpeg reads them.

## Limits

- H.264 is Constrained Baseline at a constant quality. It plays everywhere,
  and the files are larger than a slow encoder makes; a site that encodes
  uploads again will not mind. An NVIDIA card writes the High profile at half
  the size, as true to the picture. `--no-card` leaves it out.
- The card draws frames of up to 4088 pixels a side; the processor larger ones.
- 8-bit 4:2:0 colour, BT.709. Width and height are even.
- A film is kept in memory until it is written.
- Images are PNG and sound is WAV. `ovid` opens other kinds through ffmpeg, if
  the machine has it. Video cannot be put into a film.
