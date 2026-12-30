import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { home, openPage, which } from "./cdp.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const USAGE = `usage: blender.mjs finish <film-dir> [name] [--again]  all of it: the sound, the frames still missing, the checks, out/<name>.mp4 and a sheet of it, out/<name>.png
       blender.mjs model  <film-dir> <module>            car, worm, shark or your own: what its build() makes, from four sides on one sheet
       blender.mjs sound  <film-dir>                     src/blender/sound.py -> audio/mix.wav, over audio/edit.wav when there is music
       blender.mjs try    <film-dir> <shot> <frames> [--flat] [--scale 33] [--spp 14] [--cols 4]     test frames on one sheet
       blender.mjs draft  <film-dir> [shot …]                the whole cut in flat shading, to judge movement; the film page plays it
       blender.mjs render <film-dir> [shot …] [--spp 32] [--scale 100] [--again]     frames that do not exist yet; --again makes them anew
       blender.mjs check  <film-dir>                          missing, broken and odd frames
       blender.mjs where                                      the Blender this computer has
  frames: 0,12,23 or 0:47 or 0:47:4.  The cut (shots, beats, first frame, melt) is const CUT in src/scenes.js, the shots are src/blender/shots.py`;

export function findBlender() {
  const mac = "Contents/MacOS/Blender", spots = [process.env.BLENDER, `/Applications/Blender.app/${mac}`, join(homedir(), `Applications/Blender.app/${mac}`)];
  if (process.platform === "win32") for (const base of [process.env.ProgramFiles, process.env.LOCALAPPDATA && join(process.env.LOCALAPPDATA, "Programs")]) {
    const root = base && join(base, "Blender Foundation");
    if (root && existsSync(root)) spots.push(...readdirSync(root).filter((d) => /^Blender/.test(d)).sort((a, b) => b.localeCompare(a, "en", { numeric: true })).map((d) => join(root, d, "blender.exe")));
  }
  const hit = spots.find((p) => p && existsSync(p));
  if (hit) return hit;
  const onPath = which("blender");
  if (onPath) return onPath;
  // A copy kept elsewhere, such as inside another project: it is only run, never changed.
  if (process.platform === "darwin") for (const app of (spawnSync("mdfind", ["kMDItemCFBundleIdentifier == 'org.blenderfoundation.blender'"], { encoding: "utf8" }).stdout || "").split("\n")) if (app && existsSync(join(app, mac))) return join(app, mac);
  return null;
}
export const blenderVersion = (bin) => (spawnSync(bin, ["--version"], { encoding: "utf8" }).stdout || "").match(/Blender (\d+\.\d+(\.\d+)?)/)?.[1] || "";

// The cut is written once, in the film's page. A shot is as long as its longest use there.
function readCut(dir) {
  const path = join(dir, "src/scenes.js"), text = readFileSync(path, "utf8").match(/const CUT = (\{[\s\S]*?\n?\});/)?.[1];
  if (!text) throw new Error(`${path} has no "const CUT = { … };"`);
  let cut;
  try { cut = JSON.parse(text); } catch (e) { throw new Error(`CUT in ${path} has to be plain JSON: ${e.message}`); }
  const frame = (beat) => Math.round(((beat * 60) / cut.bpm) * cut.fps), used = new Map();
  let beat = 0;
  const take = (name, from, to) => { const u = used.get(name) || { name, n: 0, need: new Set() }; for (let i = from; i < to; i++) u.need.add(i); u.n = Math.max(u.n, to); used.set(name, u); };
  cut.shots.forEach(([name, beats, first = 0], i) => {
    const n = frame(beat + beats) - frame(beat), melt = cut.shots[i + 1]?.[3] || 0;      // the next shot melts in: this one goes on under it for so many frames
    take(name, first, first + n + melt); beat += beats;
  });
  if (cut.shots[0]?.[3]) throw new Error("the first shot of CUT cannot melt in: nothing comes before it. Open the film elsewhere in the story, and let the joint fall between two entries");
  return { fps: cut.fps, size: cut.size || [1920, 1080], first: cut.shots[0]?.[2] || 0, frames: frame(beat), shots: [...used.values()].map((u) => ({ ...u, need: [...u.need].sort((a, b) => a - b) })) };
}

const file = (folder, shot, f) => join(folder, `${shot}_${String(f).padStart(4, "0")}.png`);
const clock = (s) => (s < 90 ? `${Math.round(s)} s` : `${Math.round(s / 60)} min`);

function blender(dir, start, job, hear) {
  const bin = findBlender();
  if (!bin) throw new Error("no Blender here: ask the user first, then install.sh blender, or set BLENDER to the program");
  const cache = join(dir, "cache"); mkdirSync(join(cache, "blender"), { recursive: true });
  const code = `import sys; sys.path.insert(0, ${JSON.stringify(join(dir, "src/blender"))}); sys.dont_write_bytecode = True; ${start}`;
  return new Promise((done) => {
    const p = spawn(bin, ["-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", code, "--", JSON.stringify(job)], { env: { ...process.env, BLENDER_USER_RESOURCES: join(cache, "blender") } });
    let log = "", rest = "";
    const stop = () => p.kill("SIGKILL"), read = (d) => { log += d; rest += d; const lines = rest.split(/\r?\n/); rest = lines.pop(); lines.forEach(hear); };
    process.once("exit", stop);
    p.stdout.on("data", read); p.stderr.on("data", read);
    p.on("close", (code) => { process.removeListener("exit", stop); done({ code, log }); });
  });
}
const wrong = (log) => {
  const lines = log.split(/\r?\n/).filter((l) => !/frozen importlib|[\\/]importlib[\\/]|^\s*[~^]+\s*$|return _bootstrap/.test(l)), at = lines.findIndex((l) => /^Traceback|shots\.py has no shot|^Error|out of memory/i.test(l));
  return lines.slice(at < 0 ? -12 : at, at < 0 ? undefined : at + 24).join("\n").trim();
};

async function shoot(dir, cut, shot, frames, out, { scale, spp, flat, told = () => {} }) {
  const locks = home(), path = join(dir, "cache", `${shot.name}.log`), took = [];
  mkdirSync(locks, { recursive: true });
  const job = { shot: shot.name, model: shot.model, n: shot.n, frames, out, fps: cut.fps, size: cut.size, scale, spp, flat, lock: join(locks, "blender.lock") };
  const { code, log } = await blender(dir, "import kit; kit.main()", job, (l) => {
    const m = l.match(/^frame (\d+) ([\d.]+)s/);
    if (m) { took.push(Number(m[2])); told(Number(m[2])); } else if (/^(smoke |model |waiting )/.test(l)) console.log(l);
  });
  writeFileSync(path, log);
  for (const f of readdirSync(join(dir, "cache"))) if (/^dust-\d+-/.test(f) && !flat) rmSync(join(dir, "cache", f), { force: true });
  if (code === 0 && took.length === frames.length) return took;
  throw new Error(`shot ${shot.name} failed after ${took.length} of ${frames.length} frames (whole log: ${path})\n${wrong(log)}`);
}

async function sheet(tiles, across, file) {
  const made = await inPage((p) => p.evaluate(`FRAMES.sheet(${JSON.stringify(tiles)}, ${across}, ${Math.floor(1560 / across) - 6})`));
  mkdirSync(dirname(file), { recursive: true }); writeFileSync(file, Buffer.from(made.png, "base64")); return made.tokens;
}

// The sound of the world, from src/blender/sound.py, under the music when the film has some.
async function sound(dir, cut) {
  const audio = join(dir, "audio"), world = join(audio, "world.wav"); mkdirSync(audio, { recursive: true });
  const { code, log } = await blender(dir, "import foley; foley.main()", { fps: cut.fps, opens: (cut.first || 0) / cut.fps, seconds: cut.frames / cut.fps, out: world }, (l) => { if (/^sound /.test(l)) console.log(l); });
  if (code !== 0 || !existsSync(world)) throw new Error(`the sound failed\n${wrong(log)}`);
  const music = existsSync(join(audio, "edit.wav")), spec = join(dir, "cache/mix.json");
  writeFileSync(spec, JSON.stringify({ out: [join(audio, "mix.wav"), join(audio, "mix.m4a")], length: cut.frames / cut.fps, lufs: -14, tracks: [{ file: world, group: "world" }, ...(music ? [{ file: join(audio, "edit.wav"), gain: 0.5, group: "bed" }] : [])] }));
  run("audio.mjs", "mix", spec, "--base", dir);
}
function run(script, ...args) {
  const p = spawnSync(process.execPath, [join(here, script), ...args], { stdio: "inherit" });
  if (p.status !== 0) throw new Error(`${script} ${args[0]} did not pass`);
}

const inPage = async (work) => {
  const page = await openPage(pathToFileURL(join(here, "inpage/frames.js")).href);
  try { await page.evaluate(readFileSync(join(here, "inpage/frames.js"), "utf8")); return await work(page); } finally { await page.close(); }
};
const url = (p) => pathToFileURL(p).href;

async function main() {
  const args = process.argv.slice(2);
  const flag = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
  const has = (name) => { const i = args.indexOf(name); return i >= 0 && !!args.splice(i, 1); };
  const flat = has("--flat"), again = has("--again"), scale = flag("--scale", null), spp = flag("--spp", null), cols = Number(flag("--cols", 4));
  const [mode, where, ...names] = args;
  if (mode === "where") {
    const bin = findBlender();
    if (!bin) { console.log("no Blender on this computer"); process.exitCode = 1; return; }
    return console.log(`${bin}  ${blenderVersion(bin)}`);
  }
  if (!where || !["try", "draft", "render", "check", "model", "sound", "finish"].includes(mode)) throw new Error(USAGE);
  const dir = resolve(where), cut = readCut(dir), pick = (list) => list.map((n) => cut.shots.find((s) => s.name === n) || (() => { throw new Error(`the cut has no shot ${n}; it has ${cut.shots.map((s) => s.name).join(", ")}`); })());

  if (mode === "sound") return sound(dir, cut);
  if (mode === "model") {
    if (!names[0]) throw new Error(USAGE);
    const out = join(dir, "cache/try", `model-${names[0]}`), shot = { name: `model_${names[0]}`, model: names[0], n: 4 }, file_ = join(dir, `out/model-${names[0]}.png`); rmSync(out, { recursive: true, force: true });
    await shoot(dir, { fps: 24, size: [1600, 1000] }, shot, [0, 1, 2, 3], out, { scale: Number(scale || 60), spp: Number(spp || 32), flat });
    const tokens = await sheet(["front", "side", "rear", "top"].map((name, i) => ({ url: url(file(out, shot.name, i)), name })), 2, file_);
    return console.log(`${file_}  (about ${tokens} tokens to look at)`);
  }
  if (mode === "finish") {
    const page = join(dir, "src/index.html"), mp4 = join(dir, "out", `${names[0] || basename(dir)}.mp4`), mix = join(dir, "audio/mix.wav"); mkdirSync(dirname(mp4), { recursive: true });
    // What can fail in a minute goes before what takes an hour: the sound, and the page when a draft or small frames already show the whole film.
    const lies = (kinds) => cut.shots.every((s) => s.need.every((f) => kinds.some((k) => existsSync(file(join(dir, k), s.name, f)))));
    if (existsSync(join(dir, "src/blender/sound.py"))) await sound(dir, cut);
    if ((again || !lies(["frames"])) && lies(["frames", "draft"])) run("check.mjs", page);
    run("blender.mjs", "render", dir, ...(scale ? ["--scale", scale] : []), ...(spp ? ["--spp", spp] : []), ...(again ? ["--again"] : [])); run("blender.mjs", "check", dir);
    run("check.mjs", page); run("render.mjs", "video", page, mp4, ...(existsSync(mix) ? ["--audio", mix] : []), "--final", "--cinema"); run("render.mjs", "verify", page, mp4, "--final");
    run("render.mjs", "sheet", mp4, mp4.replace(/mp4$/, "png"));
    return console.log(mp4);
  }

  if (mode === "try") {
    const [shot] = pick(names.slice(0, 1)), spec = names[1] || "", r = spec.split(/[:,]/).map(Number);
    if (!spec || r.some((x) => !Number.isInteger(x) || x < 0)) throw new Error(USAGE);
    const frames = spec.includes(":") ? Array.from({ length: Math.floor((r[1] - r[0]) / (r[2] || 1)) + 1 }, (_, i) => r[0] + i * (r[2] || 1)) : r;
    const out = join(dir, "cache/try", shot.name); rmSync(out, { recursive: true, force: true });
    const across = Math.min(cols, frames.length);
    const took = await shoot(dir, cut, shot, frames, out, { scale: Number(scale || 33), spp: Number(spp || 14), flat });
    const made = join(dir, `out/try-${shot.name}.png`), tokens = await sheet(frames.map((f) => ({ url: url(file(out, shot.name, f)), name: `${shot.name} ${f}` })), across, made);
    return console.log(`${made}  (${frames.length} of ${shot.n} frames, ${(took.reduce((a, b) => a + b) / took.length).toFixed(1)} s each; about ${tokens} tokens to look at)`);
  }

  if (mode === "check") {
    const out = join(dir, "frames"); let bad = 0;
    await inPage(async (page) => {
      const sizes = new Set();
      for (const s of cut.shots) {
        const here = s.need.filter((f) => existsSync(file(out, s.name, f))), miss = s.need.filter((f) => !here.includes(f));
        const r = here.length ? await page.evaluate(`FRAMES.check(${JSON.stringify(here.map((f) => ({ url: url(file(out, s.name, f)), frame: f })))})`) : { broken: [], sizes: [], stands: [] };
        r.sizes.forEach((x) => sizes.add(x));
        const wrong = [miss.length && `${miss.length} missing (${miss.slice(0, 6).join(", ")}${miss.length > 6 ? " …" : ""})`, r.broken.length && `broken: ${r.broken.join(", ")}`, r.sizes.length > 1 && `sizes differ: ${r.sizes.join(", ")}`, r.dark && "black from end to end"].filter(Boolean);
        if (wrong.length) bad++;
        console.log(`${wrong.length ? "FAIL" : "PASS"}  ${s.name}: ${here.length} of ${s.need.length} frames${wrong.length ? `; ${wrong.join("; ")}` : ""}`);
        if (r.stands.length) console.log(`WARN  ${s.name}: frames unlike both neighbours: ${r.stands.slice(0, 10).map((p) => `${p.frame} at ${p.x},${p.y}`).join("  ")}${r.stands.length > 10 ? ` and ${r.stands.length - 10} more` : ""}. Look at them: a flash or a fast pass is fine, a blink is not`);
      }
      if (sizes.size > 1) console.log(`info  shots come in ${[...sizes].join(" and ")}: the page fits them to the frame`);
    });
    console.log(bad ? `${bad} shot(s) not ready` : `all ${cut.frames} frames of the film are there`);
    if (bad) process.exitCode = 1;
    return;
  }

  const draft = mode === "draft", out = join(dir, draft ? "draft" : "frames"), shots = names.length ? pick(names) : cut.shots, began = Date.now();
  const work = shots.map((s) => ({ s, frames: s.need.filter((f) => draft || again || !existsSync(file(out, s.name, f))) })).filter((w) => w.frames.length);
  let left = work.reduce((n, w) => n + w.frames.length, 0), spent = 0, count = 0;
  if (!left) return console.log("nothing to do: every frame is there (--again makes them anew)");
  const failed = [], one = async ({ s, frames }) => {
    let made = 0;
    try {
      const took = await shoot(dir, cut, s, frames, out, { scale: Number(scale || (draft ? 50 : 100)), spp: Number(spp || 32), flat: draft, told: () => { left--; count++; made++; } });
      spent = (Date.now() - began) / 1000;
      console.log(`${s.name}: ${frames.length} frames, ${(took.reduce((a, b) => a + b) / took.length).toFixed(1)} s each${left ? `; ${left} left, about ${clock((spent / count) * left)}` : ""}`);
    } catch (e) { failed.push(s.name); left -= frames.length - made; console.error(e.message); }
  };
  // Flat shots are light, three at a time; a lit one takes the whole graphics chip and its memory.
  const lanes = draft ? 3 : 1;
  await Promise.all(Array.from({ length: lanes }, async () => { while (work.length) await one(work.shift()); }));
  console.log(failed.length ? `failed: ${failed.join(", ")}` : `${count} frames in ${clock((Date.now() - began) / 1000)}, in ${out}`);
  if (failed.length) process.exitCode = 1;
}

if (process.argv[1] && basename(process.argv[1]) === "blender.mjs") {
  try { await main(); } catch (e) { console.error(e.message); process.exitCode = e.message === USAGE ? 2 : 1; }
}
