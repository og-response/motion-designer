// Runs in an empty page: reads rendered frames from disk, lays them on a sheet, looks for the ones that stand out.
window.FRAMES = (() => {
  let film = null;
  const still = (url) => fetch(url).then((r) => r.blob()).then(createImageBitmap);
  // One moment of a finished video: "film.mp4#t=2.5".
  async function moment(url) {
    const [file, t] = url.split("#t=");
    if (film?.file !== file) {
      const v = Object.assign(document.createElement("video"), { src: URL.createObjectURL(await (await fetch(file)).blob()), muted: true, preload: "auto" });
      await new Promise((r, x) => { v.onloadeddata = r; v.onerror = () => x(new Error(`Chrome cannot play ${file}`)); });
      film = { file, v };
    }
    const there = new Promise((r) => film.v.addEventListener("seeked", r, { once: true })); film.v.currentTime = Math.min(Number(t), film.v.duration - 0.001); await there;
    return createImageBitmap(film.v);
  }
  const load = (url) => (url.includes("#t=") ? moment(url) : still(url));
  const canvas = (w, h) => Object.assign(document.createElement("canvas"), { width: w, height: h });
  const png = (c) => new Promise((r) => c.toBlob((b) => { const f = new FileReader(); f.onload = () => r(f.result.split(",")[1]); f.readAsDataURL(b); }, "image/png"));

  async function sheet(tiles, cols, width) {
    const first = await load(tiles[0].url), h = Math.round((width * first.height) / first.width), rows = Math.ceil(tiles.length / cols);
    const c = canvas(Math.min(cols, tiles.length) * (width + 6), rows * (h + 22)), g = c.getContext("2d");
    g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.fillStyle = "#111"; g.font = "600 14px system-ui"; g.imageSmoothingQuality = "high";
    for (let i = 0; i < tiles.length; i++) {
      const im = await load(tiles[i].url), x = (i % cols) * (width + 6), y = Math.floor(i / cols) * (h + 22);
      g.drawImage(im, x, y + 20, width, h); g.fillText(tiles[i].name, x + 3, y + 15); im.close();
    }
    return { png: await png(c), tokens: Math.ceil(c.width / 28) * Math.ceil(c.height / 28) };
  }

  // Each frame shrunk to 240 px and cut into tiles: a tile brighter or darker than in both neighbouring frames, by far
  // more than is usual in this shot, is a light that blinks, a part that pops, a frame that broke.
  const W = 240, H = 135, TW = 8, TH = 9, COLS = W / TW, ROWS = H / TH;
  async function read(url) {
    const im = await load(url), g = canvas(W, H).getContext("2d", { willReadFrequently: true }), size = `${im.width}x${im.height}`, k = im.width / W, ky = im.height / H, t = new Float32Array(COLS * ROWS);
    g.imageSmoothingQuality = "high"; g.drawImage(im, 0, 0, W, H); im.close();
    const d = g.getImageData(0, 0, W, H).data;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4; t[Math.floor(y / TH) * COLS + Math.floor(x / TW)] += (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255 / TW / TH; }
    return { size, k, ky, t, mean: t.reduce((a, b) => a + b) / t.length };
  }
  async function check(list) {
    const got = new Array(list.length).fill(null), broken = [];
    let next = 0;
    await Promise.all(Array.from({ length: 6 }, async () => { while (next < list.length) { const i = next++; try { got[i] = await read(list[i].url); } catch { broken.push(list[i].frame); } } }));
    const pops = [];
    for (let i = 1; i + 1 < got.length; i++) {
      const [a, b, c] = [got[i - 1], got[i], got[i + 1]];
      if (!a || !b || !c || list[i + 1].frame - list[i - 1].frame !== 2) continue;
      let most = 0, where = 0;
      for (let j = 0; j < b.t.length; j++) { const lo = Math.min(a.t[j], c.t[j]), hi = Math.max(a.t[j], c.t[j]), d = b.t[j] > hi ? b.t[j] - hi : lo - b.t[j]; if (d > most) { most = d; where = j; } }
      pops.push({ frame: list[i].frame, most, x: Math.round(((where % COLS) + 0.5) * TW * b.k), y: Math.round((Math.floor(where / COLS) + 0.5) * TH * b.ky) });
    }
    const usual = pops.map((p) => p.most).sort((a, b) => a - b)[pops.length >> 1] || 0, seen = got.filter(Boolean);
    return { broken, sizes: [...new Set(seen.map((g) => g.size))], dark: Math.max(0, ...seen.map((g) => g.mean)) < 0.02, stands: pops.filter((p) => p.most > Math.max(0.12, usual * 2.2)) };
  }
  return { sheet, check };
})();
