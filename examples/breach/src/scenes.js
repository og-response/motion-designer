// breach.js
// A page of code that turns out to be the sea.
// Every letter in this film is this file.

film({ W: 1080, H: 1920, BPM: 120, BEATS: 32 });

const ORCA = {
  length: 7,
  // from nose to tail: half width, back, belly
  wide: [[0, 0], [0.12, 0.03], [0.24, 0.054],
    [0.35, 0.078], [0.45, 0.096], [0.55, 0.107],
    [0.63, 0.108], [0.71, 0.1], [0.77, 0.084],
    [0.84, 0.06], [0.9, 0.037], [0.95, 0.021],
    [1, 0.008]],
  back: [[0, 0], [0.12, 0.022], [0.24, 0.047],
    [0.35, 0.075], [0.45, 0.098], [0.55, 0.112],
    [0.63, 0.112], [0.71, 0.104], [0.77, 0.088],
    [0.84, 0.066], [0.9, 0.046], [0.95, 0.032],
    [1, 0.014]],
  belly: [[0, 0], [0.12, 0.032], [0.24, 0.056],
    [0.35, 0.082], [0.45, 0.102], [0.55, 0.114],
    [0.63, 0.113], [0.71, 0.104], [0.77, 0.09],
    [0.84, 0.068], [0.9, 0.046], [0.95, 0.031],
    [1, 0.014]],
};

const MOON = { high: 14, radius: 11.5 };
const GRAVITY = 9.8;
const LEAP = { at: 6, x: -3.5,
  speed: [3.05, 11.5] };

// Time slows down while it flies.
const world = curve([[0, 0], [5.4, 5.4],
  [6.6, 6.55], [7.4, 6.93], [8.3, 7.2],
  [9.2, 7.55], [10, 8.05], [10.8, 8.6],
  [11.8, 9.05], [14.4, 10.05], [16, 11.6]]);

// Where the orca is, and how it bends.
function leap(s) {
  const d = s - LEAP.at, k = clamp(d / 2.1);
  return {
    at: [LEAP.x + LEAP.speed[0] * d,
      -3.3 + LEAP.speed[1] * d
        - GRAVITY * d * d / 2, -3],
    pitch: 70 - 108 * Math.pow(k, 1.5),
    roll: -14 * E.smooth(k * 1.6)
      - 58 * E.inOut(clamp(k * 2.2 - 1.2)),
    yaw: 8 - 14 * k,
    bend: [0.05 - 0.13 * k, lerp(-0.13, 0.12,
      E.inOut(clamp(k * 1.25)))],
  };
}

function swim(t) {
  const beat = Math.sin(t * 5.2);
  if (t < 3) return {
    at: [0.4 * Math.sin(t), -2.8, 13.4 - 10.2 * t],
    pitch: 0, roll: 0, yaw: 90 + 5 * Math.cos(t),
    bend: [0, 0.05 * beat],
  };
  const k = (t - 3.8) / 2.15;
  return {
    at: [3.6 - 6.8 * k, -3 + 2.9 * Math.pow(
      Math.sin(PI * clamp(k)), 0.55), 0.6 - 1.4 * k],
    pitch: 9 * Math.cos(PI * clamp(k)), roll: 0,
    yaw: 176, bend: [0, 0.05 * beat],
  };
}
const pose = (t) => t < LEAP.at ? swim(t) : leap(world(t));
const PI = Math.PI, L = ORCA.length, HEART = 0.42;

// A point of the body, bent along its spine, then turned and moved.
function bodyPoint([x, y, z], q) {
  const r = q.roll * PI / 180, y1 = y * Math.cos(r) - z * Math.sin(r), z1 = y * Math.sin(r) + z * Math.cos(r);
  const k = q.bend[x > 0 ? 0 : 1] || 1e-5, a = k * x;
  const X = Math.sin(a) / k - Math.sin(a) * y1, Y = (1 - Math.cos(a)) / k + Math.cos(a) * y1;
  const p = q.pitch * PI / 180, X2 = X * Math.cos(p) - Y * Math.sin(p), Y2 = X * Math.sin(p) + Y * Math.cos(p);
  const w = q.yaw * PI / 180;
  return [q.at[0] + X2 * Math.cos(w) + z1 * Math.sin(w), q.at[1] + Y2, q.at[2] - X2 * Math.sin(w) + z1 * Math.cos(w)];
}
const BODY = `
uniform vec3 at0, angles; uniform vec2 bend;
vec3 bodyTurn(vec3 v, float a) {
  v.xy = vec2(v.x * cos(a) - v.y * sin(a), v.x * sin(a) + v.y * cos(a));
  v.xy = vec2(v.x * cos(angles.y) - v.y * sin(angles.y), v.x * sin(angles.y) + v.y * cos(angles.y));
  return vec3(v.x * cos(angles.x) + v.z * sin(angles.x), v.y, -v.x * sin(angles.x) + v.z * cos(angles.x));
}
vec3 rolled(vec3 v) { return vec3(v.x, v.y * cos(angles.z) - v.z * sin(angles.z), v.y * sin(angles.z) + v.z * cos(angles.z)); }
float spine(float x) { return (x > 0. ? bend.x : bend.y) * x; }
vec3 bodyAt(vec3 v) {
  float k = v.x > 0. ? bend.x : bend.y; k = abs(k) < 1e-5 ? 1e-5 : k;
  float a = k * v.x; v = rolled(v);
  return at0 + bodyTurn(vec3(sin(a) / k, (1. - cos(a)) / k, 0.), 0.) + bodyTurn(vec3(0., v.y, v.z), a);
}`;

