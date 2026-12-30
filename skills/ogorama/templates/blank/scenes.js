// A starter to replace: three shots, big type, hard cuts on the beat, one cut through the camera, a finish.
film({ W: 1920, H: 1080, BPM: 120, BEATS: 16, loop: false });

const COPY = { hook: ["Every", "frame"], number: 480, unit: "frames, drawn from one function", end: "seek(t)" };
const LINE = [0.1, 0.16, 0.14, 0.3, 0.28, 0.47, 0.44, 0.63, 0.7, 0.92];
const SHOTS = [["hook", 1], ["proof", 5], ["name", 11]];

const line = (key, text, size, css = "") => `<div class="mask" style="height:${Math.round(size * 1.22)}px"><span class="t" data-k="${key}" style="font-size:${size}px;${css}">${text}</span></div>`;

function build(stage) {
  const pts = LINE.map((v, i) => `${((i * FILM.W) / (LINE.length - 1)).toFixed(0)},${(FILM.H * (0.96 - v * 0.62)).toFixed(0)}`).join(" L");
  const big = V ? 300 : 390;
  stage.innerHTML = `
    <div class="shot" data-k="hook" style="background:var(--bg)"><div class="abs" data-k="hookIn" style="left:6%;bottom:${V ? 24 : 5}%">
      ${line("h0", COPY.hook[0], big)}${line("h1", COPY.hook[1], big)}</div></div>
    <div class="shot" data-k="proof" style="background:var(--ink);color:var(--bg)">
      <svg class="full" viewBox="0 0 ${FILM.W} ${FILM.H}"><path data-k="line" d="M${pts}" fill="none" stroke="var(--bg)" stroke-width="22" stroke-linejoin="round"/></svg>
      <div class="abs" style="left:6%;top:${V ? 14 : 6}%"><div class="t" data-k="count" style="font-size:${big}px;font-variant-numeric:tabular-nums">0</div>
        <div class="t" data-k="unit" style="display:block;font-size:${V ? 58 : 76}px">${COPY.unit}</div></div></div>
    <div class="shot center" data-k="name" style="background:var(--bg)"><div class="t" data-k="end" style="font-size:${V ? 290 : 480}px">${COPY.end}</div></div>`;
  collect(stage);
}

function apply(t) {
  SHOTS.forEach(([k, b], i) => show($[k], t >= B(b) - 1e-6 && (!SHOTS[i + 1] || t < B(SHOTS[i + 1][1]) - 1e-6)));
  setT($.hookIn, `scale(${(1 + 0.03 * prog(t, 0, B(5), (p) => p)).toFixed(4)})`);
  $.hookIn.style.transformOrigin = "0 100%";
  rise($.h0, 1);
  rise($.h1, prog(t, B(2), 0.4, E.out));
  $.count.textContent = countUp(t, B(5), 2.2, 0, COPY.number);
  drawPath($.line, prog(t, B(5), 2.6, E.inOut));
  setT($.end, `scale(${(1.35 - 0.35 * spring(t, B(11), 0.45, 0.8) + 0.03 * prog(t, B(12), B(17) - B(12), E.inOut)).toFixed(4)})`);
}

// The finish, as numbers that change with t: reference/effects.md
function post(t) {
  return blend({ contrast: 0.08, grain: 0.03 }, warpCut(t, B(11), "zoom", 0.6), { black: 0 });
}
