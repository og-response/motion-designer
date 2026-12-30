# Is it original?

Two questions, and each has its own test. Report both, with what was compared; never write "unique in the world".

## 1. The idea, before building

Write the film's idea in one sentence, technique and subject together ("a page of code turns out to be a sea, and an orca made of its letters leaps out"). Then:

1. Search the web for the sentence, for its two halves, and in the words a maker would use for a title ("orca ASCII animation", "code typography ocean"). Three searches are enough.
2. A technique belongs to nobody; **the same subject, in the same technique, with the same event** is a copy. Change the subject or the event, not the colour.
3. From a video the user showed, take what makes it work (the turn, the loop, the scale) and write that down. Take nothing that can be seen in it: not its subject, its text, its palette, its framing, its music.
4. Keep what was found, with links, in `brief.md` under `## Originality`.

## 2. The finished film, against real files

```bash
python $SKILL_DIR/scripts/unique.py out/film.mp4 references/ ../earlier-film/out/film.mp4 --sheet out/unique.jpg
```

It compares every 1.5 s of the film with every moment of the other videos: mirrored, cropped, at half to double speed, with the colours changed, inside a phone's screen recording; and the sound by its loudest points in time. Before it answers it makes an altered copy of the film itself and must catch it, or it says that the comparison cannot be trusted.

- `COPY` names the two moments: look at them side by side and change that shot or that sound.
- `PASS` is about shots and sound, not ideas: a new film with the same story passes. That is what the first test is for.
- Not caught: a shot redrawn from another angle, a stolen picture that fills less than half the width, a stretch under 1.5 s, music played again or in another key.
- Where the limit of 0.72 comes from: real forgeries (mirrored, cropped, recoloured, faster, encoded again) agree at 0.83 and more, unrelated videos at 0.61 at most.
- The sheet shows each video's nearest moment beside the film's. Look at it once: the nearest moments should have nothing in common.

Needs ffmpeg and numpy. The files stay on this computer.
