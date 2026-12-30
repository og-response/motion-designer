import { spawn, spawnSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, extname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { openPage, which } from "./cdp.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const USAGE = `usage:
  image.mjs make <plan.json> [name …] [--with codex|agy]     makes the pictures of a plan that do not exist yet
  image.mjs cutout <in> <out.png> [--in-place]               the subject alone, on a clear background (macOS);
                                                             in place: the same size, to lie over the picture as a nearer plane
  image.mjs sheet <out.png> <picture> … [--width 480]        several pictures as one, to look at them cheaply
  image.mjs routes                                           which generators this computer has
plan.json: { "look": "one line every picture shares", "pictures": { "name": { "prompt": "…", "shape": "16:9", "refs": ["a.png"], "cutout": true } } }
pictures land beside the plan in art/<name>.png`;

const has = (bin) => Boolean(which(bin));
const RULES = "No text, letters, numbers, logos, watermarks or interface in the picture. No real person's likeness.";

// Each route runs the user's own signed-in tool and returns the path of the picture it made.
const ROUTES = {
  codex: {
    what: "ChatGPT, through the Codex CLI and the user's plan",
    async make(prompt, refs, cwd) {
      const root = join(process.env.CODEX_HOME || join(homedir(), ".codex"), "generated_images");
      const out = await run("codex", ["exec", "--json", "--skip-git-repo-check", "-s", "read-only", "-c", 'model_reasoning_effort="low"', ...refs.flatMap((r) => ["-i", r]), "-C", cwd, "-"],
        `Make exactly one image with the built-in image_gen tool, then reply with the single word done. Run no commands, write no files.\n\n${prompt}`);
      const events = out.split("\n").filter((l) => l.startsWith("{")).map((l) => { try { return JSON.parse(l); } catch { return {}; } });
      const id = events.find((e) => e.type === "thread.started")?.thread_id, failed = events.find((e) => e.type === "turn.failed" || e.type === "error");
      const made = id && newest(join(root, id));
      if (!made) throw new Error(failed?.error?.message || failed?.message || "no picture came back");
      return made;
    },
  },
  agy: {
    what: "Gemini, through the Antigravity CLI and the user's plan",
    async make(prompt, refs, cwd) {
      const look = refs.length ? `First look at ${refs.join(", ")}: match what the brief says to match.\n\n` : "";
      const out = await run("agy", ["--mode", "accept-edits", "--output-format", "json", "--print-timeout", "240s", ...refs.flatMap((r) => ["--add-dir", dirname(r)]), "-p",
        `Generate exactly one image with your image generation tool, then stop. Run no shell commands, create no other files.\n\n${look}${prompt}`], "", cwd);
      const answer = JSON.parse(out.slice(out.indexOf("{"))), made = newest(join(homedir(), ".gemini/antigravity-cli/brain", answer.conversation_id || "none"));
      if (!made) throw new Error((answer.error || answer.response || "no picture came back").slice(0, 200));
      return made;
    },
  },
};
const newest = (dir) => {
  if (!existsSync(dir)) return null;
  return readdirSync(dir).filter((f) => /\.(png|jpe?g|webp)$/i.test(f)).map((f) => join(dir, f)).sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)[0] || null;
};
function run(bin, args, input, cwd) {
  return new Promise((done, fail) => {
    // A program that npm installed on Windows is a .cmd, which only starts in a shell.
    const at = which(bin), shell = /\.(cmd|bat)$/i.test(at), quote = (a) => `"${String(a).replace(/"/g, '\\"')}"`;
    const p = spawn(shell ? quote(at) : at, shell ? args.map(quote) : args, { cwd, shell, stdio: ["pipe", "pipe", "pipe"] });
    let out = "", err = "";
    const slow = setTimeout(() => p.kill(), 300000);
    p.stdout.on("data", (d) => { out += d; });
    p.stderr.on("data", (d) => { err += d; });
    p.on("error", fail);
    p.on("close", () => { clearTimeout(slow); out.includes("{") ? done(out) : fail(new Error(err.trim().slice(-300) || `${bin} said nothing`)); });
    p.stdin.end(input);
  });
}
const BY_HAND = (todo) => `No generator on this computer made: ${todo.join(", ")}.
Make them in the user's signed-in browser instead (reference/pictures.md, "In Chrome"), save each as art/<name>.png beside the plan, and run this again: what exists is kept.`;

async function make(planPath, only, forced) {
  const plan = JSON.parse(readFileSync(planPath, "utf8")), base = dirname(resolve(planPath)), art = join(base, "art");
  mkdirSync(art, { recursive: true });
  for (const n of only) if (!plan.pictures[n]) throw new Error(`no picture ${n} in the plan; there are ${Object.keys(plan.pictures).join(", ")}`);
  const names = (only.length ? only : Object.keys(plan.pictures)), todo = names.filter((n) => !existsSync(join(art, `${n}.png`)));
  for (const n of names) if (!todo.includes(n)) console.log(`${n}: kept art/${n}.png`);
  const routes = (forced ? [forced] : Object.keys(ROUTES)).filter((r) => has(r)), closed = new Set(), left = [];
  const one = async (name) => {
    const { prompt, shape = "16:9", refs = [], cutout: cut = false } = plan.pictures[name], began = Date.now();
    const brief = [prompt, cut ? "The subject alone, whole, inside the frame with room around it, on a plain flat background that contrasts with it. No shadow on the ground." : "", plan.look, `Aspect ratio ${shape}.`, RULES].filter(Boolean).join("\n");
    for (const route of routes) {
      if (closed.has(route)) continue;
      const cwd = mkdtempSync(join(tmpdir(), "ogorama-img-"));
      try {
        const made = await ROUTES[route].make(brief, refs.map((r) => resolve(base, r)), cwd), out = join(art, `${name}.png`);
        if (cut) await cutout(made, out);
        else await convert(made, out);
        console.log(`${name}: art/${name}.png by ${route} in ${((Date.now() - began) / 1000).toFixed(0)}s`);
        return;
      } catch (e) {
        const why = String(e.message).split("\n")[0].slice(0, 200);
        console.log(`${name}: ${route} did not: ${why}`);
        if (/credit|quota|limit|log ?in|sign ?in|auth/i.test(why)) closed.add(route);
      } finally { rmSync(cwd, { recursive: true, force: true }); }
    }
    left.push(name);
  };
  const queue = [...todo], first = queue.shift();
  if (first) await one(first); // alone, so a closed route is found out once
  await Promise.all([1, 2, 3].map(async () => { while (queue.length) await one(queue.shift()); }));
  if (left.length) { console.log(BY_HAND(left)); process.exitCode = 3; }
}

