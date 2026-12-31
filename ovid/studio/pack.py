"""Packs the fonts, the guide and the list of tools into packed.blood, so the
program is one file. Run it from here after a change to any of them."""
import base64, json, pathlib
here = pathlib.Path(__file__).parent
files = {"BOLD": here / "../tour/fonts/Inter-Display.ttf", "MONO": here / "../tour/fonts/JetBrainsMono-Medium.ttf",
         "GUIDE": here / "guide.md", "TOOLS": here / "tools.json"}
out = ["/// Written by pack.py: files as base64.\nnamespace ovid_studio\n"]
for name, path in files.items():
    if path.exists():
        data = path.read_bytes()
        if path.suffix == ".md": data = data.replace(b"\r\n", b"\n")
        # A message to a client is one line, so the list of tools is too.
        if path.suffix == ".json": data = json.dumps(json.loads(data), ensure_ascii=False, separators=(",", ":")).encode()
        out.append(f'const {name}: str = "{base64.b64encode(data).decode()}"\n')
(here / "packed.blood").write_text("\n".join(out), encoding="utf-8", newline="\n")