// ---- the orca as surfaces: at(p, q) is a point, p runs along a line of text, q across the lines ----
const wide = curve(ORCA.wide), back = curve(ORCA.back), belly = curve(ORCA.belly);
const girth = (u) => { const s = Math.sqrt(u); return [wide(s) * L, back(s) * L, belly(s) * L]; };
function hull(u, a) {
  const [w, up, down] = girth(u), s = Math.sin(a), c = Math.cos(a);
  return [(HEART - u) * L, (s > 0 ? up : down) * Math.sign(s) * Math.pow(Math.abs(s), 0.92), w * Math.sign(c) * Math.pow(Math.abs(c), 0.92)];
}
const near = (x, a, b, soft) => clamp((x - a) / soft + 0.5) * clamp((b - x) / soft + 0.5);
// Where an orca is white: chin and belly, the lobe on the flank, the patch behind the eye; a grey saddle behind the fin.
function markings(u, a) {
  const side = Math.atan2(Math.sin(a), Math.abs(Math.cos(a)));
  const edge = curve([[0, 0.1], [0.05, -0.12], [0.13, -0.32], [0.22, -0.85], [0.3, -1.12], [0.4, -1.02], [0.5, -0.78], [0.56, -0.3], [0.61, 0.02], [0.66, -0.22], [0.7, -0.9], [0.76, -1.6]])(u);
  const under = clamp((edge - side) / 0.07 + 0.5) * clamp((0.77 - u) / 0.02);
  const ex = (u - 0.128) / 0.047, ey = (side - 0.34 + (u - 0.128) * 1.6) / 0.17, eye = clamp((1 - ex * ex - ey * ey) * 4);
  const sx = (u - 0.545) / 0.055, sy = (side - 1.15) / 0.42, saddle = 0.3 * clamp((1 - sx * sx - sy * sy) * 2);
  return Math.max(under, eye, saddle);
}
// A fin: root, direction of its span, of its chord, and outlines along the span.
function fin({ root, span, chord, long, front, rear, thick, white = () => 0 }) {
  const n = norm(cross(span, chord));
  const at = (s, c, face) => {
    const a = front(s) * L, b = rear(s) * L, x = lerp(a, b, c), h = thick * L * (1 - 0.8 * s) * Math.sqrt(Math.max(0, c)) * (1 - c) * 2.6 * face;
    return root.map((r, i) => r + span[i] * long * L * s + chord[i] * x + n[i] * h);
  };
  return { at, long: long * L, chord: (s) => (rear(s) - front(s)) * L, white };
}
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
const less = (a, b) => a.map((v, i) => v - b[i]);
const FINS = [
  fin({ root: [(HEART - 0.385) * L, 0.09 * L, 0], span: norm([-0.32, 1, 0]), chord: [-1, 0, 0], long: 0.205, thick: 0.017,
    front: curve([[0, -0.012], [0.12, 0.012], [0.6, 0.03], [0.9, 0.05], [1, 0.075]]), rear: curve([[0, 0.135], [0.1, 0.112], [0.5, 0.076], [0.85, 0.075], [1, 0.078]]) }),
  ...[1, -1].map((side) => fin({ root: [(HEART - 0.235) * L, -0.052 * L, 0.066 * L * side], span: norm([-0.62, -0.72, 0.42 * side]), chord: norm([-1, 0.45, -0.3 * side]), long: 0.18, thick: 0.013,
    front: curve([[0, 0], [0.3, -0.018], [0.7, -0.012], [0.92, 0.016], [1, 0.045]]), rear: curve([[0, 0.062], [0.3, 0.083], [0.7, 0.088], [0.92, 0.072], [1, 0.047]]) })),
  ...[1, -1].map((side) => fin({ root: [(HEART - 0.955) * L, 0, 0.002 * side], span: norm([-0.42, 0, side]), chord: [-1, 0, 0], long: 0.165, thick: 0.009,
    front: curve([[0, -0.01], [0.25, 0.0], [0.7, 0.02], [1, 0.062]]), rear: curve([[0, 0.052], [0.2, 0.078], [0.6, 0.074], [1, 0.064]]), white: (s, c, face) => (face * side < 0 && c > 0.12 && c < 0.86 && s < 0.86 ? 0.85 : 0) })),
];

let SEA = null, TEXT = "", nextChar = 0;
const take = () => TEXT[nextChar++ % TEXT.length];

