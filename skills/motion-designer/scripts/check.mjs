import { readdirSync, readFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { studio } from "./render.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const flag = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const has = (name) => { const i = args.indexOf(name); return i >= 0 && !!args.splice(i, 1); };
const dist = flag("--dist", null), size = flag("--size", null), once = has("--no-loop"), copy = has("--copy"), quick = has("--quick");
if (!args[0]) {
  console.error(`usage: check.mjs <page.html> [--copy] [--size 1080x1920] [--no-loop] [--dist single.html] [--quick]
  --copy    also lists every line of text with its time and size: read this instead of frames to proof the words
  --quick   only the text, the timing and page errors (skips contrast and the order test)`);
  process.exit(2);
}

let failed = 0;
const say = (level, what) => { console.log(`${level}  ${what}`); if (level === "FAIL") failed++; };
const report = (ok, what) => say(ok ? "PASS" : "FAIL", what);
const some = (list, n = 12) => list.slice(0, n).concat(list.length > n ? [`and ${list.length - n} more`] : []);
const firstLine = (e) => String(e.message || e).split("\n")[0];

const CLOCKS = [
  [/Math\.random\s*\(/, "Math.random()"], [/Date\.now\s*\(|new Date\(\s*\)|performance\.now\s*\(/, "the wall clock"],
  [/\b(setTimeout|setInterval|requestAnimationFrame)\s*\(/, "a timer"],
  [/\b(transition|animation)(-[a-z-]+)?\s*:|@keyframes/, "a CSS transition or animation"],
];
const folder = dirname(resolve(args[0])), findings = [];
for (const name of readdirSync(folder).filter((f) => /\.(js|css|html)$/.test(f) && f !== "main.js")) {
  readFileSync(join(folder, name), "utf8").split("\n").forEach((line, i) => {
    if (line.length > 2000) return;
    for (const [re, what] of CLOCKS) if (re.test(line)) findings.push(`${name}:${i + 1} ${what}`);
  });
}
report(!findings.length, `no clock, timer, randomness or CSS animation in ${basename(folder)}/${findings.length ? ` (${findings.length}: ${findings.slice(0, 4).join(", ")})` : ""}`);

async function open(path) {
  try {
    const film = await studio(path, { size });
    await film.page.evaluate(readFileSync(join(here, "inpage/craft.js"), "utf8"));
    return film;
  } catch (e) { report(false, `${path} loads and seeks: ${firstLine(e)}`); return null; }
}

const film = await open(args[0]);
if (film) {
  const { page, info, mounted } = film;
  try {
    for (let at = 0; at < info.frames;) at = await page.evaluate(`CRAFT.pass(${at}, 240)`);
    const levels = mounted.direct && !quick ? await page.evaluate("CRAFT.contrast()") : null;
    const r = await page.evaluate(`CRAFT.report(${JSON.stringify(levels)})`);
    const errors = [...r.thrown, ...page.errors], end = (info.frames - 1) / info.FPS;
    report(!errors.length, `all ${info.frames} frames draw without an error${errors.length ? ` (${errors.length}, first: ${errors[0]})` : ""}`);
    if (mounted.direct && !quick) {
      const late = await page.evaluate(`CRAFT.order(${JSON.stringify([0, end * 0.23, end * 0.51, end * 0.77, end])})`);
      report(!late.length, `frames are the same whatever order they are sought in${late.length ? ` (not at ${late.map((t) => t.toFixed(3) + "s").join(", ")})` : ""}`);
      if (!once && info.loop) report(await page.evaluate("CRAFT.closes()"), `the loop closes: ${(info.frames / info.FPS).toFixed(3)}s equals 0s`);
    }
    report(!r.bad.length, "text can be seen and read, no stray flash, no empty gap");
    for (const line of some(r.bad)) console.log(`      ${line}`);
    for (const line of some(r.warn)) say("WARN", line);
    for (const line of r.note) say("info", line);
    if (copy) console.log(`\ntext on screen (time, height as a share of the short side)\n${r.copy.join("\n")}`);
    if (!mounted.direct) say("info", "this Chrome cannot draw the page to a canvas, so pictures were not measured: check contrast, flashes and cuts by eye");
    if (dist) {
      const single = await open(dist);
      if (single) {
        const apart = [];
        for (const k of [0, 0.23, 0.51, 0.77, 1]) {
          const png = await single.page.evaluate(`STUDIO.still(${end * k})`);
          if (!(await page.evaluate(`CRAFT.matches(${end * k}, ${JSON.stringify(png)})`))) apart.push((end * k).toFixed(3) + "s");
        }
        await single.page.close();
        report(!apart.length, `${dist} matches the sources${apart.length ? ` (not at ${apart.join(", ")})` : ""}`);
      }
    }
  } catch (e) { report(false, firstLine(e)); } finally { await page.close(); }
}
console.log(failed ? `${failed} check(s) failed` : "all checks passed");
process.exit(failed ? 1 : 0);
