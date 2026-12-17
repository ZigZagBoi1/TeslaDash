"""Turns a recording (rec-*.tdr, from the RECORD page) into a CSV.

  python tools/convert_recording.py rec-20260101-120000.tdr

Lines starting with F are messages, lines starting with M are your taps on MARK.
Play it back with:  python app/server.py --replay rec-20260101-120000.csv --port 8080
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "app"))
from recorder import MAGIC, MARK_ID, RECORD


def rows(data):
    if not data.startswith(MAGIC): raise SystemExit("this is not a TeslaDash recording")
    at = data.index(b"\n", len(MAGIC)) + 1
    for i in range(at, len(data) - RECORD.size + 1, RECORD.size):
        ms, cid, dlc, d = RECORD.unpack_from(data, i)
        yield ("M", ms / 1000, d[0], b"") if cid == MARK_ID else ("F", ms / 1000, cid, d[:dlc])


def convert(src):
    src = pathlib.Path(src); out = src.with_suffix(".csv"); n = m = 0
    with open(out, "w", newline="\n") as f:
        for kind, t, x, d in rows(src.read_bytes()):
            if kind == "M": f.write("M,%.3f,%.3f,%d\n" % (t, t, x)); m += 1
            else: f.write("F,%.3f,%.3f,%03X,0,%d,%s,\n" % (t, t, x, len(d), d.hex())); n += 1
    print("wrote", out, "with", n, "messages and", m, "marks")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    convert(sys.argv[1])
