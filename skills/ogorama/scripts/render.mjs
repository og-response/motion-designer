import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { cpus } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { aacTrack, closeSound } from "./audio.mjs";
import { openFilm, openPage, setting } from "./cdp.mjs";
import { readMp4, videoEntry, writeMp4 } from "./mp4.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const USAGE = `usage: render.mjs video  <page.html> <out.mp4> [--audio file] [--final] [--from s] [--to s]
       render.mjs sheet  <page.html> <out.png> <from> <to> <step> | <t1,t2,...>  [--width 300] [--fresh 2] [--phone]
       render.mjs sheet  <film.mp4> <out.png> [the same]    the finished file, as a viewer gets it
       render.mjs stills <page.html> <out-dir> <t1,t2,...> [--scale 2]
       render.mjs cover  <page.html> <out.png> [t]          a cover in full size and as a feed shows it
       render.mjs verify <page.html> <rendered.mp4>
       render.mjs cues   <page.html> <out.json>
       render.mjs mux    <video.mp4> <sound> <out.mp4>     puts a new soundtrack on a video, without rendering again
       render.mjs mute   <video.mp4> <out.mp4>             render.mjs probe <file.mp4> [--json]
  --final            drawn at 2x with motion blur (--scale 2 --blur 8)
  --size 1080x1920   the same film in another format; --out-scale 2 makes 4K out of 1080p
  --blur n           n subframes a frame, averaged in linear light;  --codec hevc;  --quality 20 (lower is better);  --rate 16 (most Mbit/s)
  --cinema           for dark, soft pictures (3D films, footage): 20 Mbit/s at 1080p30, and no tint that comes and goes
  --jobs n           Chromes that draw at the same time; with motion blur up to 4, by the processor
  --under f.mp4      draws a film with a clear background over footage [--under-from s]`;

const args = process.argv.slice(2);
const flag = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const has = (name) => { const i = args.indexOf(name); return i >= 0 && !!args.splice(i, 1); };
const cinema = has("--cinema"), final = has("--final"), phone = has("--phone"), json = has("--json");
const o = {
  big: Number(args[args.indexOf("--scale") + 1]) || 1, scale: Number(flag("--scale", final ? 2 : 1)), blur: Math.max(1, Math.round(Number(flag("--blur", final ? 8 : 1)))), size: flag("--size", null),
  outScale: Number(flag("--out-scale", 1)), audio: flag("--audio", null), from: Number(flag("--from", 0)), to: flag("--to", null),
  codec: flag("--codec", "h264"), quality: Number(flag("--quality", 20)), rate: Number(flag("--rate", 0)), jobs: Math.round(Number(flag("--jobs", 0))), under: flag("--under", null), underFrom: Number(flag("--under-from", 0)),
  width: Number(flag("--width", phone ? 360 : 300)), fresh: Number(flag("--fresh", 0)),
};
const [mode, input, out, ...rest] = args;

export async function studio(pagePath, { scale = 1, outScale = 1, size = null, under = null, blur = 1, underFrom = 0 } = {}) {
  const { page, info } = await openFilm(resolve(pagePath), { scale: 1, size });
  if (under) await page.evaluate(`document.head.insertAdjacentHTML("beforeend", "<style>html,body,#stage{background:transparent!important}</style>")`);
  await page.evaluate(readFileSync(join(here, "inpage/studio.js"), "utf8"));
  const mounted = await page.evaluate(`STUDIO.mount(${JSON.stringify({ scale: Math.max(scale, outScale), size: outScale, underUrl: under && pathToFileURL(resolve(under)).href, shots: setting("SHOTS") === "1" })})`);
  if (!mounted.direct) {
    await page.send("Emulation.setDeviceMetricsOverride", { width: info.W, height: info.H, deviceScaleFactor: Math.max(scale, outScale), mobile: false });
    if (under) await page.send("Emulation.setDefaultBackgroundColorOverride", { color: { r: 0, g: 0, b: 0, a: 0 } });
  }
  // An older Chrome cannot draw the page to a canvas: photograph each subframe instead (slower, same picture).
  const pngs = async (t) => {
    if (mounted.direct) return null;
    const list = [];
    for (const s of await page.evaluate(`STUDIO.times(${t}, ${blur})`)) {
      await page.evaluate(`seek(${s})`);
      list.push((await page.send("Page.captureScreenshot", { format: "png", optimizeForSpeed: true, captureBeyondViewport: false })).data);
    }
    return list;
  };
  const options = async (t, more = {}) => JSON.stringify({ blur, underFrom, pngs: await pngs(t), ...more });
  return { page, info, mounted, options };
}

// One Chrome that draws stretches of the film, [first frame, last frame], as long as next() has any.
async function worker(next, { codec, cap, tell }) {
  let { page, info, mounted, options } = await studio(input, o);
  const stretch = async ([first, last]) => {
    const area = info.W * info.H * o.outScale ** 2;
    const open = (from) => page.evaluate(`STUDIO.open(${JSON.stringify({ codec, quality: o.quality, bitrate: Math.round(area * info.FPS * 0.13), cap, cinema, first: from, last })})`);
    let coder = await open(first), start = first, at = first, samples = [], description = null, stuck = -1;
    while (at < last || samples.length < last - first) {
      try {
        // Few frames a time when each is drawn many times: a heavy scene must answer before the time limit.
        const r = await page.evaluate(`STUDIO.step(${mounted.direct ? (o.blur > 1 ? 10 : 30) : 1}, ${await options(at / info.FPS)})`);
        for (const x of r.samples) samples.push({ data: Buffer.from(x.data, "base64"), dur: 1, key: x.key, frame: x.frame + start - first });
        tell(r.at - at);
        at = r.at;
        description = r.description || description;
        if (r.done) break;
      } catch (e) {
        // Chrome stopped answering, or the system took its encoder away: keep what is whole up to the last key frame and go on from there, once per place.
        const key = samples.findLastIndex((x) => x.key), again = first + (key < 0 ? 0 : samples[key].frame);
        if (again === stuck || (/look\.js|post\(t\)|Error:/.test(e.message) && !/codec|encod|context lost/i.test(e.message))) throw e;
        console.error(`after frame ${at}: ${e.message.split("\n")[0]}; restarting Chrome and going on from ${(again / info.FPS).toFixed(2)}s`);
        samples = samples.slice(0, Math.max(0, key));
        tell(again - at);
        stuck = start = at = again;
        await page.close().catch(() => {});
        ({ page, info, mounted, options } = await studio(input, o));
        coder = await open(start);
      }
    }
    if (samples.length !== last - first) throw new Error(`the encoder returned ${samples.length} frames for ${last - first}`);
    if (page.errors.length) throw new Error(`page errors: ${page.errors.slice(0, 3).join("; ")}`);
    return { first, samples, description, coder, direct: mounted.direct };
  };
  const parts = [];
  try { for (let part; (part = next()); ) parts.push(await stretch(part)); } finally { await page.close(); }
  return parts;
}

async function video() {
  const started = Date.now(), { page, info } = await openFilm(resolve(input), { scale: 1, size: o.size });
  await page.close();
  const first = Math.round(o.from * info.FPS), last = o.to === null ? info.frames : Math.min(info.frames, Math.round(Number(o.to) * info.FPS));
  const seconds = (last - first) / info.FPS, area = info.W * info.H * o.outScale ** 2;
  const codec = o.codec === "hevc" ? "hvc1.1.6.L153.B0" : area > 9e6 || (area > 2.3e6 && info.FPS > 30) ? "avc1.640034" : "avc1.640033";
  const cap = o.rate ? o.rate * 1e6 : Math.round(area * info.FPS * (o.codec === "hevc" ? 0.08 : cinema ? 0.32 : 0.13));
  // One Chrome draws on one processor core: a film with motion blur is cut at key frames, and several take what is left to do.
  const piece = 2 * info.FPS, several = o.under ? 1 : o.jobs || (o.blur > 1 ? Math.min(4, Math.floor(cpus().length / 4)) : 1);
  const cuts = several > 1 ? Array.from({ length: Math.max(1, Math.ceil((last - first) / piece)) }, (_, k) => [first + k * piece, Math.min(last, first + (k + 1) * piece)]) : [[first, last]];
  let drawn = 0, told = 0;
  const tell = (n) => { drawn += n; if (drawn - told >= 240 && drawn < last - first) { told = drawn; console.log(`frame ${drawn}/${last - first}  ${((Date.now() - started) / 1000).toFixed(0)}s`); } };
  const jobs = Math.min(several, cuts.length), left = [...cuts];
  const parts = (await Promise.all(Array.from({ length: jobs }, () => worker(() => left.shift(), { codec, cap, tell })))).flat().sort((a, b) => a.first - b.first);
  if (new Set(parts.map((p) => p.description)).size > 1) throw new Error("the encoders of the parts disagree: render with --jobs 1");
  const samples = parts.flatMap((p) => { p.samples.forEach((s, i) => { s.cts = s.frame - i; }); return p.samples; }), { description, coder, direct } = parts[0];
  const early = Math.min(...samples.map((s) => s.cts));
  for (const s of samples) s.cts -= early;
  const picture = { kind: "video", entry: videoEntry(codec, Buffer.from(description, "base64"), coder.width, coder.height), timescale: info.FPS, samples, width: coder.width, height: coder.height };
  let sound = null;
  if (o.audio) sound = await aacTrack(o.audio, { from: o.from, seconds });
  else if (o.under) sound = await aacTrack(o.under, { from: o.underFrom + o.from, seconds }).catch(() => null);
  mkdirSync(dirname(resolve(out)), { recursive: true });
  const file = writeMp4([picture, sound]);
  writeFileSync(out, file);
  const took = (Date.now() - started) / 1000;
  console.log(`${out}: ${last - first} frames, ${coder.width}x${coder.height}, ${(file.length / 1e6).toFixed(1)} MB${sound ? ", with sound" : ""}, in ${took.toFixed(0)}s (${((took * 1000) / (last - first)).toFixed(0)} ms a frame${direct ? "" : ", by screenshots: this Chrome is old, a newer one is far faster"})`);
}

// The finished file itself, as a viewer gets it: 18 moments, or those that are asked for.
async function sheetOfFile(file, to, spec) {
  const { video: v } = readMp4(readFileSync(file)), [a, b, step] = spec.map(Number), rate = v.samples.length / v.seconds, tall = v.height > v.width;
  const times = String(spec[0]).includes(",") ? spec[0].split(",").map(Number) : step > 0 ? Array.from({ length: Math.floor((b - a) / step + 1e-9) + 1 }, (_, i) => a + i * step) : Array.from({ length: 18 }, (_, i) => (v.seconds * i) / 18);
  const tiles = times.map((t) => ({ url: `${pathToFileURL(resolve(file)).href}#t=${((Math.floor(t * rate + 1e-6) + 0.5) / rate).toFixed(4)}`, name: `${t.toFixed(2)}s` })), across = Math.min(tiles.length, tall ? 9 : 6), page = await openPage(pathToFileURL(join(here, "inpage/frames.js")).href);
  try {
    await page.evaluate(readFileSync(join(here, "inpage/frames.js"), "utf8"));
    const made = await page.evaluate(`FRAMES.sheet(${JSON.stringify(tiles)}, ${across}, ${Math.floor(1980 / across) - 6})`);
    mkdirSync(dirname(resolve(to)), { recursive: true }); writeFileSync(to, Buffer.from(made.png, "base64"));
    console.log(`${to}  (about ${made.tokens} tokens to look at)`);
  } finally { await page.close(); }
}

