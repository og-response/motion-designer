import array
import importlib.util
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ogorama"
SCRIPTS = SKILL / "scripts"
TMP = Path(tempfile.mkdtemp(prefix="ogorama-tests-"))


def run(*args, ok=True, timeout=600):
    # On Windows "bash" alone finds WSL's before Git's.
    args = (shutil.which(args[0]) or args[0], *args[1:])
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    if ok and p.returncode:
        raise AssertionError(f"{' '.join(map(str, args))} exited {p.returncode}\n{p.stdout}\n{p.stderr}")
    return p


def node_eval(code):
    return run("node", "--input-type=module", "-e", code)


def find_chrome():
    if not shutil.which("node"):
        return ""
    return node_eval(f"import {{ CHROME }} from {json.dumps((SCRIPTS / 'cdp.mjs').as_uri())}; console.log(CHROME || '')").stdout.strip()


CHROME = find_chrome()
HAVE_BROWSER = bool(CHROME)
BLOOD_SOUND = bool(shutil.which("node")) and "true" in node_eval(f"import {{ lab }} from {json.dumps((SCRIPTS / 'band.mjs').as_uri())}; console.log(Boolean(lab()))").stdout
HAVE_NUMPY = importlib.util.find_spec("numpy") is not None


def new_film(name, kind="mobile"):
    folder = TMP / name
    run("bash", SCRIPTS / "new_film.sh", folder, kind)
    return folder


def check(page, *extra):
    return run("node", SCRIPTS / "check.mjs", page, *extra, ok=False)


def page_eval(page, expression):
    code = f"""
import {{ openFilm }} from {json.dumps((SCRIPTS / 'cdp.mjs').as_uri())};
const {{ page }} = await openFilm({json.dumps(str(page))});
try {{ console.log(JSON.stringify(await page.evaluate({json.dumps(expression)}))); }} finally {{ await page.close(); }}
"""
    return json.loads(node_eval(code).stdout.strip().splitlines()[-1])


def probe(path):
    """{"video": {...}, "audio": {...}} of an MP4, read by the skill's own reader."""
    return json.loads(run("node", SCRIPTS / "render.mjs", "probe", path, "--json").stdout)


