import { mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { crc32, deflateSync } from "node:zlib";
import { openPage } from "./cdp.mjs";
import { audioEntry, writeMp4 } from "./mp4.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const db = (v) => 10 ** (v / 20);

// ---- a page with the browser's decoder and AAC encoder
let shared = null;
async function sound() {
  if (shared) return shared;
  const dir = mkdtempSync(join(tmpdir(), "motion-designer-audio-"));
  writeFileSync(join(dir, "a.html"), "<!doctype html><title>audio</title>");
  const page = await openPage(pathToFileURL(join(dir, "a.html")).href, { width: 64, height: 64 });
  await page.evaluate(readFileSync(join(here, "inpage/audio.js"), "utf8"));
  return (shared = { page, close: async () => { await page.close(); rmSync(dir, { recursive: true, force: true }); shared = null; } });
}
export const closeSound = async () => { if (shared) await shared.close(); };

// ---- WAV
export function readWav(buf) {
  if (buf.toString("latin1", 0, 4) !== "RIFF") return null;
  let at = 12, fmt = null;
  while (at + 8 <= buf.length) {
    const id = buf.toString("latin1", at, at + 4), size = buf.readUInt32LE(at + 4), a = at + 8;
    if (id === "fmt ") fmt = { kind: buf.readUInt16LE(a), channels: buf.readUInt16LE(a + 2), rate: buf.readUInt32LE(a + 4), bits: buf.readUInt16LE(a + 14) };
    if (id === "fmt " && fmt.kind === 0xfffe) fmt.kind = buf.readUInt16LE(a + 24);
    if (id === "data") {
      const step = fmt.bits / 8, n = Math.floor(Math.min(size, buf.length - a) / step / fmt.channels);
      const get = fmt.kind === 3 ? (o) => buf.readFloatLE(o) : fmt.bits === 16 ? (o) => buf.readInt16LE(o) / 32768 : fmt.bits === 24 ? (o) => buf.readIntLE(o, 3) / 8388608 : fmt.bits === 32 ? (o) => buf.readInt32LE(o) / 2147483648 : null;
      if (!get) return null;
      const ch = Array.from({ length: fmt.channels }, () => new Float32Array(n));
      for (let i = 0, o = a; i < n; i++) for (let c = 0; c < fmt.channels; c++, o += step) ch[c][i] = get(o);
      return { rate: fmt.rate, ch: ch.slice(0, 2) };
    }
    at = a + size + (size & 1);
  }
  return null;
}
export function writeWav(path, { rate, ch }) {
  const n = ch[0].length, C = ch.length, buf = Buffer.alloc(44 + n * C * 2);
  buf.write("RIFF", 0); buf.writeUInt32LE(36 + n * C * 2, 4); buf.write("WAVEfmt ", 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(C, 22); buf.writeUInt32LE(rate, 24); buf.writeUInt32LE(rate * C * 2, 28); buf.writeUInt16LE(C * 2, 32); buf.writeUInt16LE(16, 34);
  buf.write("data", 36); buf.writeUInt32LE(n * C * 2, 40);
  for (let i = 0, o = 44; i < n; i++) for (let c = 0; c < C; c++, o += 2) buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(ch[c][i] * 32767))), o);
  writeFileSync(path, buf);
}

export function resample(x, from, to) {
  if (from === to) return x;
  const ratio = to / from, n = Math.round(x.length * ratio), out = new Float32Array(n), cut = Math.min(1, ratio), Z = 16, half = Math.ceil(Z / cut);
  for (let i = 0; i < n; i++) {
    const c = i / ratio, a = Math.max(0, Math.ceil(c - half)), z = Math.min(x.length - 1, Math.floor(c + half));
    let s = 0;
    for (let j = a; j <= z; j++) {
      const d = (c - j) * cut, w = 0.5 + 0.5 * Math.cos((Math.PI * (c - j)) / half);
      s += x[j] * (d ? Math.sin(Math.PI * d) / (Math.PI * d) : 1) * w;
    }
    out[i] = s * cut;
  }
  return out;
}

