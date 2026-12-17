"""Draw TeslaDash pages to a picture, so you can see your screen size without a Pi or a car.

  python tools/preview.py                       320x240, dashboard, preview.png
  python tools/preview.py --size 800x480 --page TRIP --out trip.png
"""
import argparse, pathlib, struct, sys, time, zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "app"))
import demo, fbdash, ui


class Controls:
    """Stands in for the car so the button pages have something to show."""
    msg = ""
    values = dict(tempL=12, blower=3, hvacOn=1, seatL=3, seatR=1, seatRL=2, seatRR=1, rearAir=2, ac=2, mirrorHeat=1)
    def value(self, field): return self.values.get(field, 0)


def png(path, w, h, rgb):
    rows = b"".join(b"\0" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    part = lambda kind, d: struct.pack(">I", len(d)) + kind + d + struct.pack(">I", zlib.crc32(kind + d))
    pathlib.Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                                   + part(b"IDAT", zlib.compress(rows, 9)) + part(b"IEND", b""))


def draw(w, h, page="DASH", **change):
    ui.CTRL = Controls()
    ui.state.update(page=ui.PAGES.index(page), t=time.monotonic())
    now = int(time.monotonic() / .8) * .8 + .1                # arrows in their lit phase
    cv = fbdash.Canvas(w, h, 24)
    fbdash.render(cv, {**demo.state(35), "t": now, **change}, now)
    out = bytearray(cv.buf); out[0::3], out[2::3] = cv.buf[2::3], cv.buf[0::3]
    return bytes(out)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--size", default="320x240"); a.add_argument("--page", default="DASH", choices=ui.PAGES)
    a.add_argument("--out", default="preview.png"); a = a.parse_args()
    w, h = map(int, a.size.lower().split("x"))
    png(a.out, w, h, draw(w, h, a.page)); print("wrote", a.out)
