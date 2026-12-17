"""Climate, seat-heater and glovebox control by mirror-and-override.

The car's own computer sends three request frames about twice a second:
  0x2F3 UI_hvacRequest, 0x273 UI_vehicleControl, 0x3B3 UI_vehicleControl2.
We keep the latest copy of each, change only the one field the driver tapped, and send that
copy right after the car's frame, so ours is the newest request. Every other bit is left exactly
as the car sent it, and a frame is never sent if a risky field in it (frunk, horn, locks, power
off, remote start, trunk, windows...) is active. Layouts: opendbc tesla_model3_wardell.dbc,
checked against captures from this car.
"""
import socket, struct, threading, time
import settings

# name: (frame, start bit, length)
FIELDS = {
    "tempL":  (0x2F3, 0, 5),    # raw = (C - 15) * 2, 15..28 C
    "tempR":  (0x2F3, 8, 5),
    "blower": (0x2F3, 16, 4),   # 0..11
    "hvacOn": (0x2F3, 26, 3),   # UI_hvacReqUserPowerState: 0 off, 1 on
    "seatL":  (0x273, 42, 2),   # 0 off .. 3 high
    "seatR":  (0x273, 44, 2),
    "rearAir": (0x2F3, 29, 3),  # second-row climate: 0 auto, 1 off, 2 low, 3 med, 4 high
    "defog":  (0x2F3, 24, 2),   # 0 none, 1 defog, 2 defrost
    "recirc": (0x2F3, 20, 2),   # 0 auto, 1 recirculate, 2 fresh air
    "ac":     (0x2F3, 22, 2),   # 0 auto, 1 A/C off, 2 A/C on
    "seatRL": (0x273, 46, 2),
    "seatRC": (0x273, 48, 2),
    "seatRR": (0x273, 50, 2),
    "mirrorHeat": (0x273, 26, 1),
    "lights": (0x3B3, 9, 3),    # 0 auto, 1 on, 2 parking, 3 off (the menu only offers auto / on)
    "glove":  (0x3B3, 0, 1),    # pulse to open
}
# fields that must be zero in any frame we send (if the car is mid-command, we stay quiet)
MUST_BE_ZERO = {
    0x273: [(4, 1), (5, 1), (17, 3), (24, 2), (27, 3), (31, 1), (54, 2), (61, 1), (62, 1)],
    0x3B3: [(1, 1), (13, 1), (19, 1), (20, 3)],
    0x2F3: [],
}
# real frames from this car, used only if the car's computer has gone silent
FALLBACK = {
    0x2F3: bytes.fromhex("8969010400600002"),
    0x273: bytes.fromhex("81e11040c8033011"),
    0x3B3: bytes.fromhex("908005308000a880"),
}
CAN_RAW_LOOPBACK = 3
# dropped when the car switches off, so nothing keeps heating or lit in an empty car
DROP_WHEN_OFF = ("hvacOn", "seatL", "seatR", "seatRL", "seatRC", "seatRR", "mirrorHeat", "defog", "lights")


def _get(v, s, n): return (v >> s) & ((1 << n) - 1)
def _put(v, s, n, x): return (v & ~(((1 << n) - 1) << s)) | ((x & ((1 << n) - 1)) << s)


def read_conf():
    """Sending is off unless controls.conf on the SD card says tx=on."""
    return dict({"tx": "off", "parked_only": "on", "fallback": "off"}, **settings.load())