export async function decode(path, { rate = 44100, mono = false } = {}) {
  let a = readWav(readFileSync(path));
  if (a) a = { rate, ch: a.ch.map((x) => resample(x, a.rate, rate)) };
  else {
    const { page } = await sound(), info = await page.evaluate(`SOUND.decode(${JSON.stringify(pathToFileURL(resolve(path)).href)}, ${rate})`);
    const ch = [];
    for (let c = 0; c < info.channels; c++) {
      const whole = new Float32Array(info.length);
      for (let i = 0; i < info.length; i += 2 ** 20) {
        const part = Buffer.from(await page.evaluate(`SOUND.read(${c}, ${i}, ${Math.min(info.length, i + 2 ** 20)})`), "base64");
        whole.set(new Float32Array(part.buffer.slice(part.byteOffset, part.byteOffset + part.length)), i);
      }
      ch.push(whole);
    }
    a = { rate, ch };
  }
  if (mono && a.ch.length > 1) a.ch = [a.ch[0].map((v, i) => (v + a.ch[1][i]) / 2)];
  return a;
}

async function encodeAac(ch, rate, bitrate) {
  const dir = mkdtempSync(join(tmpdir(), "motion-designer-aac-"));
  try {
    writeWav(join(dir, "a.wav"), { rate, ch });
    const { page } = await sound();
    const r = await page.evaluate(`SOUND.encode(${JSON.stringify(pathToFileURL(join(dir, "a.wav")).href)}, ${bitrate})`);
    return { kind: "audio", entry: audioEntry(Buffer.from(r.config, "base64"), rate, 2, bitrate), timescale: rate,
      samples: r.chunks.map((c) => ({ data: Buffer.from(c.data, "base64"), dur: 1024, key: true })) };
  } finally { rmSync(dir, { recursive: true, force: true }); }
}

// Every AAC encoder starts late by its own number of samples (2112 on a Mac). Encode a click once and see where it lands.
let late = null;
async function encoderDelay(rate, bitrate) {
  if (late !== null) return late;
  const x = new Float32Array(rate / 2), at = 6000, dir = mkdtempSync(join(tmpdir(), "motion-designer-click-"));
  for (let i = 0; i < 40; i++) x[at + i] = 0.9 * Math.cos(i / 3) * Math.exp(-i / 10);
  try {
    writeFileSync(join(dir, "a.m4a"), writeMp4([{ ...(await encodeAac([x, x], rate, bitrate)), skip: 0 }]));
    const y = (await decode(join(dir, "a.m4a"), { rate })).ch[0];
    let best = -1;
    for (let d = 0; d < 6000; d++) { let s = 0; for (let i = 0; i < 40; i++) s += y[at + d + i] * x[at + i]; if (s > best) { best = s; late = d; } }
    return late;
  } finally { rmSync(dir, { recursive: true, force: true }); }
}

// An AAC track for writeMp4, exactly as long as the sound (or `seconds`), starting on the sample.
export async function aacTrack(path, { bitrate = 256000, from = 0, seconds = null } = {}) {
  const rate = 48000, LEAD = 2048, a = await decode(path, { rate }), at = Math.round(from * rate);
  const n = seconds === null ? a.ch[0].length - at : Math.round(seconds * rate);
  const ch = [0, 1].map((c) => { const y = new Float32Array(n + LEAD + 4096), x = a.ch[c] || a.ch[0]; y.set(x.subarray(at, Math.min(x.length, at + n)), LEAD); return y; });
  return { ...(await encodeAac(ch, rate, bitrate)), skip: LEAD + await encoderDelay(rate, bitrate), play: n / rate };
}