function orcaLetters(em) {
  const o = { home: [], right: [], up: [], tone: [], glyph: [], rise: [] }, step = em * 0.6, lead = em * 0.92;
  const add = (p, ahead, out, tone, size) => {
    const r = norm(less(ahead, p)), n = norm(out), u = cross(n, r);
    o.home.push(...p.map((v, i) => v + n[i] * 0.012)); o.right.push(...r); o.up.push(...u); o.tone.push(tone); o.glyph.push(take(), size, hash(o.tone.length, 3));
  };
  const rows = Math.round((2 * PI * 0.108 * L) / lead);
  for (let j = 0; j < rows; j++) {
    const a = ((j + 0.5) / rows) * 2 * PI;
    for (let x = 1; x > 0;) { // from the tail to the nose, letters smaller where the body is thin
      const [w, up, down] = girth(x), k = Math.min(1, (w + (up + down) / 2) / 2 / (0.108 * L)), every = k > 0.62 ? 1 : k > 0.3 ? 2 : 4, size = em * Math.min(1, k * every * 0.98);
      if (j % every === 0 && size > em * 0.3) {
        const p = hull(x, a), q = hull(Math.max(0, x - 0.004), a), e = hull(x, a + 0.02), n = cross(less(q, p), less(e, p)), out = n[1] * p[1] + n[2] * p[2] < 0 ? n.map((v) => -v) : n;
        add(p, q, out, markings(x, a), size);
      }
      x -= Math.max(0.0022, (Math.max(size, em * 0.3) * 0.6) / L);
    }
  }
  for (const f of FINS) for (const face of [1, -1]) for (let s = lead / f.long / 2; s < 1; s += (lead * 0.86) / f.long) {
    const n = Math.floor(f.chord(s) / (step * 0.86));
    for (let i = 0; i < n; i++) {
      const c = (i + 0.5) / n, p = f.at(s, c, face), q = f.at(s, c + 0.03, face), e = f.at(s + 0.03, c, face), m = cross(less(q, p), less(e, p)), mid = less(p, f.at(s, c, 0)), out = m[0] * mid[0] + m[1] * mid[1] + m[2] * mid[2] < 0 ? m.map((v) => -v) : m;
      add(p, q, out, f.white(s, c, face), em * 0.86);
    }
  }
  // When each letter leaves the water, in world time.
  const poses = Array.from({ length: 130 }, (_, i) => leap(LEAP.at + i * 0.012));
  for (let i = 0; i < o.tone.length; i++) {
    const p = o.home.slice(i * 3, i * 3 + 3), k = poses.findIndex((q) => bodyPoint(p, q)[1] > 0);
    o.rise.push(k < 0 ? 99 : LEAP.at + k * 0.012);
  }
  return o;
}

function orcaMesh() {
  const v = [], tone = [], index = [], R = 150, C = 72;
  for (let i = 0; i < R; i++) for (let j = 0; j < C; j++) { const u = Math.pow(i / (R - 1), 1.35), a = (j / (C - 1)) * 2 * PI; v.push(...hull(u, a)); tone.push(markings(u, a)); }
  index.push(...gridIndex(R, C));
  for (const f of FINS) for (const face of [1, -1]) {
    index.push(...gridIndex(26, 14, v.length / 3));
    for (let i = 0; i < 26; i++) for (let j = 0; j < 14; j++) { v.push(...f.at(i / 25, j / 13, face)); tone.push(f.white(i / 25, j / 13, face)); }
  }
  return { v, tone, index };
}

