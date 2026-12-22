// Reads and writes MP4 files: no ffmpeg, no packages.
// A track is { kind: "video"|"audio", entry: Buffer (its stsd entry), timescale, samples: [{ data, dur, cts, key }], width, height, skip }.
// `skip` is how many timescale units of the start a player drops (the AAC encoder's priming).

const u8 = (...v) => Buffer.from(v);
const u16 = (v) => { const b = Buffer.alloc(2); b.writeUInt16BE(v); return b; };
const u32 = (v) => { const b = Buffer.alloc(4); b.writeUInt32BE(v >>> 0); return b; };
const box = (type, ...parts) => {
  const body = Buffer.concat(parts);
  return Buffer.concat([u32(body.length + 8), Buffer.from(type, "latin1"), body]);
};
const full = (type, version, flags, ...parts) => box(type, u32((version << 24) | flags), ...parts);
const table = (rows, width) => {
  const b = Buffer.alloc(rows.length * width * 4);
  rows.forEach((row, i) => row.forEach((v, j) => b.writeInt32BE(v | 0, (i * width + j) * 4)));
  return b;
};
const MATRIX = Buffer.concat([0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000].map(u32));

const colr = () => box("colr", Buffer.from("nclx"), u16(1), u16(1), u16(1), u8(0));

export function videoEntry(codec, description, width, height) {
  const hevc = /^h[ev]/.test(codec);
  const head = Buffer.alloc(78);
  head.writeUInt16BE(1, 6);
  head.writeUInt16BE(width, 24);
  head.writeUInt16BE(height, 26);
  head.writeUInt32BE(0x480000, 28);
  head.writeUInt32BE(0x480000, 32);
  head.writeUInt16BE(1, 40);
  head.writeUInt16BE(24, 74);
  head.writeInt16BE(-1, 76);
  return box(hevc ? "hvc1" : "avc1", head, box(hevc ? "hvcC" : "avcC", description), colr(), box("pasp", u32(1), u32(1)));
}

export function audioEntry(config, rate, channels, bitrate) {
  const head = Buffer.alloc(28);
  head.writeUInt16BE(1, 6);
  head.writeUInt16BE(channels, 16);
  head.writeUInt16BE(16, 18);
  head.writeUInt32BE(rate * 65536, 24);
  const tag = (t, body) => Buffer.concat([u8(t, 0x80, 0x80, 0x80, body.length), body]);
  const decoder = tag(4, Buffer.concat([u8(0x40, 0x15, 0, 0, 0), u32(bitrate), u32(bitrate), tag(5, config)]));
  return box("mp4a", head, full("esds", 0, 0, tag(3, Buffer.concat([u16(1), u8(0), decoder, tag(6, u8(2))]))));
}

const runs = (values) => {
  const out = [];
  for (const v of values) {
    if (out.length && out[out.length - 1][1] === v) out[out.length - 1][0]++;
    else out.push([1, v]);
  }
  return out;
};