// ---- processing
export function biquad(x, rate, [type, f, q = 0.707, gain = 0]) {
  const w = (2 * Math.PI * f) / rate, cos = Math.cos(w), al = Math.sin(w) / (2 * q), A = 10 ** (gain / 40), s = 2 * Math.sqrt(A) * al;
  const [b0, b1, b2, a0, a1, a2] = {
    highpass: [(1 + cos) / 2, -(1 + cos), (1 + cos) / 2, 1 + al, -2 * cos, 1 - al],
    lowpass: [(1 - cos) / 2, 1 - cos, (1 - cos) / 2, 1 + al, -2 * cos, 1 - al],
    bandpass: [al, 0, -al, 1 + al, -2 * cos, 1 - al],
    peak: [1 + al * A, -2 * cos, 1 - al * A, 1 + al / A, -2 * cos, 1 - al / A],
    high: [A * (A + 1 + (A - 1) * cos + s), -2 * A * (A - 1 + (A + 1) * cos), A * (A + 1 + (A - 1) * cos - s), A + 1 - (A - 1) * cos + s, 2 * (A - 1 - (A + 1) * cos), A + 1 - (A - 1) * cos - s],
    low: [A * (A + 1 - (A - 1) * cos + s), 2 * A * (A - 1 - (A + 1) * cos), A * (A + 1 - (A - 1) * cos - s), A + 1 + (A - 1) * cos + s, -2 * (A - 1 + (A + 1) * cos), A + 1 + (A - 1) * cos - s],
  }[type];
  const y = new Float32Array(x.length);
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) {
    const v = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0;
    x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v;
  }
  return y;
}
// Compresses `ch`, listening to `key` (itself, or the voice for ducking).
export function compress(ch, key, rate, { threshold = -22, ratio = 3, attack = 6, release = 140, makeup = 0 }) {
  const up = Math.exp(-1 / (rate * attack / 1000)), down = Math.exp(-1 / (rate * release / 1000));
  let env = 0;
  const out = ch.map((x) => new Float32Array(x.length));
  for (let i = 0; i < ch[0].length; i++) {
    let level = 0;
    for (const k of key) level = Math.max(level, Math.abs(k[i] || 0));
    env = level > env ? up * env + (1 - up) * level : down * env + (1 - down) * level;
    const over = 20 * Math.log10(env + 1e-9) - threshold, g = db((over > 0 ? over * (1 / ratio - 1) : 0) + makeup);
    for (let c = 0; c < ch.length; c++) out[c][i] = ch[c][i] * g;
  }
  return out;
}
export function limit(ch, rate, ceiling = -1.5) {
  const top = db(ceiling), ahead = Math.round(0.005 * rate), rel = Math.exp(-1 / (0.06 * rate)), n = ch[0].length, need = new Float32Array(n + ahead).fill(1);
  for (let i = 0; i < n; i++) { let p = 0; for (const x of ch) p = Math.max(p, Math.abs(x[i])); need[i] = p > top ? top / p : 1; }
  const low = new Float32Array(n), q = [];
  for (let i = 0, j = 0; i < n; i++) {
    for (; j <= i + ahead && j < n; j++) { while (q.length && need[q[q.length - 1]] >= need[j]) q.pop(); q.push(j); }
    while (q[0] < i) q.shift();
    low[i] = need[q[0]];
  }
  let g = 1;
  const at = 1 - Math.exp(-4 / ahead), gains = new Float32Array(n);
  for (let i = 0; i < n; i++) { g = low[i] < g ? g + (low[i] - g) * at : 1 - (1 - g) * rel; g = Math.min(g, 1); gains[i] = g; }
  return ch.map((x) => x.map((v, i) => Math.max(-top, Math.min(top, v * gains[i]))));
}
export function loudness({ rate, ch }) {
  const run = (x, [b0, b1, b2, a1, a2]) => { const y = new Float64Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const v = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; } return y; };
  const K1 = Math.tan((Math.PI * 1681.974450955533) / rate), Q1 = 0.7071752369554196, Vh = 10 ** (3.999843853973347 / 20), Vb = Vh ** 0.4996667741545416, d1 = 1 + K1 / Q1 + K1 * K1;
  const K2 = Math.tan((Math.PI * 38.13547087602444) / rate), Q2 = 0.5003270373238773, d2 = 1 + K2 / Q2 + K2 * K2;
  const k = ch.map((x) => run(run(x, [(Vh + (Vb * K1) / Q1 + K1 * K1) / d1, (2 * (K1 * K1 - Vh)) / d1, (Vh - (Vb * K1) / Q1 + K1 * K1) / d1, (2 * (K1 * K1 - 1)) / d1, (1 - K1 / Q1 + K1 * K1) / d1]),
    [1, -2, 1, (2 * (K2 * K2 - 1)) / d2, (1 - K2 / Q2 + K2 * K2) / d2]));
  const win = Math.round(0.4 * rate), hop = Math.round(0.1 * rate), blocks = [];
  for (let a = 0; a + win <= k[0].length; a += hop) { let s = 0; for (const x of k) { let e = 0; for (let i = a; i < a + win; i++) e += x[i] * x[i]; s += e / win; } blocks.push(ch.length === 1 ? s * 2 : s); }
  const lufs = (s) => -0.691 + 10 * Math.log10(s + 1e-12), mean = (b) => b.reduce((p, v) => p + v, 0) / (b.length || 1);
  const loud = blocks.filter((s) => lufs(s) > -70);
  return lufs(mean(loud.filter((s) => lufs(s) > lufs(mean(loud)) - 10)));
}
// Softens s and sh: compresses only what is above 5.5 kHz.
export function deess(ch, rate, ratio = 3) {
  const low = ch.map((x) => biquad(x, rate, ["lowpass", 5500, 0.707])), high = ch.map((x, c) => x.map((v, i) => v - low[c][i]));
  const soft = compress(high, high, rate, { threshold: -34, ratio, attack: 1, release: 60 });
  return low.map((x, c) => x.map((v, i) => v + soft[c][i]));
}
export function trimSilence({ rate, ch }, threshold = -45) {
  const top = db(threshold), n = ch[0].length, loud = (i) => ch.some((x) => Math.abs(x[i]) > top);
  let a = 0, z = n - 1;
  while (a < n && !loud(a)) a++;
  while (z > a && !loud(z)) z--;
  const pad = Math.round(0.03 * rate);
  return { rate, ch: ch.map((x) => x.slice(Math.max(0, a - pad), Math.min(n, z + pad))) };
}
// Speeds speech up or down without changing its pitch (WSOLA).
export function stretch({ rate, ch }, tempo) {
  const win = Math.round(0.03 * rate), hop = win >> 1, reach = Math.round(0.01 * rate), n = Math.floor(ch[0].length / tempo), out = ch.map(() => new Float32Array(n + win));
  let from = 0;
  for (let o = 0; o + win < n; o += hop) {
    const want = Math.round(o * tempo);
    let best = want, score = -Infinity;
    if (o) for (let d = -reach; d <= reach; d += 2) {
      const a = want + d;
      if (a < 0 || a + win >= ch[0].length) continue;
      let s = 0;
      for (let i = 0; i < hop; i += 4) s += ch[0][a + i] * (ch[0][from + hop + i] || 0);
      if (s > score) { score = s; best = a; }
    }
    from = best;
    ch.forEach((x, c) => { for (let i = 0; i < win; i++) out[c][o + i] += (x[from + i] || 0) * (o || i >= hop ? 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / win) : 1); });
  }
  return { rate, ch: out.map((x) => x.slice(0, n)) };
}
export function stft(x, size = 2048, hop = 1024) {
  const w = Float64Array.from({ length: size }, (_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / size)), rows = [];
  for (let a = 0; a + size <= x.length; a += hop) {
    const re = Float64Array.from({ length: size }, (_, i) => x[a + i] * w[i]), im = new Float64Array(size);
    for (let i = 1, j = 0; i < size; i++) { let b = size >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) [re[i], re[j]] = [re[j], re[i]]; }
    for (let len = 2; len <= size; len <<= 1) {
      const cr = Math.cos((-2 * Math.PI) / len), ci = Math.sin((-2 * Math.PI) / len);
      for (let i = 0; i < size; i += len) for (let k = 0, wr = 1, wi = 0; k < len / 2; k++) {
        const p = i + k, q = p + len / 2, tr = re[q] * wr - im[q] * wi, ti = re[q] * wi + im[q] * wr;
        re[q] = re[p] - tr; im[q] = im[p] - ti; re[p] += tr; im[p] += ti;
        [wr, wi] = [wr * cr - wi * ci, wr * ci + wi * cr];
      }
    }
    rows.push(Float32Array.from({ length: size / 2 }, (_, i) => Math.hypot(re[i], im[i])));
  }
  return rows;
}

