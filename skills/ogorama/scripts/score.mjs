// Writes a film's music from a page of JSON: synthesised here, so it is original, exact to the beat and free of rights.
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { aacTrack, biquad, closeSound, compress, limit, loudness, writeWav } from "./audio.mjs";
import { writeMp4 } from "./mp4.mjs";

const SR = 44100, TAU = 2 * Math.PI;
export const LAYERS = "drone pad strings keys pluck arp ostinato bass sub kick taiko snare clap hat shaker tick heartbeat";
export const HITS = "boom braam riser reverse drop stab bell";
const USAGE = `usage: score.mjs <score.json> <out>      writes out.wav and out.m4a
score.json: { "bpm": 108, "beats": 48, "fps": 60, "chords": ["Dm", "Bb", "F", "C"], "bars": 1, "loop": true, "lufs": -16,
  "parts": [ { "at": 1, "play": { "drone": 1, "heartbeat": 0.6 } }, { "at": 9, "play": { "ostinato": 0.7, "taiko": 1 }, "chords": ["Gm", "A"] }, { "at": 25, "play": {} } ],
  "hits": [ [1, "boom"], [9, "riser", 4], [9, "braam", 1, 0.8] ] }
  parts: from beat "at" on, these layers at these levels; an empty "play" is silence, the strongest move there is
  hits: [beat, what, length in beats, level]; riser and reverse END on their beat, the others start on it
  layers: ${LAYERS}
  hits:   ${HITS}`;

