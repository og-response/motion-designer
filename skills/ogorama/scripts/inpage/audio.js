// Runs inside a page: decodes any sound Chrome can play, and encodes AAC.
window.SOUND = (() => {
  const b64 = (bytes) => { let s = ""; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000)); return btoa(s); };
  let held = null;
  async function decode(url, rate) {
    const buf = await (await fetch(url)).arrayBuffer();
    const a = await new OfflineAudioContext(1, 1, rate).decodeAudioData(buf);
    held = Array.from({ length: Math.min(2, a.numberOfChannels) }, (_, c) => a.getChannelData(c));
    return { channels: held.length, length: a.length, rate };
  }
  const read = (channel, from, to) => { const f = held[channel].subarray(from, to); return b64(new Uint8Array(f.buffer, f.byteOffset, f.byteLength)); };
  async function encode(url, bitrate) {
    const rate = new DataView(await (await fetch(url)).arrayBuffer()).getUint32(24, true);
    await decode(url, rate);
    const n = held[0].length, planes = held.length === 2 ? held : [held[0], held[0]], chunks = [];
    let config = null, error = null;
    const coder = new AudioEncoder({ output: (c, m) => { if (m?.decoderConfig?.description) config = b64(new Uint8Array(m.decoderConfig.description)); const d = new Uint8Array(c.byteLength); c.copyTo(d); chunks.push({ data: b64(d), at: c.timestamp }); }, error: (e) => { error = String(e); } });
    const setup = (b) => ({ codec: "mp4a.40.2", sampleRate: rate, numberOfChannels: 2, bitrate: b }), rates = [bitrate, 192000, 160000, 128000].filter((b) => b <= bitrate);      // Windows encodes AAC up to 192 kbit/s, a Mac above that
    let used = null;
    for (const b of rates) if (used === null && (await AudioEncoder.isConfigSupported(setup(b)).catch(() => ({}))).supported) used = b;
    if (used === null) throw new Error("this browser has no AAC encoder: use Google Chrome or Edge");
    coder.configure(setup(used));
    for (let i = 0; i < n; i += 4096) {
      const len = Math.min(4096, n - i), data = new Float32Array(len * 2);
      data.set(planes[0].subarray(i, i + len));
      data.set(planes[1].subarray(i, i + len), len);
      coder.encode(new AudioData({ format: "f32-planar", sampleRate: rate, numberOfFrames: len, numberOfChannels: 2, timestamp: Math.round((i / rate) * 1e6), data }));
    }
    await coder.flush();
    if (error) throw new Error(error);
    return { chunks, config, rate, length: n, bitrate: used };
  }
  return { decode, read, encode };
})();