async function sheet() {
  if (/\.mp4$/i.test(input)) return sheetOfFile(input, out, rest);
  const [a, b, step] = rest.map(Number), times = [];
  if (String(rest[0]).includes(",")) times.push(...rest[0].split(",").map(Number));
  else if (step > 0) for (let k = 0, t = a; t <= b + 1e-9; t = a + ++k * step) times.push(t);
  else throw new Error(USAGE);
  const { page, info, options } = await studio(input, o);
  try {
    await page.evaluate("STUDIO.newSheet()");
    for (const t of times) await page.evaluate(`STUDIO.tile(${t.toFixed(4)}, ${await options(t, { width: o.width, fresh: o.fresh })})`);
    const r = await page.evaluate(`STUDIO.pages(${JSON.stringify({ width: o.width, bpm: info.BPM })})`);
    mkdirSync(dirname(resolve(out)), { recursive: true });
    r.pages.forEach(({ png, tokens }, i) => {
      const path = r.pages.length === 1 ? out : out.replace(/\.png$/, `-${i + 1}.png`);
      writeFileSync(path, Buffer.from(png, "base64"));
      console.log(`${path}  (about ${tokens} tokens to look at)`);
    });
    if (r.skipped) console.log(`${r.tiles} tiles; ${r.skipped} left out because they look like the one before`);
  } finally { await page.close(); }
}