// ---- the sea: letters that stand still until the wind comes ----
const COL = 0.15, LINE = 0.292, EM_SEA = 0.25, WIDE = 52, GUTTER = 6;
const INKS = [[0.62, 0.74, 0.95], [1.0, 0.44, 0.3], [1.0, 0.78, 0.42], [0.45, 0.85, 1.0], [0.27, 0.36, 0.52], [0.42, 0.52, 0.72], [0.1, 0.135, 0.2]];
const WAVES = `
uniform float now, swell; uniform vec4 splash[2]; uniform vec4 wake;
vec3 wave(vec2 h) {
  vec3 o = vec3(0);
  for (int i = 0; i < 7; i++) {
    float f = float(i), len = 11. * pow(.62, f), k = 2. * PI / len, a = .034 * len * pow(.94, f), an = 1.25 + 1.15 * sin(f * 2.4 + .6);
    vec2 d = vec2(cos(an), sin(an)); float ph = dot(d, h) * k - sqrt(9.8 * k) * now + f * 1.7;
    o += vec3(-d.x * a * .8 * sin(ph), a * cos(ph), -d.y * a * .8 * sin(ph));
  }
  o *= swell;
  float up = now - splash[0].z, near = length((h - splash[0].xy) * vec2(.8, 1.));   // the water rises before the leap
  o.y += swell * 1.25 * smoothstep(-.6, 0., up) * exp(-max(up, 0.) * 5.) * exp(-near * near * .5);
  for (int i = 0; i < 2; i++) { // rings run out from where the orca left and where it fell
    float age = now - splash[i].z; if (age < 0.) continue;
    float r = length(h - splash[i].xy), front = 3.2 * age + .4, e = r - front;
    o.y += splash[i].w * .34 * sin(e * 2.6) * exp(-e * e * .16) * exp(-age * .62) * smoothstep(0., .25, age) * smoothstep(0., .35, swell);
  }
  float b = (wake.x - h.x) * wake.w, off = abs(h.y - wake.y) - .32 * max(b, 0.);     // the V behind the fin
  o.y += wake.z * .16 * exp(-off * off * 7.) * exp(-max(b, 0.) * .22) * smoothstep(-.9, .1, b);
  return o;
}
float foam(vec2 h) {
  float f = 0.;
  for (int i = 0; i < 2; i++) { float age = now - splash[i].z; if (age < 0.) continue; float r = length((h - splash[i].xy) * vec2(i == 1 ? .62 : 1., 1.)); f += splash[i].w * smoothstep(2.1 + age * 1.5, .3, r) * exp(-age * .7) * smoothstep(0., .1, age); }
  float up = now - splash[0].z, near = length((h - splash[0].xy) * vec2(.8, 1.)); f += .8 * smoothstep(-.6, 0., up) * exp(-max(up, 0.) * 4.) * exp(-near * near * .9);
  float b = (wake.x - h.x) * wake.w; f += wake.z * exp(-pow(h.y - wake.y, 2.) * 6. / (1. + max(b, 0.) * .5)) * exp(-max(b, 0.) * .3) * smoothstep(-.5, .2, b);
  return f * smoothstep(0., .3, swell);
}`;
const MOONLIGHT = `uniform vec3 moon; uniform float page;\nconst vec3 WARM = vec3(1., .8, .55), ICE = vec3(.3, .52, 1.);`;

function seaLetters() {
  const o = { home: [], ink: [], glyph: [] }, lines = inked(ASSETS.text.code, WIDE), flow = lines.flatMap((l) => [...l.filter(([, k], i) => k !== 6 || l[i - 1]?.[1] !== 6), ["·", 6]]), top = -6.35, left = (-WIDE / 2) * COL + 0.1;
  for (let row = -560; row < 82; row++) for (let sheet = -6; sheet <= 6; sheet++) {
    if (row < -260 && row % 2) continue;
    if (Math.abs(sheet) > 1 + Math.max(0, -row) / 28) continue;
    const line = lines[(((row + sheet * 97) % lines.length) + lines.length) % lines.length], x0 = left + sheet * (WIDE + GUTTER) * COL;
    for (let i = 0; i < WIDE + GUTTER; i++) {
      const own = sheet === 0 && row > -3 && row < 60 && i < WIDE; // the page itself keeps its margins
      const [c, kind] = own || (sheet === -1 && row > -3 && i > WIDE + 2) ? line[i] || ["·", 6] : flow[(((row * 13 + sheet) * (WIDE + GUTTER) + i) % flow.length + flow.length) % flow.length];
      o.home.push(x0 + (i + 0.5) * COL, top + row * LINE); o.ink.push(...INKS[kind]); o.glyph.push(SEA.ch(c), kind === 6 ? 0 : 1, hash(o.glyph.length, 9));
    }
  }
  return o;
}

function seaMesh() {
  const v = [], X = 300, Z = 420;
  for (let i = 0; i < Z; i++) for (let j = 0; j < X; j++) { const q = (j / (X - 1)) * 2 - 1, k = i / (Z - 1); v.push(Math.sign(q) * (Math.abs(q) * 22 + Math.pow(Math.abs(q), 6) * 420), 18 - k * 67 - Math.pow(k, 9) * 700); }
  return { v, index: gridIndex(Z, X) };
}