let seed = 1;
const rnd = () => { seed = (Math.imul(seed, 1664525) + 1013904223) | 0; return (seed >>> 0) / 2147483648 - 1; };
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);
const ROOT = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const SHAPE = { "": [0, 4, 7], m: [0, 3, 7], 5: [0, 7, 12], sus2: [0, 2, 7], sus4: [0, 5, 7], 7: [0, 4, 7, 10], m7: [0, 3, 7, 10], maj7: [0, 4, 7, 11], dim: [0, 3, 6], add9: [0, 4, 7, 14], madd9: [0, 3, 7, 14] };
export function chord(name) {
  const m = name.match(/^([A-G])([#b]?)(.*)$/);
  if (!m || !(m[3] in SHAPE)) throw new Error(`no chord ${name}: a letter, # or b, then one of ${Object.keys(SHAPE).filter(Boolean).join(", ")}`);
  return { root: ROOT[m[1]] + (m[2] === "#" ? 1 : m[2] === "b" ? -1 : 0), notes: SHAPE[m[3]] };
}

export function render(s) {
  const P = 60 / s.bpm, fps = s.fps || 60, length = Math.round(s.beats * P * fps) / fps, N = Math.round(length * SR), loop = s.loop !== false;
  const dry = [new Float32Array(N), new Float32Array(N)], wet = [new Float32Array(N), new Float32Array(N)], duck = new Float32Array(N).fill(1);
  const put = (at, x, { gain = 1, pan = 0, send = 0.2 } = {}) => {
    const l = gain * Math.cos((pan + 1) * Math.PI / 4) * 1.414, r = gain * Math.sin((pan + 1) * Math.PI / 4) * 1.414, a = Math.round(at * SR);
    for (let i = 0; i < x.length; i++) {
      let j = a + i;
      if (j >= N) { if (!loop) break; j -= N; }
      if (j < 0) { if (!loop) continue; j += N; }
      dry[0][j] += x[i] * l; dry[1][j] += x[i] * r; wet[0][j] += x[i] * l * send; wet[1][j] += x[i] * r * send;
    }
  };
  const tone = (sec, fn) => { const x = new Float32Array(Math.round(sec * SR)); for (let i = 0; i < x.length; i++) x[i] = fn(i / SR, i); return x; };
  const noise = (sec) => tone(sec, () => rnd());
  const saw = (f, phase = 0) => { let p = phase; const d = f / SR; return () => { p += d; if (p >= 1) p -= 1; let v = 2 * p - 1; if (p < d) { const u = p / d; v -= u + u - u * u - 1; } else if (p > 1 - d) { const u = (p - 1) / d; v -= u * u + u + u + 1; } return v; }; };
  // Two one-pole filters whose cutoff follows a function of time.
  const dark = (x, cut) => { let a = 0, b = 0; for (let i = 0; i < x.length; i++) { const k = 1 - Math.exp((-TAU * Math.min(16000, cut(i / SR))) / SR); a += k * (x[i] - a); b += k * (a - b); x[i] = b; } return x; };
  const env = (t, sec, a, r) => Math.min(1, t / a) * Math.min(1, Math.max(0, (sec - t) / r));

  const I = {
    pad: (f, sec, bright = 900) => [0, 1].map((side) => { const v = [saw(f * 1.004, side * 0.3), saw(f * 0.996, 0.5), saw(f * (side ? 1.009 : 0.991), 0.8)]; return dark(tone(sec, (t) => ((v[0]() + v[1]() + v[2]()) / 3) * env(t, sec, sec * 0.28, sec * 0.3)), (t) => bright * (0.5 + 0.7 * Math.sin((Math.PI * t) / sec))); }),
    bow: (f, sec) => { const v = [saw(f * 1.003), saw(f * 0.997, 0.4)], hiss = 0.03; return dark(tone(sec, (t) => ((v[0]() + v[1]()) / 2 + hiss * rnd()) * env(t, sec, 0.012, 0.05) * Math.exp(-t * 5)), (t) => f * 2 + 2600 * Math.exp(-t * 14)); },
    pluck: (f, sec) => { const n = Math.max(2, Math.round(SR / f)), b = Float32Array.from({ length: n }, () => rnd()); for (let k = 0; k < 2; k++) for (let i = 1; i < n; i++) b[i] = (b[i] + b[i - 1]) / 2; return tone(sec, (t, i) => { const v = b[i % n]; b[i % n] = 0.4985 * (v + b[(i + 1) % n]); return v * Math.min(1, (sec - t) / 0.03); }); },
    keys: (f, sec) => tone(sec, (t) => { const m = Math.exp(-t * 3.2); return (Math.sin(TAU * f * t + 1.5 * m * Math.sin(TAU * f * t)) + 0.14 * Math.exp(-t * 18) * Math.sin(TAU * f * 14 * t)) * Math.min(1, t / 0.003) * Math.exp(-t * 1.9) * Math.min(1, (sec - t) / 0.05); }),
    low: (f, sec) => tone(sec, (t) => Math.tanh(1.6 * (Math.sin(TAU * f * t) + 0.35 * Math.sin(2 * TAU * f * t) + 0.12 * Math.sin(3 * TAU * f * t))) * env(t, sec, 0.008, 0.04) * 0.8),
    thump: (f0, f1, fall, decay, sec, drive = 1.5) => { let ph = 0; return tone(sec, (t) => { ph += (TAU * (f1 + (f0 - f1) * Math.exp(-t / fall))) / SR; return Math.tanh(drive * Math.sin(ph) * Math.exp(-t / decay)) * Math.min(1, t / 0.001); }); },
    burst: (sec, decay, type, f, q = 0.8) => biquad(tone(sec, (t) => rnd() * Math.exp(-t / decay)), SR, [type, f, q]),
  };
  const beatAt = (b) => (b - 1) * P, bars = s.bars || 1, per = 4 * bars;
  const parts = [...s.parts].sort((a, b) => a.at - b.at);
  const partAt = (b) => { let k = null; for (const p of parts) if (p.at <= b + 1e-6) k = p; return k; };
  const chordAt = (b) => { const p = partAt(b), list = (p?.chords || s.chords).map(chord), from = p?.chords ? p.at : 1; return list[Math.floor((b - from + 1e-6) / per) % list.length]; };
  const oct = (c, o, k) => 12 * (o + 1) + c.root + c.notes[k % c.notes.length] + 12 * Math.floor(k / c.notes.length);
  const human = () => 1 + 0.08 * rnd();

  const kickAt = (b) => { const a = Math.round(beatAt(b) * SR), n = Math.round(0.28 * SR); for (let i = 0; i < n && a + i < N; i++) duck[a + i] = Math.min(duck[a + i], 0.45 + 0.55 * (i / n) ** 1.5); };
  // One call per eighth note of the film for every layer that plays there.
  const L = {
    drone(b, c, g, e, left) { if ((b - 1) % per < 1e-6 || e) { const sec = Math.min(per - ((b - 1) % per), left) * P + 0.5; for (const [k, v] of [[0, 1], [1, 0.5]]) { const [l, r] = I.pad(hz(24 + c.root + 12 * k + (c.root > 7 ? -12 : 0) + 12), sec, 260 + 240 * k); put(beatAt(b), l, { gain: 0.22 * g * v, pan: -0.6 }); put(beatAt(b), r, { gain: 0.22 * g * v, pan: 0.6 }); } } },
    pad(b, c, g, e, left) { if ((b - 1) % per < 1e-6 || e) { const sec = Math.min(per - ((b - 1) % per), left) * P + 0.7; c.notes.forEach((_, k) => { const [l, r] = I.pad(hz(oct(c, 4, k)), sec, 1300); put(beatAt(b), l, { gain: 0.1 * g, pan: -0.8, send: 0.5 }); put(beatAt(b), r, { gain: 0.1 * g, pan: 0.8, send: 0.5 }); }); } },
    strings(b, c, g, e, left) { if ((b - 1) % per < 1e-6 || e) { const sec = Math.min(per - ((b - 1) % per), left) * P + 0.4; [0, 2, 3].forEach((k) => { const [l, r] = I.pad(hz(oct(c, 4, k)), sec, 3200); put(beatAt(b), l, { gain: 0.09 * g, pan: -0.5, send: 0.6 }); put(beatAt(b), r, { gain: 0.09 * g, pan: 0.5, send: 0.6 }); }); } },
    keys(b, c, g) { const at = (b - 1) % 4; if (at === 0 || at === 2.5) c.notes.forEach((_, k) => put(beatAt(b) + k * 0.012, I.keys(hz(oct(c, 4, k)), 2.2), { gain: 0.13 * g * human(), pan: -0.3 + 0.2 * k, send: 0.35 })); },
    pluck(b, c, g) { const at = (b - 1) % 4, pick = { 0: 0, 0.5: 2, 1.5: 4, 2: 1, 3: 3, 3.5: 2 }[at]; if (pick !== undefined) put(beatAt(b), I.pluck(hz(oct(c, 3, pick)), 1.6), { gain: 0.32 * g * human(), pan: 0.25 * Math.sin(b), send: 0.35 }); },
    arp(b, c, g) { for (const h of [0, 0.25]) { const n = Math.round((b + h) * 4), k = [0, 1, 2, 3, 4, 3, 2, 1][n % 8]; put(beatAt(b + h), I.pluck(hz(oct(c, 5, k)), 0.7), { gain: 0.32 * g * (n % 4 ? 0.7 : 1), pan: n % 2 ? 0.5 : -0.5, send: 0.45 }); } },
    ostinato(b, c, g) { for (const h of [0, 0.25]) { const n = Math.round((b + h) * 4) % 8, k = [0, 0, 2, 0, 1, 0, 2, 1][n]; for (const [o, v] of [[3, 1], [2, 0.8]]) put(beatAt(b + h), I.bow(hz(oct(c, o, k)), 0.3), { gain: 0.44 * g * v * [1, 0.45, 0.6, 0.45, 0.85, 0.45, 0.6, 0.55][n] * human(), pan: o === 3 ? 0.3 : -0.3, send: 0.3 }); } },
    bass(b, c, g) { const at = (b - 1) % 4, f = hz(36 + c.root - (c.root > 7 ? 12 : 0)), long = { 0: 1.4, 1.5: 0.45, 2: 0.9, 3: 0.45, 3.5: 0.45 }[at]; if (long) put(beatAt(b), I.low(at === 3.5 ? f * 1.5 : f, long * P), { gain: 0.3 * g, send: 0 }); },
    sub(b, c, g, e, left) { if ((b - 1) % per < 1e-6 || e) put(beatAt(b), I.low(hz(24 + c.root + (c.root < 4 ? 12 : 0)), Math.min(per - ((b - 1) % per), left) * P), { gain: 0.26 * g, send: 0 }); },
    kick(b, c, g) { if (Number.isInteger(b)) { put(beatAt(b), I.thump(165, 48, 0.028, 0.16, 0.4), { gain: 0.62 * g, send: 0.02 }); kickAt(b); } },
    taiko(b, c, g) { const v = { 0: 1, 1.5: 0.5, 2: 0.7, 3: 0.55, 3.5: 0.7 }[(b - 1) % 4]; if (v) { put(beatAt(b), I.thump(118, 52, 0.05, 0.3, 0.9, 1 + v), { gain: 0.5 * g * v * human(), pan: v < 0.7 ? 0.35 : -0.1, send: 0.4 }); put(beatAt(b), I.burst(0.14, 0.03, "lowpass", 900), { gain: 0.35 * g * v, send: 0.4 }); if (v === 1) kickAt(b); } },
    snare(b, c, g) { if ([2, 4].includes(((b - 1) % 4) + 1)) { put(beatAt(b), I.burst(0.3, 0.07, "highpass", 1400), { gain: 0.24 * g, send: 0.25 }); put(beatAt(b), I.thump(230, 180, 0.02, 0.07, 0.2), { gain: 0.25 * g, send: 0.1 }); } },
    clap(b, c, g) { if ([2, 4].includes(((b - 1) % 4) + 1)) for (const d of [0, 0.011, 0.024]) put(beatAt(b) + d, I.burst(0.22, d === 0.024 ? 0.06 : 0.008, "bandpass", 1500, 1.1), { gain: 0.95 * g, send: 0.3 }); },
    hat(b, c, g) { put(beatAt(b), I.burst(0.09, Number.isInteger(b) ? 0.012 : 0.03, "highpass", 8000), { gain: 0.15 * g * human(), pan: 0.3, send: 0.05 }); },
    shaker(b, c, g) { for (const h of [0, 0.25]) put(beatAt(b + h), I.burst(0.08, 0.02, "bandpass", 6500, 1.2), { gain: 0.16 * g * (h ? 0.55 : 1) * human(), pan: -0.35, send: 0.1 }); },
    tick(b, c, g) { put(beatAt(b), I.burst(0.05, 0.004, "bandpass", Number.isInteger(b) ? 2600 : 3400, 4), { gain: 0.9 * g, pan: Number.isInteger(b) ? -0.4 : 0.4, send: 0.3 }); },
    heartbeat(b, c, g) { if (Number.isInteger(b) && b % 2 === 1) for (const [d, v] of [[0, 1], [0.24, 0.7]]) put(beatAt(b) + d, I.thump(72, 42, 0.04, 0.12, 0.4, 2), { gain: 0.42 * g * v, send: 0.15 }); },
  };
  for (const p of parts) for (const k of Object.keys(p.play)) if (!L[k]) throw new Error(`no layer ${k}; there are ${LAYERS}`);
  for (let e = 0; e < s.beats * 2; e++) {
    const b = 1 + e / 2, p = partAt(b);
    if (!p) continue;
    const next = parts.find((q) => q.at > b), left = (next ? next.at : s.beats + 1) - b;
    for (const [k, g] of Object.entries(p.play)) if (g) L[k](b, chordAt(b), g, b === p.at, left);
  }
  const H = {
    boom(at, n, g) { put(at, I.thump(74, 27, 0.35, 0.9, 3.2, 2.2), { gain: 0.75 * g, send: 0.35 }); put(at, I.burst(1.2, 0.14, "lowpass", 700), { gain: 0.8 * g, send: 0.7 }); },
    braam(at, n, g, c) { const sec = Math.max(1.6, n * P), f = hz(24 + c.root + (c.root < 5 ? 12 : 0)); for (const [m, v, pan] of [[1, 1, 0], [1.5, 0.5, -0.5], [2, 0.6, 0.5], [2.003, 0.5, -0.5]]) { const o = [saw(f * m), saw(f * m * 1.006, 0.3)]; put(at, dark(tone(sec, (t) => Math.tanh(2.4 * (o[0]() + o[1]())) * Math.min(1, t / 0.03) * Math.min(1, (sec - t) / (sec * 0.6))), (t) => 160 + 1500 * Math.min(1, t / 0.12) * Math.exp(-t * 1.6)), { gain: 0.3 * g * v, pan, send: 0.5 }); } },
    riser(at, n, g) { const sec = n * P, x = noise(sec); let a = 0, b = 0; for (let i = 0; i < x.length; i++) { const p = i / x.length, w = (TAU * 260 * 26 ** p) / SR; a += w * (x[i] - a - 0.5 * b); b += w * a; x[i] = a * p ** 2.4 * Math.min(1, (x.length - i) / 200); } put(at - sec, x, { gain: 0.24 * g, send: 0.35 }); const f = hz(50); let ph = 0; put(at - sec, tone(sec, (t) => { const p = t / sec; ph += (f * 2 ** (p * 2)) / SR; return Math.sin(TAU * ph) * p ** 3 * Math.min(1, (sec - t) / 0.01); }), { gain: 0.12 * g, send: 0.5 }); },
    reverse(at, n, g) { const sec = n * P; put(at - sec, biquad(tone(sec, (t) => rnd() * Math.exp(((t - sec) / sec) * 6) * Math.min(1, (sec - t) / 0.006)), SR, ["highpass", 3000]), { gain: 0.2 * g, send: 0.3 }); },
    drop(at, n, g) { put(at, I.thump(95, 24, 0.5, 1.1, 2.4, 1.6), { gain: 0.6 * g, send: 0.1 }); },
    stab(at, n, g, c) { c.notes.forEach((_, k) => [3, 4].forEach((o) => put(at, I.bow(hz(oct(c, o, k)), 0.5), { gain: 0.3 * g, pan: 0.3 * (k - 1), send: 0.5 }))); put(at, I.thump(120, 50, 0.05, 0.25, 0.7, 2), { gain: 0.5 * g, send: 0.3 }); },
    bell(at, n, g, c) { const f = hz(oct(c, 5, 0)); put(at, tone(3.5, (t) => [[1, 1, 1.5], [2.01, 0.5, 0.9], [2.99, 0.3, 0.6], [4.2, 0.18, 0.35]].reduce((v, [m, a, d]) => v + a * Math.sin(TAU * f * m * t) * Math.exp(-t / d), 0) * Math.min(1, t / 0.002)), { gain: 0.16 * g, send: 0.6 }); },
  };
  for (const [b, what, n = 1, g = 1] of s.hits || []) { if (!H[what]) throw new Error(`no hit ${what}; there are ${HITS}`); H[what](beatAt(b), n, g, chordAt(Math.min(b, s.beats + 0.5))); }

  // Room: eight delays feeding each other, twice round so a loop's tail is already there when it starts.
  const D = [1557, 1617, 1491, 1422, 1277, 1356, 1188, 1116].map((d) => Math.round(d * 1.9)), rt = s.room || 2.2, line = D.map((d) => new Float32Array(d)), at = D.map(() => 0), lp = D.map(() => 0), fb = D.map((d) => 10 ** ((-3 * d) / SR / rt));
  const room = [new Float32Array(N), new Float32Array(N)];
  for (let turn = loop ? 0 : 1; turn < 2; turn++) for (let i = 0; i < N; i++) {
    let sum = 0;
    const o = line.map((l, k) => l[at[k]]);
    for (const v of o) sum += v;
    for (let k = 0; k < 8; k++) { lp[k] += 0.42 * ((o[k] - sum / 4) * fb[k] - lp[k]); line[k][at[k]] = lp[k] + wet[k & 1][i] * 0.5; if (++at[k] === D[k]) at[k] = 0; }
    if (turn) { room[0][i] = o[0] + o[2] - o[4] + o[6]; room[1][i] = o[1] + o[3] - o[5] + o[7]; }
  }
  let out = [0, 1].map((c) => { const x = new Float32Array(N); for (let i = 0; i < N; i++) x[i] = dry[c][i] * (0.55 + 0.45 * duck[i]) + room[c][i] * 0.6; return biquad(x, SR, ["highpass", 28]); });
  out = compress(out, out, SR, { threshold: -16, ratio: 2, attack: 25, release: 160, makeup: 0 });
  if (s.raw) return { rate: SR, ch: out, length };
  const gain = 10 ** (((s.lufs ?? -16) - loudness({ rate: SR, ch: out })) / 20);
  out = limit(out.map((x) => x.map((v) => v * gain)), SR, -1.5);
  if (!loop) { const f = Math.round(0.04 * SR); for (const x of out) for (let i = 0; i < f; i++) x[N - 1 - i] *= i / f; }
  return { rate: SR, ch: out, length };
}

async function main() {
  const [, , from, to] = process.argv;
  if (!from || !to) { console.error(USAGE); return 2; }
  const s = JSON.parse(readFileSync(from, "utf8")), a = render(s), dir = mkdtempSync(join(tmpdir(), "ogorama-score-"));
  writeWav(`${to}.wav`, a);
  try { writeWav(join(dir, "a.wav"), a); writeFileSync(`${to}.m4a`, writeMp4([await aacTrack(join(dir, "a.wav"))])); } finally { rmSync(dir, { recursive: true, force: true }); await closeSound(); }
  console.log(`${to}.wav ${to}.m4a: ${a.length.toFixed(3)} s, ${loudness(a).toFixed(1)} LUFS\nfilm: film({ BPM: ${s.bpm}, BEATS: ${s.beats}${s.loop === false ? ", loop: false" : ""} })`);
  return 0;
}
if (process.argv[1]?.endsWith("score.mjs")) process.exit(await main().catch((e) => { console.error(e.message); return 1; }));
