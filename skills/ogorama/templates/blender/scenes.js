// The cut: [shot in blender/shots.py, beats, first frame (0)]. blender.mjs reads it too, so it stays plain JSON.
const CUT = {
  "fps": 24, "bpm": 120, "size": [1920, 1080],
  "shots": [["run", 4], ["hit", 2], ["end", 6]]
};
film({ W: CUT.size[0], H: CUT.size[1], FPS: CUT.fps, BPM: CUT.bpm, BEATS: cutBeats(CUT), loop: false });

function build(stage) {
  stage.innerHTML = `
    ${cutLayer()}
    <div class="abs mask" style="left:112px;top:96px;height:210px"><div data-k="title" class="t" style="font-size:184px">One push.</div></div>`;
  collect(stage);
}

function apply(t) {
  showCut($.cut, t, CUT);
  show($.title, t >= B(8));
  rise($.title, prog(t, B(8), 0.45, E.out));
}

// Where the sounds sit, for sfx.py. A shot knows its own frames: cutShots(CUT) gives where each begins in the film.
function cues() {
  const at = (shot, frame) => (cutShots(CUT).find((s) => s.name === shot).at + frame) / CUT.fps;
  const wave = Array.from({ length: 37 }, (_, i) => ["click", 0.06 + i * 0.055, { gain: -22 + i * 0.3, note: i % 3, pan: -0.6 + i * 0.016 }]);
  return [...wave, ["thud", at("hit", 7)], ["swish", at("end", 0), { gain: -6 }], ["chime", B(8)]];
}