def pixel(path, x, y):
    """One pixel of an 8-bit PNG, unpacked with the standard library."""
    data, at, idat = Path(path).read_bytes(), 8, b""
    while at < len(data):
        n, kind = int.from_bytes(data[at:at + 4], "big"), data[at + 4:at + 8]
        if kind == b"IHDR":
            w, colour = int.from_bytes(data[at + 8:at + 12], "big"), data[at + 17]
        if kind == b"IDAT":
            idat += data[at + 8:at + 8 + n]
        at += n + 12
    c = {2: 3, 6: 4}[colour]
    raw, last = zlib.decompress(idat), bytearray(w * c)
    for r in range(y + 1):
        o = r * (w * c + 1)
        kind, line = raw[o], bytearray(raw[o + 1:o + 1 + w * c])
        for i in range(w * c):
            left, up, diag = line[i - c] if i >= c else 0, last[i], last[i - c] if i >= c else 0
            p = left + up - diag
            near = min((abs(p - left), 0, left), (abs(p - up), 1, up), (abs(p - diag), 2, diag))[2]
            line[i] = (line[i] + [0, left, up, (left + up) // 2, near][kind]) & 255
        last = line
    return tuple(last[x * c:x * c + 3])


def write_png(path, w, h, colour):
    """colour(x, y) -> (r, g, b)"""
    raw = b"".join(b"\0" + bytes(v for x in range(w) for v in colour(x, y)) for y in range(h))
    part = lambda kind, data: len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", w.to_bytes(4, "big") + h.to_bytes(4, "big") + b"\x08\x02\0\0\0") + part(b"IDAT", zlib.compress(raw)) + part(b"IEND", b""))


def png_size(path):
    head = Path(path).read_bytes()[:24]
    assert head[1:4] == b"PNG", path
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def write_wav(path, x, rate=44100, channels=2):
    pcm = array.array("h", (int(max(-1, min(1, v)) * 32767) for v in x for _ in range(channels)))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def tone(path, seconds):
    write_wav(path, [0.12 * math.sin(2 * math.pi * 220 * i / 44100) for i in range(round(seconds * 44100))])


def hiss(path, seconds):
    rnd, low, x = random.Random(3), 0.0, []
    for _ in range(round(seconds * 44100)):
        low = 0.97 * low + 0.03 * rnd.uniform(-1, 1)
        x.append(2 * low)
    write_wav(path, x)


def lufs(path):
    return float(run("node", SCRIPTS / "audio.mjs", "lufs", path).stdout.split()[0])


BPM, OFFSET, SR, BARS = 124.0, 0.37, 22050, 24
LEVEL = {**dict.fromkeys(range(1, 9), 0.22), **dict.fromkeys(range(9, 17), 1.0),
         **dict.fromkeys(range(17, 21), 0.2), **dict.fromkeys(range(21, 25), 1.0)}


def synth_track(path, bpm=BPM):
    beat = 60 / bpm
    x = [0.0] * int((OFFSET + BARS * 4 * beat + 1.0) * SR)
    rnd = random.Random(7)

    def add(t, seconds, fn, gain):
        i0 = int(round(t * SR))
        for i in range(min(int(seconds * SR), len(x) - i0)):
            x[i0 + i] += gain * fn(i / SR)

    kick = lambda s: math.sin(2 * math.pi * (50 * s + 2 * (1 - math.exp(-30 * s)))) * math.exp(-18 * s)
    snare = lambda s: rnd.uniform(-1, 1) * math.exp(-25 * s)
    hat = lambda s: rnd.uniform(-1, 1) * math.exp(-90 * s)
    bass = lambda s: math.sin(2 * math.pi * 55 * s) * min(1.0, s * 40)
    for bar in range(1, BARS + 1):
        g = LEVEL[bar]
        for k in range(4):
            t = OFFSET + ((bar - 1) * 4 + k) * beat
            add(t, 0.25, kick, g)
            add(t, beat * 0.9, bass, 0.35 * g)
            if k in (1, 3):
                add(t, 0.2, snare, 0.5 * g)
            add(t, 0.05, hat, 0.25 * g)
            add(t + beat / 2, 0.05, hat, 0.25 * g)
    peak = max(abs(v) for v in x)
    pcm = array.array("h", (int(v / peak * 26000) for v in x))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def wav_frames(path):
    with wave.open(str(path)) as w:
        return w.getnframes(), w.getframerate()


class Skills(unittest.TestCase):

    @staticmethod
    def frontmatter(path):
        text = path.read_text("utf-8")
        head, body = text.split("---\n", 2)[1:]
        meta = {}
        for line in head.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip().strip('"')
        return meta, body

    def test_every_skill_has_a_name_and_a_description_within_limits(self):
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual([p.parent.name for p in skills], ["ogorama"])
        for path in skills:
            meta, body = self.frontmatter(path)
            self.assertEqual(meta["name"], path.parent.name)
            for line in path.read_text("utf-8").split("---\n", 2)[1].splitlines():
                value = line.partition(": ")[2]
                self.assertTrue(value.startswith('"') or ": " not in value, f"not valid YAML, quote it: {line[:60]}")
            self.assertGreater(len(meta["description"]), 200, path)
            self.assertLessEqual(len(meta["description"]) + len(meta.get("when_to_use", "")), 1536, path)
            self.assertLess(len(body.splitlines()), 500, path)

    def test_links_between_documents_resolve(self):
        slug = lambda heading: re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
        for md in [*ROOT.glob("skills/**/*.md"), ROOT / "README.md"]:
            for target, anchor in re.findall(r"\]\(([^)#\s]+)(?:#([^)]*))?\)", md.read_text("utf-8")):
                if "://" in target:
                    continue
                path = md.parent / target
                self.assertTrue(path.exists(), f"{md.relative_to(ROOT)} links to missing {target}")
                if anchor:
                    headings = {slug(h) for h in re.findall(r"^#+ (.+)$", path.read_text("utf-8"), re.M)}
                    self.assertIn(anchor, headings, f"{md.relative_to(ROOT)} links to missing #{anchor} in {target}")

    def test_scripts_the_skills_call_exist(self):
        named = set()
        for md in ROOT.glob("skills/**/*.md"):
            named |= set(re.findall(r"SKILL_DIR/scripts/([\w.]+)", md.read_text("utf-8")))
        self.assertGreaterEqual(len(named), 10)
        for name in named:
            self.assertTrue((SCRIPTS / name).is_file(), name)

    @unittest.skipUnless(shutil.which("claude"), "needs the claude CLI")
    def test_manifest_validates(self):
        self.assertIn("Validation passed", run("claude", "plugin", "validate", ROOT, "--strict").stdout)


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class Film(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = new_film("film")
        cls.page = cls.dir / "src/index.html"
        tone(cls.dir / "audio/edit.wav", 12)
        run("node", SCRIPTS / "audio.mjs", "convert", cls.dir / "audio/edit.wav", cls.dir / "audio/edit.m4a")

    def test_new_film_lays_out_a_project(self):
        for name in ["index.html", "film.css", "assets.js", "core.js", "fx.js", "look.js", "device.js", "scenes.js", "main.js"]:
            self.assertTrue((self.dir / "src" / name).is_file(), name)
        for name in ["audio", "out", "dist"]:
            self.assertTrue((self.dir / name).is_dir(), name)
        self.assertEqual((self.dir / ".gitignore").read_text("utf-8").split(), ["out/", "audio/source/"])

    def test_new_film_never_overwrites_a_film(self):
        p = run("bash", SCRIPTS / "new_film.sh", self.dir, ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("not overwriting", p.stderr)

    def test_template_passes_every_check(self):
        p = check(self.page)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(p.stdout.count("PASS"), 5, p.stdout)

    def test_video_has_every_frame_the_sound_and_the_same_picture_as_a_still(self):
        out = self.dir / "out/second.mp4"
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--audio", self.dir / "audio/edit.m4a", "--from", 0, "--to", 1)
        s = probe(out)
        self.assertTrue(s["video"]["codec"].startswith("avc1"), s)
        self.assertEqual((s["video"]["width"], s["video"]["height"], s["video"]["frames"]), (1440, 1440, 60))
        self.assertAlmostEqual(s["audio"]["seconds"], 1.0, delta=0.001)
        self.assertGreater(self.likeness(out, 0.5), 32)

    def likeness(self, out, t, **options):
        """PSNR in dB between the rendered file and the film at t, by Chrome's decoder."""
        code = f"""
import {{ studio }} from {json.dumps((SCRIPTS / 'render.mjs').as_uri())};
const {{ page }} = await studio({json.dumps(str(self.page))}, {json.dumps(options)});
try {{ console.log((await page.evaluate(`STUDIO.against("{Path(out).as_uri()}", [{t}], {json.dumps(options)})`)).psnr[0]); }} finally {{ await page.close(); }}
process.exit(0);
"""
        return float(node_eval(code).stdout.strip().splitlines()[-1])

    def test_verify_compares_a_render_with_the_film(self):
        out = self.dir / "out/part.mp4"
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--audio", self.dir / "audio/edit.m4a", "--to", 1)
        p = run("node", SCRIPTS / "render.mjs", "verify", self.page, out, ok=False)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertRegex(p.stdout, r"FAIL  frames 60 \(film \d+\)")
        self.assertIn("PASS  size 1440x1440", p.stdout)
        self.assertIn("info  with sound", p.stdout)

    def test_a_dark_film_keeps_its_colour_and_the_finished_file_shows_itself(self):
        folder = new_film("dark", "blank")
        page, out, picture = folder / "src/index.html", folder / "out/dark.mp4", folder / "out/dark.png"
        scene = """film({ W: 480, H: 480, FPS: 30, BPM: 120, BEATS: 8, loop: false });
function build(stage) { stage.innerHTML = '<div data-k="sky" class="full" style="background:rgb(42,39,41)"></div>'; collect(stage); }
function apply(t) { $.sky.style.opacity = 1 - 0.02 * t; }
function post() { return { grain: 0.04 }; }
"""
        (folder / "src/scenes.js").write_text(scene, "utf-8")
        run("node", SCRIPTS / "render.mjs", "video", page, out, "--cinema")
        self.assertRegex(run("node", SCRIPTS / "render.mjs", "verify", page, out).stdout, r"PASS  the colour of large areas holds \(at most [01]\.\d levels off")
        self.assertIn(str(picture), run("node", SCRIPTS / "render.mjs", "sheet", out, picture, "0,1.5,3").stdout)
        self.assertEqual(png_size(picture)[0], 3 * 660)
        (folder / "src/scenes.js").write_text(scene.replace("42,39,41", "46,38,41"), "utf-8")
        self.assertRegex(run("node", SCRIPTS / "render.mjs", "verify", page, out, ok=False).stdout, r"PASS  frames at .*\nFAIL  the colour of large areas holds .*--cinema")

    def test_supersampled_video_keeps_the_film_size(self):
        out = self.dir / "out/scaled.mp4"
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--scale", 2, "--from", 0.5, "--to", 0.7)
        v = probe(out)["video"]
        self.assertEqual((v["width"], v["height"], v["frames"]), (1440, 1440, 12))

    @unittest.skipIf(os.name == "nt", "the slow Chrome of this test is a shell script")
    def test_a_chrome_slow_to_quit_does_not_fail_the_render(self):
        fake = TMP / "slow-chrome" / Path(CHROME).name
        fake.parent.mkdir()
        fake.write_text("""#!/bin/bash
for a; do case $a in --user-data-dir=*) profile=${a#*=};; esac; done
echo "$profile" >> "${0%/*}/profiles"
mkdir "$profile/held" && touch "$profile/held/file" && chmod 500 "$profile/held"
trap 'kill -KILL $chrome; sleep 1; chmod 700 "$profile/held"; exit' TERM
"$REAL_CHROME" "$@" & chrome=$!
wait $chrome
""", "utf-8")
        fake.chmod(0o755)
        p = subprocess.run(["node", str(SCRIPTS / "render.mjs"), "stills", str(self.page), str(self.dir / "out/slow"), "0.5"],
                           capture_output=True, text=True, timeout=120, env={**os.environ, "CHROME": str(fake), "REAL_CHROME": CHROME})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue((self.dir / "out/slow/t0.500.png").is_file())
        profiles = (fake.parent / "profiles").read_text("utf-8").splitlines()
        self.assertTrue(profiles)
        for profile in profiles:
            self.assertFalse(Path(profile).exists(), f"left behind: {profile}")

    def test_contact_sheet(self):
        out = self.dir / "out/sheet.png"
        run("node", SCRIPTS / "render.mjs", "sheet", self.page, out, 0, 1, 0.5)
        self.assertEqual(png_size(out), (3 * 306, 322))

    def test_phone_sheet_shows_frames_at_phone_width_on_one_readable_page(self):
        out = self.dir / "out/phone.png"
        run("node", SCRIPTS / "render.mjs", "sheet", self.page, out, 0, 1, 0.5, "--phone")
        self.assertEqual(png_size(out), (3 * 366, 360 + 22))

    def test_a_sheet_leaves_out_frames_that_look_like_the_one_before(self):
        printed = run("node", SCRIPTS / "render.mjs", "sheet", self.page, self.dir / "out/fresh.png", 0, 14, 0.25, "--fresh", 3).stdout
        kept, left = map(int, re.search(r"(\d+) tiles; (\d+) left out", printed).groups())
        self.assertEqual(kept + left, 57)
        self.assertGreater(left, 20, printed)

    def test_motion_blur_averages_subframes_the_same_in_video_and_stills(self):
        out = self.dir / "out/blur.mp4"
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--from", 0, "--to", 0.2, "--blur", 4)
        v = probe(out)["video"]
        self.assertEqual((v["width"], v["height"], v["frames"]), (1440, 1440, 12))
        self.assertGreater(self.likeness(out, 0.1, blur=4), 32)

    def test_any_number_of_blur_steps_keeps_the_brightness(self):
        folder = new_film("flat", "blank")
        (folder / "src/scenes.js").write_text("""film({ W: 320, H: 180, FPS: 24, BPM: 120, BEATS: 2, loop: false });
function build(stage) { stage.innerHTML = '<div class="full" style="background:rgb(200,128,40)"></div>'; }
function apply(t) {}
""", "utf-8")
        for steps in (8, 24, 40):
            run("node", SCRIPTS / "render.mjs", "stills", folder / "src/index.html", folder / f"out/{steps}", "0.5", "--final", "--blur", steps)
            got = pixel(folder / f"out/{steps}/t0.500.png", 160, 90)
            self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(got, (200, 128, 40))), (steps, got))

    def test_a_canvas_of_its_own_lies_between_the_layers_of_the_page(self):
        folder = new_film("between", "blank")
        (folder / "src/scenes.js").write_text("""film({ W: 400, H: 200, FPS: 24, BPM: 120, BEATS: 2, loop: false });
let gls;
function build(stage) {
  stage.style.background = "rgb(0,0,200)";
  const canvas = (k) => `<canvas data-own data-k="${k}" width="400" height="200" style="position:absolute;left:0;top:0;width:400px;height:200px"></canvas>`;
  stage.innerHTML = `<div style="position:absolute;left:0;top:0;width:200px;height:200px;background:rgb(200,0,0)"></div>${canvas("low")}
    <div data-k="words" style="position:absolute;left:100px;top:60px;width:200px;height:80px;background:#000;color:#fff;font:700 40px/80px sans-serif;text-align:center">Between</div>${canvas("high")}`;
  gls = ["low", "high"].map((k) => stage.querySelector(`[data-k=${k}]`).getContext("webgl2", { preserveDrawingBuffer: true }));
}
function apply(t) {                             // low: a green band at the top half; high: a yellow one at the right
  gls.forEach((gl, i) => { gl.enable(gl.SCISSOR_TEST); gl.scissor(...(i ? [280, 0, 120, 200] : [0, 100, 400, 100])); gl.clearColor(i, 0.8, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); });
  gls[1].canvas.style.opacity = t < 0.5 ? "1" : "0";
}
""", "utf-8")
        page = folder / "src/index.html"
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out/st", "0.25,0.75")
        early, late = folder / "out/st/t0.250.png", folder / "out/st/t0.750.png"
        for path, x, y, want in ((early, 20, 180, (200, 0, 0)), (early, 240, 180, (0, 0, 200)), (early, 20, 20, (0, 204, 0)),
                                 (early, 110, 70, (0, 0, 0)), (early, 290, 70, (255, 204, 0)), (late, 290, 70, (0, 0, 0)), (late, 390, 180, (0, 0, 200))):
            got = pixel(path, x, y)
            self.assertTrue(all(abs(a - b) <= 3 for a, b in zip(got, want)), (path.name, x, y, got, want))
        p = check(page, "--copy")
        self.assertRegex(p.stdout, r"%  Between", "the words of every layer are still read")
        self.assertRegex(p.stdout, "PASS  frames are the same whatever order")

    def test_layers_around_a_canvas_follow_the_stage_and_come_back_together(self):
        folder = new_film("follow", "blank")
        scenes, page = folder / "src/scenes.js", folder / "src/index.html"
        text = """film({ W: 400, H: 200, FPS: 24, BPM: 120, BEATS: 4, loop: false });
let gl, held;
const at = (x, css, text = "") => `<div style="position:absolute;left:${x}px;top:0;width:100px;height:200px;${css}">${text}</div>`;
function build(stage) {
  held = stage;
  stage.style.top = "0px";
  stage.innerHTML = `${at(0, "background:var(--ink)")}${at(200, "font:700 30px/200px sans-serif;color:#fff", "Under")}<canvas data-own width="200" height="200" style="display:none;position:absolute;left:200px;top:0;width:200px;height:200px"></canvas>${at(100, "background:var(--ink)")}${at(300, "font:700 30px/200px sans-serif;color:#000", "Above")}`;
  gl = stage.querySelector("canvas").getContext("webgl2", { preserveDrawingBuffer: true });
}
function apply(t) {                             // in the second half the canvas appears, the ground and the ink change
  const late = t >= 1;
  held.style.background = late ? "rgb(0,120,0)" : "rgb(0,0,120)";
  held.style.setProperty("--ink", late ? "rgb(200,0,200)" : "rgb(200,0,0)");
  gl.canvas.style.display = late ? "block" : "none";
  gl.clearColor(1, 0.8, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
}
"""
        scenes.write_text(text, "utf-8")
        picture = ((0.5, 20, (200, 0, 0)), (0.5, 120, (200, 0, 0)), (0.5, 205, (0, 0, 120)), (1.5, 20, (200, 0, 200)), (1.5, 120, (200, 0, 200)), (1.5, 205, (255, 204, 0)))

        def right(out):
            run("node", SCRIPTS / "render.mjs", "stills", page, folder / out, "0.5,1.5")
            for t, x, want in picture:
                got = pixel(folder / out / f"t{t:.3f}.png", x, 10)
                self.assertTrue(all(abs(a - b) <= 3 for a, b in zip(got, want)), (out, t, x, got, want))

        right("out/layers")
        said = check(page, "--copy").stdout
        self.assertRegex(said, r"0\.0–1\.0s +[\d.]+%  Under", "words under an opaque canvas are not on screen")
        self.assertNotRegex(said, '"Under" .*(can hardly be seen|melts)')
        self.assertRegex(said, r"%  Above")
        # A Chrome whose drawElementImage fails gets the stage back as it was, and photographs it.
        scenes.write_text("CanvasRenderingContext2D.prototype.drawElementImage = () => { throw new Error('no'); };\n" + text, "utf-8")
        right("out/photographed")
        mounted = page_eval(page, f"(async () => {{ (0, eval)({json.dumps((SCRIPTS / 'inpage/studio.js').read_text('utf-8'))}); await STUDIO.mount(); const s = document.getElementById('stage'); "
                                  "return [STUDIO.direct, document.querySelectorAll('#stage').length, s.style.position, s.style.top, [...s.children].map((e) => e.tagName).join(' ')]; })()")
        self.assertEqual(mounted, [False, 1, "", "0px", "DIV DIV CANVAS DIV DIV"])

    def test_long_contact_sheet_comes_in_pages(self):
        out = self.dir / "out/long.png"
        printed = run("node", SCRIPTS / "render.mjs", "sheet", self.page, out, 0, 2.5, 0.1).stdout
        self.assertEqual(re.findall(r"long-\d\.png", printed), ["long-1.png", "long-2.png"])
        self.assertEqual(png_size(self.dir / "out/long-1.png"), (5 * 306, 4 * 322))
        self.assertIn("tokens to look at", printed)

    def test_single_file_is_self_contained_and_identical(self):
        dist = self.dir / "dist/film.html"
        run(sys.executable, SCRIPTS / "build_single.py", self.page, dist)
        html = dist.read_text("utf-8")
        self.assertIn('src="data:audio/mp4;base64,', html)
        self.assertNotRegex(html, r'<script src=|<link rel="stylesheet"')
        p = check(self.page, "--dist", dist)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("matches the sources", p.stdout)
        silent = self.dir / "dist/film-silent.html"
        run(sys.executable, SCRIPTS / "build_single.py", self.page, silent, "--no-audio")
        self.assertNotIn("data:audio", silent.read_text("utf-8"))
        self.assertIn('<source src="">', silent.read_text("utf-8"))


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class DesktopFilm(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = new_film("desktop", "desktop")
        cls.page = cls.dir / "src/index.html"

    def test_passes_every_check(self):
        p = check(self.page)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(p.stdout.count("PASS"), 5, p.stdout)

    def test_renders_a_second(self):
        out = self.dir / "out/second.mp4"
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--from", 9.5, "--to", 10.5)
        v = probe(out)["video"]
        self.assertEqual((v["width"], v["height"], v["frames"]), (1440, 1440, 60))

    def test_the_story_reaches_every_scene(self):
        got = page_eval(self.page, """(async () => {
            const at = async (t) => { await seek(t); return [$.world.style.visibility !== "hidden", $.palette.style.visibility !== "hidden",
              $.pointer.style.visibility !== "hidden", $.desk.style.visibility !== "hidden", $.lid.style.transform]; };
            return [await at(0), await at(K.palette + 0.4), await at(K.check), await at(K.laptop + 0.8), await at(K.close + 0.2)];
        })()""")
        opening, palette, check_, laptop, closing = got
        self.assertFalse(opening[0], "the world is hidden behind the wordmark at the start")
        self.assertTrue(palette[1], "the palette is up after ⌘K")
        self.assertTrue(check_[2], "the pointer is there to tick the task")
        self.assertTrue(laptop[3], "the desktop shows on the pull-back")
        self.assertIn("rotateX", closing[4], "the lid turns while it closes")
        self.assertEqual(laptop[4], "none", "the open lid has no transform, so it stays crisp")


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class AnyVideo(unittest.TestCase):

    def test_the_starter_passes_wide_and_vertical(self):
        page = new_film("blank", "blank") / "src/index.html"
        for size in [[], ["--size", "1080x1920"]]:
            p = check(page, *size)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(p.stdout.count("PASS"), 4, p.stdout)
            self.assertNotIn("WARN", p.stdout)

    def test_every_join_and_effect_is_a_function_of_time(self):
        folder = new_film("effects", "blank")
        for name in ["scenes.js", "film.css"]:
            shutil.copy(ROOT / "tests/effects" / name, folder / "src" / name)
        p = check(folder / "src/index.html")
        for passed in ["draw without an error", "whatever order", "the loop closes"]:
            self.assertRegex(p.stdout, f"PASS .*{passed}")

    def test_planes_dust_and_the_finish_draw_and_a_bare_edge_is_refused(self):
        folder = new_film("planes", "blank")
        page = folder / "src/index.html"
        scenes = """film({ W: 640, H: 360, FPS: 30, BPM: 120, BEATS: 4, loop: false });
const DOT = "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 9"><rect width="16" height="9" fill="#26a"/></svg>');
function build(stage) { stage.innerHTML = plane("far", DOT, { bleed: 1.1 }) + motesLayer("air"); collect(stage); }
function apply(t) { planes({ far: 1 }, { x: MOVE * t, s: 1 }); motes($.air, t, { n: 20 }); }
function post(t) { return blend({ grain: 0.05 }, { black: prog(t, 1.5, 0.3) }); }
"""
        (folder / "src/scenes.js").write_text(scenes.replace("MOVE", "10"), "utf-8")
        p = check(page, "--quick")
        self.assertNotIn("Error", p.stdout + p.stderr)
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out", "0.5,1.9")
        self.assertGreater(sum(pixel(folder / "out/t0.500.png", 320, 180)), 200)
        self.assertLess(sum(pixel(folder / "out/t1.900.png", 320, 180)), 12)
        (folder / "src/scenes.js").write_text(scenes.replace("MOVE", "90"), "utf-8")
        self.assertIn("give it a bleed of", check(page).stdout)

    def test_motion_blur_never_mixes_two_shots(self):
        folder = new_film("cutblur", "blank")
        page = folder / "src/index.html"
        (folder / "src/scenes.js").write_text("""film({ W: 640, H: 360, BPM: 120, BEATS: 4, loop: false });
function build(stage) { stage.innerHTML = '<div data-k="a" style="position:absolute;inset:0;background:#d02020"></div><div data-k="b" style="position:absolute;inset:0;background:#2020d0"></div>'; collect(stage); }
function apply(t) { show($.b, t >= B(2) - 1e-6 && t < 1.003); }
""", "utf-8")
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out", "0.48333333,0.5,1.0,1.01666667", "--blur", 8)
        red, blue = (208, 32, 32), (32, 32, 208)
        for name, colour in [("t0.483", red), ("t0.500", blue), ("t1.000", blue), ("t1.017", red)]:
            got = pixel(folder / f"out/{name}.png", 320, 180)
            self.assertLess(sum(abs(x - y) for x, y in zip(got, colour)), 12, (name, got))

    def test_grain_does_not_blow_up_the_file(self):
        folder = new_film("grain", "blank")
        page = folder / "src/index.html"
        (folder / "src/scenes.js").write_text("""film({ W: 1280, H: 720, BPM: 120, BEATS: 6, loop: false });
function build(stage) { stage.innerHTML = '<div style="width:1280px;height:720px;background:linear-gradient(90deg,#123,#c84)"></div>'; }
function apply() {}
function post() { return { grain: 0.1 }; }
""", "utf-8")
        run("node", SCRIPTS / "render.mjs", "video", page, folder / "out/a.mp4")
        self.assertLess(probe(folder / "out/a.mp4")["video"]["kbps"], 1280 * 720 * 60 * 0.13 / 1000 * 1.35)

    def test_verify_knows_a_final_render_by_itself(self):
        folder = new_film("final", "blank")
        page, out = folder / "src/index.html", folder / "out/f.mp4"
        (folder / "src/scenes.js").write_text("""film({ W: 960, H: 540, BPM: 120, BEATS: 2, loop: false });
function build(stage) { stage.innerHTML = '<div data-k="b" style="position:absolute;left:0;top:0;width:200px;height:540px;background:repeating-linear-gradient(90deg,#fff 0 20px,#111 20px 40px)"></div>'; collect(stage); }
function apply(t) { setT($.b, `translateX(${(t * 760).toFixed(2)}px)`); }
""", "utf-8")
        run("node", SCRIPTS / "render.mjs", "video", page, out, "--final")
        for more in ([], ["--final"]):
            self.assertNotIn("FAIL", run("node", SCRIPTS / "render.mjs", "verify", page, out, *more).stdout)

    def test_takes_the_sound_off_and_puts_another_on_without_rendering(self):
        folder = new_film("sound", "blank")
        page, out = folder / "src/index.html", folder / "out"
        tone(folder / "audio/a.wav", 1), tone(folder / "audio/b.wav", 3)
        run("node", SCRIPTS / "render.mjs", "video", page, out / "a.mp4", "--to", 1, "--audio", folder / "audio/a.wav")
        run("node", SCRIPTS / "render.mjs", "mute", out / "a.mp4", out / "mute.mp4")
        self.assertNotIn("audio", probe(out / "mute.mp4"))
        run("node", SCRIPTS / "render.mjs", "mux", out / "mute.mp4", folder / "audio/b.wav", out / "b.mp4")
        s = probe(out / "b.mp4")
        self.assertEqual(s["video"]["frames"], 60)
        self.assertAlmostEqual(s["audio"]["seconds"], 1, delta=0.05)

    def test_a_cover_comes_with_its_feed_sizes(self):
        folder = new_film("cover", "cover")
        run("node", SCRIPTS / "render.mjs", "cover", folder / "src/index.html", folder / "out/cover.png")
        self.assertEqual(png_size(folder / "out/cover.png"), (1280, 720))
        self.assertEqual(png_size(folder / "out/cover-feed.png")[0], 616)
        self.assertGreater((folder / "out/cover.jpg").stat().st_size, 5000)

    def test_overlay_is_drawn_over_the_footage(self):
        folder = new_film("overlay", "overlay")
        page = folder / "src/index.html"
        self.assertEqual(check(page).returncode, 0)
        footage = folder / "footage.mp4"
        plain = new_film("footage", "blank")
        (plain / "src/scenes.js").write_text("""film({ W: 640, H: 360, FPS: 30, BPM: 120, BEATS: 6 });
function build(stage) { stage.innerHTML = '<div style="width:640px;height:360px;background:#2060c0"></div>'; }
function apply() {}
""", "utf-8")
        tone(plain / "audio/edit.wav", 3)
        run("node", SCRIPTS / "render.mjs", "video", plain / "src/index.html", footage, "--audio", plain / "audio/edit.wav")
        out = folder / "out/over.mp4"
        run("node", SCRIPTS / "render.mjs", "video", page, out, "--under", footage, "--from", 2, "--to", 2.5)
        s = probe(out)
        self.assertEqual((s["video"]["width"], s["video"]["height"], s["video"]["frames"]), (1920, 1080, 30))
        self.assertIn("audio", s)
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out/st", "2.2", "--under", footage)
        r, g, b = pixel(folder / "out/st/t2.200.png", 1800, 60)
        self.assertLess(abs(r - 32) + abs(g - 96) + abs(b - 192), 24, (r, g, b))


def find_blender():
    if not shutil.which("node"):
        return ""
    return node_eval(f"import {{ findBlender }} from {json.dumps((SCRIPTS / 'blender.mjs').as_uri())}; console.log(findBlender() || '')").stdout.strip()


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class LettersFilm(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = new_film("letters", "letters")
        cls.page = cls.dir / "src/index.html"

    def test_the_starter_passes_every_check(self):
        p = check(self.page)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNotIn("WARN", p.stdout)

    def test_a_render_shared_between_chromes_is_whole(self):
        out = self.dir / "out/shared.mp4"
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--jobs", 2, "--to", 5)
        v = probe(out)["video"]
        self.assertEqual((v["frames"], v["seconds"]), (300, 5))

    @unittest.skipUnless(HAVE_NUMPY and shutil.which("ffmpeg"), "needs ffmpeg and numpy")
    def test_a_copy_is_told_from_another_film(self):
        out, copy, other = (self.dir / "out" / f"{n}.mp4" for n in ["film", "copy", "other"])
        run("node", SCRIPTS / "render.mjs", "video", self.page, out, "--to", 5)
        run("ffmpeg", "-v", "error", "-y", "-i", out, "-vf", "crop=iw*0.88:ih*0.88,hflip,eq=gamma=1.4:saturation=0.3,pad=iw+80:ih*1.3:40:60:gray", "-crf", "30", copy)
        run("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=30:duration=6", other)
        p = run(sys.executable, SCRIPTS / "unique.py", out, copy, other, "--json", self.dir / "out/unique.json", ok=False)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        said = {Path(v["file"]).stem: v for v in json.loads((self.dir / "out/unique.json").read_text())["videos"]}
        self.assertTrue(said["copy"]["copied"] and said["copy"]["mirrored"], p.stdout)
        self.assertFalse(said["other"]["copied"], p.stdout)


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class ShotFrames(unittest.TestCase):
    """Frames of shots that were rendered elsewhere: the cut, the check and the page that plays them."""

    def film(self, name):
        folder = new_film(name, "blender")
        scenes = folder / "src/scenes.js"
        text = scenes.read_text("utf-8").replace('"size": [1920, 1080]', '"size": [320, 180]').replace('[["run", 4], ["hit", 2], ["end", 6]]', '[["a", 1], ["b", 1, 5]]')
        scenes.write_text(re.sub(r"function build[\s\S]*", """function build(stage) { stage.innerHTML = cutLayer(); collect(stage); }
function apply(t) { showCut($.cut, t, CUT); }
""", text), "utf-8")
        return folder

    def frames(self, folder, kind, shot, numbers, colour, size=(320, 180)):
        (folder / kind).mkdir(exist_ok=True)
        for f in numbers:
            write_png(folder / kind / f"{shot}_{f:04d}.png", *size, lambda x, y: colour(f, x, y))

    def test_check_names_what_is_missing_broken_or_odd(self):
        folder = self.film("frames-check")
        p = run("node", SCRIPTS / "blender.mjs", "check", folder, ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("a: 0 of 12 frames", p.stdout)
        self.assertIn("(5, 6, 7", p.stdout)  # b is used from its fifth frame on
        self.frames(folder, "frames", "a", range(12), lambda f, x, y: (240, 240, 240) if f == 6 and x < 60 and y < 60 else (60 + 4 * f, 60, 90))
        self.frames(folder, "frames", "b", range(5, 17), lambda f, x, y: (90, 60 + 4 * f, 60))
        p = run("node", SCRIPTS / "blender.mjs", "check", folder)
        self.assertRegex(p.stdout, r"WARN  a: frames unlike both neighbours: 6 at \d+,\d+\.")
        self.assertNotIn("WARN  b", p.stdout)
        self.assertIn("all 24 frames of the film are there", p.stdout)
        self.frames(folder, "frames", "a", range(12), lambda f, x, y: (240, 240, 240) if f == 6 and x < 60 and y > 290 else (60 + 4 * f, 60, 90), (180, 320))
        x, y = map(int, re.search(r"unlike both neighbours: 6 at (\d+),(\d+)\.", run("node", SCRIPTS / "blender.mjs", "check", folder).stdout).groups())
        self.assertTrue(x < 60 and 285 < y < 320, (x, y))
        (folder / "frames/b_0009.png").write_bytes(b"cut short")
        p = run("node", SCRIPTS / "blender.mjs", "check", folder, ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("broken: 9", p.stdout)

    def test_the_page_plays_each_frame_and_drafts_until_they_are_rendered(self):
        folder = self.film("frames-play")
        page = folder / "src/index.html"
        self.assertIn("no frame a_0000.png", check(page).stdout)
        self.frames(folder, "draft", "a", range(12), lambda f, x, y: (200, 10 * f, 0))
        self.frames(folder, "frames", "b", range(5, 17), lambda f, x, y: (0, 10 * f, 200))
        self.assertIn("all 24 frames draw without an error", check(page).stdout)
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out/st", f"{7 / 24:.3f},{13 / 24:.3f}")
        for name, want in (("t0.292.png", (200, 70, 0)), ("t0.542.png", (0, 60, 200))):
            got = pixel(folder / "out/st" / name, 160, 90)
            self.assertLess(sum(abs(a - b) for a, b in zip(got, want)), 12, (name, got))

    def test_a_shot_melts_into_the_next(self):
        folder = self.film("frames-melt")
        scenes = folder / "src/scenes.js"
        whole = scenes.read_text("utf-8")
        scenes.write_text(whole.replace('["b", 1, 5]', '["b", 1, 5, 4]'), "utf-8")
        self.assertIn("a: 0 of 16 frames", run("node", SCRIPTS / "blender.mjs", "check", folder, ok=False).stdout, "the shot before goes on under it")
        self.frames(folder, "frames", "a", range(16), lambda f, x, y: (200, 0, 0))
        self.frames(folder, "frames", "b", range(5, 17), lambda f, x, y: (0, 0, 200))
        page = folder / "src/index.html"
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out/st", ",".join(f"{f / 24:.3f}" for f in (11, 13, 14, 17)))
        red = [pixel(p, 160, 90)[0] for p in sorted((folder / "out/st").glob("t*.png"))]
        self.assertEqual(len(red), 4)
        self.assertGreater(red[0], 190)
        self.assertTrue(190 > red[1] > red[2] > 20, red)
        self.assertLess(red[3], 10)
        scenes.write_text(whole.replace('["a", 1]', '["a", 1, 0, 4]'), "utf-8")
        self.assertIn("cannot melt in", run("node", SCRIPTS / "blender.mjs", "check", folder, ok=False).stderr)

    def test_words_over_a_draft_are_not_judged_by_its_grey(self):
        folder = self.film("frames-words")
        scenes, page = folder / "src/scenes.js", folder / "src/index.html"
        scenes.write_text(scenes.read_text("utf-8").replace("stage.innerHTML = cutLayer();", """stage.innerHTML = cutLayer() + '<div class="abs t" style="left:40px;top:60px;font-size:40px;color:#fff">Read me</div>';"""), "utf-8")
        for shot, numbers in (("a", range(12)), ("b", range(5, 17))):
            self.frames(folder, "draft", shot, numbers, lambda f, x, y: (225, 225, 225))
        p = check(page)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertRegex(p.stdout, 'WARN  contrast to be measured again .*"Read me"')
        self.assertRegex(p.stdout, r"hard cuts on beats  2\n", "the film says where its shots change, however alike they look")
        whole = scenes.read_text("utf-8")
        scenes.write_text(whole.replace("Read me</div>", """Read me</div><div class="abs" style="left:0;top:110px;width:320px;height:70px;background:#fff"></div><div class="abs t" style="left:40px;top:120px;font-size:40px;color:#fff">On a card</div>"""), "utf-8")
        p = check(page)
        self.assertEqual(p.returncode, 1, "a card of its own does not wait for the frames\n" + p.stdout)
        self.assertRegex(p.stdout, '"On a card" .*(melts into the picture|can hardly be seen)')
        self.assertRegex(p.stdout, 'WARN  contrast to be measured again .*"Read me"')
        scenes.write_text(whole, "utf-8")
        for shot, numbers in (("a", range(12)), ("b", range(5, 17))):
            self.frames(folder, "frames", shot, numbers, lambda f, x, y: (225, 225, 225))
        p = check(page)
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertRegex(p.stdout, '"Read me" .*(melts into the picture|can hardly be seen)')

    def test_a_phone_lies_over_a_shot(self):
        folder = self.film("frames-phone")
        scenes, page = folder / "src/scenes.js", folder / "src/index.html"
        text = scenes.read_text("utf-8").replace("stage.innerHTML = cutLayer();", """stage.innerHTML = cutLayer() + deviceMarkup('<div class="screen" style="background:#00c040"></div>', "18:40");""")
        scenes.write_text(text.replace("showCut($.cut, t, CUT);", "showCut($.cut, t, CUT); placeDevice({ s: 0.2, x: 120, y: 2 }, FULL, 1, 1);"), "utf-8")
        for shot, numbers in (("a", range(12)), ("b", range(5, 17))):
            self.frames(folder, "frames", shot, numbers, lambda f, x, y: (90, 20 + 4 * f, 200))
        p = check(page)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(page_eval(page, "$.devClock.textContent"), "18:40")
        run("node", SCRIPTS / "render.mjs", "stills", page, folder / "out/st", "0.25")
        inside, beside = (pixel(folder / "out/st/t0.250.png", x, 90) for x in (160, 30))
        self.assertLess(sum(abs(a - b) for a, b in zip(inside, (0, 192, 64))), 12, inside)
        self.assertLess(sum(abs(a - b) for a, b in zip(beside, (90, 44, 200))), 12, beside)

    def test_the_joint_of_a_loop_made_of_frames(self):
        folder = self.film("frames-loop")
        scenes = folder / "src/scenes.js"
        text = scenes.read_text("utf-8")
        scenes.write_text(re.sub(r"film\(\{.*\}\);", "film({ W: CUT.size[0], H: CUT.size[1], FPS: CUT.fps, BPM: CUT.bpm, BEATS: cutBeats(CUT), loop: true });", text), "utf-8")
        self.frames(folder, "frames", "a", range(12), lambda f, x, y: (60 + 6 * f, 60, 90))
        self.frames(folder, "frames", "b", range(5, 17), lambda f, x, y: (60 + 6 * (16 - f), 60, 90))
        self.assertIn("PASS  the loop closes: the last frame runs on into the first", check(folder / "src/index.html").stdout)
        self.frames(folder, "frames", "b", range(5, 17), lambda f, x, y: (132 + 4 * (f - 5), 60, 90))
        self.assertIn("FAIL  the loop closes", check(folder / "src/index.html").stdout)

    def test_says_what_is_wrong_with_a_cut(self):
        folder = self.film("frames-cut")
        self.assertIn("the cut has no shot c; it has a, b", run("node", SCRIPTS / "blender.mjs", "render", folder, "c", ok=False).stderr)
        scenes = folder / "src/scenes.js"
        scenes.write_text(scenes.read_text("utf-8").replace('"fps": 24', "fps: 24"), "utf-8")
        self.assertIn("plain JSON", run("node", SCRIPTS / "blender.mjs", "check", folder, ok=False).stderr)


class PhotorealKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = new_film("wood", "photoreal")

    def test_the_kit_is_whole_and_every_file_parses(self):
        files = sorted(self.folder.rglob("*.py"))
        self.assertGreater(len(files), 15)
        for file in files:
            compile(file.read_text("utf-8"), str(file), "exec")
        run("bash", "-n", self.folder / "film.sh")
        run("bash", "-n", self.folder / "night/film.sh")
        run("bash", "-n", self.folder / "day/film.sh")
        run("bash", "-n", self.folder / "watch/film.sh")
        run("bash", "-n", self.folder / "coffee/film.sh")
        for made in ["frames/", "cache/", "out/", "assets/"]:
            self.assertIn(made, (self.folder / ".gitignore").read_text("utf-8"))

    def test_the_guide_names_only_commands_the_kit_has(self):
        guide = (SKILL / "reference/photoreal.md").read_text("utf-8")
        parts = re.split(r"(?m)^## ", guide)
        own = {name: next(part for part in parts if part.startswith(name.capitalize())) for name in ["night", "day", "watch", "coffee"]}
        texts = [(guide.replace(own["night"], "").replace(own["day"], "").replace(own["watch"], "").replace(own["coffee"], ""), "film.sh")]
        texts += [(text.replace(f"film.sh {name}", ""), f"{name}/film.sh") for name, text in own.items()]
        for text, file in texts:
            kit = (self.folder / file).read_text("utf-8")
            for command in set(re.findall(r"(?<!new_)film\.sh ([a-z]+)", text)):
                self.assertRegex(kit, rf"(?m)^  {command}\)", command)

    @unittest.skipUnless(HAVE_NUMPY, "needs numpy")
    def test_the_day_follows_the_sun_and_ends_where_it_began(self):
        folder = new_film("day", "photoreal")
        run("bash", folder / "film.sh", "day")
        for part in ["surf", "mats", "look", "nature", "day", "place", "shoot", "check"]:
            self.assertTrue((folder / f"src/{part}.py").exists(), part)
        code = "import sys; sys.path.insert(0, sys.argv[1]); from day import *; " \
            "print(json.dumps([sun(12)[1], sun(0)[1], hour(BEATS - 1e-6) - 24 - hour(0), [lamp(r, 17.5) for r in ON], [lamp(r, 0) for r in ON]]))"
        noon, midnight, seam, lit, dark = json.loads(run(sys.executable, "-B", "-c", "import json; " + code, folder / "src").stdout)
        self.assertAlmostEqual(noon, 90 - 52 + 12, delta=.1)
        self.assertLess(midnight, -18)
        self.assertAlmostEqual(seam, 0, places=3)
        self.assertEqual(lit, [1] * 6)
        self.assertEqual(dark, [0] * 6)

    @unittest.skipUnless(HAVE_NUMPY, "needs numpy")
    def test_the_watch_lets_one_tooth_go_at_a_time_and_keeps_time(self):
        folder = new_film("watch", "photoreal")
        run("bash", folder / "film.sh", "watch")
        for part in ["surf", "mats", "look", "clock", "escape", "shapes", "watch", "shoot", "sound", "check"]:
            self.assertTrue((folder / f"src/{part}.py").exists(), part)
        (folder / "cache").mkdir(exist_ok=True)
        said = run(sys.executable, "-B", folder / "src/escape.py", folder / "cache/escape.npz").stdout
        for turn in re.search(r"tock ([\d.-]+) ([\d.-]+) degrees", said).groups():
            self.assertAlmostEqual(float(turn), 12, delta=.1)
        code = "import json, sys; sys.path.insert(0, sys.argv[1]); from clock import *; a, b = turns(10.05), turns(70.05); " \
            "print(json.dumps([(b[k] - a[k]) / TAU for k in ['escape', 'fourth', 'centre']]))"
        escape, fourth, centre = json.loads(run(sys.executable, "-B", "-c", code, folder / "src").stdout)
        self.assertAlmostEqual(escape, -10, places=2)
        self.assertAlmostEqual(fourth, 1, places=3)
        self.assertAlmostEqual(centre, 1 / 60, places=4)

    @unittest.skipUnless(HAVE_NUMPY and find_blender(), "needs numpy and Blender")
    def test_the_coffee_fills_by_volume_and_its_rings_die_out(self):
        folder = new_film("coffee", "photoreal")
        run("bash", folder / "film.sh", "coffee")
        for part in ["surf", "mats", "bars", "film", "crema", "kitchen", "beans", "air", "vdb", "liquid", "shoot", "sound", "check"]:
            self.assertTrue((folder / f"src/{part}.py").exists(), part)
        probe = folder / "probe.py"
        probe.write_text("""import sys; sys.path.insert(0, sys.argv[-1])
import json, liquid as q; from bars import *
far = np.linspace(0, 2.2, 400); tall = lambda t: float(np.abs(q.waves(far, t)).max())
fall = [dict(i=np.arange(200.), x=np.zeros(200), y=np.zeros(200), q=np.ones(200), h=np.full(200, .4))]; q.D.update(fps=60, tracks=fall)
z, x, y, r, *_ = q.falls(3., 14.)[0][0]; at = lambda d: float(np.interp(d, z, r))
print('SAID', json.dumps([N, [shot(k * BAR)[1] for k in range(BARS)], [q.level(v) for v in (5, 10, 20, 40)], [tall(t) for t in (0, .03, .1, .4)], [at(2), at(6), at(12)]]))
""", "utf-8")
        said = run(find_blender(), "-b", "--factory-startup", "-P", probe, "--", folder / "src").stdout
        frames, shots, levels, tall, radius = json.loads(re.search(r"SAID (.*)", said)[1])
        self.assertEqual((frames, len(set(shots))), (540, 9))
        rise = [b - a for a, b in zip(levels, levels[1:])]
        self.assertTrue(0 < rise[0] < rise[1] < rise[2], levels)
        self.assertEqual(tall[0], 0)
        self.assertTrue(tall[1] > tall[2] > tall[3], tall)
        self.assertTrue(radius[0] > radius[1] > radius[2] > 0, radius)

    @unittest.skipUnless(HAVE_NUMPY and find_blender(), "needs numpy and Blender")
    def test_the_night_replaces_the_drive_and_its_flight_is_smooth(self):
        folder = new_film("night", "photoreal")
        run("bash", folder / "film.sh", "night")
        self.assertIn("station.py", (folder / "film.sh").read_text("utf-8"))
        for part in ["coupe", "racer", "surf", "look", "mats", "station", "fly", "beat"]:
            self.assertTrue((folder / f"src/{part}.py").exists(), part)
        said = run(sys.executable, "-B", folder / "src/fly.py").stdout
        self.assertLess(int(re.search(r"TURN (\d+)", said)[1]), 30)
        self.assertEqual(float(re.search(r"SEAM ([\d.]+)", said)[1]), 0)


HAVE_VFX = HAVE_NUMPY and all(importlib.util.find_spec(m) for m in ["cv2", "scipy", "PIL"]) and shutil.which("ffmpeg")


class VfxKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = new_film("vfx", "vfx")

    def test_the_kit_is_whole_and_every_file_parses(self):
        files = sorted(self.folder.rglob("*.py"))
        self.assertGreater(len(files), 10)
        for file in files:
            compile(file.read_text("utf-8"), str(file), "exec")
        run("bash", "-n", self.folder / "film.sh")
        ignored = (self.folder / ".gitignore").read_text("utf-8")
        for made in ["plate/", "frames/", "cache/", "out/"]:
            self.assertIn(made, ignored, "the user's clip must never be committed by accident")
        subprocess.run(["git", "init", "-q", str(self.folder)], check=True)
        clips = ["clip.mov", "IMG_1.MOV", "take.mp4", "plate/0001.png"]
        found = subprocess.run(["git", "check-ignore", *clips], cwd=self.folder, capture_output=True, text=True).stdout.split()
        self.assertEqual(found, clips)

    def test_the_guide_names_only_commands_and_files_the_kit_has(self):
        guide = (SKILL / "reference/vfx.md").read_text("utf-8")
        kit = (self.folder / "film.sh").read_text("utf-8")
        for command in set(re.findall(r"(?<!new_)film\.sh ([a-z]+)", guide)):
            self.assertRegex(kit, rf"(?m)^  {command}\)", command)
        for file in set(re.findall(r"`(\w+\.py)`", guide)):
            self.assertTrue((self.folder / "src" / file).exists(), file)

    @unittest.skipUnless(HAVE_VFX, "needs ffmpeg, numpy, opencv, scipy and pillow")
    def test_the_track_finds_the_planes_and_the_old_picture_goes(self):
        folder = new_film("vfxrun", "vfx")
        run("bash", folder / "film.sh", "sample")
        run("bash", folder / "film.sh", "track")
        run("bash", folder / "film.sh", "look", "1,62")
        code = """import cv2, json, numpy as np
a, b = np.load("cache/track.npz"), np.load("cache/truth.npz"); worst = {}
for k in a.files:
    q = b[k]; seen = ((q > 0) & (q < [1080, 1920])).all(2); worst[k] = float(np.linalg.norm(a[k] - q, axis=2)[seen].max())
old, new = cv2.imread("plate/0062.png").astype(float), cv2.imread("frames/0062.png").astype(float); change = np.abs(old - new).mean(2)
print(json.dumps([worst, change[650:1150, 500:1000].mean(), cv2.imread("frames/0001.png").shape]))"""
        worst, change, shape = json.loads(subprocess.run([sys.executable, "-B", "-c", code], cwd=folder, capture_output=True, text=True, check=True).stdout)
        self.assertLess(max(worst.values()), 9, worst)
        self.assertGreater(change, 15)
        self.assertEqual(shape, [1920, 1080, 3])
        code = """import json, shot as S, comp as C, numpy as np
x, y = np.int32(C.P.quad(C.PIC, 62).mean(0)); S.FRONT = [[[x - 90, y - 90], [x + 90, y - 90], [x + 90, y + 90], [x - 90, y + 90]]]
kept = np.abs(C.frame(62)[y - 40:y + 40, x - 40:x + 40].astype(float) - C.raw(62)[y - 40:y + 40, x - 40:x + 40]).mean()
C.light = lambda f, p: None; C.LAST_LIGHT = None; C.frame(62); print(json.dumps(kept))"""
        p = subprocess.run([sys.executable, "-B", "-c", code], cwd=folder, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "src"})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertLess(json.loads(p.stdout), 12, "what stands in front of the picture stays")
        (folder / "cache/room.wav").write_bytes(b"the clip before")
        run("bash", folder / "film.sh", "take", "cache/sample.mp4")     # it has no sound
        self.assertFalse((folder / "cache/room.wav").exists(), "the sound of the clip before this one")


# A take with a known camera, drawn without Blender: a patterned ground, a far wall, a hand that walks sideways.
GIANT_TAKE = """import json, os, sys; sys.path.insert(0, "src")
import cv2, numpy as np, shot as S
R = np.random.default_rng(2); n = 1024; tex = sum(cv2.resize(R.random((k, k), np.float32), (n, n), interpolation=cv2.INTER_CUBIC) * g for k, g in ((16, .3), (64, .3), (200, .25), (512, .2))); tex = np.clip(tex * 255, 0, 255)
lens = S.LENS * 1.03; mid = np.array([S.W, S.H]) / 2; view = []; os.makedirs("plate", exist_ok=True); os.makedirs("cache", exist_ok=True); v, u = np.mgrid[:S.H, :S.W] + .5; ray = np.stack([(u - mid[0]) / lens, (v - mid[1]) / lens, u * 0 + 1], -1)
for f in range(S.LAST):
    t = f / S.LAST; a, b, c = .08 * t + .004 * np.sin(f * .7), -.16 + .004 * np.sin(f * .9), .006 * np.sin(f * .5); C = np.array([-3 + 6 * t, .6 * t, S.HEIGHT + .05 * np.sin(f * .4)])
    Z = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)]); X = np.cross(Z, [0, 0, 1]); X /= np.linalg.norm(X); Y = np.cross(Z, X); X, Y = X * np.cos(c) + Y * np.sin(c), Y * np.cos(c) - X * np.sin(c); M = np.stack([X, Y, Z]); d = ray @ M
    far = (58 - C[1]) / np.maximum(d[..., 1], 1e-6); g = np.where(d[..., 2] < 0, -C[2] / np.minimum(d[..., 2], -1e-6), 1e9); wall = far < g; s = np.where(wall, far, g); p = C + d * s[..., None]
    x = np.where(wall, p[..., 0] * 22, p[..., 0] * 40) % n; y = np.where(wall, p[..., 2] * 22, p[..., 1] * 40) % n; im = cv2.remap(tex, np.float32(x), np.float32(y), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); cv2.imwrite(f"plate/{f + 1:04d}.png", cv2.cvtColor(np.uint8(np.clip(im * .7 + 50 + R.normal(0, 1.5, im.shape), 0, 255)), cv2.COLOR_GRAY2BGR))
    V = np.eye(4); flip = np.diag([1, -1, -1.]); V[:3, :3] = flip @ M; V[:3, 3] = -flip @ M @ C; view.append(V.tolist())
json.dump(dict(lens=lens, view=view), open("cache/truth.json", "w"))"""


class GiantKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = new_film("giant", "giant")

    def code(self, text, **more):
        p = subprocess.run([sys.executable, "-B", "-c", text], cwd=self.folder, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "src", "PYTHONUTF8": "1", **more})
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def small(self):
        shot = self.folder / "src/shot.py"
        if "W, H = 540, 960" not in shot.read_text("utf-8"):
            shot.write_text(shot.read_text("utf-8") + "\nW, H = 540, 960; LAST = 60; LENS = 700.; GROUND = dict(at=30, area=[(30, 560), (510, 560), (530, 940), (10, 940)]); BURST = (270, 640); WHITE = (30, 270, 850)\n", "utf-8")

    def test_the_kit_is_whole_and_every_file_parses(self):
        files = sorted(self.folder.rglob("*.py"))
        self.assertGreater(len(files), 15)
        for file in files:
            compile(file.read_text("utf-8"), str(file), "exec")
        run("bash", "-n", self.folder / "film.sh")
        subprocess.run(["git", "init", "-q", str(self.folder)], check=True)
        clips = ["clip.mov", "IMG_1.MOV", "take.mp4", "plate/0001.png", "cg/0001.exr", "layers/ice/0001.exr"]
        found = subprocess.run(["git", "check-ignore", *clips], cwd=self.folder, capture_output=True, text=True).stdout.split()
        self.assertEqual(found, clips, "the user's clip must never be committed by accident")

    def test_the_guide_names_only_commands_and_files_the_kit_has(self):
        guide = (SKILL / "reference/giant.md").read_text("utf-8")
        kit = (self.folder / "film.sh").read_text("utf-8")
        for command in set(re.findall(r"(?<!new_)film\.sh ([a-z]+)", guide)):
            self.assertRegex(kit, rf"(?m)^  {command}\)", command)
        for file in set(re.findall(r"`(\w+\.py)`", guide)):
            self.assertTrue((self.folder / "src" / file).exists(), file)

    @unittest.skipUnless(HAVE_VFX, "needs ffmpeg, numpy, opencv, scipy and pillow")
    def test_the_camera_is_found_from_the_picture_alone(self):
        self.small()
        self.code(GIANT_TAKE)
        self.code("import solve; solve.main()")
        found = json.loads(self.code("import json, solve; print(json.dumps(solve.check()))").splitlines()[-1])
        self.assertLess(found["off"], 2, found)
        self.assertLess(found["slide"], 1.5, found)
        self.assertLess(found["shake"], .6, found)

    @unittest.skipUnless(HAVE_VFX, "needs ffmpeg, numpy, opencv, scipy and pillow")
    def test_the_ice_breaks_as_solid_bodies_do(self):
        self.small()
        said = self.code("import runpy, shot; shot.LAST = 156; runpy.run_module('rig', run_name='__main__')")
        for fault in ("JUMPS", "SHORT"):
            self.assertNotIn(fault, said)
        self.code("import runpy; runpy.run_module('rig', run_name='__main__')")
        self.code("import ice; ice.main()")
        told = json.loads(self.code("""import json, numpy as np, ice, shot as S
d, i = np.load("cache/fall.npz"), np.load("cache/ice.npz"); x, first = d["x"].astype(float), S.BLOWS[0][0]; v = np.linalg.norm(np.diff(x, axis=0), axis=2) * S.FPS
a, b, ra, rb = ice.limbs(); limb = max(np.linalg.norm(np.diff(k, axis=0), axis=2).max() * S.FPS for k in (a, b))
area = sum(abs(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1))) / 2 * np.ptp(z) for r, z in zip(np.split(i["ring"], i["start"][1:-1]), i["deep"])); hole = (i["away"] < 0).sum() * ice.CELL ** 2 * ice.T
print(json.dumps(dict(still=float(np.abs(x[:first - 1] - d["com"]).max()), fast=float(v.max() / limb), whole=float(area / hole), up=float(x[-1, :, 2].max()), fine=bool(np.isfinite(x).all()))))""").splitlines()[-1])
        self.assertTrue(told["fine"])
        self.assertLess(told["still"], 1e-3, "nothing moves before the first blow")
        self.assertLess(told["fast"], 1.1, "ice cannot be faster than what threw it")
        self.assertAlmostEqual(told["whole"], 1, delta=.03, msg="the pieces fill the hole, no more and no less")
        self.assertGreater(told["up"], .3, "and it is thrown up")

    @unittest.skipUnless(HAVE_VFX and find_blender(), "needs Blender and what the vfx kit needs")
    def test_from_a_take_to_a_finished_frame(self):
        self.small()
        self.code(GIANT_TAKE)
        for step in (["solve"], ["move"], ["look", "10,56"]):
            run("bash", self.folder / "film.sh", *step)
        before, after = json.loads(self.code("""import comp, cv2, json, numpy as np; comp.S.SHAKE = 0
print(json.dumps([float(np.abs(comp.frame(f).astype(float) - cv2.imread(f"plate/{f:04d}.png")).mean()) for f in (10, 56)]))"""))
        self.assertLess(before, 1.5, "before the first blow the clip is as it was")
        self.assertGreater(after, 4, "then the ice is open")


@unittest.skipUnless(HAVE_BROWSER and find_blender(), "needs Blender, Node 22+ and Chrome")
class BlenderFilm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = new_film("dominoes", "blender")

    def test_the_sample_drafts_and_passes_every_check(self):
        run("node", SCRIPTS / "blender.mjs", "draft", self.folder)
        self.assertEqual(len(list((self.folder / "draft").glob("*_*.png"))), 144)
        p = check(self.folder / "src/index.html")
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_a_lit_frame_and_a_render_that_goes_on(self):
        p = run("node", SCRIPTS / "blender.mjs", "try", self.folder, "hit", "3,9", "--scale", 20, "--spp", 4)
        self.assertIn("2 of 24 frames", p.stdout)
        self.assertGreater(png_size(self.folder / "out/try-hit.png")[0], 1000)
        scenes = self.folder / "src/scenes.js"
        whole = scenes.read_text("utf-8")
        self.addCleanup(scenes.write_text, whole)
        scenes.write_text(whole.replace('["hit", 2]', '["hit", 0.25]'), "utf-8")
        run("node", SCRIPTS / "blender.mjs", "render", self.folder, "hit", "--scale", 10, "--spp", 1)
        self.assertIn("nothing to do", run("node", SCRIPTS / "blender.mjs", "render", self.folder, "hit").stdout)
        self.assertEqual(png_size(self.folder / "frames/hit_0000.png"), (192, 108))

    def test_people_smoke_sparks_and_cloth(self):
        folder = new_film("kit", "blender")
        scenes = folder / "src/scenes.js"
        scenes.write_text(scenes.read_text("utf-8").replace('[["run", 4], ["hit", 2], ["end", 6]]', '[["all", 2]]'), "utf-8")
        (folder / "src/blender/shots.py").write_text("""from kit import *
import people as P

@shot(fstop=5.6)
def all(n):
    sky(); lamp((-6, 8, 7), (0, 0, 1), 4, 1800); mat("floor", (.03, .03, .034), .35, bump=.15); box("floor", (30, 30, .1), "floor", (0, 0, -.05))
    m = P.Man("m", "marshal", at(0, 0, 0, -90), back="SAFETY"); P.cheer(m, 0, 1); m.bake(0, n); fl = flag("f", .9, .6, ((1, .6, 0), (0, 0, 0)), chequer=True); fl.parent = m.palm["r"]
    w = P.Man("w", "fan", lambda t: at(-3 + 4.5 * t, 2)); P.run(w, 0, 1); w.bake(0, n)
    sparks("s", lambda t, r: ((1, 0, 1), (r.gauss(0, 3), 0, 4)), [(0, .5)], 30, n)
    smoke("d", (1, -1, 0), (3, 1, 2), [dict(at=lambda t: Vector((2, 0, .4)))], n, res=24)
    return lambda t: dict(at=(0, -6, 1.4), to=(0, 0, 1), lens=35, shake=.4)
""", "utf-8")
        p = run("node", SCRIPTS / "blender.mjs", "try", folder, "all", "0,20", "--scale", 20, "--spp", 4)
        self.assertIn("smoke d: 25 frames baked", p.stdout)
        (folder / "src/blender/shots.py").write_text("from kit import *\n@shot()\ndef all(n): return nothing\n", "utf-8")
        p = run("node", SCRIPTS / "blender.mjs", "try", folder, "all", "0", ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("name 'nothing' is not defined", p.stderr)


@unittest.skipUnless(HAVE_BROWSER and find_blender(), "needs Blender, Node 22+ and Chrome")
class Reel(unittest.TestCase):
    """The cinematic starter: its models, its worlds, its sound."""

    @classmethod
    def setUpClass(cls):
        cls.folder = new_film("reel", "reel")

    def test_its_picture_and_its_sound(self):
        p = run("node", SCRIPTS / "blender.mjs", "try", self.folder, "chase", "60,440", "--scale", 15, "--spp", 2, timeout=600)
        self.assertIn("2 of 490 frames", p.stdout)
        a, b = (sorted((self.folder / "cache/try/chase").glob(f"*{f}*.png"))[0] for f in ("0060", "0440"))
        w, h = png_size(a)
        sky, ground = pixel(a, w // 4, int(h * .42)), pixel(a, w // 4, int(h * .9))
        self.assertGreater(sum(sky), 4 * sum(ground), "after sunset the ground is far darker than the sky above it")
        self.assertLess(max(sky) - min(sky), 110, "and its colours are quiet")
        self.assertGreater(sum(pixel(a, w // 2, int(h * .25))) - sum(pixel(b, int(w * .55), int(h * .25))), 60, "something huge stands against the sky")
        self.assertRegex(run("node", SCRIPTS / "blender.mjs", "sound", self.folder, timeout=600).stdout, r"sound 16\.000s: peak 0\.\d+, joint 0\.0")
        self.assertEqual(wav_frames(self.folder / "audio/mix.wav"), (16 * 44100, 44100))

    def test_the_street(self):
        folder = new_film("street", "street")
        p = run("node", SCRIPTS / "blender.mjs", "try", folder, "street", "12,200", "--scale", 15, "--spp", 2, timeout=600)
        self.assertIn("2 of 288 frames", p.stdout)
        a, b = (sorted((folder / "cache/try/street").glob(f"*{f}*.png"))[0] for f in ("0012", "0200"))
        w, h = png_size(a)
        warmth = lambda p: sum(c[0] - c[2] for c in (pixel(p, int(w * x / 100), int(h * y / 100)) for x in range(35, 66, 5) for y in range(5, 40, 5))) / 49
        self.assertGreater(warmth(b), warmth(a) + 4, "the lamps light a belly where the cold sky was")
        self.assertRegex(run("node", SCRIPTS / "blender.mjs", "sound", folder, timeout=600).stdout, r"sound 12\.000s: peak 0\.\d+, joint 0\.0")

    def test_finish_makes_the_file_and_stops_early_when_something_is_wrong(self):
        folder = new_film("finish", "reel")
        scenes, sound = folder / "src/scenes.js", folder / "src/blender/sound.py"
        s = re.sub(r'"shots": \[.*\]\n', '"shots": [["ball", 1]]\n', scenes.read_text("utf-8"))
        self.assertIn("loop: true", s)
        scenes.write_text(s.replace("loop: true", "loop: false"), "utf-8")
        (folder / "src/blender/shots.py").write_text("""from kit import *
from desert import Desert
@shot(grade="dusk")
def ball(n):
    Desert(n); bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 6, 2)); return lambda t: dict(at=(t, -8, 1.6), to=(0, 6, 2), lens=30)
""", "utf-8")
        sound.write_text("from foley import *\ndef make(s): s.engin(10)\n", "utf-8")
        p = run("node", SCRIPTS / "blender.mjs", "finish", folder, "ball", "--scale", 20, "--spp", 2, ok=False, timeout=600)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("engin", p.stdout + p.stderr)
        self.assertFalse(list(folder.glob("frames/*.png")), "no hour of rendering for a film whose sound cannot be made")
        sound.write_text("from foley import *\ndef make(s): s.wind()\n", "utf-8")
        p = run("node", SCRIPTS / "blender.mjs", "finish", folder, "ball", "--scale", 20, "--spp", 2, timeout=600)
        self.assertNotIn("FAIL", p.stdout)
        self.assertEqual((probe(folder / "out/ball.mp4")["video"]["width"], png_size(folder / "out/ball.png")[0] > 1000), (1080, True), p.stdout)

    def test_a_sheet_of_a_model(self):
        p = run("node", SCRIPTS / "blender.mjs", "model", self.folder, "shark", timeout=600)
        self.assertIn("shark", p.stdout)
        self.assertGreater(png_size(next((self.folder / "out").glob("*shark*.png")))[0], 1000)

    def test_every_world_at_its_hours(self):
        folder = new_film("worlds", "reel")
        shots = [("sand", "Desert", "day"), ("sea", "Sea", "afterglow"), ("night", "Sea", "night"), ("street", "City", "dusk")]
        scenes = folder / "src/scenes.js"
        scenes.write_text(re.sub(r'"shots": \[.*\]\n', '"shots": ' + json.dumps([[name, 1] for name, _, _ in shots]) + "\n", scenes.read_text("utf-8")), "utf-8")
        (folder / "src/blender/shots.py").write_text("from kit import *\nfrom desert import Desert\nfrom sea import Sea\nfrom city import City, Rain\n" + "".join(f"""
@shot(grade="dusk")
def {name}(n):
    {world}(n, run=lambda t: 5 * t, hour="{hour}"); cam = lambda t: dict(at=(0, -8, 1.6), to=(0, 6, 2), lens=30)
    {'Rain(n, eye=lambda t: cam(t)["at"])' if world == "City" else "pass"}
    return cam
""" for name, world, hour in shots), "utf-8")
        for name, _, _ in shots:
            self.assertIn("1 of", run("node", SCRIPTS / "blender.mjs", "try", folder, name, "3", "--scale", 15, "--spp", 2, timeout=600).stdout)


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class StoryFilm(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.page = new_film("story", "story") / "src/index.html"

    def test_passes_the_checks(self):
        p = check(self.page)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(p.stdout.count("PASS"), 5, p.stdout)

    def test_the_story_plays_its_parts(self):
        got = page_eval(self.page, """(async () => {
            const up = (k) => [...Array(KIT[k].words).keys()].filter((j) => Math.abs(parseFloat($[k + "w" + j].style.transform.split("(")[1])) < 2).length;
            await seek(0); const start = up("h3");
            await seek(K.h3 + 1.2); const hook = [up("h3"), KIT.h3.words];
            await seek(B(17) + 0.4); const ticked = [0, 1, 2, 3].map((i) => $["chk" + i].style.background);
            await seek(K.out - 0.3); const end = [$.cta.style.transform, [...APP.url].every((_, i) => $["url" + i].style.visibility !== "hidden")];
            return { start, hook, ticked, end };
        })()""")
        self.assertEqual(got["start"], 0, "the first frame is empty")
        self.assertEqual(got["hook"][0], got["hook"][1], "every word of the line is up")
        self.assertEqual(got["ticked"][:3], ["var(--accent)"] * 3, "three tasks ticked on their beats")
        self.assertNotEqual(got["ticked"][3], "var(--accent)", "the fourth task stays open")
        self.assertIn("scale(1", got["end"][0], "the call to action is up on the end card")
        self.assertTrue(got["end"][1], "the address is typed out on the end card")

    def test_the_story_says_where_its_sounds_go(self):
        out = TMP / "story-cues.json"
        run("node", SCRIPTS / "render.mjs", "cues", self.page, out)
        film = json.loads(out.read_text("utf-8"))
        times = [c["t"] for c in film["cues"]]
        self.assertEqual(times, sorted(times))
        self.assertTrue(all(0 <= t < film["frames"] / film["fps"] for t in times), times)
        beat = 60 / film["bpm"]
        pops = [c["t"] for c in film["cues"] if c["sound"] == "pop"]
        for b in (15, 16, 17):
            self.assertTrue(any(abs(t - (b - 1) * beat) < 1e-3 for t in pops), f"a pop on beat {b}")
        self.assertGreaterEqual(sum(c["sound"] == "whoosh" for c in film["cues"]), 4, "a whoosh on every scene")


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class BrokenFilms(unittest.TestCase):

    def broken(self, name, line, function="apply"):
        folder = new_film(name)
        scenes = folder / "src/scenes.js"
        text, n = re.subn(rf"(function {function}\([^)]*\) {{\n)", lambda m: m[1] + "  " + line + "\n", scenes.read_text("utf-8"), count=1)
        self.assertEqual(n, 1)
        scenes.write_text(text, "utf-8")
        return check(folder / "src/index.html")

    def test_randomness(self):
        p = self.broken("random", "$.wm.style.color = `rgb(${Math.floor(Math.random() * 200)},0,0)`;")
        self.assertEqual(p.returncode, 1)
        self.assertIn("FAIL  frames are the same whatever order", p.stdout)

    def test_a_loop_seam(self):
        p = self.broken("seam", '$.wm.style.color = t > FILM.DURATION - 0.1 ? "red" : "";')
        self.assertEqual(p.returncode, 1)
        self.assertIn("FAIL  the loop closes", p.stdout)
        self.assertIn("PASS  frames are the same whatever order", p.stdout)

    def test_a_frame_that_throws(self):
        p = self.broken("throws", "if (t > 3) null.boom;")
        self.assertEqual(p.returncode, 1)
        self.assertRegex(p.stdout, r"FAIL  all \d+ frames draw without an error .* first: 3\.0\ds TypeError")

    def test_a_frame_that_never_finishes_fails_instead_of_hanging(self):
        folder = new_film("endless")
        scenes = folder / "src/scenes.js"
        scenes.write_text(scenes.read_text("utf-8").replace("function apply(t) {\n", "function apply(t) {\n  if (t > 0.3) for (;;) {}\n", 1), "utf-8")
        env = {**os.environ, "OGORAMA_CDP_TIMEOUT": "3"}
        p = subprocess.run(["node", str(SCRIPTS / "render.mjs"), "video", str(folder / "src/index.html"), str(folder / "out/x.mp4"),
                            "--from", "0", "--to", "0.5"], capture_output=True, text=True, timeout=120, env=env)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("restarting Chrome", p.stderr)
        self.assertIn("did not answer", p.stderr)

    def test_words_cut_covered_or_gone_too_soon(self):
        folder = new_film("words", "blank")
        (folder / "src/scenes.js").write_text("""film({ W: 1280, H: 720, FPS: 30, BPM: 120, BEATS: 8, loop: false });
const at = (y, text, css = "") => `<div style="position:absolute;left:80px;top:${y}px;font-size:80px;white-space:nowrap;${css}">${text}</div>`;
function build(stage) { stage.innerHTML = at(20, "Sideways", "width:180px;overflow:hidden") + at(160, "Half a line", "height:52px;overflow:hidden")
  + at(300, "First") + at(310, "Second") + `<div data-k="soon">${at(440, "Gone before anyone could read all of it")}</div>` + at(560, "Fine as it is")
  + `<div data-ui style="position:absolute;left:900px;top:0;width:200px;height:300px;overflow:hidden">${at(10, "Savings", "left:20px")}${at(270, "Next row", "left:0;font-size:40px")}</div>`; collect(stage); }
function apply(t) { show($.soon, t > 1 && t < 1.5); }
""", "utf-8")
        p = check(folder / "src/index.html")
        self.assertNotEqual(p.returncode, 0)
        for said in ['"Sideways" .* cut off', '"Half a line" .* cut off', '"First" and "Second" lie on each other', '"Gone before', 'half its letters .*"Savings"']:
            self.assertRegex(p.stdout, said)
        for quiet in ["Fine as it is", "Next row"]:
            self.assertNotIn(quiet, p.stdout)

    def test_letters_the_colour_of_what_lies_behind_them(self):
        folder = new_film("melts", "blank")
        (folder / "src/scenes.js").write_text("""film({ W: 1280, H: 720, FPS: 30, BPM: 120, BEATS: 6, loop: false });
function build(stage) { stage.innerHTML = `<svg viewBox="0 0 1280 720" style="position:absolute;inset:0"><rect width="1280" height="720" fill="#101830"/><circle cx="330" cy="200" r="150" fill="#fff3dc"/>
  <text x="80" y="640" font-size="90" fill="#ffffff">Drawn as a shape</text></svg><div style="position:absolute;left:80px;top:150px;font-size:100px;color:#fff3dc;white-space:nowrap">Blue bounces</div>
  <div style="position:absolute;left:80px;top:380px;font-size:100px;color:#fff3dc">Easy to read</div>`; collect(stage); }
function apply(t) {}
""", "utf-8")
        p = check(folder / "src/index.html")
        self.assertNotEqual(p.returncode, 0)
        self.assertRegex(p.stdout, '"Blue bounces" .* melts into the picture')
        self.assertNotIn("Easy to read", p.stdout)
        self.assertNotIn("Drawn as a shape", p.stdout)

    def test_a_css_transition(self):
        folder = new_film("transition")
        css = folder / "src/film.css"
        css.write_text(css.read_text("utf-8") + "\n.card { transition: transform .3s ease; }\n", "utf-8")
        p = check(folder / "src/index.html")
        self.assertEqual(p.returncode, 1)
        self.assertRegex(p.stdout, r"FAIL  no clock, timer, randomness or CSS animation .*film\.css:\d+ a CSS transition")

    def test_a_film_that_cannot_build(self):
        p = self.broken("nobuild", 'stage.innerHTML = sym("gearshape@medium", 20, "red");', "build")
        self.assertEqual(p.returncode, 1)
        self.assertRegex(p.stdout, r"FAIL  .*index\.html loads and seeks: Error: no symbol gearshape@medium")


@unittest.skipUnless(HAVE_BROWSER and shutil.which("swift"), "needs macOS Swift and Chrome")
class Assets(unittest.TestCase):

    def test_symbols_font_and_image_load(self):
        film = new_film("assets")
        sym = film / "assets/sym"
        run("swift", SCRIPTS / "symbols.swift", sym, "plus@semibold", "creditcard.fill@medium")
        manifest = json.loads((sym / "manifest.json").read_text("utf-8"))
        self.assertEqual(sorted(manifest), ["creditcard.fill@medium", "plus@semibold"])
        self.assertTrue(all(v["w"] > 0.5 and v["h"] > 0.5 for v in manifest.values()))

        fonts = sorted(Path("/System/Library/Fonts/Supplemental").glob("*.ttf")) + sorted(Path("/Library/Fonts").glob("*.ttf"))
        font_args = ["--font", f"Test Face:400={fonts[0]}"] if fonts else []
        run(sys.executable, SCRIPTS / "assets.py", film / "src/assets.js", *font_args,
            "--img", f"icon={sym / 'plus__semibold.png'}", "--sym", sym)
        got = page_eval(film / "src/index.html", """[
            [...document.fonts].some((f) => f.family.replace(/"/g, "") === "Test Face" && f.status === "loaded"),
            sym("plus@semibold", 20, "red").includes("mask:url(data:image/png;base64,"),
            Object.keys(ASSETS.sym).sort().join(),
            ASSETS.img.icon.startsWith("data:image/png;base64,"),
            (() => { try { sym("nope@bold", 20, "red"); return ""; } catch (e) { return e.message; } })(),
        ]""")
        self.assertEqual(got[1:4], [True, "creditcard.fill@medium,plus@semibold", True])
        self.assertIn("no symbol nope@bold", got[4])
        if fonts:
            self.assertTrue(got[0], "the packed font was not loaded before the first frame")
        self.assertEqual(check(film / "src/index.html").returncode, 0)

    def test_unknown_symbol_fails(self):
        p = run("swift", SCRIPTS / "symbols.swift", TMP / "nosym", "no.such.symbol@bold", ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("not found: no.such.symbol@bold", p.stderr)

    def test_assets_rejects_a_bad_argument(self):
        p = run(sys.executable, SCRIPTS / "assets.py", TMP / "x.js", "--img", "icon", ok=False)
        self.assertEqual(p.returncode, 2)
        self.assertIn("expected name=file", p.stderr)


class Setup(unittest.TestCase):

    def test_doctor_reports_every_tool(self):
        p = run("bash", SCRIPTS / "doctor.sh", "--json", ok=False)
        tools = {t["name"]: t for t in json.loads(p.stdout)}
        self.assertLessEqual({"node", "chrome", "python3", "codex", "blender", "chatterbox", "kokoro", "blood-sound", "acestep"}, set(tools))
        self.assertEqual(tools["python3"]["status"], "ok")
        required_missing = [t for t in tools.values() if t["need"] == "required" and t["status"] != "ok"]
        self.assertEqual(p.returncode, 1 if required_missing else 0)
        for t in tools.values():
            self.assertEqual(bool(t["install"]), t["status"] != "ok" and t["name"] not in ("codex", "agy"), t)

    def test_install_has_a_command_for_every_tool(self):
        for tool in ["node", "chrome", "python3", "uv", "blender", "chatterbox", "kokoro", "blood-sound", "acestep"]:
            p = run("bash", SCRIPTS / "install.sh", tool, "--dry-run", ok=False)
            self.assertTrue(p.stdout.startswith("+ ") or p.returncode == 1, (tool, p.stdout, p.stderr))
        self.assertIn("@puppeteer/browsers install chrome-headless-shell", run("bash", SCRIPTS / "install.sh", "chrome", "--dry-run").stdout)
        self.assertEqual(run("bash", SCRIPTS / "install.sh", "nothing", "--dry-run", ok=False).returncode, 2)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_finds_chrome_for_testing_where_install_puts_it(self):
        home = TMP / "lf-home"
        binary = home / "browsers/chrome-headless-shell/mac_arm-140.0.1/chrome-headless-shell-mac-arm64/chrome-headless-shell"
        binary.parent.mkdir(parents=True)
        binary.write_text("", "utf-8")
        code = f"import {{ installedBrowser }} from {json.dumps((SCRIPTS / 'cdp.mjs').as_uri())}; console.log(installedBrowser())"
        p = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, env={**os.environ, "OGORAMA_HOME": str(home)})
        self.assertEqual(p.stdout.strip(), str(binary))


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class Music(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = TMP / "music"
        cls.dir.mkdir()
        cls.track = cls.dir / "track.wav"
        synth_track(cls.track)
        cls.printed = run(sys.executable, SCRIPTS / "beats.py", cls.track, "--json", cls.dir / "grid.json").stdout
        cls.grid = json.loads((cls.dir / "grid.json").read_text("utf-8"))

    def test_tempo(self):
        self.assertAlmostEqual(self.grid["bpm"], BPM, delta=0.005, msg=self.printed)

    def test_hears_how_busy_full_and_bright_each_bar_is(self):
        quiet = [b["hits"] for b in self.grid["bars"] if b["bar"] <= 8]
        loud = [b["hits"] for b in self.grid["bars"] if 9 <= b["bar"] <= 16]
        for hits in quiet + loud:
            self.assertTrue(0.75 <= hits <= 2, (quiet, loud))
        self.assertLess(abs(sum(quiet) / 8 - sum(loud) / 8), 0.4, "how busy a bar is does not depend on how loud it is")
        self.assertTrue(all(0 < b["fill"] < 1 and b["bright"] > 0 and b["crest"] > 0 for b in self.grid["bars"]))
        self.assertRegex(self.printed, r"sound: [\d.]+ attacks a second, [\d.]+ kHz, fill \d+%, crest \d+ dB; ")

    def test_draws_the_track_with_its_bars(self):
        sheet = self.dir / "sheet.png"
        run(sys.executable, SCRIPTS / "beats.py", self.track, "--sheet", sheet)
        self.assertEqual(png_size(sheet), (1400, 364))

    def test_a_known_tempo_is_taken_as_it_is(self):
        printed = run(sys.executable, SCRIPTS / "beats.py", self.track, "--bpm", BPM, "--json", self.dir / "known.json").stdout
        grid = json.loads((self.dir / "known.json").read_text("utf-8"))
        self.assertEqual(grid["bpm"], BPM)
        self.assertAlmostEqual(grid["bar1"], OFFSET, delta=0.004, msg=printed)
        for wrong in (0, -96, "nan", "inf"):
            self.assertIn("--bpm takes a tempo above 0", run(sys.executable, SCRIPTS / "beats.py", self.track, f"--bpm={wrong}", ok=False).stderr)

    def test_a_known_tempo_never_loses_the_first_bar(self):
        with wave.open(str(self.track)) as w:
            rate, pcm = w.getframerate(), w.readframes(w.getnframes())
        for late in (0, 0.003, 0.05):             # where the first downbeat falls
            track = self.dir / f"late{late}.wav"
            with wave.open(str(track), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm[2 * round((OFFSET - late) * rate):])
            printed = run(sys.executable, SCRIPTS / "beats.py", track, "--bpm", BPM, "--json", self.dir / "late.json").stdout
            self.assertAlmostEqual(json.loads((self.dir / "late.json").read_text("utf-8"))["bar1"], late, delta=0.005, msg=printed)

    def test_bar_one_starts_on_the_first_downbeat(self):
        self.assertAlmostEqual(self.grid["bar1"], OFFSET, delta=0.002, msg=self.printed)

    def test_drops_and_breakdowns(self):
        marks = {b["bar"]: b["mark"] for b in self.grid["bars"] if b["mark"]}
        self.assertEqual(marks, {9: "drop", 17: "breakdown", 21: "drop"}, self.printed)

    def test_cut_is_bar_exact_and_starts_on_a_downbeat(self):
        out = self.dir / "edit"
        printed = run(sys.executable, SCRIPTS / "music_edit.py", self.track, self.dir / "grid.json",
                      "--from-bar", 5, "--bars", 8, "--out", out).stdout
        frames = round(8 * 4 * 60 / self.grid["bpm"] * 60)
        self.assertIn(f"film: BEATS 32, DURATION {frames} / 60", printed)
        self.assertRegex(printed, r"track bar 9 \(drop\) → film beat 17 at 7\.74\ds")
        samples, rate = wav_frames(f"{out}.wav")
        self.assertEqual(rate, 44100)
        self.assertEqual(samples, round(frames / 60 * 44100))
        self.assertAlmostEqual(float(probe(f"{out}.m4a")["audio"]["seconds"]), frames / 60, delta=0.001)

        again = run(sys.executable, SCRIPTS / "beats.py", f"{out}.wav", "--json", self.dir / "edit.json").stdout
        grid = json.loads((self.dir / "edit.json").read_text("utf-8"))
        bar = 4 * 60 / grid["bpm"]
        self.assertAlmostEqual(grid["bpm"], BPM, delta=0.02, msg=again)
        self.assertLess(min(grid["bar1"], bar - grid["bar1"]), 0.003, again)

    def test_tempo_between_autocorrelation_steps(self):
        track = self.dir / "track128.wav"
        synth_track(track, 128.0)
        printed = run(sys.executable, SCRIPTS / "beats.py", track).stdout
        self.assertRegex(printed, r"^128\.00\d BPM", printed)

    def test_cut_refuses_bars_past_the_end(self):
        p = run(sys.executable, SCRIPTS / "music_edit.py", self.track, self.dir / "grid.json",
                "--from-bar", 20, "--bars", 8, "--out", self.dir / "late", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("whole bars", p.stderr)


class MusicGen(unittest.TestCase):

    def setUp(self):
        self.dir = TMP / f"music-gen-{self._testMethodName}"
        (self.dir / "audio/source").mkdir(parents=True)
        self.spec = self.dir / "music.json"
        self.spec.write_text(json.dumps({"bpm": 120, "key": "D major", "seconds": 48, "takes": {
            "pop": {"seed": 7, "caption": "Instrumental indie pop, 120 BPM, a build and a drop, no vocals"},
            "house": {"seed": 11, "caption": "Instrumental piano house, 120 BPM, no vocals"}}}), "utf-8")

    def gen(self, *takes, **env):
        return subprocess.run([sys.executable, SCRIPTS / "music_gen.py", self.spec, *takes], capture_output=True, text=True,
                              timeout=120, env={**os.environ, "OGORAMA_ACESTEP_URL": "", **env})

    def test_makes_the_missing_takes_on_a_server(self):
        import http.server
        import threading
        asked, polls = [], {}

        class Ace(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def reply(self, data, raw=False):
                body = data if raw else json.dumps({"data": data, "code": 200, "error": None}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/release_task":
                    asked.append((self.headers.get("Authorization"), body))
                    self.reply({"task_id": f"task{len(asked)}", "status": "queued"})
                else:
                    items = []
                    for task in body["task_id_list"]:
                        polls[task] = polls.get(task, 0) + 1
                        done = polls[task] > 1
                        items.append({"task_id": task, "status": int(done),
                                      "result": json.dumps([{"file": f"/v1/audio?path={task}.wav", "status": 1}]) if done else ""})
                    self.reply(items)

            def do_GET(self):
                self.reply(b"RIFF" + self.path.encode(), raw=True)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ace)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        kept = self.dir / "audio/source/ace-house.wav"
        kept.write_bytes(b"made before")
        try:
            p = self.gen(MOTION_DESIGNER_ACESTEP_URL=f"http://127.0.0.1:{server.server_port}", MOTION_DESIGNER_ACESTEP_KEY="k")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(len(asked), 1, "only the take that is not there yet is asked for")
        key, body = asked[0]
        self.assertEqual(key, "Bearer k")
        self.assertEqual({k: body[k] for k in ["prompt", "thinking", "bpm", "key_scale", "audio_duration", "seed", "use_random_seed", "audio_format"]},
                         {"prompt": "Instrumental indie pop, 120 BPM, a build and a drop, no vocals", "thinking": True, "bpm": 120,
                          "key_scale": "D major", "audio_duration": 48, "seed": 7, "use_random_seed": False, "audio_format": "wav"})
        self.assertTrue(body["lyrics"].startswith("[Intro]\n[Instrumental]"), body["lyrics"])
        self.assertEqual((self.dir / "audio/source/ace-pop.wav").read_bytes(), b"RIFF/v1/audio?path=task1.wav")
        self.assertEqual(kept.read_bytes(), b"made before")
        self.assertIn("house: kept", p.stdout)

    def test_says_where_ace_step_is_missing(self):
        p = self.gen("pop", OGORAMA_ACESTEP=str(TMP / "no-ace"))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("setup_music.sh", p.stderr)

    def test_refuses_a_take_that_is_not_in_the_file(self):
        p = self.gen("techno")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no take techno", p.stderr)

    def test_says_what_a_planned_take_will_sound_like_without_planning_it_again(self):
        sys.path.insert(0, str(SCRIPTS))
        import music_gen
        spec = json.loads(self.spec.read_text("utf-8"))
        cache = self.dir / "out/music"
        cache.mkdir(parents=True)
        (cache / "pop.codes").write_text("<|audio_code_1|>", "utf-8")
        hears = {"caption": "A light lo-fi groove with a soft kick.", "bpm": 120, "key": "D major", "vocals": False}
        (cache / "pop.about.json").write_text(json.dumps({"asked": music_gen.asked(spec, "pop"), "hears": hears}), "utf-8")
        p = self.gen("pop", "--plan-only", OGORAMA_ACESTEP=str(TMP / "no-ace"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("pop: hears 120 BPM, D major: A light lo-fi groove with a soft kick.", p.stdout)
        spec["takes"]["pop"]["seed"] = 8
        self.spec.write_text(json.dumps(spec), "utf-8")
        self.assertIn("setup_music.sh", self.gen("pop", "--plan-only", OGORAMA_ACESTEP=str(TMP / "no-ace")).stderr,
                      "a changed seed plans again")


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class Score(unittest.TestCase):

    SPEC = {"bpm": 120, "beats": 16, "loop": False, "chords": ["Dm", "Bb"],
            "parts": [{"at": 1, "play": {"drone": 0.5, "tick": 0.4}}, {"at": 5, "play": {"kick": 1, "ostinato": 1, "bass": 1}}, {"at": 13, "play": {}}],
            "hits": [[5, "boom"], [13, "riser", 2]]}

    def score(self, name, **change):
        spec = TMP / f"{name}.json"
        spec.write_text(json.dumps({**self.SPEC, **change}), "utf-8")
        return run("node", SCRIPTS / "score.mjs", spec, TMP / name, ok=False)

    def test_is_exactly_as_long_as_the_film_and_as_loud_as_asked(self):
        p = self.score("score")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("film({ BPM: 120, BEATS: 16, loop: false })", p.stdout)
        frames, rate = wav_frames(TMP / "score.wav")
        self.assertEqual(frames, 8 * rate)
        self.assertAlmostEqual(lufs(TMP / "score.wav"), -16, delta=0.6)
        self.assertTrue((TMP / "score.m4a").exists())

    def test_builds_and_falls_silent_where_the_score_says(self):
        self.score("arc", room=0.4)
        with wave.open(str(TMP / "arc.wav")) as w:
            x = array.array("h", w.readframes(w.getnframes()))
        level = lambda a, b: math.sqrt(sum(v * v for v in x[int(a * 88200):int(b * 88200)]) / ((b - a) * 88200))
        self.assertGreater(level(2, 4), 2 * level(0.2, 1.8))
        self.assertLess(level(7.4, 7.9), 0.2 * level(4, 6))

    def test_the_same_score_is_the_same_music(self):
        self.score("one"), self.score("two")
        self.assertEqual((TMP / "one.wav").read_bytes(), (TMP / "two.wav").read_bytes())

    def test_says_what_it_does_not_know(self):
        self.assertIn("no layer trombone", self.score("bad", parts=[{"at": 1, "play": {"trombone": 1}}]).stderr)
        self.assertIn("no chord H", self.score("bad2", chords=["H"]).stderr)


@unittest.skipUnless(shutil.which("node"), "needs Node")
class Band(unittest.TestCase):
    SPEC = {"bpm": 120, "beats": 16, "loop": False, "chords": ["Dm", "Bb"], "players": {"keys": "felt_upright"}, "lead": [[9, "A4", 2]],
            "parts": [{"at": 1, "play": {"keys": 1, "hat": 0.5}}, {"at": 9, "play": {"bass": 1, "kick": 1}}, {"at": 13, "play": {}}],
            "hits": [[9, "riser", 4], [9, "boom"]], "sfx": [[5, "glass_clink", -6]]}

    def sheet(self, **change):
        code = f"import {{ cueSheet }} from {json.dumps((SCRIPTS / 'band.mjs').as_uri())}; console.log(JSON.stringify(cueSheet({json.dumps({**self.SPEC, **change})})))"
        return subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, encoding="utf-8")

    def test_hands_over_the_score_on_its_beats(self):
        a = json.loads(self.sheet().stdout)
        cues = {}
        for c in a["sheet"]["cues"]:
            cues.setdefault(c["bus"], []).append(c)
        self.assertEqual(a["length"], 8)
        self.assertEqual(cues["keys"][0]["id"], "felt_upright")
        self.assertEqual({n["midi"] % 12 for n in cues["keys"][0]["notes"]}, {2, 5, 9, 10}, "D minor, then B flat")
        self.assertAlmostEqual(cues["lead"][0]["notes"][0]["offset_s"], 4, delta=0.01)
        self.assertEqual(cues["lead"][0]["notes"][0]["midi"], 69)
        self.assertEqual(len(cues["kick"]), 4)
        self.assertAlmostEqual(cues["riser"][0]["at_s"], 2, delta=0.01, msg="a riser ends on its beat")
        self.assertAlmostEqual(cues["sfx-0"][0]["at_s"], 2)
        self.assertLess(max(n["offset_s"] for c in a["sheet"]["cues"] for n in c.get("notes", [])), 6.01, "silence where the score says so")
        self.assertEqual(set(a["level"]), set(cues), "every part has a level")

    def test_a_riser_to_an_early_beat_starts_before_the_film(self):
        a = json.loads(self.sheet(hits=[[3, "riser", 4], [3, "boom"]]).stdout)
        at = {c["bus"]: c["at_s"] for c in a["sheet"]["cues"]}
        self.assertAlmostEqual(a["pre"], 1)
        self.assertAlmostEqual(at["boom"] - at["riser"], 2, msg="still four beats long")
        self.assertAlmostEqual(at["boom"], a["pre"] + 1)

    def test_a_silent_hit_changes_nothing(self):
        plain, more = (json.loads(self.sheet(hits=h).stdout) for h in ([[9, "boom"]], [[9, "boom"], [5, "boom", 1, 0]]))
        self.assertEqual(plain, more)

    def test_says_what_it_does_not_know(self):
        self.assertIn("no layer trombone", self.sheet(parts=[{"at": 1, "play": {"trombone": 1}}]).stderr)
        self.assertIn("no note H2", self.sheet(lead=[[1, "H2"]]).stderr)

    def test_a_wrong_name_is_answered_with_its_key_and_the_nearest(self):
        code = f"""import {{ cueSheet, strangers }} from {json.dumps((SCRIPTS / 'band.mjs').as_uri())};
const s = {json.dumps({**self.SPEC, "players": {"keys": "felt_piano"}, "kit": "jazz"})};
console.log(strangers(s, cueSheet(s).sheet.cues, {{ instrument: ["felt_upright", "electric_bass", "vibraphone"], kit: ["jazz_brush"], noise: ["glass_clink", "trailer_riser", "cinematic_boom"] }}).join("\\n"));"""
        said = node_eval(code).stdout.splitlines()
        self.assertEqual(len(said), 2, said)
        self.assertIn('"players", "keys": there is no instrument "felt_piano"; near it: felt_upright', said)
        self.assertIn('"kit": there is no kit "jazz"; near it: jazz_brush', said)
        typo = node_eval(code.replace("felt_piano", "vibraphon")).stdout.splitlines()
        self.assertIn('"players", "keys": there is no instrument "vibraphon"; near it: vibraphone', typo)

    @unittest.skipUnless(BLOOD_SOUND, "needs blood-sound")
    def test_lists_everything_it_can_play(self):
        listed = re.findall(r"^\s*(\w+)\t", run("node", SCRIPTS / "band.mjs", "list").stdout, re.M)
        self.assertGreaterEqual(len(listed), 209 + 16 + 240)
        for name in ("felt_upright", "muted_trumpet", "flugelhorn", "fretless_bass", "jazz_brush", "steam_hiss"):
            self.assertIn(name, listed)
        spec = TMP / "band-wrong.json"
        spec.write_text(json.dumps({**self.SPEC, "players": {"keys": "felt_piano"}}), "utf-8")
        p = run("node", SCRIPTS / "band.mjs", spec, TMP / "band-wrong", ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn('"players", "keys"', p.stderr)

    def test_without_it_the_way_to_get_it_is_printed(self):
        spec = TMP / "band.json"
        spec.write_text(json.dumps(self.SPEC), "utf-8")
        env = {**os.environ, "OGORAMA_HOME": str(TMP / "nothing-here"), "OGORAMA_BLOOD_SOUND": ""}
        p = subprocess.run(["node", str(SCRIPTS / "band.mjs"), str(spec), str(TMP / "band")], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(p.returncode, 3)
        self.assertIn("blood-sound", p.stderr)
        self.assertIn("score.mjs", p.stderr)

    @unittest.skipUnless(HAVE_BROWSER and BLOOD_SOUND, "needs blood-sound, Node 22+ and Chrome")
    def test_plays_the_film_to_the_frame_at_its_loudness(self):
        spec = TMP / "band-live.json"
        spec.write_text(json.dumps(self.SPEC), "utf-8")
        p = run("node", SCRIPTS / "band.mjs", spec, TMP / "band-live")
        frames, rate = wav_frames(TMP / "band-live.wav")
        self.assertEqual(frames, 8 * rate)
        self.assertAlmostEqual(lufs(TMP / "band-live.wav"), -16, delta=0.6)
        self.assertEqual((TMP / "band-live.m4a").exists(), "No .m4a" not in p.stderr)


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class Pictures(unittest.TestCase):

    def test_keeps_what_exists_and_says_how_to_make_the_rest_by_hand(self):
        folder = TMP / "pictures"
        (folder / "art").mkdir(parents=True)
        shutil.copy(ROOT / "examples/rolyn/poster.jpg", folder / "art/a.png")
        plan = folder / "pictures.json"
        plan.write_text(json.dumps({"look": "ink", "pictures": {"a": {"prompt": "x"}, "b": {"prompt": "y"}}}), "utf-8")
        env = {**os.environ, "PATH": os.pathsep.join(str(p) for p in {Path(shutil.which("node")).parent, Path("/usr/bin"), Path("/bin")}), "HOME": str(TMP / "nobody")}
        self.assertIn("kept", run("node", SCRIPTS / "image.mjs", "make", plan, "a").stdout)
        if any(shutil.which(t, path=env["PATH"]) for t in ["codex", "agy"]):
            self.skipTest("a generator sits beside node here, and a test must not spend its limits")
        p = subprocess.run(["node", str(SCRIPTS / "image.mjs"), "make", str(plan)], capture_output=True, text=True, env=env, timeout=60)
        self.assertIn("In Chrome", p.stdout + p.stderr)

    def test_puts_pictures_on_one_sheet(self):
        out = TMP / "sheet-of-pictures.png"
        run("node", SCRIPTS / "image.mjs", "sheet", out, ROOT / "examples/rolyn/poster.jpg", ROOT / "examples/oryn/poster.jpg", "--width", 200)
        self.assertGreaterEqual(png_size(out)[0], 400)


@unittest.skipUnless(HAVE_BROWSER, "needs Node 22+ and Chrome")
class Sounds(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = TMP / "sfx"
        cls.dir.mkdir()
        cls.cues = cls.dir / "cues.json"
        cls.cues.write_text(json.dumps({"fps": 60, "frames": 300, "bpm": 120, "cues": [
            {"sound": "pop", "t": 1.0, "note": 2}, {"sound": "whoosh", "t": 2.0, "pan": 0.5}, {"sound": "tick", "t": 3.0},
            {"sound": "chime", "t": 3.5}]}), "utf-8")
        tone(cls.dir / "bed.wav", 5)
        cls.printed = run(sys.executable, SCRIPTS / "sfx.py", cls.cues, "--key", "D major", "--music", cls.dir / "bed.wav",
                          "--out", cls.dir / "mix").stdout

    def test_every_sound_starts_on_its_cue(self):
        frames, rate = wav_frames(self.dir / "mix-sfx.wav")
        self.assertEqual((frames, rate), (5 * 44100, 44100))
        with wave.open(str(self.dir / "mix-sfx.wav")) as w:
            x = array.array("h", w.readframes(w.getnframes()))[::2]
        first = lambda a, b: next(i for i in range(int(a * rate), int(b * rate)) if abs(x[i]) > 30) / rate
        for t in (1.0, 2.0, 3.0, 3.5):
            self.assertAlmostEqual(first(t - 0.2, t + 0.3), t, delta=0.02)
        self.assertLess(max(abs(v) for v in x[int(0.8 * rate):int(0.95 * rate)]), 30, "silence between cues")
        self.assertGreater(max(abs(v) for v in x[:int(0.3 * rate)]), 30, "the chime's tail runs on into the start, as the film loops")

    def test_mixes_the_sounds_over_the_music(self):
        self.assertIn("4 cues over 5.000s", self.printed)
        self.assertAlmostEqual(lufs(self.dir / "mix.wav"), -16, delta=1.5)
        self.assertAlmostEqual(float(probe(self.dir / "mix.m4a")["audio"]["seconds"]), 5, delta=0.001)

    def test_refuses_a_sound_it_does_not_have(self):
        bad = self.dir / "bad.json"
        bad.write_text(json.dumps({"fps": 60, "frames": 60, "cues": [{"sound": "kazoo", "t": 0.1}]}), "utf-8")
        p = run(sys.executable, SCRIPTS / "sfx.py", bad, "--out", self.dir / "bad", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no sound 'kazoo'", p.stderr)


@unittest.skipUnless(HAVE_BROWSER and shutil.which("say"), "needs Chrome and macOS say")
class Voiceover(unittest.TestCase):

    FRAMES = 600

    @classmethod
    def setUpClass(cls):
        cls.dir = TMP / "voice"
        (cls.dir / "audio").mkdir(parents=True)
        hiss(cls.dir / "audio/edit.wav", 10)
        cls.printed = cls.speak("voiceover.json", [
            {"id": "n01", "start": 0.5, "voice": "narrator", "text": "This is a short test line."},
            {"id": "n02", "start": 5.0, "voice": "narrator", "text": "Saved in one tap.", "until": 7.0},
        ]).stdout

    @classmethod
    def speak(cls, name, lines, ok=True):
        spec = {"frames": cls.FRAMES, "fps": 60, "music": "audio/edit.wav", "out": "audio/voiceover-mix",
                "backend": "say", "voices": {"narrator": {}}, "lines": lines}
        (cls.dir / name).write_text(json.dumps(spec), "utf-8")
        return run(sys.executable, SCRIPTS / "voiceover.py", cls.dir / name, ok=ok)

    def test_lines_start_where_the_script_puts_them(self):
        self.assertRegex(self.printed, r"0\.50–\s*\d\.\d\ds  narrator  This is a short test line\.")
        self.assertRegex(self.printed, r"5\.00–\s*\d\.\d\ds  narrator  Saved in one tap\.")

    def test_mix_is_exactly_as_long_as_the_film(self):
        samples, rate = wav_frames(self.dir / "audio/voiceover-mix.wav")
        self.assertEqual((samples, rate), (round(self.FRAMES / 60 * 44100), 44100))
        self.assertTrue((self.dir / "audio/voiceover-mix.m4a").is_file())

    def test_voice_sits_well_above_the_music(self):
        above = float(re.search(r"voice (-?[\d.]+) dB above the music", self.printed)[1])
        self.assertGreater(above, 10, self.printed)

    def test_takes_are_cached_beside_the_script(self):
        self.assertLessEqual({"n01.wav", "n02.wav"}, {p.name for p in (self.dir / "out/voiceover/say").glob("*.wav")})

    def test_a_line_that_cannot_fit_stops_the_mix(self):
        p = self.speak("tight.json", [{"id": "t01", "start": 1.0, "voice": "narrator", "until": 1.6,
                                       "text": "This sentence is far too long to be spoken in half a second."}], ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("cannot fit before 1.60s", p.stderr)


sys.path.insert(0, str(SCRIPTS))
from settings import HOME, setting, venv_python  # noqa: E402

TTS_PYTHON = Path(setting("TTS_PYTHON", venv_python(HOME / "chatterbox")))


@unittest.skipUnless(HAVE_BROWSER and TTS_PYTHON.exists(), "needs Chrome and the Chatterbox environment (scripts/setup_tts.sh)")
class Chatterbox(unittest.TestCase):

    def test_turbo_voice_line(self):
        folder = TMP / "chatterbox"
        (folder / "audio").mkdir(parents=True)
        hiss(folder / "audio/edit.wav", 6)
        spec = {"frames": 360, "fps": 60, "music": "audio/edit.wav", "out": "audio/mix", "backend": "chatterbox",
                "voices": {"narrator": {"sample": "turbo", "exaggeration": 0.6, "cfg_weight": 0.4}},
                "lines": [{"id": "n01", "start": 0.8, "voice": "narrator", "text": "Every coin, in plain view."}]}
        (folder / "voiceover.json").write_text(json.dumps(spec), "utf-8")
        printed = run(sys.executable, SCRIPTS / "voiceover.py", folder / "voiceover.json", timeout=1800).stdout
        takes = json.loads((folder / "out/voiceover/chatterbox/takes.json").read_text("utf-8"))
        self.assertIn(takes["n01"]["seed"], (1, 2, 3))
        self.assertTrue((folder / "out/voiceover/chatterbox/narrator-voice.wav").is_file())
        self.assertEqual(wav_frames(folder / "audio/mix.wav"), (360 * 44100 // 60, 44100))
        self.assertGreater(float(re.search(r"voice (-?[\d.]+) dB above the music", printed)[1]), 10, printed)


KOKORO_PYTHON = Path(setting("KOKORO_PYTHON", venv_python(HOME / "kokoro")))
KOKORO_MODELS = Path(setting("KOKORO_MODELS", HOME / "kokoro/models"))


@unittest.skipUnless(HAVE_BROWSER and KOKORO_PYTHON.exists() and (KOKORO_MODELS / "voices-v1.0.bin").exists(),
                     "needs Chrome and the Kokoro environment (scripts/setup_kokoro.sh)")
class Kokoro(unittest.TestCase):

    def test_preset_voices_line(self):
        folder = TMP / "kokoro"
        (folder / "audio").mkdir(parents=True)
        hiss(folder / "audio/edit.wav", 6)
        spec = {"frames": 360, "fps": 60, "music": "audio/edit.wav", "out": "audio/mix", "backend": "kokoro",
                "voices": {"narrator": {"kokoro": "af_heart"}, "customer": {"kokoro": "bm_george", "speed": 1.05, "lang": "en-gb"}},
                "lines": [{"id": "c01", "start": 0.4, "voice": "customer", "text": "Coffee, four fifty."},
                          {"id": "n01", "start": 2.6, "voice": "narrator", "text": "Every coin, in plain view."}]}
        (folder / "voiceover.json").write_text(json.dumps(spec), "utf-8")
        printed = run(sys.executable, SCRIPTS / "voiceover.py", folder / "voiceover.json", timeout=600).stdout
        self.assertIn("c01: bm_george", printed)
        self.assertIn("n01: af_heart", printed)
        self.assertEqual(sorted(p.name for p in (folder / "out/voiceover/kokoro").glob("*.wav")), ["c01.wav", "n01.wav"])
        self.assertEqual(wav_frames(folder / "audio/mix.wav"), (360 * 44100 // 60, 44100))
        self.assertGreater(float(re.search(r"voice (-?[\d.]+) dB above the music", printed)[1]), 10, printed)

def tearDownModule():
    if not os.environ.get("OGORAMA_KEEP"):
        shutil.rmtree(TMP, ignore_errors=True)
    else:
        print(f"\nkept {TMP}")


if __name__ == "__main__":
    unittest.main()
