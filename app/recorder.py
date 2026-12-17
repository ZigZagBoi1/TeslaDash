"""Recording mode: saves every message on the bus, for finding out what they mean.

The drive log only takes a short sample once a minute, and none in Park. This keeps everything, at
full speed, from START until STOP. Tap MARK right before you press something in the car, and the
recording shows which messages changed at that moment.

Files go to logs/rec-*.tdr on the SD card. Turn one into a CSV with tools/convert_recording.py.
Position, VIN, serial number and phone key messages are never recorded, see PRIVATE in logger.py.
"""
import json, os, socket, struct, threading, time
import logger

RECORD = struct.Struct("<IIB8s")          # milliseconds since the start, ID, length, data
MARK_ID = 0xFFFFFFFF                      # a tap on MARK, its number is in the data
MAGIC = b"TDREC1\n"
MAX_S = 600                               # stops by itself after 10 minutes
SAVE_S = 30                               # the most you lose if the power is pulled
MIN_FREE_MB = 60                          # leave room on the card


class Recorder:
    def __init__(self, st, lock, iface="can0"):
        self.st, self.lock, self.iface = st, lock, iface
        self.on = False
        self.msg = ""
        self.frames = self.marks = 0
        self.t0 = 0.0
        self._pending = []                # marks waiting for the recording thread
        self._thread = None

    def seconds(self):
        return int(time.monotonic() - self.t0) if self.on else 0

    # ---- the two buttons
    def toggle(self):
        if self.on:
            self.on = False; self.msg = "SAVING"
        elif self._thread is None or not self._thread.is_alive():
            self.frames = self.marks = 0; self._pending = []
            self.t0 = time.monotonic(); self.on = True; self.msg = ""
            self._flag(True)
            self._thread = threading.Thread(target=self._run, daemon=True); self._thread.start()

    def mark(self):
        if self.on:
            self.marks += 1
            self._pending.append((time.monotonic(), self.marks))

    # ---- the work
    def _flag(self, on):
        with self.lock:
            self.st["recording"] = on
            if on: self.st["saved"] = False       # not safe to unplug now

    def _open(self):
        s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        s.bind((self.iface,)); s.setblocking(False)
        return s

    def _run(self):
        sock = None
        try:
            if logger.free_mb() < MIN_FREE_MB: self.msg = "CARD IS FULL"; return
            sock = self._open()
            with self.lock: utc = self.st.get("utc")
            name = "rec-" + ("%04d%02d%02d-%02d%02d%02d" % tuple(utc) if utc else "boot-%d" % int(time.time())) + ".tdr"
            buf = bytearray(MAGIC + json.dumps({"utc": utc}).encode() + b"\n")
            last = time.monotonic()
            while self.on:
                time.sleep(0.01)                  # collect in small batches, so the screen stays smooth
                self._drain(sock, buf)
                now = time.monotonic()
                if now - self.t0 > MAX_S: self.on = False
                if now - last > SAVE_S:
                    logger.append(name, bytes(buf)); buf.clear(); last = time.monotonic()
            self._drain(sock, buf)
            logger.append(name, bytes(buf))
            self.msg = "SAVED" if self.frames else "SAVED BUT EMPTY"
        except OSError as e:
            print("recorder:", e, flush=True)
            self.msg = "COULD NOT SAVE" if sock else "NO CAN ADAPTER"
        finally:
            self.on = False
            if sock: sock.close()
            self._flag(False)

    def _drain(self, sock, buf):
        while self._pending:
            t, n = self._pending.pop(0)
            buf += RECORD.pack(max(0, int((t - self.t0) * 1000)), MARK_ID, 1, bytes([n & 255]) + bytes(7))
        ms = max(0, int((time.monotonic() - self.t0) * 1000))
        for _ in range(5000):
            try: f = sock.recv(16)
            except BlockingIOError: return
            cid, dlc, data = struct.unpack("=IB3x8s", f)
            cid &= 0x7FF
            if cid in logger.PRIVATE: continue
            buf += RECORD.pack(ms, cid, dlc, data); self.frames += 1
