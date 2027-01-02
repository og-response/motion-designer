// Runs inside the film's page. Takes frames of the stage, averages subframes in linear light, applies the film's
// look, and encodes. render.mjs and check.mjs drive it over the DevTools protocol.
window.STUDIO = (() => {
  const stage = document.getElementById("stage");
  const { W, H, FPS, frames } = window.FILM_INFO;
  const DURATION = frames / FPS;
  const clips = !!stage.querySelector("video");
  // A canvas the graphics chip draws, marked data-behind, is the lowest layer of the stage. It is taken from the chip
  // directly: photographed with the page, a large one costs 40 ms a time and now and then comes out black.
  let behind = [...stage.querySelectorAll("canvas[data-behind]")];
  // Full-size canvases marked data-own lie between the layers of the stage, as many as the film needs. They are laid over those
  // layers here and never photographed as a part of the page: after some hundred pictures of an element that holds a live
  // WebGL canvas Chrome stops dead.
  let layers = null;
  let S = 1, O = 1, live = null, ctx = null, acc = null, out = null, octx = null, look = null, under = null, direct = false;
  const canvas = (w, h) => Object.assign(document.createElement("canvas"), { width: w, height: h });
  const b64 = (bytes) => {
    let s = "";
    for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(s);
  };
  const bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

  // scale: how finely the stage is drawn; size: how large the picture that comes out is, against the stage.
  async function mount({ scale = 1, size = 1, underUrl = null, shots = false } = {}) {
    S = scale;
    O = size;
    live = canvas(W * S, H * S);
    direct = !shots && typeof CanvasRenderingContext2D.prototype.drawElementImage === "function";
    if (direct) {
      live.setAttribute("layoutsubtree", "");
      live.setAttribute("content", "drawable");
      live.style.cssText = `display:block;width:${W}px;height:${H}px`;
      stage.setAttribute("drawable", "");
      stage.parentElement.append(live);
      live.append(stage);
    }
    ctx = live.getContext("2d", { alpha: !!underUrl });
    acc = canvas(W * S, H * S).getContext("2d", { colorType: "float16", colorSpace: "srgb-linear" });
    out = canvas(Math.round(W * O), Math.round(H * O));
    octx = out.getContext("2d", { alpha: false });
    octx.imageSmoothingQuality = "high";
    if (typeof lookPass === "function" && typeof post === "function") look = lookPass(out.width, out.height);
    if (underUrl) {
      const url = URL.createObjectURL(await (await fetch(underUrl)).blob());
      under = Object.assign(document.createElement("video"), { src: url, muted: true, preload: "auto" });
      await new Promise((r, x) => { under.onloadeddata = r; under.onerror = () => x(new Error(`Chrome cannot decode ${underUrl}`)); });
    }
    if (direct) {
      const whole = [...stage.childNodes], inline = stage.style.cssText;
      if (behind.length) { behind.forEach((c) => { c.style.visibility = "hidden"; }); stage.style.setProperty("background", "transparent", "important"); }
      split();
      try { await seek(0); if (layers) follow(); await paint(); } catch (e) {
        direct = false; live.after(stage); live.remove();
        if (layers) stage.append(...whole);
        layers = null; behind.forEach((c) => { c.style.visibility = ""; }); behind = []; stage.style.cssText = inline;
      }
    }
    return { direct, look: !!look, under: under && under.duration };
  }

  // What lies before a data-own canvas moves into a shell, a copy of the empty stage; what comes after the last one stays in the stage.
  function split() {
    const own = new Map([...stage.children].filter((e) => e.matches("canvas[data-own]")).map((c) => [c, measured(c)]));
    if (!own.size) return;
    layers = [];
    ground.background = stage.style.background;
    let shell = stage.cloneNode(false);
    for (const e of [...stage.childNodes]) {
      if (!own.has(e)) { shell.append(e); continue; }
      layers.push({ shell }, { canvas: e, ...own.get(e) });
      live.insertBefore(shell, stage);
      e.remove();
      shell = stage.cloneNode(false);
    }
    stage.append(...shell.childNodes);
    layers.push({ shell: stage });
    follow();
  }
  // Out of the page a canvas has no box and no stylesheet: keep its box, also of one that starts hidden, and what it is without inline style.
  function measured(c) {
    const inline = c.style.cssText;
    for (const p of ["display", "visibility", "opacity"]) c.style.removeProperty(p);
    const { display, visibility, opacity } = getComputedStyle(c), sheet = { display, visibility, opacity };
    c.style.setProperty("display", "block", "important");
    const box = [c.offsetLeft, c.offsetTop, c.offsetWidth, c.offsetHeight];
    c.style.cssText = inline;
    return { box, sheet };
  }
  // The film holds on to the stage, which is now the top layer: what it does to the stage reaches the shells below. Only the lowest
  // layer has a ground.
  const ground = document.createElement("i").style;
  let followed = "";
  function follow() {
    const said = () => [...stage.attributes].map((a) => `${a.name}=${a.value}`).join("\n"), s = stage.style;
    if (said() === followed) return;
    const given = [...s].filter((p) => p.startsWith("background-") && s.getPropertyPriority(p) !== "important");
    if (!s.backgroundColor) ground.background = "";
    for (const p of given) ground.setProperty(p, s.getPropertyValue(p));
    Object.assign(s, { position: "absolute", left: 0, top: 0 });
    s.setProperty("background", "transparent", "important");
    for (const [i, { shell }] of layers.entries()) {
      if (!shell || shell === stage) continue;
      for (const a of [...shell.attributes]) if (!stage.hasAttribute(a.name)) shell.removeAttribute(a.name);
      for (const a of stage.attributes) shell.setAttribute(a.name, a.value);
      if (i || behind.length) continue;
      shell.style.removeProperty("background");
      for (const p of ground) shell.style.setProperty(p, ground.getPropertyValue(p));
    }
    followed = said();
  }
  const shown = ({ canvas: c, sheet }) => {
    const is = (p) => c.style[p] || sheet[p];
    return is("visibility") === "hidden" || is("display") === "none" ? 0 : Number(is("opacity"));
  };
  function lay(l) {
    if (l.shell) return ctx.drawElementImage(l.shell, 0, 0);
    ctx.globalAlpha = shown(l);
    if (ctx.globalAlpha) ctx.drawImage(l.canvas, ...l.box.map((v) => v * S));
    ctx.globalAlpha = 1;
  }
  // Do the data-own canvases above an element hide the box [x0, y0, x1, y1] of the stage? The page cannot tell, they are not in it.
  // Reading a canvas back from the graphics chip is slow, so it happens once a frame: a map of how solid each 8 x 8 px of it is.
  const solid = new Map();
  function hidden(el, [x0, y0, x1, y1]) {
    const from = layers ? layers.findIndex((l) => l.shell && l.shell.contains(el)) : -1;
    if (from < 0) return false;
    if (!solid.has(from)) {
      const above = layers.slice(from).filter((l) => l.canvas && shown(l));
      const g = above.length ? canvas(Math.ceil(W / 8), Math.ceil(H / 8)).getContext("2d", { willReadFrequently: true }) : null;
      for (const l of above) { g.globalAlpha = shown(l); g.drawImage(l.canvas, ...l.box.map((v) => v / 8)); }
      solid.set(from, g && g.getImageData(0, 0, g.canvas.width, g.canvas.height));
    }
    const map = solid.get(from);
    if (!map) return false;
    const span = (a, b, n) => { const p = Math.min(n - 1, Math.max(0, Math.round(a / 8))); return [p, Math.min(n, Math.max(p + 1, Math.round(b / 8)))]; };
    const [l, r] = span(x0, x1, map.width), [t, b] = span(y0, y1, map.height);
    let n = 0;
    for (let y = t; y < b; y++) for (let x = l; x < r; x++) n += map.data[(y * map.width + x) * 4 + 3] > 230;
    return n > 0.9 * (r - l) * (b - t);
  }

  const paint = () => new Promise((resolve, reject) => {
    live.onpaint = () => {
      live.onpaint = null;
      try {
        ctx.reset();
        for (const c of behind) ctx.drawImage(c, c.offsetLeft * S, c.offsetTop * S, c.offsetWidth * S, c.offsetHeight * S);
        if (layers) layers.forEach(lay); else ctx.drawElementImage(stage, 0, 0);
        resolve();
      } catch (e) { reject(e); }
    };
    live.requestPaint();
  });
  // Without drawElementImage the driver sends each picture in as a PNG.
  async function grab(t, png) {
    if (direct) { await seek(t); solid.clear(); if (layers) follow(); if (clips) await paint(); return paint(); }
    const bmp = await createImageBitmap(new Blob([bytes(png)], { type: "image/png" }));
    ctx.reset();
    ctx.drawImage(bmp, 0, 0, live.width, live.height);
    bmp.close();
  }
  const times = (t, blur) => (blur <= 1 ? [t] : Array.from({ length: blur }, (_, k) =>
    Math.min(DURATION, Math.max(0, t + ((k + 0.5) / blur - 0.5) * (0.5 / FPS)))));

  async function footage(t) {
    const at = Math.min(under.duration - 1e-3, t + 0.5 / FPS);
    if (Math.abs(under.currentTime - at) < 1e-4) return;
    const done = new Promise((r) => under.addEventListener("seeked", r, { once: true }));
    under.currentTime = at;
    await done;
  }
  const cover = (c, w, h, iw, ih) => {
    const k = Math.max(w / iw, h / ih);
    c.drawImage(under, (w - iw * k) / 2, (h - ih * k) / 2, iw * k, ih * k);
  };

  // Draws the finished frame at t and returns the canvas that holds it.
  async function frame(t, { blur = 1, pngs = null, underFrom = 0 } = {}) {
    const ts = times(t, blur);
    let source = live;
    if (blur > 1) {
      const average = async (list, seen) => {
        acc.reset();
        acc.globalCompositeOperation = "lighter";
        // The canvas keeps alpha in 255ths: 1/40 would become 6/255, and forty of them a darker picture. These add up to exactly one.
        const upTo = (k) => Math.round((k * 255) / list.length);
        for (const [k, i] of list.entries()) { acc.globalAlpha = (upTo(k + 1) - upTo(k)) / 255; await grab(ts[i], pngs && pngs[i]); acc.drawImage(live, 0, 0); if (seen) seen(i); }
      };
      const last = blur - 1, all = ts.map((_, i) => i), looks = [];
      await average(all, (i) => { if (i === 0 || i === last) looks[i] = small(live); });
      // A shutter never spans a cut: when one step holds the whole change, keep the side the frame belongs to.
      const change = apart(looks[0], looks[last]);
      if (change > 6) {
        await average(all, (i) => { looks[i] = small(live); });
        const steps = all.slice(1).map((i) => apart(looks[i - 1], looks[i])), most = Math.max(...steps), cut = steps.indexOf(most) + 1;
        if (most > 0.6 * change && most > 4 * (steps.reduce((x, y) => x + y) - most) / Math.max(1, steps.length - 1)) await average(all.filter((i) => (i >= cut) === (cut <= blur / 2)));
      }
      source = acc.canvas;
    } else await grab(t, pngs && pngs[0]);
    octx.globalCompositeOperation = "source-over";
    octx.clearRect(0, 0, out.width, out.height);
    if (under) { await footage(underFrom + t); cover(octx, out.width, out.height, under.videoWidth, under.videoHeight); }
    octx.drawImage(source, 0, 0, out.width, out.height);
    return look ? look.draw(out, t, post(t % DURATION)) : out;
  }

  // Encoder: step() encodes the next frames and hands back what is ready.
  let enc = null;
  async function open({ codec, quality, bitrate, cap, first, last, cinema = false, key = 2 }) {
    const base = { codec, width: out.width, height: out.height, framerate: FPS, latencyMode: "quality", ...(codec.startsWith("avc") ? { avc: { format: "avc" } } : { hevc: { format: "hevc" } }) };
    // The graphics chip's encoder rounds the faint colour of a dark, soft picture away or up, and changes its mind between key frames: a grey sky turns purple for two seconds.
    // Chrome's own encoder keeps it still.
    const options = cinema ? [{ ...base, bitrateMode: "variable", bitrate: cap, hardwareAcceleration: "prefer-software" }, { ...base, bitrateMode: "variable", bitrate: cap }] : [
      { ...base, bitrateMode: "quantizer", hardwareAcceleration: "prefer-hardware" },
      { ...base, bitrateMode: "variable", bitrate, hardwareAcceleration: "prefer-hardware" },
      { ...base, bitrateMode: "variable", bitrate },
    ];
    let config = null;
    for (const o of options) if (!config && (await VideoEncoder.isConfigSupported(o).catch(() => ({}))).supported) config = o;
    if (!config) throw new Error(`this Chrome cannot encode ${codec} at ${out.width}x${out.height}`);
    if (enc) enc.coder.close();
    enc = { config, quality, q: quality, cap: cap / FPS / 8, spent: [], sizes: 0, i: first, first, last, key: Math.round(key * FPS), ready: [], description: null, error: null };
    enc.coder = new VideoEncoder({
      output: (c, meta) => {
        if (meta?.decoderConfig?.description && !enc.description) enc.description = b64(new Uint8Array(meta.decoderConfig.description.slice?.(0) ?? meta.decoderConfig.description.buffer));
        const data = new Uint8Array(c.byteLength);
        c.copyTo(data);
        enc.spent.push(c.byteLength);
        if (enc.spent.length > FPS) enc.spent.shift();
        enc.ready.push({ data: b64(data), key: c.type === "key", frame: Math.round((c.timestamp * FPS) / 1e6) });
      },
      error: (e) => { enc.error = String(e); },
    });
    enc.coder.configure(config);
    return { mode: config.bitrateMode, hardware: config.hardwareAcceleration === "prefer-hardware", width: out.width, height: out.height };
  }
  async function encode(source, i) {
    const n = i - enc.first;
    const f = new VideoFrame(source, { timestamp: Math.round((n * 1e6) / FPS), duration: Math.round(1e6 / FPS) });
    // Constant quality, up to a ceiling: grain and dust would otherwise cost ten times what a viewer can see.
    if (enc.spent.length > 3) {
      const over = Math.log2(enc.spent.reduce((s, x) => s + x) / enc.spent.length / enc.cap);
      enc.q = Math.min(40, Math.max(enc.quality, enc.q + (over > 0 ? Math.min(1, over * 1.5) : Math.max(-0.12, over * 0.3))));
    }
    const q = enc.config.bitrateMode === "quantizer" ? { [enc.config.codec.startsWith("avc") ? "avc" : "hevc"]: { quantizer: Math.round(enc.q) } } : {};
    if (enc.error) throw new Error(enc.error);
    enc.coder.encode(f, { keyFrame: n % enc.key === 0, ...q });
    f.close();
    while (enc.coder.encodeQueueSize > 6) await new Promise((r) => enc.coder.addEventListener("dequeue", r, { once: true }));
    if (enc.error) throw new Error(enc.error);
  }
  async function step(count, options) {
    for (let k = 0; k < count && enc.i < enc.last; k++, enc.i++) await encode(await frame(enc.i / FPS, options), enc.i);
    if (enc.i >= enc.last) await enc.coder.flush();
    const samples = enc.ready.splice(0);
    return { samples, description: enc.description, at: enc.i, done: enc.i >= enc.last };
  }

  // Not canvas.toBlob or convertToBlob: both wait for an idle moment that a headless page never has, 7 s a picture.
  const png = async (c, type = "image/png", q) => c.toDataURL(type, q).split(",")[1];
  const still = async (t, options = {}) => png(await frame(t, options), options.type, options.q);

  // A contact sheet in one picture. `fresh` leaves out tiles that look like the one before.
  let sheet = null;
  const small = (c, w = 64) => {
    const h = Math.round((w * H) / W), k = canvas(w, h).getContext("2d", { willReadFrequently: true });
    k.drawImage(c, 0, 0, w, h);
    return k.getImageData(0, 0, w, h).data;
  };
  const apart = (a, b) => { let s = 0; for (let i = 0; i < a.length; i += 4) s += Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]); return s / (a.length * 0.75); };
  function newSheet() { sheet = { tiles: [], last: null, skipped: 0 }; }
  async function tile(t, { width, fresh = 0, ...options }) {
    const c = await frame(t, options), now = small(c);
    if (fresh && sheet.last && apart(now, sheet.last) < fresh) { sheet.skipped++; return false; }
    sheet.last = now;
    const k = canvas(width, Math.round((width * H) / W)), g = k.getContext("2d");
    g.imageSmoothingQuality = "high";
    g.drawImage(c, 0, 0, k.width, k.height);
    sheet.tiles.push({ t, k });
    return true;
  }
  async function pages({ width, page = 1568, bpm = 0 }) {
    const th = Math.round((width * H) / W), cols = Math.max(1, Math.floor(page / (width + 6))), rows = Math.max(1, Math.floor(page / (th + 22)));
    const made = [];
    for (let i = 0; i < sheet.tiles.length; i += cols * rows) {
      const part = sheet.tiles.slice(i, i + cols * rows), n = Math.ceil(part.length / cols);
      const c = canvas(Math.min(cols, part.length) * (width + 6), n * (th + 22)), g = c.getContext("2d");
      g.fillStyle = "#fff";
      g.fillRect(0, 0, c.width, c.height);
      g.fillStyle = "#111";
      g.font = "600 14px system-ui";
      part.forEach(({ t, k }, j) => {
        const x = (j % cols) * (width + 6), y = Math.floor(j / cols) * (th + 22);
        g.drawImage(k, x, y + 20);
        g.fillText(`${t.toFixed(2)}s${bpm ? `  beat ${Math.floor((t * bpm) / 60 + 1e-6) + 1}` : ""}`, x + 3, y + 15);
      });
      made.push({ png: await png(c), tokens: Math.ceil(c.width / 28) * Math.ceil(c.height / 28) });
    }
    return { pages: made, tiles: sheet.tiles.length, skipped: sheet.skipped };
  }

  // Compares a frame of the film with the same frame of a rendered file.
  async function against(url, seconds, options) {
    const v = Object.assign(document.createElement("video"), { src: URL.createObjectURL(await (await fetch(url)).blob()), muted: true, preload: "auto" });
    await new Promise((r, x) => { v.onloadeddata = r; v.onerror = () => x(new Error(`Chrome cannot play ${url}`)); });
    const read = (src) => { const k = canvas(W, H).getContext("2d"); k.drawImage(src, 0, 0, W, H); return k.getImageData(0, 0, W, H).data; };
    const at = async (t) => { const p = new Promise((r) => v.addEventListener("seeked", r, { once: true })); v.currentTime = t; await p; return read(v); };
    const db = (a, b) => { let e = 0; for (let i = 0; i < a.length; i++) { const d = a[i] - b[i]; e += d * d; } return e ? 10 * Math.log10((65025 * a.length) / e) : 99; };
    const psnr = [];
    for (const t of seconds) { const film = read(await frame(t, options)); psnr.push(db(film, await at(t + 0.5 / FPS))); }
    // The tint of 6 x 6 areas, once between every two key frames: noise and edges average out, a shift of colour stays. It counts when five of them have it.
    const areas = (d, n = 6) => {
      const sum = Array.from({ length: n * n }, () => [0, 0, 0, 0]);
      for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) { const i = (y * W + x) * 4, s = sum[Math.floor((y * n) / H) * n + Math.floor((x * n) / W)]; s[0] += d[i]; s[1] += d[i + 1]; s[2] += d[i + 2]; s[3]++; }
      return sum.map(([r, g, b, k]) => [(r - g) / k, (b - g) / k]);
    };
    const tint = { off: 0, at: 0 }, every = Math.max(2, Math.ceil(v.duration / 24) * 2);
    for (let t = Math.min(1, v.duration / 2); t < v.duration; t += every) {
      const f = Math.floor(t * FPS), a = areas(read(await frame(f / FPS, options))), b = areas(await at((f + 0.5) / FPS));
      const off = a.map((x, i) => Math.max(Math.abs(x[0] - b[i][0]), Math.abs(x[1] - b[i][1]))).sort((x, y) => y - x)[4];
      if (off > tint.off) Object.assign(tint, { off, at: t });
    }
    const first = await at(0.5 / FPS), last = await at(v.duration - 0.5 / FPS);
    return { psnr, tint, loop: db(first, last), width: v.videoWidth, height: v.videoHeight, duration: v.duration };
  }

  return { mount, frame, open, step, still, newSheet, tile, pages, against, small, apart, hidden, times, b64, bytes, canvas, png, get direct() { return direct; }, get live() { return live; } };
})();
