// A cover is one frame: 1280x720 for YouTube, --size 1080x1350 or 1080x1920 for feeds and stories.
film({ W: 1280, H: 720, FPS: 1, BPM: 60, BEATS: 1, loop: false });

const COVER = { words: ["Start", "with six."], art: ASSETS.img.art };

function build(stage) {
  stage.innerHTML = `
    <div class="full" style="background:#1a1410 url(${COVER.art || ""}) 70% 50%/cover no-repeat"></div>
    <div class="full" style="background:linear-gradient(90deg,rgba(0,0,0,.72) 0%,rgba(0,0,0,.35) 42%,transparent 62%)"></div>
    <div class="abs" data-k="say" style="left:56px;top:0;height:720px;display:flex;flex-direction:column;justify-content:center">
      ${COVER.words.map((w) => `<div class="t" style="font-size:168px;font-weight:800;line-height:.98;letter-spacing:-.02em;color:#fff">${w}</div>`).join("")}</div>`;
  collect(stage);
}
function apply() {}
