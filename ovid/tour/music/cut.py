"""Cuts the tour's music out of the whole track, which SOURCE.md says where to
get:  python cut.py TRACK.wav     writes killa-krusher.wav beside this file.
Needs numpy, and ffmpeg for the loudness."""
import pathlib, subprocess, sys, tempfile, wave
import numpy as np

if len(sys.argv) != 2: sys.exit(__doc__)
with wave.open(sys.argv[1]) as w:
    if w.getsampwidth() != 2 or w.getnchannels() != 2: sys.exit("the track has to be 16 bit stereo")
    rate = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(np.float64) / 32768

def many(seconds): return int(round(seconds * rate))
def beat(n): return many(0.0467 + n * 60 / 116)

# The two parts cross in 4 ms, and are done with it before the stroke.
cross, early = many(0.004), many(0.0005)
a, b = x[beat(24):beat(48) - early + cross], x[beat(80) - early:beat(98)]
k = np.linspace(0, 1, cross)[:, None]
y = np.concatenate([a[:-cross], a[-cross:] * (1 - k) + b[:cross] * k, b[cross:]])
first, last = many(0.001), many(1.5 * 60 / 116)
y[:first] *= np.linspace(0, 1, first)[:, None]
y[-last:] *= (np.cos(np.linspace(0, np.pi, last)) * 0.5 + 0.5)[:, None]

to = pathlib.Path(__file__).with_name("killa-krusher.wav")
with tempfile.TemporaryDirectory() as folder:
    raw = pathlib.Path(folder) / "raw.wav"
    with wave.open(str(raw), "wb") as o:
        o.setnchannels(2); o.setsampwidth(2); o.setframerate(rate)
        o.writeframes((np.clip(y * 0.5, -1, 1) * 32767).astype("<i2").tobytes())
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    loud = float([l for l in heard.splitlines() if "I:" in l][-1].split()[1])
    subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-af", f"volume={-11 - loud:.2f}dB,alimiter=limit=0.89:level=false",
                    "-ar", "44100", "-c:a", "pcm_s16le", "-y", to], check=True)
print("wrote", to)