// ---- spray: letters thrown off the body and out of the water, each on its own parabola ----
function spray(orca) {
  const o = { from: [], speed: [], life: [], glyph: [] }, count = orca.tone.length;
  const add = (p, v, born, size, bright) => { o.from.push(...p); o.speed.push(...v); o.life.push(born, bright); o.glyph.push(take(), size, hash(o.life.length, 21)); };
  const rnd = (i, k) => hash(i, 100 + k), bell = (i, k) => rnd(i, k) + rnd(i, k + 50) + rnd(i, k + 90) - 1.5;
  for (let i = 0; i < 13000; i++) { // water that runs off while it flies
    const k = Math.floor(rnd(i, 1) * count), rise = orca.rise[k]; if (rise > 90) continue;
    const born = rise + 1.5 * Math.pow(rnd(i, 2), 1.7), p = orca.home.slice(k * 3, k * 3 + 3), a = bodyPoint(p, leap(born)), b = bodyPoint(p, leap(born + 0.01));
    if (a[1] < 0 || born > 7.95) continue;
    const n = norm(less(a, bodyPoint([p[0], 0, 0], leap(born))));
    add(a, a.map((v, j) => ((b[j] - v) / 0.01) * (0.55 + 0.35 * rnd(i, 3)) + n[j] * 1.1 * rnd(i, 4) + bell(i, 5 + j) * 0.8), born, 0.045 + 0.075 * Math.pow(rnd(i, 9), 3), 0.5 + 0.9 * rnd(i, 10));
  }
  const [out, hit] = SPLASH;
  for (let i = 0; i < 9000; i++) { // the hole it comes out of
    const a = rnd(i, 11) * 2 * PI, f = Math.pow(rnd(i, 12), 0.6), up = 1 + 5.6 * Math.pow(rnd(i, 13), 2);
    add([out[0] + Math.cos(a) * (0.5 + 0.5 * f), 0, out[1] + Math.sin(a) * (0.4 + 0.5 * f)], [Math.cos(a) * (0.4 + 1.9 * rnd(i, 14)) + 0.8, up, Math.sin(a) * (0.4 + 1.9 * rnd(i, 15))], out[2] - 0.05 + 0.5 * rnd(i, 16), 0.05 + 0.1 * Math.pow(rnd(i, 17), 3), 0.7 + rnd(i, 18));
  }
  for (let i = 0; i < 25000; i++) { // the wall of water when it falls
    const along = bell(i, 21) * 2.9, side = rnd(i, 22) < 0.5 ? -1 : 1, k = 1 - Math.min(1, Math.abs(along) / 4.4), up = (2 + 9.5 * Math.pow(rnd(i, 23), 1.35)) * (0.35 + 0.65 * k);
    add([hit[0] + along, 0, hit[1] + side * (0.3 + 0.7 * rnd(i, 24))], [along * 0.45 + bell(i, 25) * 1.4, up, side * (0.5 + 4.6 * Math.pow(rnd(i, 26), 1.5))], hit[2] - 0.06 + 0.3 * rnd(i, 27) + Math.abs(along) * 0.035, 0.07 + 0.2 * Math.pow(rnd(i, 28), 3), 0.1 + 0.36 * Math.pow(rnd(i, 29), 2));
  }
  return o;
}
const SHADE = 1.6; // the shape under the page is larger than the orca: it is close below the lines
const SPLASH = [[-3.1, -3, 6.03, 0.55], [2.6, -3, 7.93, 1]]; // x, z, world time, strength

