"""Builds dist/tesladash-vX.Y.Z.zip: everything that has to be copied to an SD card.

Only the files named here go in, so a login, a Wi-Fi password or a drive log can never end up
in a release by accident.
"""
import pathlib, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSION = (ROOT / "VERSION").read_text().strip()
TOP = "tesladash-v%s/" % VERSION
CARD = TOP + "copy-to-sd-card/"

files = {TOP + "READ-ME-FIRST.txt": "sdcard/READ-ME-FIRST.txt", CARD + "vendor-data": "sdcard/vendor-data"}
for p in sorted((ROOT / "app").glob("*.py")): files[CARD + "dash/" + p.name] = "app/" + p.name
for n in ("install.sh", "start.sh", "settings.conf", "controls.conf"): files[CARD + "dash/" + n] = "sdcard/" + n
files[CARD + "dash/page.html"] = "app/page.html"
for n in ("LICENSE", "THIRD_PARTY_NOTICES.md", "VERSION"): files[CARD + "dash/" + n] = n

out = ROOT / "dist" / ("tesladash-v%s.zip" % VERSION)
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for name, src in files.items():
        data = (ROOT / src).read_bytes().replace(b"\r\n", b"\n")       # the Pi needs Unix line ends
        if name.endswith((".txt", ".conf")): data = data.replace(b"\n", b"\r\n")   # these get opened in Notepad
        z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data)
print("wrote", out.relative_to(ROOT), "with", len(files), "files,", out.stat().st_size // 1024, "KB")