class Controller:
    def __init__(self, st, lock, iface="can0"):
        self.st, self.lock, self.iface = st, lock, iface
        self.conf = read_conf()
        self.tpl = {}            # arb -> (bytes, time seen)
        self.latch = {}          # field -> (value, car value when latched)
        self.pulse = {}          # field -> (value, until time)
        self.door = False
        self.empty_since = None
        self.sock = None
        self.mx = threading.Lock()
        self.msg = ""
        threading.Thread(target=self._timer, daemon=True).start()

    # ---- gate --------------------------------------------------------------------------------
    def parked(self):
        s = self.st
        return s.get("gear") == "P" and (s.get("speed_kph") or 0) < 1

    def allowed(self, field):
        if self.conf.get("tx") != "on":
            return "controls are off"
        if self.st.get("gear") not in ("P", "R", "N", "D"):
            return "car is off"
        if field == "glove" and not self.parked():
            return "park first"
        if self.conf.get("parked_only") == "on" and not self.parked():
            return "park first (test mode)"
        return None

    # ---- requests from the touch menu ---------------------------------------------------------
    def car_value(self, field):
        arb, s, n = FIELDS[field]
        t = self.tpl.get(arb)
        base = t[0] if t else FALLBACK[arb]
        return _get(int.from_bytes(base, "little"), s, n)

    def value(self, field):
        if field in self.latch: return self.latch[field][0]
        return self.car_value(field)

    def set(self, field, val):
        return self.set_many({field: val})

    def set_many(self, vals):
        """Change several fields of one frame together (e.g. both temperatures)."""
        for f in vals:
            why = self.allowed(f)
            if why:
                self.msg = why; return False
        with self.mx:
            for f, v in vals.items():
                if f == "glove":
                    self.pulse[f] = (v, time.monotonic() + 1.0)
                else:
                    self.latch[f] = (v, self.car_value(f))
        self.msg = "sent"
        for arb in {FIELDS[f][0] for f in vals}:
            self._send_now(arb)
        return True

    # ---- frames ------------------------------------------------------------------------------
    def on_frame(self, arb, data):
        """Called for every 0x2F3 / 0x273 / 0x3B3 the car sends."""
        if arb not in FALLBACK: return
        self.tpl[arb] = (bytes(data), time.monotonic())
        door = bool(self.st.get("door_fl"))                  # driver getting out in Park: same as off
        leaving = door and not self.door and self.parked()
        self.door = door
        if self.st.get("seat") is not False: self.empty_since = None
        elif self.empty_since is None: self.empty_since = time.monotonic()
        gone = self.parked() and self.empty_since is not None and time.monotonic() - self.empty_since > 5
        if self.st.get("gear") == "-" or leaving or gone:
            with self.mx:
                for f in DROP_WHEN_OFF: self.latch.pop(f, None)
        with self.mx:            # the driver changed it some other way (app, voice): let go
            for f, (want, was) in list(self.latch.items()):
                if FIELDS[f][0] == arb:
                    now = _get(int.from_bytes(data, "little"), FIELDS[f][1], FIELDS[f][2])
                    if now != was and now != want:
                        del self.latch[f]
        self._send_now(arb)

    def _wanted(self, arb):
        now = time.monotonic()
        out = {}
        with self.mx:
            for f, (v, until) in list(self.pulse.items()):
                if until < now: del self.pulse[f]
                elif FIELDS[f][0] == arb and self.allowed(f) is None: out[f] = v
            for f, (v, _) in self.latch.items():
                if FIELDS[f][0] == arb and self.allowed(f) is None: out[f] = v
        return out

    def _build(self, arb, base, want):
        v = int.from_bytes(base, "little")
        for s, n in MUST_BE_ZERO[arb]:
            if _get(v, s, n):
                return None                      # car is mid-command: never piggyback on it
        mask = 0
        for f, x in want.items():
            _, s, n = FIELDS[f]
            v = _put(v, s, n, x); mask |= ((1 << n) - 1) << s
        out = v.to_bytes(len(base), "little")
        diff = int.from_bytes(out, "little") ^ int.from_bytes(base, "little")
        assert diff & ~mask == 0                 # nothing outside the tapped field changed
        return out

    def _send_now(self, arb, fallback=False):
        want = self._wanted(arb)
        if not want: return
        t = self.tpl.get(arb)
        if fallback:
            if self.conf.get("fallback") != "on": return
            base = FALLBACK[arb] if not t else t[0]
        else:
            if not t: return
            base = t[0]
        out = self._build(arb, base, want)
        if out is not None:
            self._tx(arb, out)

    def _timer(self):
        """If the car's computer is silent, keep our requests going on our own at 2 Hz."""
        while True:
            time.sleep(0.5)
            if self.st.get("asleep"): continue
            now = time.monotonic()
            for arb in FALLBACK:
                t = self.tpl.get(arb)
                if t is None or now - t[1] > 1.2:
                    try: self._send_now(arb, fallback=True)
                    except Exception: pass

    def _tx(self, arb, data):
        try:
            if self.sock is None:
                s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
                s.setsockopt(socket.SOL_CAN_RAW, CAN_RAW_LOOPBACK, 0)   # our own frames must not come back as "the car's"
                s.bind((self.iface,))
                self.sock = s
            self.sock.send(struct.pack("=IB3x8s", arb, len(data), data.ljust(8, b"\0")))
        except OSError:
            try: self.sock and self.sock.close()
            except OSError: pass
            self.sock = None
