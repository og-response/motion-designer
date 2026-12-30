// The cut: [shot in blender/shots.py, beats, first frame (0), melt (0)].
// An exact loop of 288 frames; the film opens four seconds into it, when something is already coming out of the haze.
// blender.mjs reads this too, so it stays plain JSON.
const CUT = {
  "fps": 24, "bpm": 120, "size": [1080, 1920],
  "shots": [["street", 16, 96], ["street", 8, 0]]
};
film({ W: CUT.size[0], H: CUT.size[1], FPS: CUT.fps, BPM: CUT.bpm, BEATS: cutBeats(CUT), loop: true });

function build(stage) {
  stage.innerHTML = cutLayer();
  collect(stage);
}

function apply(t) { showCut($.cut, t, CUT); }

// The grade is in the frames already; grain and darker corners belong to the whole film.
function post() { return { grain: 0.04, vignette: 0.16 }; }
