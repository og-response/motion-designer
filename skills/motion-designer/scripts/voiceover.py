import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from sound import audio, mix as mix_tracks, samples

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("MOTION_DESIGNER_HOME", Path.home() / ".cache/motion-designer"))
TTS_PYTHON = Path(os.environ.get("MOTION_DESIGNER_TTS_PYTHON", HOME / "chatterbox/bin/python"))
KOKORO_PYTHON = Path(os.environ.get("MOTION_DESIGNER_KOKORO_PYTHON", HOME / "kokoro/bin/python"))
VOICE_EQ = [["highpass", 85, 0.707, 0], ["peak", 280, 1.1, -2.5], ["peak", 3300, 1.3, 2.5], ["peak", 9500, 1, 1.5]]


def run(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True)


def duration(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def trimmed(src, dst):
    audio("trim", src, dst)
    return dst


def say(text, out, *options):
    run("say", *options, "--file-format=WAVE", "--data-format=LEI16@44100", "-o", out, text)


def longest_gap(path, sr=8000, win=0.02):
    x, n = samples(path, sr), int(sr * win)
    env = [math.sqrt(sum(v * v for v in x[i:i + n]) / n) for i in range(0, len(x) - n, n)]
    peak, gap, best = max(env) or 1, 0, 0
    for e in env:
        gap = gap + 1 if e < peak * 0.02 else 0
        best = max(best, gap)
    return best * win


def level_db(path, windows, sr=8000):
    x = samples(path, sr)
    acc = n = 0
    for a, b in windows:
        seg = x[int(a * sr):int(b * sr)]
        acc += sum(v * v for v in seg)
        n += len(seg)
    return 10 * math.log10(acc / max(n, 1) + 1e-12)


def plain_length(text, tmp, key):
    if not shutil.which("say"):
        return len(text.split()) / 2.6
    say(text, tmp / f"{key}.said.wav", "-r", "172")
    return duration(trimmed(tmp / f"{key}.said.wav", tmp / f"{key}.plain.wav"))


def speak(spec, backend, cache, tmp):
    cache.mkdir(parents=True, exist_ok=True)
    todo = [ln for ln in spec["lines"] if not (cache / f"{ln['id']}.wav").exists()]
    if backend == "say":
        for ln in todo:
            v = spec["voices"].get(ln["voice"], {})
            say(ln["text"], cache / f"{ln['id']}.wav", "-v", v.get("say", "Samantha"), "-r", str(v.get("rate", 172)))
        return
    if not todo:
        return
    jobs = [{**ln, "settings": spec["voices"].get(ln["voice"], {}), "plain": ln["plain"]} for ln in todo]
    (tmp / "lines.json").write_text(json.dumps(jobs))
    if backend == "kokoro":
        if not KOKORO_PYTHON.exists():
            raise SystemExit(f"Kokoro is not set up at {KOKORO_PYTHON}. Ask the user, then run: bash {HERE / 'install.sh'} kokoro "
                             f"(a local Python environment, about 0.6 GB). Or draft with --backend say.")
        subprocess.run([str(KOKORO_PYTHON), str(HERE / "tts_kokoro.py"), str(tmp / "lines.json"), str(cache)], check=True)
        return
    if not TTS_PYTHON.exists():
        raise SystemExit(f"Chatterbox is not set up at {TTS_PYTHON}. Ask the user, then run: bash {HERE / 'install.sh'} chatterbox "
                         f"(a local Python environment, about 4 GB), or choose --backend kokoro. Or draft with --backend say.")
    subprocess.run([str(TTS_PYTHON), str(HERE / "tts_chatterbox.py"), str(tmp / "lines.json"), str(cache)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--backend")
    a = ap.parse_args()
    path = Path(a.script).resolve()
    spec = json.loads(path.read_text())
    base = path.parent
    backend = a.backend or spec.get("backend", "chatterbox")
    fps = spec.get("fps", 60)
    length = spec["frames"] / fps
    mix = {"music_gain": 0.26, "duck_ratio": 2.8, "lufs": -16, **spec.get("mix", {})}
    cache = base / "out/voiceover" / backend
    for v in spec.get("voices", {}).values():
        if v.get("sample") not in (None, "turbo"):
            v["sample"] = str((base / v["sample"]).resolve())

    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        lines = sorted(spec["lines"], key=lambda ln: ln["start"])
        for ln in lines:
            ln["plain"] = plain_length(ln["text"], tmp, ln["id"])
        speak({**spec, "lines": lines}, backend, cache, tmp)

        clips, speech = [], []
        for ln, nxt in zip(lines, [ln["start"] for ln in lines[1:]] + [length]):
            clip = trimmed(cache / f"{ln['id']}.wav", tmp / f"{ln['id']}.wav")
            got = duration(clip)
            assert 0.7 <= got / ln["plain"] <= 1.7, f"{ln['id']} {ln['text']!r}: {got:.2f}s against {ln['plain']:.2f}s read plainly; delete its cached take to speak it again"
            gap = longest_gap(clip)
            assert gap < 0.7, f"{ln['id']} {ln['text']!r}: a {gap:.2f}s gap inside the take; delete it to speak it again"
            limit = ln.get("until", nxt - 0.05)
            if ln.get("until") and ln["start"] + got > limit:
                tempo = got / (limit - ln["start"])
                assert tempo <= 1.2, f"{ln['id']} {ln['text']!r}: {got:.2f}s cannot fit before {limit:.2f}s"
                clip = tmp / f"{ln['id']}.fit.wav"
                audio("stretch", tmp / f"{ln['id']}.wav", clip, f"{tempo:.4f}")
                got = duration(clip)
            assert ln["start"] + got <= limit + 0.01, f"{ln['id']} {ln['text']!r} ends at {ln['start'] + got:.2f}s, past {limit:.2f}s"
            print(f"{ln['start']:6.2f}–{ln['start'] + got:6.2f}s  {ln['voice']:9s} {ln['text']}")
            clips.append((ln["start"], clip))
            speech.append((ln["start"], ln["start"] + got))

        out = base / spec["out"]
        out.parent.mkdir(parents=True, exist_ok=True)
        voice = {"group": "voice", "eq": VOICE_EQ, "comp": {"threshold": -22, "ratio": 3, "attack": 6, "release": 140, "makeup": 3}, "deess": 3}
        duck = {"by": "voice", "threshold": -38, "ratio": mix["duck_ratio"], "attack": 20, "release": 900}
        mix_tracks({"out": [f"{out}.wav", f"{out}.m4a"], "length": length, "lufs": mix["lufs"],
                    "stems": {"voice": str(tmp / "voice.wav"), "music": str(tmp / "music.wav")},
                    "tracks": [{"file": str(clip), "at": start, **voice} for start, clip in clips] +
                              [{"file": spec["music"], "gain": mix["music_gain"], "group": "music", "eq": [["peak", 2600, 1.4, -5]], "duck": duck}]}, base)

        v = level_db(tmp / "voice.wav", speech)
        edges = [0.0] + [x for seg in speech for x in seg] + [length]
        gaps = [(p, q) for p, q in zip(edges[::2], edges[1::2]) if q - p > 1.0]
        between = f"{level_db(tmp / 'music.wav', gaps) - v:.1f} dB against the voice" if gaps else "n/a (no gap over 1 s)"
        print(f"voice {v - level_db(tmp / 'music.wav', speech):.1f} dB above the music while speaking; music between lines {between}")
        print(f"{out}.wav {duration(f'{out}.wav'):.3f}s, {out}.m4a")


if __name__ == "__main__":
    main()
