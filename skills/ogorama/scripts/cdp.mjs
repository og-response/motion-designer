import { spawn, spawnSync } from "node:child_process";
import { appendFileSync, existsSync, mkdtempSync, readdirSync, rmSync, statSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { pathToFileURL } from "node:url";

// A setting by its name. Until version 3 the skill had another name: what was set or installed under that one still counts.
export const setting = (name) => process.env[`OGORAMA_${name}`] ?? process.env[`MOTION_DESIGNER_${name}`];
export function home() {
  const now = join(homedir(), ".cache", "ogorama"), before = join(homedir(), ".cache", "motion-designer");
  return setting("HOME") || (!existsSync(now) && existsSync(before) ? before : now);
}
export function which(program) {
  const p = process.platform === "win32" ? spawnSync("where.exe", [program], { encoding: "utf8" }) : spawnSync("/bin/sh", ["-c", 'command -v "$0"', program], { encoding: "utf8" });
  const found = p.status === 0 ? p.stdout.split(/\r?\n/).map((x) => x.trim()).filter(Boolean) : [];
  return (process.platform === "win32" ? found.find((x) => /\.(exe|cmd|bat)$/i.test(x)) : found[0]) || "";
}

export function installedBrowser() {
  const root = join(home(), "browsers", "chrome-headless-shell");
  if (!existsSync(root)) return null;
  for (const build of readdirSync(root).sort().reverse()) {
    for (const dir of readdirSync(join(root, build))) {
      for (const name of ["chrome-headless-shell", "chrome-headless-shell.exe"]) {
        const bin = join(root, build, dir, name);
        if (existsSync(bin)) return bin;
      }
    }
  }
  return null;
}

export const CHROME = [
  process.env.CHROME,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
  ...(process.platform === "win32" ? ["ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"].filter((k) => process.env[k]).map((k) => join(process.env[k], "Google", "Chrome", "Application", "chrome.exe")) : []),
  installedBrowser(),
  ...(process.platform === "win32" ? ["ProgramFiles(x86)", "ProgramFiles"].filter((k) => process.env[k]).map((k) => join(process.env[k], "Microsoft", "Edge", "Application", "msedge.exe")) : []),
].find((p) => p && existsSync(p));

// How Chrome talks to the graphics chip. OGORAMA_ANGLE overrides it: d3d11, gl, vulkan, metal.
const ANGLE = setting("ANGLE") || { darwin: "metal" }[process.platform];

export async function openPage(url, { width = 1440, height = 1440, scale = 1 } = {}) {
  if (!CHROME) throw new Error("Chrome not found: run scripts/doctor.sh, or set CHROME to a Chrome or Chromium binary");
  const profile = mkdtempSync(join(tmpdir(), "ogorama-"));
  const headless = basename(CHROME).startsWith("chrome-headless-shell") ? [] : ["--headless=new"];
  const gpu = setting("GPU") === "0" ? ["--disable-gpu"] : ["--enable-gpu", "--ignore-gpu-blocklist", ...(ANGLE ? [`--use-angle=${ANGLE}`] : [])];
  const chrome = spawn(CHROME, [
    ...headless, ...gpu, "--disable-gpu-vsync", "--disable-frame-rate-limit", "--hide-scrollbars", "--mute-audio",
    "--autoplay-policy=no-user-gesture-required", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
    "--run-all-compositor-stages-before-draw", "--disable-low-res-tiling", "--disable-partial-raster",
    "--allow-file-access-from-files", `--force-device-scale-factor=${scale}`,
    `--window-size=${width},${height}`, "--remote-debugging-port=0",
    `--user-data-dir=${profile}`, "about:blank",
  ], { stdio: ["ignore", "ignore", "pipe"] });
  // Whatever happens to this script, its Chrome goes with it.
  const last = () => { try { chrome.kill("SIGKILL"); } catch {} };
  process.once("exit", last);
  // asked: Chrome was told to close by itself. On Windows a kill reaches only its first process, and the others go on holding the profile.
  const quit = async (asked = false) => {
    process.removeListener("exit", last);
    if (chrome.exitCode === null && chrome.signalCode === null) {
      const gone = new Promise((r) => chrome.once("exit", r));
      if (!asked) chrome.kill("SIGTERM");
      const stuck = setTimeout(() => chrome.kill("SIGKILL"), asked ? 4000 : 1500);
      await gone;
      clearTimeout(stuck);
    }
    chrome.stderr.destroy();
    for (let attempt = 1; attempt <= 10; attempt++) {
      try {
        rmSync(profile, { recursive: true, force: true });
        break;
      } catch (e) {
        if (attempt < 10) await sleep(attempt * 100);
        else console.warn(`could not remove Chrome's profile ${profile}: ${e.code || e.message}`);
      }
    }
  };
  try {
    return await connect(chrome, url, { scale, width, height }, quit);
  } catch (e) {
    await quit();
    throw e;
  }
}

async function connect(chrome, url, { scale, width, height }, quit) {
  const wsUrl = await new Promise((resolve, reject) => {
    let buf = "";
    chrome.stderr.on("data", (d) => {
      buf += d;
      const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
      if (m) resolve(m[1]);
    });
    chrome.on("exit", () => reject(new Error("chrome exited before it was ready")));
  });
  const port = new URL(wsUrl).port;
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  if (setting("LOG")) chrome.stderr.on("data", (d) => appendFileSync(setting("LOG"), d));
  const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));

  let id = 0;
  const pending = new Map();
  const listeners = new Map();
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result);
    } else if (msg.method && listeners.has(msg.method)) {
      for (const fn of listeners.get(msg.method)) fn(msg.params);
    }
  });
  const limit = Number(setting("CDP_TIMEOUT") || 90) * 1000;
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const mid = ++id;
    const timer = setTimeout(() => {
      pending.delete(mid);
      reject(new Error(`Chrome did not answer ${method} within ${limit / 1000} s`));
    }, limit);
    pending.set(mid, { resolve: (v) => { clearTimeout(timer); resolve(v); }, reject: (e) => { clearTimeout(timer); reject(e); } });
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
  const on = (method, fn) => {
    if (!listeners.has(method)) listeners.set(method, []);
    listeners.get(method).push(fn);
  };

  const errors = [];
  on("Runtime.exceptionThrown", (p) => errors.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text));
  on("Runtime.consoleAPICalled", (p) => {
    if (p.type === "error") errors.push(p.args.map((a) => a.value ?? a.description).join(" "));
  });
  await send("Runtime.enable");
  await send("Page.enable");
  const resize = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: scale, mobile: false });
  await resize(width, height);
  const loaded = new Promise((r) => on("Page.loadEventFired", r));
  await send("Page.navigate", { url });
  await loaded;

  const ask = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  // Node's WebSocket drops a message over some 4 MB without a word, so a long answer is fetched in pieces.
  const PIECE = 2e6;
  const evaluate = async (expression) => {
    const v = await ask(`(async () => { const v = JSON.stringify(await (0, eval)(${JSON.stringify(expression)})); if (v === undefined || v.length <= ${PIECE}) return v; window.__answer = v; return v.length; })()`);
    if (typeof v !== "number") return v === undefined ? undefined : JSON.parse(v);
    let all = "";
    while (all.length < v) all += await ask(`__answer.slice(${all.length}, ${all.length + PIECE})`);
    await ask("delete window.__answer");
    return JSON.parse(all);
  };
  const screenshot = async () => {
    const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false, optimizeForSpeed: false });
    return Buffer.from(r.data, "base64");
  };
  const close = async () => {
    let asked = false;
    if (process.platform === "win32") try { ws.send(JSON.stringify({ id: ++id, method: "Browser.close" })); asked = ws.readyState === WebSocket.OPEN; } catch {}
    await quit(asked);
    try { ws.close(); } catch {}
  };
  return { send, evaluate, screenshot, resize, close, errors };
}

export async function openFilm(pagePath, { scale = 1, size = null } = {}) {
  const url = `${pathToFileURL(pagePath).href}?render${size ? `&size=${size}` : ""}`;
  const page = await openPage(url, { scale });
  try {
    const info = await page.evaluate("seek(0).then(() => window.FILM_INFO)");
    if (!info || !info.frames) throw new Error(`${pagePath} does not expose FILM_INFO with frames`);
    if (info.W !== 1440 || info.H !== 1440) {
      await page.resize(info.W, info.H);
      await page.evaluate("seek(0)");
    }
    return { page, info };
  } catch (e) {
    await page.close();
    throw e;
  }
}

// Chrome on Windows opens a window when it is asked for its version: there the folder beside it has the number.
function version() {
  const number = /\d+(\.\d+)+/;
  if (process.platform !== "win32") return spawnSync(CHROME, ["--version"], { encoding: "utf8" }).stdout?.match(number)?.[0] || "";
  return readdirSync(dirname(CHROME)).filter((d) => /^\d+(\.\d+){3}$/.test(d)).pop() || CHROME.match(number)?.[0] || "";
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href && process.argv[2] === "where" && CHROME) console.log(`${version()}|${CHROME}`);
