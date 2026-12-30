// The cut: [shot in blender/shots.py, beats, first frame (0), melt (0)]. melt: over how many frames the shot before still shows through.
// The film opens as the dust clears, a second and a half into the story; where the story ends and begins again lies inside the film, buried in sand.
// blender.mjs reads this too, so it stays plain JSON.
const CUT = {
  "fps": 30, "bpm": 90, "size": [1080, 1920],
  "shots": [["chase", 21, 60], ["chase", 3, 0, 10]]
};
film({ W: CUT.size[0], H: CUT.size[1], FPS: CUT.fps, BPM: CUT.bpm, BEATS: cutBeats(CUT), loop: true });

function build(stage) {
  stage.innerHTML = cutLayer();
  collect(stage);
}

function apply(t) { showCut($.cut, t, CUT); }

// The grade is in the frames already; grain and darker corners belong to the whole film.
function post() { return { grain: 0.035, vignette: 0.16 }; }