function build(stage) {
  SEA = letterWorld({ font: "Mono", weight: 700, glow: 0.24 });
  stage.append(SEA.canvas);
  stage.insertAdjacentHTML("beforeend", `<div class="say" data-k="say" data-ok="overlap hold"><span class="t">Just a page<br>of code.</span></div>`);
  collect(stage);
  TEXT = [...ASSETS.text.code.replace(/\s+/g, "")].map((c) => SEA.ch(c));
  const f = (a) => new Float32Array(a), orca = orcaLetters(0.108), mesh = orcaMesh(), water = seaMesh(), page = seaLetters(), drops = spray(orca);

  // The orca from above, for the shape that passes under the page.
  const top = Object.assign(document.createElement("canvas"), { width: 512, height: 512 }), g = top.getContext("2d");
  g.fillStyle = "#000"; g.fillRect(0, 0, 512, 512); g.filter = "blur(3px)"; g.fillStyle = "#fff";
  const flat = ([x, , z]) => [256 + (x / L) * 440, 256 + (z / L) * 440], trace = (pts) => { g.beginPath(); pts.forEach((p, i) => g[i ? "lineTo" : "moveTo"](...flat(p))); g.fill(); };
  trace([...Array.from({ length: 80 }, (_, i) => hull(i / 79, 0)), ...Array.from({ length: 80 }, (_, i) => hull(1 - i / 79, PI))]);
  for (const s of FINS.slice(1)) trace([...Array.from({ length: 20 }, (_, i) => s.at(i / 19, 0, 0)), ...Array.from({ length: 20 }, (_, i) => s.at(1 - i / 19, 1, 0))]);
  g.fillStyle = "#000"; g.filter = "blur(3px)";
  for (const [u, z, w, h] of [[0.13, 0.034, 15, 6], [0.13, -0.034, 15, 6], [0.545, 0, 15, 8]]) { g.beginPath(); g.ellipse(...flat([(HEART - u) * L, 0, z * L * 1.25]), w, h, 0, 0, 2 * PI); g.fill(); }
  SEA.texture("shape", top);

  SEA.sky(`
vec3 sky(vec3 d) {
  float up = max(d.y, 0.), c = acos(clamp(dot(d, moon), -1., 1.)) * 57.3;
  vec3 low = mix(vec3(.007, .015, .042), vec3(.02, .026, .058), exp(-pow(d.x * 2.2, 2.)));
  vec3 s = mix(low, vec3(.0016, .003, .009), smoothstep(0., .5, up));
  return s + WARM * .045 * exp(-max(c - ${MOON.radius.toFixed(2)}, 0.) * .3) + vec3(.012, .02, .045) * exp(-c * .05);
}`, MOONLIGHT);

  SEA.solid({ name: "water", index: new Uint32Array(water.index), data: { h: [2, f(water.v)] }, uniforms: MOONLIGHT + WAVES, glsl: {
    spot: "vec3 spot() { vec3 w = wave(h), x = vec3(.1, 0, 0) + wave(h + vec2(.1, 0)) - w, z = vec3(0, 0, .1) + wave(h + vec2(0, .1)) - w; tone = cross(z, x); return vec3(h.x + w.x, w.y, h.y + w.z); }",
    paint: `vec3 paint(vec3 at, vec3 n) {
  n = normalize(tone); vec3 v = normalize(eye - at); float f = pow(1. - max(dot(n, v), 0.), 5.), d = length(eye - at);
  vec3 r = reflect(-v, n); r.y = abs(r.y); float g = max(dot(r, moon), 0.);
  vec3 c = vec3(.0012, .0026, .0062) + f * vec3(.012, .02, .042) + WARM * (pow(g, 140.) * .3 + pow(g, 12.) * .012) * (1. - page);
  return mix(c, vec3(.022, .026, .046), smoothstep(60., 420., d) * (1. - page));
}` } });

  SEA.letters({ name: "page", data: { home: [2, f(page.home)], tint: [3, f(page.ink)], glyph: [3, f(page.glyph)] }, uniforms: `${MOONLIGHT}${WAVES}
uniform vec4 under; uniform sampler2D shape;`, glsl: `
Letter place() {
  Letter l; vec3 w = wave(home), wx = wave(home + vec2(.12, 0)), wz = wave(home + vec2(0, .12));
  vec3 r = normalize(vec3(.12, 0, 0) + wx - w), down = normalize(vec3(0, 0, .12) + wz - w), n = normalize(cross(down, r));
  l.p = vec3(home.x, 0, home.y) + w; l.r = r; l.u = -down; l.size = ${EM_SEA}; l.ch = glyph.x;
  float light = 1., thrown = 0.;
  // What passes below pushes the letters up and puts them in its shade.
  vec2 q = turn(under.z) * (home - under.xy); float s = texture(shape, q / ${(L * SHADE).toFixed(2)} * .859 + .5).r * under.w;
  float s1 = texture(shape, (q + vec2(.16, 0)) / ${(L * SHADE).toFixed(2)} * .859 + .5).r, s2 = texture(shape, (q + vec2(0, .16)) / ${(L * SHADE).toFixed(2)} * .859 + .5).r;
  float edge = length(vec2(s1, s2) * under.w - s) * step(max(abs(q.x), abs(q.y)), ${(3.95 * SHADE).toFixed(2)}); s *= step(max(abs(q.x), abs(q.y)), ${(3.95 * SHADE).toFixed(2)});
  l.p.y += s * .9; light = mix(1., .02, s) + edge * 2.6;
  // A splash throws the page into the air; every letter comes back to its own place.
  for (int i = 0; i < 2; i++) {
    vec2 from = home - splash[i].xy; float far = length(from * vec2(i == 1 ? .7 : 1., 1.)), reach = i == 1 ? 5.2 : 2.6, k = 1. - far / reach;
    if (k <= 0.) continue;
    float v = (i == 1 ? 9.4 : 5.6) * pow(k, .8) * (.35 + .65 * glyph.z), age = now - splash[i].z - far * .06, whole = 2. * v / 9.8;
    if (age <= 0. || age >= whole) continue;
    float x = age / whole; l.p.y += v * age - 4.9 * age * age; l.p.xz += normalize(from + 1e-4) * sin(PI * x) * (1.4 + 2.2 * glyph.z) * k;
    float a = sin(PI * x) * (hash(glyph.z * 91.) - .5) * 14.; l.r = normalize(l.r * cos(a) + l.u * sin(a)); l.u = normalize(cross(n, l.r)); thrown = max(thrown, sin(PI * x));
  }
  float d = length(l.p - eye); vec3 v = (eye - l.p) / d; l.p += n * (.015 + .0035 * d * (1. - page));
  vec3 jit = normalize(n + (hash3(glyph.z * 733.) - .5) * .34 * (1. - page)), refl = reflect(-v, jit);
  float spec = pow(max(dot(refl, moon), 0.), 26.), rim = pow(1. - max(dot(n, v), 0.), 3.);
  vec3 sea = mix(tint * vec3(.5, .72, 1.), ICE, .45) * (.1 + .26 * rim + .5 * max(w.y, 0.)) + WARM * spec * 3.4;
  sea += vec3(.72, .86, 1.) * foam(home) * (.12 + .42 * glyph.z);
  sea *= mix(1., .35, step(glyph.y, .5)) * exp(-max(d - 14., 0.) * .017);
  l.col = mix(sea, tint * 1.05 * exp(-max(d - 14., 0.) * .03), page) * light + vec3(.75, .87, 1.) * thrown * .2 * (.4 + glyph.y); l.a = 1.;
  return l;
}` });

  SEA.solid({ name: "hide", index: new Uint32Array(mesh.index), data: { home: [3, f(mesh.v)], white: [1, f(mesh.tone)] }, uniforms: MOONLIGHT + BODY, glsl: {
    spot: "vec3 spot() { tone = vec3(white); return bodyAt(home); }",
    paint: `vec3 paint(vec3 at, vec3 n) {
  vec3 v = normalize(eye - at); float f = pow(1. - max(dot(n, v), 0.), 3.), back = max(dot(n, moon), 0.), s = pow(max(dot(reflect(-v, n), moon), 0.), 18.);
  return vec3(.001, .0015, .003) + tone * vec3(.21, .21, .23) * (.75 + .25 * n.y) + f * (.15 + back) * WARM * .07 + s * WARM * .12;
}` } });

  SEA.letters({ name: "orca", data: { home: [3, f(orca.home)], right: [3, f(orca.right)], up: [3, f(orca.up)], white: [1, f(orca.tone)], glyph: [3, f(orca.glyph)], rise: [1, f(orca.rise)] }, uniforms: `${MOONLIGHT}${BODY}
uniform float now, leaping;`, glsl: `
Letter place() {
  Letter l; float a = spine(home.x);
  l.p = bodyAt(home); l.r = bodyTurn(rolled(right), a); l.u = bodyTurn(rolled(up), a); l.size = glyph.y; l.ch = glyph.x;
  vec3 n = cross(l.r, l.u), v = normalize(eye - l.p); float fresh = 0.;
  if (leaping > 0.) { // the sea climbs onto it: letters arrive from the water around it, a moment after the skin does
    float k = clamp((now - rise - .02 - .1 * glyph.z) / (.16 + .3 * hash(glyph.z * 57.)), 0., 1.), e = 1. - pow(1. - k, 3.), side = (hash(glyph.z * 311.) - .5) * 2.4;
    vec3 from = l.p + n * (.5 + 1.1 * hash(glyph.z * 13.)) + vec3(side, -1.1 - glyph.z, 0.);
    l.p = mix(from, l.p, e); float w = (1. - e) * 7. * (glyph.z - .5); vec3 r = l.r; l.r = normalize(r * cos(w) + l.u * sin(w)); l.u = cross(n, l.r);
    fresh = exp(-max(now - rise - .2, 0.) * 2.4); l.a = step(1e-3, k); if (l.a > 0. && l.p.y < 0. && k < 1.) l.a = 0.;
  } else l.a = 1.;
  float f = pow(1. - max(dot(n, v), 0.), 2.5), s = pow(max(dot(reflect(-v, n), moon), 0.), 9.), sky = .5 + .5 * n.y, wet = noise2(home.xy * vec2(5., 7.) + vec2(now * 1.2, now * 3.));
  vec3 dark = ICE * (.05 + .07 * sky + .3 * f) + WARM * (s * 1.1 + f * max(dot(n, moon), 0.) * 1.6), pale = vec3(1., .95, .88) * (.8 + .3 * sky + .2 * f) + WARM * s * 1.1;
  l.col = mix(dark, pale, white) * (.72 + .56 * glyph.z) + vec3(.7, .86, 1.) * (fresh * .32 + .1 * smoothstep(.7, .9, wet)) * leaping;
  return l;
}` });

  SEA.letters({ name: "spray", data: { from: [3, f(drops.from)], speed: [3, f(drops.speed)], life: [2, f(drops.life)], glyph: [3, f(drops.glyph)] }, uniforms: `${MOONLIGHT}\nuniform float now;`, glsl: `
Letter place() {
  Letter l; float age = now - life.x; l.a = 0.; l.size = glyph.y; l.ch = glyph.x; l.col = vec3(0); l.r = camR; l.u = camU;
  float drag = (1. - exp(-age * .35)) / .35; l.p = from + vec3(speed.x, 0, speed.z) * drag + vec3(0, speed.y * age - 4.9 * age * age, 0);
  if (age <= 0. || l.p.y < -.05) return l;
  float a = glyph.z * 6.3 + age * (hash(glyph.z * 77.) - .5) * 9.; l.r = camR * cos(a) + camU * sin(a); l.u = camU * cos(a) - camR * sin(a);
  vec3 v = normalize(l.p - eye); float back = pow(max(dot(v, moon), 0.), 10.);
  l.col = (vec3(.5, .7, 1.) * .22 + WARM * back * .32) * life.y; l.a = smoothstep(0., .05, age) * smoothstep(-.05, .15, l.p.y) * (.4 + .6 * smoothstep(.1, .8, age)); // dense at first: less light each
  return l;
}` });

  // The moon is written too, and the stars are its punctuation.
  const dir = moonAt(), side = [1, 0, 0], up = cross(side, dir).map((v) => -v), disc = { home: [], glyph: [], shade: [] }, R = Math.tan((MOON.radius * PI) / 180) * 400, em = 4.3;
  for (let y = -R; y < R; y += em * 1.04) { const w = Math.sqrt(R * R - y * y); for (let x = -w; x < w; x += em * 0.6) {
    const q = Math.hypot(x, y) / R, u = x / R, v = y / R, sea = clamp(1.25 - Math.hypot((u + 0.34) * 1.5, (v - 0.28) * 1.7) * 2) + clamp(1.1 - Math.hypot((u - 0.3) * 1.7, (v - 0.38) * 2.2) * 2) + clamp(1 - Math.hypot((u + 0.1) * 1.4, (v + 0.3) * 2.2) * 1.9);
    disc.home.push(...dir.map((d, i) => d * 400 + side[i] * x + up[i] * y)); disc.glyph.push(take(), em, hash(disc.shade.length, 4)); disc.shade.push((1 - 0.62 * clamp(sea)) * (0.55 + 0.45 * Math.sqrt(1 - q * q * 0.98)));
  } }
  for (let i = 0; i < 520; i++) { const a = (hash(i, 31) - 0.5) * 1.3, e = 0.04 + hash(i, 32) * 0.75, d = [Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)]; if (dot(d, dir) > Math.cos(((MOON.radius + 1.5) * PI) / 180)) continue; disc.home.push(...d.map((v) => v * 420)); disc.glyph.push(SEA.ch(".*'+,:"[i % 6]), 3 + 4.5 * Math.pow(hash(i, 33), 3), hash(i, 34)); disc.shade.push(-0.25 - 0.9 * Math.pow(hash(i, 35), 3)); }
  SEA.letters({ name: "moon", data: { home: [3, f(disc.home)], glyph: [3, f(disc.glyph)], shade: [1, f(disc.shade)] }, uniforms: MOONLIGHT, glsl: `
Letter place() { Letter l; l.p = eye + home; l.r = vec3(1, 0, 0); l.u = normalize(cross(l.r, normalize(home))) * 1.; l.size = glyph.y; l.ch = glyph.x; l.a = 1. - page;
  l.col = shade > 0. ? WARM * vec3(1.12, .98, .84) * shade * shade * (.8 + .45 * glyph.z) * 1.7 : vec3(.6, .75, 1.) * -shade; return l; }` });
}
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const moonAt = () => [0, Math.sin((MOON.high * PI) / 180), -Math.cos((MOON.high * PI) / 180)];