export function writeMp4(tracks) {
  const MOVIE = 1000;
  tracks = tracks.filter((t) => t && t.samples.length);
  for (const t of tracks) {
    t.length = t.samples.reduce((s, x) => s + x.dur, 0);
    t.seconds = t.play ?? (t.length - (t.skip || 0)) / t.timescale;
  }
  // Half-second chunks, tracks interleaved, so a player never seeks back and forth.
  const chunks = [];
  tracks.forEach((t, k) => {
    let at = 0, open = null;
    t.samples.forEach((s) => {
      const slot = Math.floor(at / t.timescale / 0.5);
      if (!open || open.slot !== slot) chunks.push((open = { track: k, slot, samples: [] }));
      open.samples.push(s);
      at += s.dur;
    });
  });
  chunks.sort((a, b) => a.slot - b.slot || a.track - b.track);

  const moov = (base) => {
    let at = base;
    const offsets = tracks.map(() => []);
    for (const c of chunks) {
      offsets[c.track].push([at, c.samples.length]);
      for (const s of c.samples) at += s.data.length;
    }
    const seconds = Math.max(...tracks.map((t) => t.seconds));
    const mvhd = full("mvhd", 0, 0, u32(0), u32(0), u32(MOVIE), u32(Math.round(seconds * MOVIE)), u32(0x10000), u16(0x100), Buffer.alloc(10), MATRIX, Buffer.alloc(24), u32(tracks.length + 1));
    return box("moov", mvhd, ...tracks.map((t, k) => {
      const video = t.kind === "video";
      const shown = Math.round(t.seconds * MOVIE);
      const tkhd = full("tkhd", 0, 3, u32(0), u32(0), u32(k + 1), u32(0), u32(shown), Buffer.alloc(8), u16(0), u16(0), u16(video ? 0 : 0x100), u16(0), MATRIX,
        u32((t.width || 0) * 65536), u32((t.height || 0) * 65536));
      const first = t.samples[0].cts || 0;
      const edts = box("edts", full("elst", 0, 0, u32(1), u32(shown), u32((t.skip || 0) + first), u32(0x10000)));
      const key = t.samples.flatMap((s, i) => (s.key ? [[i + 1]] : []));
      const perChunk = [];
      offsets[k].forEach(([, n], i) => { if (!perChunk.length || perChunk[perChunk.length - 1][1] !== n) perChunk.push([i + 1, n, 1]); });
      const durations = runs(t.samples.map((s) => s.dur)), shifts = runs(t.samples.map((s) => s.cts || 0));
      const stbl = box("stbl",
        full("stsd", 0, 0, u32(1), t.entry),
        full("stts", 0, 0, u32(durations.length), table(durations, 2)),
        ...(shifts.some(([, v]) => v) ? [full("ctts", 0, 0, u32(shifts.length), table(shifts, 2))] : []),
        ...(video && key.length < t.samples.length ? [full("stss", 0, 0, u32(key.length), table(key, 1))] : []),
        full("stsc", 0, 0, u32(perChunk.length), table(perChunk, 3)),
        full("stsz", 0, 0, u32(0), u32(t.samples.length), table(t.samples.map((s) => [s.data.length]), 1)),
        full("stco", 0, 0, u32(offsets[k].length), table(offsets[k].map(([o]) => [o]), 1)),
        // Without this mark Apple's players assume 2112 samples of priming on top of the edit list and play 44 ms early.
        ...(video ? [] : [full("sgpd", 1, 0, Buffer.from("roll"), u32(2), u32(1), u16(0xffff)), full("sbgp", 0, 0, Buffer.from("roll"), u32(1), u32(t.samples.length), u32(1))]));
      const media = video ? full("vmhd", 0, 1, Buffer.alloc(8)) : full("smhd", 0, 0, Buffer.alloc(4));
      return box("trak", tkhd, edts, box("mdia",
        full("mdhd", 0, 0, u32(0), u32(0), u32(t.timescale), u32(t.length), u16(0x55c4), u16(0)),
        full("hdlr", 0, 0, u32(0), Buffer.from(video ? "vide" : "soun"), Buffer.alloc(12), Buffer.from("motion-designer\0")),
        box("minf", media, box("dinf", full("dref", 0, 0, u32(1), full("url ", 0, 1))), stbl)));
    }));
  };
  const ftyp = box("ftyp", Buffer.from("isom"), u32(0x200), Buffer.from("isomiso2avc1mp41"));
  const base = ftyp.length + moov(0).length + 8;
  const data = chunks.flatMap((c) => c.samples.map((s) => s.data));
  const size = data.reduce((s, d) => s + d.length, 0);
  if (base + size > 0xffffffff) throw new Error("the film is over 4 GB: lower --quality or render it in parts");
  return Buffer.concat([ftyp, moov(base), u32(size + 8), Buffer.from("mdat"), ...data]);
}

const CONTAINERS = new Set(["moov", "trak", "mdia", "minf", "stbl", "edts"]);

