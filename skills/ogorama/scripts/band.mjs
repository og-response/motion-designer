// Plays a score.json with modelled instruments instead of the built-in synthesiser: the same parts and hits, handed to blood-sound note by note.
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { aacTrack, closeSound, limit, loudness, readWav, writeWav } from "./audio.mjs";
import { writeMp4 } from "./mp4.mjs";
import { chord, HITS, LAYERS } from "./score.mjs";

const SR = 44100, TAIL = 4, USAGE = `usage: band.mjs <score.json> <out> [--cues]      writes out.wav and out.m4a; --cues keeps the cue sheet beside them
The score.json of score.mjs, and three more keys:
  "players": { "keys": "felt_upright", "bass": "fretless_bass", "lead": "flugelhorn" }, "kit": "jazz_brush"
  "lead": [ [beat, "E5", beats, level], ... ]      a melody
  "sfx":  [ [beat, "steam_hiss", dB, beats], ... ]      a noise on the picture
band.mjs list        every instrument, kit and noise`;

/** Where setup_blood.sh put it. */
export function lab() {
  const set = process.env.OGORAMA_BLOOD_SOUND, old = join(homedir(), ".cache/motion-designer"), now = join(homedir(), ".cache/ogorama");
  const home = process.env.OGORAMA_HOME || process.env.MOTION_DESIGNER_HOME || (!existsSync(now) && existsSync(old) ? old : now);
  return [set, join(home, "blood-sound/lab.exe"), join(home, "blood-sound/lab")].find((p) => p && existsSync(p)) || null;
}
export const PLAYERS = { drone: "bowed_cello", pad: "tape_strings", strings: "chamber_strings", keys: "rhodes_mk1", pluck: "nylon_guitar", arp: "concert_harp", ostinato: "chamber_strings", bass: "electric_bass", sub: "analog_sub", taiko: "taiko", lead: "vibraphone", stab: "chamber_strings", bell: "tubular_bells", braam: "braam" };
// How loud each part stands in the band, in LUFS, when its level is 1.
const LEVEL = { drone: -27, pad: -29, strings: -24, keys: -23, pluck: -24, arp: -27, ostinato: -23, bass: -22, sub: -24, kick: -22, taiko: -20, snare: -25, clap: -27, hat: -33, shaker: -34, tick: -33, heartbeat: -26, lead: -23, boom: -19, braam: -20, riser: -24, reverse: -27, drop: -21, stab: -21, bell: -26 };
const NOTE = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const midi = (n) => { if (typeof n === "number") return n; const m = /^([A-G])([#b]?)(-?\d)$/.exec(n); if (!m) throw new Error(`no note ${n}: a letter, # or b, an octave, like F#4`); return 12 * (+m[3] + 1) + NOTE[m[1]] + (m[2] === "#" ? 1 : m[2] === "b" ? -1 : 0); };

/** The cue sheet for blood-sound, and the level each part should come back at. */
export function cueSheet(s) {
  const P = 60 / s.bpm, fps = s.fps || 60, length = Math.round(s.beats * P * fps) / fps, who = { ...PLAYERS, ...s.players }, kit = s.kit || "studio_tight";
  let seed = 7; const rnd = () => { seed = (Math.imul(seed, 1664525) + 1013904223) | 0; return (seed >>> 0) / 2147483648 - 1; };
  const at = (b) => (b - 1) * P, bars = s.bars || 1, per = 4 * bars, notes = {}, cues = [], power = {};
  const parts = [...s.parts].sort((a, b) => a.at - b.at), partAt = (b) => parts.filter((p) => p.at <= b + 1e-6).at(-1);
  const chordAt = (b) => { const p = partAt(b), list = (p?.chords || s.chords).map(chord); return list[Math.floor((b - (p?.chords ? p.at : 1) + 1e-6) / per) % list.length]; };
  const oct = (c, o, k) => 12 * (o + 1) + c.root + c.notes[k % c.notes.length] + 12 * Math.floor(k / c.notes.length);
  const heard = (bus, g) => { (power[bus] ||= []).push(g * g); };
  // A player is a little early or late and never hits twice the same; never before the film starts.
  const note = (bus, b, m, beats, v, g, late = 0) => { heard(bus, g); ((notes[bus] ||= {})[g] ||= []).push({ offset_s: +Math.max(0, at(b) + late + 0.004 * rnd()).toFixed(4), midi: m, vel: +Math.min(1, Math.max(0.05, v + 0.03 * rnd())).toFixed(3), dur_s: +(beats * P).toFixed(4) }); };
  const db = (g) => +(20 * Math.log10(g)).toFixed(2);
  const drum = (bus, b, piece, v, g, style = kit) => { heard(bus, g); cues.push({ kind: "drum", kit: style, piece, at_s: +Math.max(0, at(b) + 0.002 * rnd()).toFixed(4), vel: +Math.min(1, v + 0.04 * rnd()).toFixed(3), gain_db: db(g), bus }); };
  const noise = (bus, t, id, g, sec) => { heard(bus, g); cues.push({ kind: "sfx", id, at_s: t, gain_db: db(g), bus, max_dur_s: sec ? +sec.toFixed(3) : 0, seed: 11 + cues.length }); };
  const brushes = kit === "jazz_brush";

  const held = (b, e) => (b - 1) % per < 1e-6 || e, span = (b, left) => Math.min(per - ((b - 1) % per), left), four = (b) => (b - 1) % 4;
  const L = {
    drone(b, c, g, e, left) { if (held(b, e)) for (const m of [36, 43]) note("drone", b, m + c.root - (c.root > 7 ? 12 : 0), span(b, left), 0.45, g); },
    pad(b, c, g, e, left) { if (held(b, e)) c.notes.forEach((_, k) => note("pad", b, oct(c, 4, k), span(b, left), 0.45, g)); },
    strings(b, c, g, e, left) { if (held(b, e)) [0, 2, 3].forEach((k) => note("strings", b, oct(c, k === 0 ? 3 : 4, k === 0 ? 0 : k), span(b, left), 0.65, g)); },
    keys(b, c, g) { const a = four(b); if (a === 0 || a === 2.5) c.notes.forEach((_, k) => note("keys", b, oct(c, 4, k), a ? 1.3 : 2.3, a ? 0.4 : 0.52, g, k * 0.011)); },
    pluck(b, c, g) { const k = { 0: 0, 0.5: 2, 1.5: 4, 2: 1, 3: 3, 3.5: 2 }[four(b)]; if (k !== undefined) note("pluck", b, oct(c, 3, k), 1.5, four(b) % 2 ? 0.45 : 0.6, g); },
    arp(b, c, g) { for (const h of [0, 0.25]) { const n = Math.round((b + h) * 4); note("arp", b + h, oct(c, 5, [0, 1, 2, 3, 4, 3, 2, 1][n % 8]), 0.6, n % 4 ? 0.4 : 0.6, g); } },
    ostinato(b, c, g) { for (const h of [0, 0.25]) { const n = Math.round((b + h) * 4) % 8; for (const o of [3, 2]) note("ostinato", b + h, oct(c, o, [0, 0, 2, 0, 1, 0, 2, 1][n]) + (who.ostinato === "chamber_strings" ? 12 : 0), 0.2, 0.85 * [1, 0.55, 0.7, 0.55, 0.9, 0.55, 0.7, 0.6][n], g); } },
    bass(b, c, g) { const a = four(b), long = { 0: 1.3, 1.5: 0.4, 2: 0.85, 3: 0.4, 3.5: 0.4 }[a]; if (long) note("bass", b, 36 + c.root - (c.root > 7 ? 12 : 0) + (a === 3.5 ? 7 : 0), long, a ? 0.55 : 0.72, g); },
    sub(b, c, g, e, left) { if (held(b, e)) note("sub", b, 24 + c.root + (c.root < 4 ? 12 : 0), span(b, left), 0.7, g); },
    kick(b, c, g) { if (Number.isInteger(b)) drum("kick", b, "kick", brushes ? 0.45 : 0.8, g); },
    taiko(b, c, g) { const v = { 0: 1, 1.5: 0.5, 2: 0.7, 3: 0.55, 3.5: 0.7 }[four(b)]; if (v) note("taiko", b, v < 0.6 ? 48 : 41, 1, 0.9 * v, g); },
    snare(b, c, g) { if ([1, 3].includes(four(b))) drum("snare", b, "snare", brushes ? 0.5 : 0.75, g); if (brushes && [0, 2].includes(four(b))) drum("snare", b, "brush_sweep", 0.45, g); },
    clap(b, c, g) { if ([1, 3].includes(four(b))) drum("clap", b, "clap", 0.75, g); },
    hat(b, c, g) { drum("hat", b, brushes ? "ride" : "hat_closed", Number.isInteger(b) ? 0.6 : 0.42, g); },
    shaker(b, c, g) { for (const h of [0, 0.25]) drum("shaker", b + h, "shaker", h ? 0.35 : 0.6, g, "chamber_folk"); },
    tick(b, c, g) { drum("tick", b, Number.isInteger(b) ? "woodblock" : "claves", 0.5, g, "chamber_folk"); },
    heartbeat(b, c, g) { if (Number.isInteger(b) && b % 2 === 1) noise("heartbeat", at(b), "heartbeat", g); },
  };
  for (const p of parts) for (const k of Object.keys(p.play)) if (!L[k]) throw new Error(`no layer ${k}; there are ${LAYERS}`);
  for (let e = 0; e < s.beats * 2; e++) {
    const b = 1 + e / 2, p = partAt(b);
    if (!p) continue;
    const next = parts.find((q) => q.at > b), left = (next ? next.at : s.beats + 1) - b;
    for (const [k, g] of Object.entries(p.play)) if (g) L[k](b, chordAt(b), g, b === p.at, left);
  }
  const H = {
    boom: (b, n, g) => noise("boom", at(b), "cinematic_boom", g), drop: (b, n, g) => noise("drop", at(b), "abyss_drop", g),
    braam: (b, n, g, c) => note("braam", b, 24 + c.root + (c.root < 5 ? 12 : 0), Math.max(2, n), 0.9, g),
    // These two end on their beat: their loudest moment is this far into them.
    riser: (b, n, g) => noise("riser", at(b) - n * P, "trailer_riser", g, (n * P) / 0.94), reverse: (b, n, g) => noise("reverse", at(b) - n * P, "reverse_suck", g, (n * P) / 0.94),
    stab: (b, n, g, c) => { c.notes.forEach((_, k) => [3, 4].forEach((o) => note("stab", b, oct(c, o, k), 0.5, 0.9, g))); },
    bell: (b, n, g, c) => note("bell", b, oct(c, 4, 0), 4, 0.6, g),
  };
  for (const [b, what, n = 1, g = 1] of s.hits || []) { if (!H[what]) throw new Error(`no hit ${what}; there are ${HITS}`); if (g) H[what](b, n, g, chordAt(Math.min(b, s.beats + 0.5))); }
  for (const [b, n, beats = 1, g = 1] of s.lead || []) if (g) note("lead", b, midi(n), beats, 0.5 + 0.12 * g, g);
  (s.sfx || []).forEach(([b, id, gain = 0, beats = 0], i) => { cues.push({ kind: "sfx", id, at_s: +at(b).toFixed(4), gain_db: 0, bus: `sfx-${i}`, max_dur_s: beats * P, seed: 11 + cues.length }); LEVEL[`sfx-${i}`] = -24 + gain; });
  for (const [bus, levels] of Object.entries(notes)) for (const [g, list] of Object.entries(levels)) cues.push({ kind: "notes", id: who[bus], at_s: 0, bus, gain_db: db(+g), notes: list });
  // A riser to an early beat begins before the film does: the sheet starts that much sooner.
  const pre = Math.max(0, ...cues.map((c) => -c.at_s));
  for (const c of cues) c.at_s = +(c.at_s + pre).toFixed(4);
  const level = Object.fromEntries([...new Set(cues.map((c) => c.bus))].map((b) => [b, LEVEL[b] + (power[b] ? 10 * Math.log10(power[b].reduce((a, v) => a + v, 0) / power[b].length) : 0)]));
  return { length, pre, level, sheet: { version: 1, title: "score", fps, sample_rate: SR, bpm: s.bpm, duration_s: pre + length + TAIL, tail_s: 0, normalize: false, seed: 7, cues } };
}

const LISTS = { instrument: ["instruments"], kit: ["drums", "--list"], noise: ["sfx", "--list"] };
const ask = (program, kind) => execFileSync(program, LISTS[kind], { encoding: "utf8", maxBuffer: 1 << 24 });

// How many letters have to change to make one word of the other.
const typos = (a, b) => { let row = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) row = row.reduce((now, up, j) => [...now, j ? Math.min(up + 1, now[j - 1] + 1, row[j - 1] + (a[i - 1] !== b[j - 1])) : i], []); return row[b.length]; };

/** The names of a score that the player does not know, each with its key and the nearest it does know. */
export function strangers(s, cues, names) {
  const near = (kind, id) => {
    const words = id.split("_"), far = (n) => Math.min(typos(id, n), ...words.filter((w) => w.length > 3).flatMap((w) => n.split("_").map((o) => typos(w, o) + 0.5)));
    const same = names[kind].filter((n) => n.split("_").some((w) => words.includes(w))), hit = (same.length ? same : names[kind].filter((n) => far(n) <= 2.5)).sort((a, b) => far(a) - far(b)).slice(0, 6);
    return hit.length ? `; near it: ${hit.join(", ")}` : "";
  };
  const out = new Set(), test = (kind, id, key) => { if (!names[kind].includes(id)) out.add(`${key}: there is no ${kind} "${id}"${near(kind, id)}`); };
  for (const c of cues) c.kind === "notes" ? test("instrument", c.id, `"players", "${c.bus}"`) : c.kind === "drum" ? test("kit", c.kit, '"kit"') : test("noise", c.id, '"sfx"');
  return [...out];
}

/** Plays it: every part at its level, folded into a loop or faded, at the loudness asked for. */
export function play(s, program) {
  const { length, pre, level, sheet } = cueSheet(s), N = Math.round(length * SR), lead = Math.round(pre * SR), loop = s.loop !== false, dir = mkdtempSync(join(tmpdir(), "ogorama-band-"));
  try {
    writeFileSync(join(dir, "cues.json"), JSON.stringify(sheet));
    try { execFileSync(program, ["render-cues", "cues.json", "raw.wav", "--stems", "stems", "--sr", String(SR), "--raw"], { cwd: dir, env: { ...process.env, BLOOD_SOUND_SILENT: "1" }, stdio: ["ignore", "ignore", "pipe"] }); }
    catch (e) {
      let wrong = [];
      try { wrong = strangers(s, sheet.cues, Object.fromEntries(Object.keys(LISTS).map((k) => [k, [...ask(program, k).matchAll(/^\s*(\w+)\t/gm)].map((m) => m[1])]))); } catch { /* it cannot list them either: what it said about the score is all there is */ }
      throw new Error(wrong.length ? `${wrong.join("\n")}\nband.mjs list prints them all` : `blood-sound: ${String(e.stderr || e.message).trim()}`);
    }
    let out = [new Float32Array(N), new Float32Array(N)];
    for (const f of readdirSync(join(dir, "stems")).sort()) {
      const w = readWav(readFileSync(join(dir, "stems", f))), now = loudness(w), g = now > -69 ? 10 ** ((level[f.replace(/\.wav$/, "")] - now) / 20) : 0;
      for (let c = 0; c < 2; c++) for (let i = 0, x = w.ch[c]; i < x.length; i++) { const j = i - lead; if (j >= 0 && j < N) out[c][j] += x[i] * g; else if (loop) out[c][((j % N) + N) % N] += x[i] * g; }
    }
    if (!loop) { const f = Math.round(0.25 * SR); for (const x of out) for (let i = 0; i < f; i++) x[N - 1 - i] *= i / f; }
    for (let k = 0; k < 2; k++) { const g = 10 ** (((s.lufs ?? -16) - loudness({ rate: SR, ch: out })) / 20); out = limit(out.map((x) => x.map((v) => v * g)), SR, -1.5); }
    return { rate: SR, ch: out, length, sheet };
  } finally { rmSync(dir, { recursive: true, force: true }); }
}

async function main() {
  const [from, to, flag] = process.argv.slice(2), program = lab();
  if (!from || (from !== "list" && !to)) { console.error(USAGE); return 2; }
  if (!program) { console.error(`blood-sound is not installed. After the user's yes: bash ${join(dirname(fileURLToPath(import.meta.url)), "install.sh")} blood-sound\nWithout it, score.mjs plays the same file with its own synthesiser.`); return 3; }
  if (from === "list") { for (const kind of Object.keys(LISTS)) console.log(`${kind === "noise" ? "Noises:\n" : ""}${ask(program, kind)}`); return 0; }
  const s = JSON.parse(readFileSync(from, "utf8")), a = play(s, program), dir = mkdtempSync(join(tmpdir(), "ogorama-band-"));
  writeWav(`${to}.wav`, a);
  if (flag === "--cues") writeFileSync(`${to}.cues.json`, JSON.stringify(a.sheet, null, 1));
  let m4a = ` ${to}.m4a`;
  try { writeWav(join(dir, "a.wav"), a); writeFileSync(`${to}.m4a`, writeMp4([await aacTrack(join(dir, "a.wav"))])); }
  catch (e) { if (!/AAC encoder/.test(e.message)) throw e; m4a = ""; console.error("No .m4a: no browser here writes AAC (Chrome on Linux does not). The .wav is whole."); }
  finally { rmSync(dir, { recursive: true, force: true }); await closeSound(); }
  console.log(`${to}.wav${m4a}: ${a.length.toFixed(3)} s, ${loudness(a).toFixed(1)} LUFS, played by blood-sound\nfilm: film({ BPM: ${s.bpm}, BEATS: ${s.beats}${s.loop === false ? ", loop: false" : ""} })`);
  return 0;
}
if (process.argv[1]?.endsWith("band.mjs")) process.exit(await main().catch((e) => { console.error(e.message); return 1; }));
