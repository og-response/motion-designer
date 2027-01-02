// Runs inside the film's page, after studio.js. Watches the whole film frame by frame and says in words what a
// reviewer would otherwise have to find in pictures. check.mjs drives it.
// data-ui on an element: a drawn screen, whose own small text is not copy to be read.
// data-ok="size hold overlap cut contrast" on an element: this one is meant to be like that.
window.CRAFT = (() => {
  // studio.js may have dealt the stage out into several layers, each with the same id, all in the same parent.
  const stage = document.getElementById("stage");
  const { W, H, FPS, BPM, frames, overlay, loop } = window.FILM_INFO;
  const SHORT = Math.min(W, H), EVERY = Math.max(1, Math.round(FPS / 8)), STEP = EVERY / FPS;
  const thumbs = [], runs = [], open = new Map(), pairs = new Map(), thrown = [];
  const mean = (a) => a.reduce((s, v) => s + v, 0) / (a.length || 1);

  // ---- the text on screen now, by block
  function texts() {
    const css = new Map(), box = new Map(), origin = stage.getBoundingClientRect(), k = origin.width / W || 1;
    const style = (el) => css.get(el) || css.set(el, getComputedStyle(el)).get(el);
    const rect = (el) => box.get(el) || box.set(el, el.getBoundingClientRect()).get(el);
    const blocks = new Map(), walk = document.createTreeWalker(stage.parentElement, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      const el = n.parentElement;
      if (style(el).visibility !== "visible") continue;
      let block = el;
      while (block.id !== "stage" && style(block).display.startsWith("inline")) block = block.parentElement;
      if (!n.data.trim()) { if (blocks.has(block)) blocks.get(block).text += " "; continue; }
      let alpha = 1, x0 = -1e9, y0 = -1e9, x1 = 1e9, y1 = 1e9;
      for (let e = el; e && e !== stage.parentElement; e = e.parentElement) {
        const s = style(e);
        if (s.display === "none") { alpha = 0; break; }
        alpha *= Number(s.opacity);
        if (e.id !== "stage" && (s.overflowX !== "visible" || s.clipPath.startsWith("inset"))) { const r = rect(e); x0 = Math.max(x0, r.left); x1 = Math.min(x1, r.right); y0 = Math.max(y0, r.top); y1 = Math.min(y1, r.bottom); }
      }
      if (alpha < 0.05) continue;
      const range = document.createRange();
      range.selectNodeContents(n);
      const b = blocks.get(block) || blocks.set(block, { el: block, text: "", lines: [], area: 0, seen: 0, wide: 0, wideSeen: 0, alpha: 0, size: 0, clear: true }).get(block);
      b.text += n.data;
      b.alpha = Math.max(b.alpha, alpha);
      const own = el.offsetHeight ? rect(el).height / el.offsetHeight : 1;
      b.size = Math.max(b.size, (parseFloat(style(el).fontSize) * own) / k);
      if (alphaOf(style(el).webkitTextFillColor) > 0.2) b.clear = false;
      for (const r of range.getClientRects()) {
        const w = Math.max(0, Math.min(r.right, x1) - Math.max(r.left, x0)), top = r.top + 0.15 * r.height, low = r.bottom - 0.05 * r.height, h = Math.max(0, Math.min(low, y1) - Math.max(top, y0));
        b.area += r.width * (low - top);
        b.seen += w * h;
        if (h > 0) { b.wide += r.width; b.wideSeen += w; }
        b.lines.push([(r.left - origin.left) / k, (r.top - origin.top) / k, (r.right - origin.left) / k, (r.bottom - origin.top) / k]);
      }
    }
    const list = [];
    for (const b of blocks.values()) {
      b.text = b.text.replace(/\s+/g, " ").trim();
      if (!b.area || b.alpha < 0.5 || b.seen / b.area < 0.02) continue;
      const l = b.lines;
      b.box = [Math.min(...l.map((r) => r[0])), Math.min(...l.map((r) => r[1])), Math.max(...l.map((r) => r[2])), Math.max(...l.map((r) => r[3]))];
      b.shown = b.seen / b.area;
      b.ui = !!b.el.closest("[data-ui], [data-k=screen], [data-k=win], [data-k=appwin]");
      b.ok = b.el.closest("[data-ok]")?.dataset.ok || "";
      b.id = idOf(b.el);
      if (b.box[2] < 0 || b.box[3] < 0 || b.box[0] > W || b.box[1] > H) continue;
      if (STUDIO.hidden(b.el, b.box) || covered(b, origin, k, style)) continue;
      list.push(b);
    }
    return list;
  }
  const alphaOf = (c) => { const m = c.match(/[\d.]+/g); return !m ? 1 : m.length > 3 ? Number(m[3]) : 1; };
  const ids = new WeakMap();
  let next = 0;
  const idOf = (el) => ids.get(el) || ids.set(el, ++next).get(el);
  const nameOf = (el) => { const e = el.closest("[data-k]"); return e ? e.dataset.k : el.tagName.toLowerCase(); };
  // Something opaque lies over the middle of the text.
  function covered(b, origin, k, style) {
    const x = origin.left + ((b.box[0] + b.box[2]) / 2) * k, y = origin.top + ((b.box[1] + b.box[3]) / 2) * k;
    if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return false;
    for (const hit of document.elementsFromPoint(x, y)) {
      if (hit === b.el || b.el.contains(hit) || hit.contains(b.el)) return false;
      const s = style(hit);
      let a = 1;
      for (let e = hit; e && e.id !== "stage"; e = e.parentElement) a *= Number(style(e).opacity);
      const drawn = hit instanceof SVGGeometryElement && s.fill !== "none" && alphaOf(s.fill) * Number(s.fillOpacity) > 0.9 && !s.fill.startsWith("url");
      if (a > 0.9 && (drawn || /^(IMG|VIDEO|CANVAS)$/.test(hit.tagName) || (s.backgroundColor !== "rgba(0, 0, 0, 0)" && alphaOf(s.backgroundColor) > 0.9))) return true;
    }
    return false;
  }

  // ---- how long each text stays
  const ink = (r) => [r[1] + 0.24 * (r[3] - r[1]), r[3] - 0.2 * (r[3] - r[1])];
  const plain = (s) => s.replace(/\d/g, "0");
  // The same line while it is typed, counted or unscrambled.
  const goesOn = (a, b) => a.startsWith(b) || b.startsWith(a) || (a.length === b.length && [...a].filter((c, i) => c === b[i]).length > a.length * 0.3);
  function watch(t) {
    const list = texts(), now = new Set();
    for (const b of list) {
      if (b.shown < 0.15) continue;
      const text = plain(b.text), was = open.get(b.id);
      let run = was;
      if (!run || !goesOn(run.plain, text)) run = runs.find((r) => r.plain === text && r.to >= t - STEP && r.to <= t + STEP && !list.some((o) => o !== b && o.id === r.id && plain(o.text) === text));
      if (run && run !== was) open.set(b.id, run);
      if (!run) {
        run = { id: b.id, el: b.el, name: nameOf(b.el), from: t, ui: b.ui, ok: b.ok, size: 0, text: "", plain: "", still: 0, cut: 0, off: 0, unsafe: 0, stills: [], clear: b.clear };
        runs.push(run);
        open.set(b.id, run);
      }
      if (b.text.length >= run.text.length) { run.text = b.text; run.plain = text; }
      run.to = t + STEP;
      run.size = Math.max(run.size, b.size);
      const still = run.box && b.box.every((v, i) => Math.abs(v - run.box[i]) < 1.5);
      run.still = still ? run.still + 1 : 0;
      // In a drawn app a list may run under its lower edge; a word cut at its side is a fault anywhere.
      if (still && (b.ui ? b.wideSeen < 0.9 * b.wide : b.shown < 0.9)) run.cut++;
      if (still && (b.box[0] < -2 || b.box[1] < -2 || b.box[2] > W + 2 || b.box[3] > H + 2)) run.off++;
      if (still && H > W * 1.5 && (b.box[1] < H * 0.115 || b.box[3] > H * 0.78 || b.box[0] < W * 0.055 || b.box[2] > W * 0.945)) run.unsafe++;
      run.box = b.box;
      if (still) run.stills.push(t);
      run.when = run.stills.length ? run.stills[run.stills.length >> 1] : t;
      now.add(b.id);
    }
    for (const id of [...open.keys()]) if (!now.has(id)) open.delete(id);
    // text lying on text
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {
      const a = list[i], b = list[j];
      if ((a.ui && b.ui) || a.alpha < 0.6 || b.alpha < 0.6 || a.shown < 0.6 || b.shown < 0.6 || /overlap/.test(a.ok + b.ok) || a.el.contains(b.el) || b.el.contains(a.el)) continue;
      let both = 0;
      for (const p of a.lines) for (const q of b.lines) both += Math.max(0, Math.min(p[2], q[2]) - Math.max(p[0], q[0])) * Math.max(0, Math.min(ink(p)[1], ink(q)[1]) - Math.max(ink(p)[0], ink(q)[0]));
      // A line box is taller than its letters: compare the letters.
      const size = (l) => l.reduce((s, r) => s + (r[2] - r[0]) * (r[3] - r[1]), 0), key = `${a.id}|${b.id}`;
      if (both > 0.2 * Math.min(size(a.lines), size(b.lines))) { const p = pairs.get(key) || pairs.set(key, { a: a.text, b: b.text, from: t, n: 0 }).get(key); p.n++; }
    }
  }

  // ---- one pass over every frame
  async function pass(from, count) {
    for (let i = from; i < Math.min(frames, from + count); i++) {
      const t = i / FPS;
      try {
        if (STUDIO.direct) {
          const now = STUDIO.small(await STUDIO.frame(t)), before = thumbs[i - 1]?.px, two = thumbs[i - 2]?.px;
          const lum = [];
          for (let k = 0; k < now.length; k += 4) lum.push(0.2126 * now[k] + 0.7152 * now[k + 1] + 0.0722 * now[k + 2]);
          const m = mean(lum);
          thumbs[i] = { px: now, d: before ? STUDIO.apart(now, before) : 0, back: two ? STUDIO.apart(now, two) : 0, spread: Math.sqrt(mean(lum.map((v) => (v - m) ** 2))) };
          if (thumbs[i - 3]) thumbs[i - 3].px = null;
        } else await seek(t);
      } catch (e) { thrown.push(`${t.toFixed(2)}s ${String(e.message ? `${e.name}: ${e.message}` : e).split("\n")[0]}`); thumbs[i] = { d: 0, back: 0, spread: 99 }; if (thrown.length > 40) return frames; continue; }
      if (i % EVERY === 0) watch(t);
    }
    return Math.min(frames, from + count);
  }

  // ---- contrast, measured on the picture: the same frame with and without its text
  const inked = (c) => Object.assign(document.createElement("style"), { textContent: `#stage *{color:${c}!important;-webkit-text-fill-color:${c}!important;text-shadow:none!important;transition:none!important}#stage :is(text,tspan){fill:${c}!important;stroke:none!important}` });
  const hide = inked("transparent"), white = inked("#fff"), black = inked("#000");
  const tinted = (filter) => Object.assign(document.createElement("style"), { textContent: `${hide.textContent}#stage img[data-from=draft]{filter:${filter}!important}` });
  const luma = (r, g, b) => { const f = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  async function contrast() {
    const todo = runs.filter((r) => !r.ui && !r.clear && !/contrast/.test(r.ok) && r.to - r.from >= 0.4), out = [];
    todo.sort((a, b) => a.when - b.when);
    while (todo.length && out.length < 400) {
      const t = todo[0].when, group = todo.filter((r) => r.when <= t + 0.001 || r.stills.some((x) => Math.abs(x - t) < 0.001));
      group.forEach((r) => todo.splice(todo.indexOf(r), 1));
      const read = async (css) => { if (css) document.head.append(css); try { const c = await STUDIO.frame(t), g = STUDIO.canvas(c.width, c.height).getContext("2d", { willReadFrequently: true }); g.drawImage(c, 0, 0); return g; } finally { if (css) css.remove(); } };
      const withText = await read(), sketch = [...document.querySelectorAll("#stage img[data-from=draft]")].some((e) => getComputedStyle(e).visibility === "visible");
      const boxes = texts().filter((b) => group.some((r) => r.id === b.id));
      // The letters themselves are where white and black text differ, whatever lies behind them.
      const without = await read(hide), light = await read(white), dark = await read(black);
      // Where a black and a white draft make a difference, the draft is what lies behind the letters; on a card of its own they are judged as ever.
      const night = sketch && await read(tinted("brightness(0)")), day = sketch && await read(tinted("brightness(0) invert(1)"));
      for (const b of boxes) {
        const x = Math.max(0, Math.floor(b.box[0])), y = Math.max(0, Math.floor(b.box[1])), w = Math.min(W, Math.ceil(b.box[2])) - x, h = Math.min(H, Math.ceil(b.box[3])) - y;
        if (w < 4 || h < 4) continue;
        const [p, q, u, v] = [withText, without, light, dark].map((g) => g.getImageData(x, y, w, h).data), d = [];
        let top = 0, ink = 0, back = 0, n = 0, lost = 0, grey = 0;
        for (let i = 0; i < p.length; i += 4) { const e = Math.abs(u[i] - v[i]) + Math.abs(u[i + 1] - v[i + 1]) + Math.abs(u[i + 2] - v[i + 2]); d.push(e); top = Math.max(top, e); }
        const [s, z] = sketch ? [night, day].map((g) => g.getImageData(x, y, w, h).data) : [];
        const ratioOf = (a, c) => (Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05);
        if (top > 60) d.forEach((e, i) => {
          if (e < 0.7 * top) return;
          const a = luma(p[i * 4], p[i * 4 + 1], p[i * 4 + 2]), c = luma(q[i * 4], q[i * 4 + 1], q[i * 4 + 2]);
          ink += a; back += c; n++;
          if (s && Math.abs(s[i * 4] - z[i * 4]) + Math.abs(s[i * 4 + 1] - z[i * 4 + 1]) + Math.abs(s[i * 4 + 2] - z[i * 4 + 2]) > 30) grey++;
          if (ratioOf(a, c) < 1.35 && Math.abs(p[i * 4] - q[i * 4]) + Math.abs(p[i * 4 + 1] - q[i * 4 + 1]) + Math.abs(p[i * 4 + 2] - q[i * 4 + 2]) < 60) lost++;
        });
        const shadow = [b.el, ...b.el.querySelectorAll("*")].some((e) => getComputedStyle(e).textShadow !== "none");
        out.push({ text: b.text, t, ratio: n ? ratioOf(ink / n, back / n) : 1, lost: n && !shadow ? lost / n : 0, need: b.size >= SHORT * 0.035 ? 3 : 4.5, draft: grey > 0.05 * n });
      }
    }
    return out;
  }

  // ---- the same frame, however it is reached
  let kept = [];
  const pixels = async (t) => { const c = await STUDIO.frame(t), g = STUDIO.canvas(c.width, c.height).getContext("2d", { willReadFrequently: true }); g.drawImage(c, 0, 0); return g.getImageData(0, 0, c.width, c.height).data; };
  const worst = (a, b) => { let m = 0, s = 0; for (let i = 0; i < a.length; i++) { const d = Math.abs(a[i] - b[i]); if (d) { s += d; if (d > m) m = d; } } return { max: m, mean: s / a.length }; };
  const same = (a, b) => { const w = worst(a, b); return w.max <= 3 || w.mean < 0.004; };
  async function order(times) {
    kept = [];
    for (const t of times) kept.push(await pixels(t));
    const differs = [];
    for (const k of [3, 0, 4, 1, 2]) if (!same(await pixels(times[k]), kept[k])) differs.push(times[k]);
    return differs;
  }
  // A film drawn by a function comes back to the very same picture. One played from rendered frames has no frame after the last:
  // there the step from the last to the first must be no bigger than the steps on either side of it.
  async function closes() {
    if (!FILM.played) { const first = await pixels(0); await seek(frames / FPS - 1e-6); return { ok: same(await pixels(frames / FPS), first), how: `${(frames / FPS).toFixed(3)}s equals 0s` }; }
    const at = []; for (const f of [frames - 2, frames - 1, 0, 1]) at.push((await pixels(f / FPS)).slice());
    const step = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]); return s / a.length; };
    const [before, joint, after] = [step(at[0], at[1]), step(at[1], at[2]), step(at[2], at[3])];
    return { ok: joint <= 1.5 * Math.max(before, after) + 0.3, how: `the last frame runs on into the first (steps ${before.toFixed(2)}, ${joint.toFixed(2)}, ${after.toFixed(2)})` };
  }
  async function matches(t, png) {
    const b = await createImageBitmap(new Blob([STUDIO.bytes(png)], { type: "image/png" })), g = STUDIO.canvas(b.width, b.height).getContext("2d", { willReadFrequently: true });
    g.drawImage(b, 0, 0);
    return same(await pixels(t), g.getImageData(0, 0, b.width, b.height).data);
  }

  // ---- what it all says
  const quote = (s) => `"${s.length > 44 ? s.slice(0, 42) + "…" : s}"`, sec = (t) => t.toFixed(2) + "s", beat = (t) => +((t * BPM) / 60 + 1).toFixed(2);
  function report(levels) {
    const bad = [], warn = [], note = [], end = frames / FPS, tiny = [], brief = [], hidden = [], faint = [], grey = [], half = [], stock = new Set();
    const list = (a) => [...new Set(a)].slice(0, 6).join(", ") + (new Set(a).size > 6 ? ` and ${new Set(a).size - 6} more` : "");
    for (const r of runs) {
      r.held = r.to - r.from;
      const words = r.text.split(" ").length, need = words <= 2 ? 0.4 : 0.75 * (0.5 + 0.3 * words), at = `${quote(r.text)} at ${sec(r.from)}`;
      if (r.cut >= (r.ui ? 8 : 3) && !/cut/.test(r.ok)) r.ui ? half.push(`${at} (data-k ${r.name})`) : bad.push(`${at} is cut off by its own box: give the box more room (data-k ${r.name})`);
      if (r.off >= 3 && !/cut/.test(r.ok)) bad.push(`${at} runs off the frame`);
      if (r.ui) continue;
      if (r.held >= 0.5 && r.size < SHORT * 0.026 && !/size/.test(r.ok)) tiny.push(`${at} (${r.size.toFixed(0)} px)`);
      if (r.held < need && r.text.length > 2 && !/hold/.test(r.ok) && !(loop && (r.from === 0 || r.to > end - 0.2))) brief.push(`${at} (${r.held.toFixed(1)}s, needs ${need.toFixed(1)}s)`);
      if (r.unsafe >= 3 && !/safe/.test(r.ok)) hidden.push(at);
      if (/\b(Appname|Your app|Say what it does|Example Co|lorem ipsum)\b/i.test(r.text)) stock.add(quote(r.text));
    }
    if (tiny.length) warn.push(`too small to read on a phone, at least ${Math.ceil(SHORT * 0.026)} px or cut it: ${list(tiny)}`);
    if (brief.length) warn.push(`gone before it is read: ${list(brief)}`);
    if (hidden.length) warn.push(`under the buttons of phone apps, keep copy ${Math.round(H * 0.115)}–${Math.round(H * 0.78)} px down and ${Math.round(W * 0.055)} px in: ${list(hidden)}`);
    if (half.length) warn.push(`only half its letters show in the interface, fine for a row that scrolls sideways: ${list(half)}`);
    if (stock.size) warn.push(`the template's own text: ${list([...stock])}`);
    for (const p of pairs.values()) if (p.n >= 3) bad.push(`${quote(p.a)} and ${quote(p.b)} lie on each other for ${(p.n * STEP).toFixed(1)}s from ${sec(p.from)}`);
    // A draft has neither the light nor the colours of the film: what it says about contrast is a hint.
    for (const c of levels || []) if (c.draft && (c.lost > 0.12 || c.ratio < c.need)) grey.push(`${quote(c.text)} at ${sec(c.t)}`);
    levels = (levels || []).filter((c) => !c.draft);
    if (grey.length) warn.push(`contrast to be measured again once these frames are rendered, now it is against the grey draft: ${list(grey)}`);
    for (const c of levels || []) if (c.lost > 0.12) bad.push(`${quote(c.text)} at ${sec(c.t)} melts into the picture: ${(c.lost * 100).toFixed(0)}% of its letters have the colour of what is behind them`);
    for (const c of levels || []) if (c.ratio < c.need && !(c.lost > 0.12)) c.ratio < c.need * 0.6 ? bad.push(`${quote(c.text)} at ${sec(c.t)} can hardly be seen: contrast ${c.ratio.toFixed(1)}, needs ${c.need}`) : faint.push(`${quote(c.text)} at ${sec(c.t)} (${c.ratio.toFixed(1)}, needs ${c.need})`);
    if (faint.length) warn.push(`low contrast: ${list(faint)}`);

    let line = "", cuts = [];
    if (STUDIO.direct && thumbs.length) {
      const d = thumbs.map((f) => f.d);
      const spans = (test, least, say) => { for (let i = 0; i < thumbs.length;) { let j = i; while (j < thumbs.length && test(thumbs[j], j)) j++; if ((j - i) / FPS >= least) say(i / FPS, (j - i) / FPS); i = Math.max(j, i + 1); } };
      for (let i = 1; i + 1 < frames; i++) if (d[i] > 10 && d[i + 1] > 10 && thumbs[i + 1].back < 2.5) bad.push(`one frame at ${sec(i / FPS)} is different from both its neighbours: a flash nobody meant`);
      if (!overlay) {
        if (thumbs[0].spread < 2.5) warn.push("the first frame is empty, and it is the picture people see before the film plays");
        spans((f, j) => f.spread < 1.5 && j > 2 && j < frames - 3, 0.5, (at, s) => bad.push(`nothing on screen for ${s.toFixed(1)}s from ${sec(at)}`));
      }
      spans((f, j) => j > 0 && f.d < 0.03, overlay ? 1e9 : 2.5, (at, s) => { if (at + s < end - 0.1 || s > 3.5) warn.push(`nothing moves for ${s.toFixed(1)}s from ${sec(at)}`); });
      for (let i = 2; i + 2 < frames; i++) if (d[i] > 12 && d[i] > 4 * Math.max(d[i - 2], d[i - 1], d[i + 1], d[i + 2])) cuts.push(i);
      cuts = [...new Set([...cuts, ...(FILM.cuts || [])])].sort((a, b) => a - b);      // two dark shots cut alike: a film of shots knows its own cuts
      const off = cuts.filter((i) => { const b = ((i / FPS) * BPM) / 60; return Math.abs(b * 2 - Math.round(b * 2)) * (30 / BPM) > 1.6 / FPS; });
      if (off.length) warn.push(`cuts between beats at ${off.map((i) => sec(i / FPS)).join(", ")}: put them on a beat or a half beat`);
      const shots = [0, ...cuts, frames].map((v, i, a) => (a[i + 1] - v) / FPS).slice(0, -1);
      if (shots.length >= 5) {
        if (Math.max(...shots) / Math.min(...shots) < 1.35) warn.push(`all ${shots.length} shots run ${Math.min(...shots).toFixed(1)}–${Math.max(...shots).toFixed(1)}s: vary them, a long one before the big moment`);
        if (shots.at(-1) > end * 0.3) warn.push(`the last shot is ${((shots.at(-1) / end) * 100).toFixed(0)}% of the film`);
      }
      const per = (60 / BPM) * FPS, moves = [];
      for (let b = 0; b * per < frames; b++) moves.push(mean(d.slice(Math.round(b * per), Math.round((b + 1) * per)).filter((v) => v < 12)));
      const low = Math.min(...moves), top = Math.max(1.5, ...moves) - low;
      moves.forEach((m, b) => { line += (b && b % 4 === 0 ? " " : "") + "▁▂▃▄▅▆▇█"[Math.min(7, Math.floor(Math.sqrt((m - low) / top) * 7.99))]; });
      note.push(`movement in each beat  ${line}`);
      if (cuts.length) note.push(`hard cuts on beats  ${cuts.map((i) => beat(i / FPS)).join(", ")}`);
    }
    const copy = runs.filter((r) => !r.ui).map((r) => `${r.from.toFixed(1)}–${r.to.toFixed(1)}s  ${(r.size / SHORT * 100).toFixed(1)}%  ${r.text}`);
    return { thrown, bad: [...new Set(bad)], warn: [...new Set(warn)], note, copy };
  }
  return { pass, contrast, order, closes, matches, report };
})();