async function stills() {
  const { page, options } = await studio(input, { ...o, outScale: Math.max(o.big, o.outScale) });
  try {
    mkdirSync(out, { recursive: true });
    for (const t of rest[0].split(",").map(Number)) {
      const path = join(out, `t${t.toFixed(3)}.png`);
      writeFileSync(path, Buffer.from(await page.evaluate(`STUDIO.still(${t}, ${await options(t)})`), "base64"));
      console.log(path);
    }
  } finally { await page.close(); }
}

// One frame as a cover: PNG and JPEG, and the two sizes a feed shows it at, side by side on one small picture.
async function cover() {
  const { page, info, options } = await studio(input, { ...o, outScale: 1 });
  try {
    const at = rest[0] ? Number(rest[0]) : 0, base = out.replace(/\.(png|jpe?g)$/i, ""), opts = await options(at);
    mkdirSync(dirname(resolve(out)), { recursive: true });
    writeFileSync(`${base}.png`, Buffer.from(await page.evaluate(`STUDIO.still(${at}, ${opts})`), "base64"));
    writeFileSync(`${base}.jpg`, Buffer.from(await page.evaluate(`STUDIO.still(${at}, ${JSON.stringify({ ...JSON.parse(opts), type: "image/jpeg", q: 0.92 })})`), "base64"));
    const feed = await page.evaluate(`(async () => {
      const c = await STUDIO.frame(${at}, ${opts}), k = c.height / c.width, big = STUDIO.canvas(392, Math.round(392 * k)), small = STUDIO.canvas(168, Math.round(168 * k)), all = STUDIO.canvas(616, big.height + 24), g = all.getContext("2d");
      for (const x of [big, small]) { const y = x.getContext("2d"); y.imageSmoothingQuality = "high"; y.drawImage(c, 0, 0, x.width, x.height); }
      g.fillStyle = "#fff"; g.fillRect(0, 0, all.width, all.height); g.drawImage(big, 12, 12); g.drawImage(small, 424, 12);
      g.fillStyle = "#0f0f0f"; g.fillRect(424, small.height + 24, 180, big.height - small.height - 12); g.drawImage(small, 430, small.height + 30);
      return STUDIO.png(all); })()`);
    writeFileSync(`${base}-feed.png`, Buffer.from(feed, "base64"));
    console.log(`${base}.png ${base}.jpg (${info.W}x${info.H})\n${base}-feed.png  as a feed shows it, on light and dark: look at this one`);
  } finally { await page.close(); }
}

