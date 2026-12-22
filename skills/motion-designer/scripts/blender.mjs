import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { openPage } from "./cdp.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const USAGE = `usage: blender.mjs try    <film-dir> <shot> <frames> [--flat] [--scale 33] [--spp 14] [--cols 4]     test frames on one sheet
       blender.mjs draft  <film-dir> [shot …]                the whole cut in flat shading, to judge movement; the film page plays it
       blender.mjs render <film-dir> [shot …] [--spp 32] [--scale 100] [--again]     frames that do not exist yet; --again makes them anew
       blender.mjs check  <film-dir>                          missing, broken and odd frames
       blender.mjs where                                      the Blender this computer has
  frames: 0,12,23 or 0:47 or 0:47:4.  The cut (shots and their beats) is const CUT in src/scenes.js, the shots are src/blender/shots.py`;

export function findBlender() {
  const mac = "Contents/MacOS/Blender", spots = [process.env.BLENDER, `/Applications/Blender.app/${mac}`, join(homedir(), `Applications/Blender.app/${mac}`)];
  const hit = spots.find((p) => p && existsSync(p));
  if (hit) return hit;
  const onPath = spawnSync("/bin/sh", ["-c", "command -v blender"], { encoding: "utf8" }).stdout?.trim();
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
  for (const [name, beats, first = 0] of cut.shots) {
    const n = frame(beat + beats) - frame(beat), u = used.get(name) || { name, n: 0, need: new Set() };
    for (let i = 0; i < n; i++) u.need.add(first + i);
    u.n = Math.max(u.n, first + n); used.set(name, u); beat += beats;
  }
  return { fps: cut.fps, size: cut.size || [1920, 1080], frames: frame(beat), shots: [...used.values()].map((u) => ({ ...u, need: [...u.need].sort((a, b) => a - b) })) };
}

const file = (folder, shot, f) => join(folder, `${shot}_${String(f).padStart(4, "0")}.png`);
const clock = (s) => (s < 90 ? `${Math.round(s)} s` : `${Math.round(s / 60)} min`);

function shoot(dir, cut, shot, frames, out, { scale, spp, flat, told = () => {} }) {
  const bin = findBlender();
  if (!bin) throw new Error("no Blender here: ask the user first, then install.sh blender, or set BLENDER to the program");
  const cache = join(dir, "cache"), locks = process.env.MOTION_DESIGNER_HOME || join(homedir(), ".cache/motion-designer");
  mkdirSync(join(cache, "blender"), { recursive: true }); mkdirSync(locks, { recursive: true });
  const job = { shot: shot.name, n: shot.n, frames, out, fps: cut.fps, size: cut.size, scale, spp, flat, lock: join(locks, "blender.lock") };
  const start = `import sys; sys.path.insert(0, ${JSON.stringify(join(dir, "src/blender"))}); sys.dont_write_bytecode = True; import kit; kit.main()`;
  return new Promise((done, fail) => {
    const p = spawn(bin, ["-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", start, "--", JSON.stringify(job)], { env: { ...process.env, BLENDER_USER_RESOURCES: join(cache, "blender") } });
    let log = "", rest = "", took = [];
    const stop = () => p.kill("SIGKILL");
    process.once("exit", stop);
    const hear = (d) => {
      log += d; rest += d;
      const lines = rest.split("\n"); rest = lines.pop();
      for (const l of lines) { const m = l.match(/^frame (\d+) ([\d.]+)s/); if (m) { took.push(Number(m[2])); told(Number(m[2])); } else if (/^smoke /.test(l)) console.log(l); }
    };
    p.stdout.on("data", hear); p.stderr.on("data", hear);
    p.on("close", (code) => {
      process.removeListener("exit", stop);
      const path = join(cache, `${shot.name}.log`); writeFileSync(path, log);
      if (code === 0 && took.length === frames.length) return done(took);
      const lines = log.split("\n").filter((l) => !/frozen importlib|\/importlib\/|^\s*[~^]+\s*$|return _bootstrap/.test(l)), at = lines.findIndex((l) => /^Traceback|shots\.py has no shot|^Error|out of memory/i.test(l));
      fail(new Error(`shot ${shot.name} failed after ${took.length} of ${frames.length} frames (whole log: ${path})\n${lines.slice(at < 0 ? -12 : at, at < 0 ? undefined : at + 24).join("\n").trim()}`));
    });
  });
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
  if (!where || !["try", "draft", "render", "check"].includes(mode)) throw new Error(USAGE);
  const dir = resolve(where), cut = readCut(dir), pick = (list) => list.map((n) => cut.shots.find((s) => s.name === n) || (() => { throw new Error(`the cut has no shot ${n}; it has ${cut.shots.map((s) => s.name).join(", ")}`); })());

  if (mode === "try") {
    const [shot] = pick(names.slice(0, 1)), spec = names[1] || "", r = spec.split(/[:,]/).map(Number);
    if (!spec || r.some((x) => !Number.isInteger(x) || x < 0)) throw new Error(USAGE);
    const frames = spec.includes(":") ? Array.from({ length: Math.floor((r[1] - r[0]) / (r[2] || 1)) + 1 }, (_, i) => r[0] + i * (r[2] || 1)) : r;
    const out = join(dir, "cache/try", shot.name); rmSync(out, { recursive: true, force: true });
    const across = Math.min(cols, frames.length);
    const took = await shoot(dir, cut, shot, frames, out, { scale: Number(scale || 33), spp: Number(spp || 14), flat });
    const sheet = join(dir, `out/try-${shot.name}.png`), made = await inPage((p) => p.evaluate(`FRAMES.sheet(${JSON.stringify(frames.map((f) => ({ url: url(file(out, shot.name, f)), name: `${shot.name} ${f}` })))}, ${across}, ${Math.floor(1560 / across) - 6})`));
    mkdirSync(dirname(sheet), { recursive: true }); writeFileSync(sheet, Buffer.from(made.png, "base64"));
    return console.log(`${sheet}  (${frames.length} of ${shot.n} frames, ${(took.reduce((a, b) => a + b) / took.length).toFixed(1)} s each; about ${made.tokens} tokens to look at)`);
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

if (process.argv[1] && resolve(process.argv[1]).endsWith("blender.mjs")) {
  try { await main(); } catch (e) { console.error(e.message); process.exitCode = e.message === USAGE ? 2 : 1; }
}