// ---- the track as a picture: loudness of every pitch over time, bar lines, drops and breakdowns
export function writePng(path, w, h, rgb) {
  const raw = Buffer.alloc(h * (w * 3 + 1));
  for (let y = 0; y < h; y++) Buffer.from(rgb.buffer, y * w * 3, w * 3).copy(raw, y * (w * 3 + 1) + 1);
  const head = Buffer.alloc(13);
  head.writeUInt32BE(w, 0); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 2;
  const chunk = (type, data) => { const b = Buffer.concat([Buffer.from(type), data]), n = Buffer.alloc(4), c = Buffer.alloc(4); n.writeUInt32BE(data.length); c.writeUInt32BE(crc32(b)); return Buffer.concat([n, b, c]); };
  writeFileSync(path, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
}
function picture(a, bars, W = 1400, H = 364) {
  const seconds = a.ch[0].length / a.rate, rows = stft(a.ch[0], 4096, Math.max(256, Math.floor(a.ch[0].length / W))), px = new Uint8Array(W * H * 3), hz = a.rate / 4096;
  const bin = (y) => 40 * 400 ** (1 - y / H) / hz; // 40 Hz at the bottom, 16 kHz at the top
  const top = Math.log(rows.reduce((p, m) => m.reduce((q, v) => Math.max(q, v), p), 1e-6));
  for (let x = 0; x < W; x++) {
    const m = rows[Math.min(rows.length - 1, Math.floor((x / W) * rows.length))];
    for (let y = 0; y < H; y++) {
      let v = 0;
      for (let k = Math.floor(bin(y + 1)); k <= Math.max(Math.floor(bin(y + 1)), Math.floor(bin(y))); k++) v = Math.max(v, m[k] || 0);
      const l = Math.max(0, 1 + (Math.log(v + 1e-9) - top) / 8), o = (y * W + x) * 3;
      px[o] = 255 * Math.min(1, l * 1.7); px[o + 1] = 255 * Math.max(0, l * 1.6 - 0.55); px[o + 2] = 255 * Math.max(l > 0.75 ? (l - 0.75) * 4 : 0, 0.35 * Math.sin(Math.PI * Math.min(1, l * 1.8)));
    }
  }
  const box = (x0, x1, y0, y1, [r, g, b], al) => { for (let y = y0; y < y1; y++) for (let x = Math.max(0, x0); x < Math.min(W, x1); x++) { const o = (y * W + x) * 3; [r, g, b].forEach((v, c) => { px[o + c] += (v - px[o + c]) * al; }); } };
  for (const b of bars) {
    const x = Math.round((b.at / seconds) * W);
    box(x, x + (b.strong ? 2 : 1), 0, H, [255, 255, 255], b.strong ? 0.7 : 0.3);
    if (b.mark) box(x, x + Math.round((b.len / seconds) * W), 0, 10, b.mark === "drop" ? [61, 220, 132] : [255, 90, 90], 1);
  }
  return { W, H, px };
}

// Mixes the tracks of a spec. A track with `duck` listens to the group it names.
export async function mix(spec, base = ".") {
  const rate = spec.rate || 44100, n = Math.round(spec.length * rate), groups = {};
  for (const t of spec.tracks) {
    const a = await decode(resolve(base, t.file), { rate }), g = db(t.db || 0) * (t.gain ?? 1), at = Math.round((t.at || 0) * rate), ch = [0, 1].map(() => new Float32Array(n));
    for (let c = 0; c < 2; c++) { const x = a.ch[c] || a.ch[0]; for (let i = Math.max(0, -at); i < x.length && at + i < n; i++) ch[c][at + i] = x[i] * g; }
    const into = (groups[t.group || t.file] ??= { ch: [new Float32Array(n), new Float32Array(n)], eq: t.eq, comp: t.comp, deess: t.deess, duck: t.duck });
    for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) into.ch[c][i] += ch[c][i];
  }
  for (const g of Object.values(groups)) {
    for (const f of g.eq || []) g.ch = g.ch.map((x) => biquad(x, rate, f));
    if (g.comp) g.ch = compress(g.ch, g.ch, rate, g.comp);
    if (g.deess) g.ch = deess(g.ch, rate, g.deess);
  }
  for (const g of Object.values(groups)) if (g.duck) g.ch = compress(g.ch, groups[g.duck.by].ch, rate, g.duck);
  let out = [0, 1].map((c) => { const x = new Float32Array(n); for (const g of Object.values(groups)) for (let i = 0; i < n; i++) x[i] += g.ch[c][i]; return x; });
  if (spec.lufs !== undefined) { const g = db(spec.lufs - loudness({ rate, ch: out })); out = limit(out.map((x) => x.map((v) => v * g)), rate, spec.peak ?? -1.5); }
  const edge = Math.round(0.006 * rate);
  if (spec.fade !== false) for (const x of out) for (let i = 0; i < edge; i++) { x[i] *= i / edge; x[n - 1 - i] *= i / edge; }
  return { mix: { rate, ch: out }, groups, rate };
}