function apply(t) {
  const down = prog(t, 1.95, 2.2, E.inOut), rise1 = prog(t, 11.3, 3.1, E.inOut), low = down - rise1, q = pose(t), now = world(t);
  const hit = t - 9.78, jolt = hit > 0 ? Math.exp(-hit * 3.2) : 0, float = low * 0.05 * Math.sin(now * 1.5);
  const follow = lerp(-1.7, 2.1, prog(t, 6, 4.2, E.inOut)) * prog(t, 5, 1.2, E.inOut) * (1 - prog(t, 10.4, 2.4, E.inOut));
  const push = prog(t, 5.6, 4.6, E.inOut) - prog(t, 10, 3, E.inOut);
  SEA.draw({
    eye: [jolt * 0.1 * Math.sin(hit * 61), lerp(12.2, 1.15, low) + float + jolt * 0.12 * Math.sin(hit * 47), lerp(0.3, 9.4 - 0.9 * push, low)],
    pitch: lerp(-90, 5.5, low) + jolt * 1.1 * Math.sin(hit * 53), yaw: low * (0.8 * Math.sin(t * 0.5) + 3.4 * follow), roll: low * (0.7 * Math.sin(now * 0.9) + jolt * 1.4 * Math.sin(hit * 39)),
    fov: 60, focus: lerp(12, 10, low), aperture: 0.016 * low, exposure: 1.05,
    values: {
      moon: moonAt(), now, page: 1 - low, swell: low * low, splash: SPLASH, leaping: t >= LEAP.at ? 1 : 0,
      wake: t > 3 && t < LEAP.at ? [q.at[0] - 0.2, q.at[2], E.smooth(clamp((q.at[1] + 2.2) / 1.2))] .concat(-1) : [0, 0, 0, 0],
      under: [q.at[0], q.at[2], (q.yaw * PI) / 180, t < 3 ? 1 - down : 0],
      at0: q.at, angles: [q.yaw, q.pitch, q.roll].map((v) => (v * PI) / 180), bend: q.bend,
    },
  });
  const say = Math.max(1 - prog(t, 1.3, 0.25, E.in), prog(t, 14.6, 0.4, E.out));
  show($.say, say > 0.001);
  $.say.style.opacity = say.toFixed(3);
}

// What is heard, at the moment it is seen.
function cues() {
  return [["whoosh", 2.3, { gain: -7 }], ["swish", 4.25, { gain: -14, pan: 0.4 }], ["whoosh", 6.05, { gain: -3, pan: -0.3 }],
    ["thud", 9.86, { gain: 3 }], ["whoosh", 9.95, { gain: 0, pan: 0.3 }], ["whoosh", 11.9, { gain: -9 }],
    ...Array.from({ length: 9 }, (_, i) => ["tick", 12.2 + i * 0.25, { gain: -15 - i * 0.6, pan: i % 2 ? 0.5 : -0.5 }])];
}

const post = (t) => ({ grain: 0.03, vignette: 0.16, contrast: 0.08 });