async function cutout(from, to, inPlace = false) {
  if (process.platform !== "darwin" || !has("swift")) throw new Error("cutouts need macOS with Swift: ask the generator for a clear background instead");
  const p = spawnSync("swift", [join(here, "cutout.swift"), from, to, ...(inPlace ? ["--in-place"] : [])], { encoding: "utf8" });
  if (p.status) throw new Error(p.stderr.trim().split("\n").pop());
}

// ---- pictures through Chrome: one format, one sheet
async function inPage(fn) {
  const dir = mkdtempSync(join(tmpdir(), "ogorama-pic-"));
  writeFileSync(join(dir, "a.html"), "<!doctype html><title>pictures</title>");
  const page = await openPage(pathToFileURL(join(dir, "a.html")).href, { width: 64, height: 64 });
  try {
    await page.evaluate(`window.PIC = {
      open: async (u) => createImageBitmap(await (await fetch(u)).blob()),
      png: (c) => new Promise((r) => c.toBlob(async (b) => { const x = new Uint8Array(await b.arrayBuffer()); let s = ""; for (let i = 0; i < x.length; i += 32768) s += String.fromCharCode.apply(null, x.subarray(i, i + 32768)); r(btoa(s)); }, "image/png")) }`);
    return await fn(page);
  } finally { await page.close(); rmSync(dir, { recursive: true, force: true }); }
}
async function convert(from, to) {
  if (extname(from).toLowerCase() === ".png") return copyFileSync(from, to);
  await inPage(async (page) => writeFileSync(to, Buffer.from(await page.evaluate(`(async () => { const i = await PIC.open(${JSON.stringify(pathToFileURL(resolve(from)).href)}), c = document.createElement("canvas"); c.width = i.width; c.height = i.height; c.getContext("2d").drawImage(i, 0, 0); return PIC.png(c); })()`), "base64")));
}
async function sheet(out, files, width) {
  const r = await inPage((page) => page.evaluate(`(async () => {
    const list = ${JSON.stringify(files.map((f) => [f.split("/").pop(), pathToFileURL(resolve(f)).href]))}, W = ${width}, cols = Math.min(list.length, Math.max(1, Math.floor(1568 / (W + 8)))), pics = [];
    for (const [name, url] of list) { const i = await PIC.open(url); pics.push({ name: name + "  " + i.width + "x" + i.height, i, h: Math.round(W * i.height / i.width) }); }
    const rows = []; for (let k = 0; k < pics.length; k += cols) rows.push(pics.slice(k, k + cols));
    const c = document.createElement("canvas"); c.width = cols * (W + 8); c.height = rows.reduce((s, r) => s + Math.max(...r.map((p) => p.h)) + 26, 0);
    const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.font = "600 14px system-ui"; g.imageSmoothingQuality = "high";
    let y = 0;
    for (const r of rows) {
      r.forEach((p, k) => { const x = k * (W + 8); g.fillStyle = "#111"; g.fillText(p.name, x + 2, y + 15); for (let a = 0; a < W; a += 16) for (let b = 0; b < p.h; b += 16) { g.fillStyle = (a + b) / 16 % 2 ? "#ddd" : "#eee"; g.fillRect(x + a, y + 20 + b, Math.min(16, W - a), Math.min(16, p.h - b)); } g.drawImage(p.i, x, y + 20, W, p.h); });
      y += Math.max(...r.map((p) => p.h)) + 26;
    }
    return { png: await PIC.png(c), tokens: Math.ceil(c.width / 28) * Math.ceil(c.height / 28) };
  })()`));
  mkdirSync(dirname(resolve(out)), { recursive: true });
  writeFileSync(out, Buffer.from(r.png, "base64"));
  console.log(`${out}  (about ${r.tokens} tokens to look at)`);
}

const args = process.argv.slice(2);
const flag = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const width = Number(flag("--width", 480)), forced = flag("--with", null), inPlace = args.includes("--in-place") && !!args.splice(args.indexOf("--in-place"), 1), [mode, a, ...rest] = args;
try {
  if (mode === "make" && a) await make(a, rest, forced);
  else if (mode === "cutout" && rest[0]) { await cutout(a, rest[0], inPlace); console.log(rest[0]); }
  else if (mode === "sheet" && rest.length) await sheet(a, rest, width);
  else if (mode === "routes") for (const [name, r] of Object.entries(ROUTES)) console.log(`${has(name) ? "✓" : "✗"} ${name}: ${r.what}`);
  else { console.error(USAGE); process.exitCode = 2; }
} catch (e) { console.error(String(e.message || e).split("\n").slice(0, 6).join("\n")); process.exitCode = 1; }
process.exit(process.exitCode || 0);