async function verify() {
  const file = readMp4(readFileSync(out)), v = file.video;
  let { page, info, mounted, options } = await studio(input, o);
  try {
    const at = [0.2, 0.5, 0.8].map((k) => Math.floor(info.frames * k) / info.FPS);
    const against = async (opts) => page.evaluate(`STUDIO.against(${JSON.stringify(pathToFileURL(resolve(out)).href)}, ${JSON.stringify(at)}, ${opts})`);
    let r = mounted.direct ? await against(await options(0)) : null;
    if (r && !final && o.blur === 1 && Math.min(...r.psnr) <= 28) { // fast shots differ when the file has motion blur: compare it as --final drew it
      await page.close();
      ({ page, options } = await studio(input, { ...o, scale: 2, blur: 8 }));
      const blurred = await against(await options(0));
      if (Math.min(...blurred.psnr) > Math.min(...r.psnr)) r = blurred;
    }
    const film = info.frames / info.FPS, checks = [
      [v.samples.length === info.frames, `frames ${v.samples.length} (film ${info.frames})`],
      [Math.abs(v.width / v.height - info.W / info.H) < 0.01, `size ${v.width}x${v.height} (film ${info.W}x${info.H})`],
      [Math.abs(v.seconds - film) < 0.02, `picture ${v.seconds.toFixed(3)}s (film ${film.toFixed(3)}s)`],
      ...(file.audio ? [[Math.abs(file.audio.seconds - film) < 0.1, `sound ${file.audio.seconds.toFixed(3)}s`]] : []),
      ...(r ? [[Math.min(...r.psnr) > 28, `frames at ${at.map((t) => t.toFixed(2)).join(", ")}s match the film (${r.psnr.map((x) => x.toFixed(0)).join(", ")} dB)`]] : []),
      ...(r ? [[r.tint.off <= 2.5, `the colour of large areas holds (at most ${r.tint.off.toFixed(1)} levels off, at ${r.tint.at.toFixed(1)}s)${r.tint.off > 2.5 ? ": render it with --cinema" : ""}`]] : []),
      [file.faststart, "starts playing before it is fully loaded"],
    ];
    for (const [ok, what] of checks) console.log(`${ok ? "PASS" : "FAIL"}  ${what}`);
    if (r) console.log(`info  ${file.audio ? "with" : "no"} sound; first and last frame ${r.loop > 90 ? "identical" : `${r.loop.toFixed(1)} dB apart`}`);
    if (checks.some(([ok]) => !ok)) process.exitCode = 1;
  } finally { await page.close(); }
}