export function readMp4(buf) {
  const walk = (start, end, visit) => {
    for (let at = start; at + 8 <= end;) {
      let size = buf.readUInt32BE(at), head = 8;
      const type = buf.toString("latin1", at + 4, at + 8);
      if (size === 1) { size = Number(buf.readBigUInt64BE(at + 8)); head = 16; }
      if (size === 0) size = end - at;
      if (size < head) break;
      visit(type, at + head, at + size);
      if (CONTAINERS.has(type)) walk(at + head, at + size, visit);
      at += size;
    }
  };
  const tracks = [];
  let t = null, faststart = null, movie = 1000;
  const rows = (at, width) => Array.from({ length: buf.readUInt32BE(at + 4) }, (_, i) =>
    Array.from({ length: width }, (_, j) => buf.readUInt32BE(at + 8 + (i * width + j) * 4)));
  walk(0, buf.length, (type, a, b) => {
    const v1 = buf[a] === 1;
    if (type === "moov") faststart ??= true;
    if (type === "mdat") faststart ??= false;
    if (type === "trak") tracks.push((t = { skip: 0 }));
    else if (type === "tkhd") { t.width = buf.readUInt32BE(b - 8) / 65536; t.height = buf.readUInt32BE(b - 4) / 65536; }
    else if (type === "mdhd") { t.timescale = buf.readUInt32BE(a + (v1 ? 20 : 12)); t.length = v1 ? Number(buf.readBigUInt64BE(a + 24)) : buf.readUInt32BE(a + 16); }
    else if (type === "hdlr" && t) { const k = buf.toString("latin1", a + 8, a + 12); t.kind ??= { vide: "video", soun: "audio" }[k] || k; }
    else if (type === "mvhd") movie = buf.readUInt32BE(a + (v1 ? 20 : 12));
    else if (type === "elst") { t.play = (v1 ? Number(buf.readBigUInt64BE(a + 8)) : buf.readUInt32BE(a + 8)) / movie; const at = a + 8 + (v1 ? 8 : 4); t.skip = Math.max(0, v1 ? Number(buf.readBigInt64BE(at)) : buf.readInt32BE(at)); }
    else if (type === "stsd") { t.entry = buf.subarray(a + 8, a + 8 + buf.readUInt32BE(a + 8)); t.codec = t.entry.toString("latin1", 4, 8); }
    else if (type === "stts") t.stts = rows(a, 2);
    else if (type === "ctts") t.ctts = rows(a, 2).map(([n, v]) => [n, v | 0]);
    else if (type === "stss") t.stss = new Set(rows(a, 1).map(([v]) => v));
    else if (type === "stsc") t.stsc = rows(a, 3);
    else if (type === "stco") t.chunks = rows(a, 1).map(([v]) => v);
    else if (type === "co64") t.chunks = Array.from({ length: buf.readUInt32BE(a + 4) }, (_, i) => Number(buf.readBigUInt64BE(a + 8 + i * 8)));
    else if (type === "stsz") { const same = buf.readUInt32BE(a + 4), n = buf.readUInt32BE(a + 8); t.sizes = Array.from({ length: n }, (_, i) => same || buf.readUInt32BE(a + 12 + i * 4)); }
  });
  for (const k of tracks) {
    if (!k.sizes || !k.chunks) { k.samples = []; continue; }
    const spread = (pairs) => (pairs || []).flatMap(([n, v]) => Array(n).fill(v));
    const durs = spread(k.stts), cts = spread(k.ctts);
    k.samples = [];
    k.chunks.forEach((offset, c) => {
      const per = k.stsc.findLast(([first]) => first <= c + 1)[1];
      for (let i = 0; i < per && k.samples.length < k.sizes.length; i++) {
        const n = k.samples.length, size = k.sizes[n];
        k.samples.push({ data: buf.subarray(offset, offset + size), dur: durs[n], cts: cts[n] || 0, key: !k.stss || k.stss.has(n + 1) });
        offset += size;
      }
    });
    const first = k.samples[0]?.cts || 0;
    k.skip = Math.max(0, k.skip - first);
    k.seconds = k.play || (k.samples.reduce((s, x) => s + x.dur, 0) - k.skip) / k.timescale;
  }
  return { tracks, video: tracks.find((k) => k.kind === "video"), audio: tracks.find((k) => k.kind === "audio"), faststart };
}
