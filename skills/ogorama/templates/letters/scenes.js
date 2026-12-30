// A starter to replace: a page of text whose letters leave their lines, dress a solid shape, and go home again.
// Everything on screen is TEXT: give it the film's own words, code or data (assets.py --text code=file, ASSETS.text.code).
film({ W: 1080, H: 1080, BPM: 120, BEATS: 16 });

const COPY = "Every surface\nis written.";
const TEXT = ASSETS.text.code || `const shape = (u) => 1.15 * Math.sqrt(1 - u * u);
for (const letter of page) letter.goTo(shape);
// letters are instances: one quad each, one draw call
`.repeat(4);
const LINES = 46, WIDE = 78, EM = 0.13, STEP = EM * 0.6, LEAD = 0.155; // the page, in metres
const SHAPE = curve([[0, 0], [0.04, 0.42], [0.2, 0.98], [0.42, 1.16], [0.62, 0.92], [0.78, 0.46], [0.9, 0.4], [1, 0.56]]); // radius up the axis
const TALL = 3.1, INKS = [[0.8, 0.88, 1], [1, 0.42, 0.26], [1, 0.76, 0.4], [0.4, 0.85, 1], [0.36, 0.46, 0.64], [0.5, 0.6, 0.8], [0.1, 0.13, 0.2]];
const at = (v, a) => [SHAPE(v) * Math.cos(a), (v - 0.5) * TALL, SHAPE(v) * Math.sin(a)];

let WORLD = null;
function build(stage) {
  WORLD = letterWorld({ font: "ui-monospace, Consolas, Menlo, monospace", glow: 0.3 });
  stage.append(WORLD.canvas);
  stage.insertAdjacentHTML("beforeend", `<div class="say" data-k="say">${COPY.split("\n").map((l) => `<span class="t">${l}</span>`).join("<br>")}</div>`);
  collect(stage);

  // Each letter knows two places: on the page, and on the shape, where lines run around it.
  const o = { page: [], spot: [], home: [], tint: [], glyph: [] }, flow = inked(TEXT).flatMap((l) => [...l, ["·", 6]]), spots = [];
  for (let v = 0.02; v < 0.985; v += (LEAD * 0.62) / TALL) { const n = Math.floor((SHAPE(v) * 2 * Math.PI) / (STEP * 1.12)); for (let i = 0; i < n; i++) spots.push([v, (-i / n) * 2 * Math.PI]); }
  for (let i = 0; i < LINES * WIDE; i++) {
    const [c, kind] = flow[i % flow.length], row = Math.floor(i / WIDE), col = i % WIDE, s = spots[i % spots.length]; // letters too many for the shape fade on the way
    o.page.push((col - WIDE / 2 + 0.5) * STEP, (LINES / 2 - row) * LEAD); o.spot.push(...s); o.home.push(...at(...s)); o.tint.push(...INKS[kind]); o.glyph.push(WORLD.ch(c), hash(i, 5), i < spots.length ? 0 : 1);
  }
  const f = (a) => new Float32Array(a), skin = [], R = 90, C = 80;
  for (let i = 0; i < R; i++) for (let j = 0; j < C; j++) skin.push(...at(i / (R - 1), (j / (C - 1)) * 2 * Math.PI));

  WORLD.sky("vec3 sky(vec3 d) { return mix(vec3(.004, .006, .012), vec3(.03, .034, .06), exp(-dot(d.xy, d.xy) * 5.)); }");
  const SPIN = "uniform float spin, whole;\nvec3 spun(vec3 p) { p.xz = turn(spin) * p.xz; return p; }\n";
  // The solid under the letters hides the ones on the far side; it is there only while the shape is.
  WORLD.solid({ index: new Uint32Array(gridIndex(R, C)), data: { home: [3, f(skin)] }, uniforms: SPIN, glsl: {
    spot: "vec3 spot() { return spun(home * vec3(.985, 1., .985) * smoothstep(.75, 1., whole)); }",
    paint: "vec3 paint(vec3 at, vec3 n) { vec3 v = normalize(eye - at); return vec3(.002, .003, .006) + vec3(.03, .05, .1) * pow(1. - max(dot(n, v), 0.), 3.); }" } });
  WORLD.letters({ data: { page: [2, f(o.page)], spot: [2, f(o.spot)], home: [3, f(o.home)], tint: [3, f(o.tint)], glyph: [3, f(o.glyph)] }, uniforms: SPIN, glsl: `
Letter place() {
  Letter l; l.ch = glyph.x; l.size = ${EM}; l.a = 1.;
  // Bottom letters go first; each takes its own time and swings out on the way.
  float k = clamp(whole * 1.7 - .5 * spot.x - .2 * glyph.y, 0., 1.), e = k * k * (3. - 2. * k), out1 = sin(PI * e);
  vec3 r = spun(vec3(-sin(spot.y), 0, cos(spot.y))) * -1., n = spun(vec3(cos(spot.y), 0, sin(spot.y)));
  l.p = mix(vec3(page, 0.), spun(home), e) + (hash3(glyph.y * 91.) - .5) * out1 * 1.6 + vec3(0, 0, out1 * .9);
  l.r = normalize(mix(vec3(1, 0, 0), r, e) + vec3(1e-4)); l.u = normalize(cross(normalize(mix(vec3(0, 0, 1), n, e)), l.r));
  float rim = pow(1. - abs(dot(n, normalize(eye - l.p))), 2.), key = max(dot(n, normalize(vec3(-.6, .5, .7))), 0.);
  l.col = tint * mix(.8, .18 + 1.1 * key + .9 * rim, e) + vec3(.5, .7, 1.) * out1 * .25;
  l.a = 1. - glyph.z * smoothstep(.2, .9, e);
  return l;
}` });
}

function apply(t) {
  const whole = prog(t, B(3), 2.2, (p) => p) - prog(t, B(12), 1.7, (p) => p), shape = E.inOut(clamp(whole));
  WORLD.draw({ eye: [0, -0.1 * shape, 5.4 + 1.1 * shape], pitch: -3 * shape, roll: 2 * shape * Math.sin(t), fov: 44, focus: 4.7, aperture: 0.03 * shape,
    values: { whole: clamp(whole), spin: 0.9 * (t - 4) } });
  const say = prog(t, B(6), 0.5, E.out) * (1 - prog(t, B(12), 0.3, E.in));
  show($.say, say > 0.001);
  $.say.style.opacity = say.toFixed(3);
}

const post = () => ({ grain: 0.03, vignette: 0.14, contrast: 0.06 });