const facts = (path) => {
  const { video: v, audio: a } = readMp4(readFileSync(path));
  const rate = (t) => Math.round((t.samples.reduce((s, x) => s + x.data.length, 0) * 8) / t.seconds / 1000);
  return { ...(v && { video: { codec: v.codec, width: v.width, height: v.height, frames: v.samples.length, fps: +(v.samples.length / v.seconds).toFixed(3), seconds: +v.seconds.toFixed(4), kbps: rate(v) } }), ...(a && { audio: { codec: a.codec, rate: a.timescale, seconds: +a.seconds.toFixed(4), kbps: rate(a) } }) };
};
const probe = (path) => {
  const { video: v, audio: a } = facts(path);
  return [v && `${v.codec} ${v.width}x${v.height}, ${v.frames} frames, ${v.fps} fps, ${v.seconds.toFixed(3)}s, ${(v.kbps / 1000).toFixed(1)} Mbit/s`, a && `${a.codec} ${a.rate} Hz, ${a.seconds.toFixed(3)}s, ${a.kbps} kbit/s`].filter(Boolean).join("\n");
};

async function main() {
  if (mode === "probe" && input) return console.log(json ? JSON.stringify(facts(input)) : probe(input));
  if (!input || !out) throw new Error(USAGE);
  if (mode === "video") return video();
  if (mode === "sheet") return sheet();
  if (mode === "stills" && rest[0]) return stills();
  if (mode === "verify") return verify();
  if (mode === "cover") return cover();
  if (mode === "cues") {
    const { page, info } = await openFilm(resolve(input), { size: o.size });
    const cues = (await page.evaluate("window.FILM_CUES")) || [];
    await page.close();
    writeFileSync(out, JSON.stringify({ fps: info.FPS, frames: info.frames, bpm: info.BPM, cues }, null, 1));
    return console.log(`${out}: ${cues.length} cues`);
  }
  if (mode === "mute") { writeFileSync(out, writeMp4([readMp4(readFileSync(input)).video])); return console.log(out); }
  if (mode === "mux" && rest[0]) {
    const { video: v } = readMp4(readFileSync(input));
    writeFileSync(rest[0], writeMp4([v, await aacTrack(out, { seconds: v.seconds })]));
    return console.log(`${rest[0]}\n${probe(rest[0])}`);
  }
  throw new Error(USAGE);
}

if (process.argv[1] && resolve(process.argv[1]).endsWith("render.mjs")) {
  try { await main(); } catch (e) { console.error(String(e.message || e).split("\n").slice(0, 16).join("\n")); process.exitCode = e.message === USAGE ? 2 : 1; } finally { await closeSound(); }
  process.exit(process.exitCode || 0); // Node can wait forever for a socket whose Chrome is gone
}
