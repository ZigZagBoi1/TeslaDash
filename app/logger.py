"""Drive logger: records what the Pi sees so drives can be studied later.

Writes to the SD card's boot partition (the root filesystem is read-only), folder logs/:
  - once a second: the decoded dashboard state (speed, gear, battery, power, FSD, steering, ...)
  - once a minute: a 2 second sample of EVERY CAN ID on the bus (count + last payloads),
    which is the raw material for finding new signals later.
Built for having its power cable pulled: records wait in memory, the card is writable only for the
moment of a save (every SAVE_S while driving, and once on shifting into Park), and nothing is written
while parked. st["saved"] tells the screen that unplugging is safe.
Only logs while the car is sending data. New file every 10 minutes, oldest deleted past MAX_MB.
Download: http://<pi>/logs on the phone, or python tools/pull_logs.py from the PC.
"""
import json, os, shutil, socket, struct, subprocess, threading, time

DIR = "/boot/firmware/logs"
MAX_MB = 300
CHUNK_S = 600
SAMPLE_EVERY, SAMPLE_S = 60, 2.0
SAVE_S = 120
# Never written to the card: GPS position, VIN, battery serial number, and the phone key's messages
PRIVATE = (0x309, 0x405, 0x72A, 0x1D9, 0x1DA, 0x482)
CARD = threading.Lock()           # one writer at a time: the drive log or recorder.py


def _mount(mode):
    return subprocess.run(["mount", "-o", "remount," + mode, "/boot/firmware"], timeout=15,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def _save(name, lines):
    """Append lines to one log file."""
    return append(name + ".jsonl", "".join(lines).encode())


def append(name, data):
    """Add bytes to a file in logs/ with the card writable only for that moment."""
    with CARD:
        _mount("rw")
        try:
            os.makedirs(DIR, exist_ok=True)
            _trim()
            with open(os.path.join(DIR, name), "ab") as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
        finally:
            os.sync()
            ro = _mount("ro")
        return ro


def free_mb():
    return shutil.disk_usage(os.path.dirname(DIR)).free / 1e6


def _trim():
    fs = sorted(f for f in os.listdir(DIR) if f.endswith(".jsonl"))
    tot = sum(os.path.getsize(os.path.join(DIR, f)) for f in fs)
    while fs and tot > MAX_MB * 1e6:
        f = fs.pop(0); tot -= os.path.getsize(os.path.join(DIR, f)); os.remove(os.path.join(DIR, f))


def _sample_bus(iface):
    """Read everything on the bus for SAMPLE_S seconds: {id: [count, [distinct payloads up to 4]]}."""
    out = {}
    s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
    try:
        s.bind((iface,)); s.settimeout(0.5)
        t0 = time.monotonic()
        while time.monotonic() - t0 < SAMPLE_S:
            try: cid, dlc, data = struct.unpack("=IB3x8s", s.recv(16))
            except socket.timeout: continue
            if cid & 0x7FF in PRIVATE: continue
            k = "%03X" % (cid & 0x7FF); h = data[:dlc].hex()
            e = out.setdefault(k, [0, []]); e[0] += 1
            if h not in e[1]:
                if len(e[1]) >= 4: e[1].pop(0)
                e[1].append(h)
    finally:
        s.close()
    return out


def run(st, lock, iface="can0"):
    buf, name, opened, last_sample = [], None, 0.0, 0.0
    last_save = time.monotonic(); retry = 0.0; was_parked = False
    _mount("ro")                                  # the start-up copy leaves the card writable
    while True:
        time.sleep(1.0)
        with lock:
            s = dict(st)
        now = time.monotonic()
        live = now - s.pop("t", -99) < 3
        s.pop("saved", None); s.pop("asleep", None); s.pop("recording", None)
        parked = live and s.get("gear") not in ("R", "N", "D")      # parked or switched off
        ended = (parked and not was_parked) or (not live and bool(buf) and not was_parked)
        if live and not was_parked or parked and not was_parked:
            u = s.get("utc")
            if name is None or now - opened > CHUNK_S:
                if buf and name: ended = True     # finish the old file first
                else:
                    name = ("%04d%02d%02d-%02d%02d%02d" % tuple(u)) if u else "boot-%d" % int(time.time())
                    opened = now
            rec = {"m": round(now, 1)}
            rec.update({k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items()})
            buf.append(json.dumps(rec, separators=(",", ":")) + "\n")
            if not parked and now - last_sample > SAMPLE_EVERY:
                last_sample = now
                try: buf.append(json.dumps({"m": round(now, 1), "bus": _sample_bus(iface)}, separators=(",", ":")) + "\n")
                except Exception: pass
        if buf and now > retry and (ended or parked or now - last_save > SAVE_S):
            with lock: st["saved"] = False
            try:
                ok = _save(name or "boot-%d" % int(time.time()), buf)
                buf = []; last_save = now
                if now - opened > CHUNK_S: name = None
                with lock: st["saved"] = ok and not st.get("recording")
            except Exception as e:
                print("logger:", e, flush=True); retry = now + 10
                buf = buf[-3600:]
        elif not buf and parked:
            with lock: st["saved"] = not st.get("recording")
        was_parked = parked or (was_parked and not live)