// ---- command line
const USAGE = `usage:
  audio.mjs convert <in> <out>… [--from s] [--dur s | --samples n] [--rate 44100] [--mono | --stereo] [--fade in,out]
  audio.mjs trim <in> <out> · stretch <in> <out> <tempo> · lufs <in> · mix <spec.json> [--base folder]
  audio.mjs features <in> <out.json> · picture <in> <out.png> [bars.json]
an <out> is .wav, .m4a or .f32 (raw floats of the first channel)`;
async function main() {
  const args = process.argv.slice(2);
  const flag = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
  const on = (name) => { const i = args.indexOf(name); return i >= 0 && !!args.splice(i, 1); };
  const mono = on("--mono"), stereo = on("--stereo"), rate = Number(flag("--rate", 44100)), from = Number(flag("--from", 0)), dur = flag("--dur", null), count = flag("--samples", null);
  const bitrate = Number(flag("--bitrate", 256000)), base = flag("--base", null), fade = flag("--fade", "0,0").split(",").map(Number);
  const [mode, input, ...outs] = args, out = outs[0];
  const cut = (a) => {
    const s = Math.round(from * a.rate), n = count !== null ? Number(count) : dur !== null ? Math.round(Number(dur) * a.rate) : a.ch[0].length - s, up = Math.round(fade[0] * a.rate), down = Math.round((fade[1] || 0) * a.rate);
    const ch = a.ch.map((x) => { const y = new Float32Array(n); y.set(x.subarray(s, s + n)); for (let i = 0; i < up; i++) y[i] *= i / up; for (let i = 0; i < down; i++) y[n - 1 - i] *= i / down; return y; });
    return { rate: a.rate, ch: stereo && ch.length === 1 ? [ch[0], ch[0]] : ch };
  };
  const save = async (path, a) => {
    if (path.endsWith(".f32")) return writeFileSync(path, Buffer.from(a.ch[0].buffer, a.ch[0].byteOffset, a.ch[0].byteLength));
    if (path.endsWith(".wav")) return writeWav(path, a);
    const dir = mkdtempSync(join(tmpdir(), "motion-designer-enc-"));
    try {
      writeWav(join(dir, "a.wav"), a);
      writeFileSync(path, writeMp4([await aacTrack(join(dir, "a.wav"), { bitrate })]));
    } finally { rmSync(dir, { recursive: true, force: true }); }
  };
  if (mode === "convert" && out) { const a = cut(await decode(input, { rate, mono })); for (const path of outs) await save(path, a); }
  else if (mode === "trim" && out) await save(out, trimSilence(await decode(input, { rate })));
  else if (mode === "stretch" && outs[1]) await save(out, stretch(await decode(input, { rate }), Number(outs[1])));
  else if (mode === "lufs" && input) {
    const a = await decode(input, { rate: 48000 }), top = a.ch.reduce((p, x) => x.reduce((q, v) => Math.max(q, Math.abs(v)), p), 0);
    console.log(`${loudness(a).toFixed(1)} LUFS, peak ${(20 * Math.log10(top + 1e-9)).toFixed(1)} dB, ${(a.ch[0].length / a.rate).toFixed(3)} s`);
  } else if (mode === "features" && out) {
    // [time, spectral centroid in Hz, spectral flatness] for every frame that is not silent
    const a = await decode(input, { rate: 22050, mono: true }), hz = 22050 / 2048;
    writeFileSync(out, JSON.stringify(stft(a.ch[0]).map((m, i) => {
      let s = 0, f = 0, l = 0;
      m.forEach((v, k) => { v /= 2048; s += v; f += v * k * hz; l += Math.log(v + 1.2e-7); });
      return s > 1e-4 ? [i * 1024 / 22050, f / s, Math.exp(l / m.length) / (s / m.length + 1.2e-7)] : null;
    }).filter(Boolean)));
  } else if (mode === "picture" && out) {
    const { W, H, px } = picture(await decode(input, { rate: 44100, mono: true }), outs[1] ? JSON.parse(readFileSync(outs[1], "utf8")) : []);
    writePng(out, W, H, px);
  } else if (mode === "mix" && input) {
    const spec = JSON.parse(readFileSync(input, "utf8")), dir = resolve(base || dirname(resolve(input))), { mix: m, groups, rate: r } = await mix(spec, dir);
    for (const path of [spec.out].flat()) await save(resolve(dir, path), m);
    for (const [name, path] of Object.entries(spec.stems || {})) writeWav(resolve(dir, path), { rate: r, ch: groups[name].ch });
    console.log(`${[spec.out].flat().join(" ")}: ${loudness(m).toFixed(1)} LUFS, ${spec.length.toFixed(3)} s`);
  } else { console.error(USAGE); process.exitCode = 2; }
  await closeSound();
}
if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) { await main(); process.exit(process.exitCode || 0); }
