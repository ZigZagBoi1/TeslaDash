"""Dashboard for a small Pi screen, drawn straight into the Linux framebuffer.
Pure Python standard library, no packages to install.

server.py starts this when the Pi has a screen. To see it on a PC: python tools/preview.py
"""
import calendar, os, time
import power, settings, ui

FONT = {  # 5x7 bitmap font, rows top->bottom, 5 bits each
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    "P": "11110 10001 10001 11110 10000 10000 10000", "R": "11110 10001 10001 11110 10100 10010 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001", "D": "11100 10010 10001 10001 10001 10010 11100",
    "k": "10000 10000 10010 10100 11000 10100 10010", "m": "00000 00000 11010 10101 10101 10101 10101",
    "W": "10001 10001 10001 10101 10101 10101 01010", "h": "10000 10000 10110 11001 10001 10001 10001",
    "/": "00001 00010 00010 00100 01000 01000 10000", "%": "11001 11010 00010 00100 01000 01011 10011",
    "-": "00000 00000 00000 11111 00000 00000 00000", "+": "00000 00100 00100 11111 00100 00100 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000", "o": "00000 00000 01110 10001 10001 10001 01110",
    "n": "00000 00000 10110 11001 10001 10001 10001", "C": "01110 10001 10000 10000 10000 10001 01110",
    "A": "01110 10001 10001 11111 10001 10001 10001", "d": "00001 00001 01101 10011 10001 10011 01101",
    "a": "00000 00000 01110 00001 01111 10001 01111", "t": "01000 01000 11100 01000 01000 01001 00110",
}
SEG = {  # 7-segment: a b c d e f g
    "0": "1111110", "1": "0110000", "2": "1101101", "3": "1111001", "4": "0110011",
    "5": "1011011", "6": "1011111", "7": "1110000", "8": "1111111", "9": "1111011", "-": "0000001",
}
FONT.update({
    "F": "11111 10000 10000 11110 10000 10000 10000", "S": "01111 10000 10000 01110 00001 00001 11110",
    "H": "10001 10001 10001 11111 10001 10001 10001", "E": "11111 10000 10000 11110 10000 10000 11111",
    "L": "10000 10000 10000 10000 10000 10000 11111", "V": "10001 10001 10001 10001 10001 01010 00100",
    "B": "11110 10001 10001 11110 10001 10001 11110", "G": "01110 10001 10000 10111 10001 10001 01111",
    "U": "10001 10001 10001 10001 10001 10001 01110", "O": "01110 10001 10001 10001 10001 10001 01110",
    "M": "10001 11011 10101 10101 10001 10001 10001", "I": "01110 00100 00100 00100 00100 00100 01110",
    "T": "11111 00100 00100 00100 00100 00100 00100", "K": "10001 10010 10100 11000 10100 10010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Z": "11111 00001 00010 00100 01000 10000 11111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "e": "00000 00000 01110 10001 11111 10000 01110", "s": "00000 00000 01111 10000 01110 00001 11110",
    "r": "00000 00000 10110 11001 10000 10000 10000", "l": "01100 00100 00100 00100 00100 00100 01110",
    "i": "00100 00000 01100 00100 00100 00100 01110", "u": "00000 00000 10001 10001 10001 10011 01101",
    "c": "00000 00000 01110 10000 10000 10001 01110", "g": "00000 01111 10001 10001 01111 00001 01110",
    ".": "00000 00000 00000 00000 00000 01100 01100", ":": "00000 01100 01100 00000 01100 01100 00000",
})

FONT.update({
    "p": "00000 00000 11110 10001 11110 10000 10000", "f": "00110 01001 01000 11100 01000 01000 01000",
    "(": "00010 00100 01000 01000 01000 00100 00010", ")": "01000 00100 00010 00010 00010 00100 01000",
    "y": "00000 00000 10001 10001 01111 00001 01110", "b": "10000 10000 10110 11001 10001 10001 11110",
    "v": "00000 00000 10001 10001 10001 01010 00100", "w": "00000 00000 10001 10001 10101 10101 01010",
})

WHITE, DIM, GREEN, BLUE, RED, BLACK = (235, 235, 235), (100, 100, 100), (40, 200, 90), (62, 106, 225), (230, 60, 60), (0, 0, 0)


class Canvas:
    def __init__(self, w, h, bpp, stride=None):
        """stride = bytes per screen row; some panels pad their rows, so it can exceed the visible width"""
        self.w, self.h, self.bpp = w, h, bpp
        self.bypp = bpp // 8
        self.stride = stride or w * self.bypp
        self.buf = bytearray(self.stride * h)

    def px(self, c):
        r, g, b = c
        if self.bpp == 16:
            v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
            return v.to_bytes(2, "little")
        return bytes((b, g, r, 0)[:self.bypp])

    def rect(self, x, y, w, h, c):
        x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(self.w, int(x + w)), min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        row = self.px(c) * (x1 - x0)
        st = self.stride
        for yy in range(y0, y1):
            o = yy * st + x0 * self.bypp
            self.buf[o:o + len(row)] = row

    def text(self, s, x, y, scale, c, anchor="l"):
        wtot = len(s) * 6 * scale - scale
        if anchor == "c": x -= wtot / 2
        if anchor == "r": x -= wtot
        for ch in s:
            rows = FONT.get(ch, FONT[" "]).split()
            for ry, bits in enumerate(rows):
                run = None
                for rx, b in enumerate(bits + "0"):
                    if b == "1" and run is None: run = rx
                    if b != "1" and run is not None:
                        self.rect(x + run * scale, y + ry * scale, (rx - run) * scale, scale, c); run = None
            x += 6 * scale

    def seg(self, s, cx, cy, dh, c):
        dw, t, gap = dh * 0.55, max(3, dh * 0.13), dh * 0.18
        wide = [t if ch == "1" else dw for ch in s]      # a 1 is only one bar wide, so it centres properly
        x = cx - (sum(wide) + gap * (len(s) - 1)) / 2
        for ch, dw in zip(s, wide):
            on = SEG.get(ch, "0000000")
            hh = dh / 2
            parts = [(x, cy - hh, dw, t), (x + dw - t, cy - hh, t, hh), (x + dw - t, cy, t, hh),
                     (x, cy + hh - t, dw, t), (x, cy, t, hh), (x, cy - hh, t, hh), (x, cy - t / 2, dw, t)]
            for k, p in enumerate(parts):
                if on[k] == "1": self.rect(*p, c)
            x += dw + gap

    def line(self, x0, y0, x1, y1, t, c):
        """Thick line from (x0,y0) to (x1,y1)."""
        import math
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            y = y0 + (y1 - y0) * i / n
            self.rect(x - t / 2, y - t / 2, t, t, c)

    def wheel(self, cx, cy, k, engaged, angle=0.0):
        """Steering wheel like the car's Autosteer symbol: white on a blue disc when engaged, plain
        grey when available. Turns with `angle` (degrees, + is right). Pictures come from wheelart."""
        import wheelart as A
        n = 0 if abs(angle) < 2.5 else int(round(angle / 3.0)) % 120         # ignore tiny corrections
        k = max(1, int(k)); R = (28 if engaged else A.N) * k + k         # keep all of it on the screen
        cx, cy = min(max(cx, R), self.w - R), min(max(cy, R), self.h - R)
        key = (int(cx), int(cy), k, engaged, n)
        cache = self.__dict__.setdefault("_wheels", {})
        if key not in cache:
            if len(cache) > 260: cache.clear()
            base, D, rows = n * A.SIZE * A.SIZE, 28 if engaged else A.N, []
            fg, bg = (WHITE, BLUE) if engaged else ((150, 150, 150), BLACK)
            pal = [self.px(tuple((f * m + g * (15 - m)) // 15 for f, g in zip(fg, bg))) * k for m in range(16)]
            for yy in range(-D, D + 1):
                half = int((D * D - yy * yy + D) ** 0.5) if engaged else A.N
                half = min(half, D)
                row = bytearray()
                for xx in range(-half, half + 1):
                    ok = abs(xx) <= A.N and abs(yy) <= A.N
                    row += pal[A.DATA[base + (yy + A.N) * A.SIZE + xx + A.N] if ok else 0]
                for j in range(k):
                    rows.append(((int(cy) + yy * k + j) * self.stride + (int(cx) - half * k) * self.bypp, bytes(row)))
            cache[key] = rows
        for o, row in cache[key]: self.buf[o:o + len(row)] = row

    def sign(self, x, y, k, txt, c):
        """Speed limit drawn like the road sign: white, MAXIMUM on top, big number below."""
        w, h = 60 * k, 44 * k
        self.rect(x, y, w, h, WHITE)
        for a in ((x + 2 * k, y + 2 * k, w - 4 * k, k), (x + 2 * k, y + h - 3 * k, w - 4 * k, k),
                  (x + 2 * k, y + 2 * k, k, h - 4 * k), (x + w - 3 * k, y + 2 * k, k, h - 4 * k)):
            self.rect(*a, BLACK)
        self.text("MAXIMUM" if settings.metric(ui.CAR) else "LIMIT", x + w / 2, y + 6 * k, max(1, int(k)), BLACK, "c")
        self.text(txt, x + w / 2, y + 17 * k, max(1, int(3 * k)), c, "c")

    def battery(self, x, y, k, pct):
        """Battery icon that fills with the charge: green, orange at 20 %, red at 10 %."""
        c = RED if pct <= 10 else ORANGE if pct <= 20 else GREEN
        self.rect(x, y, 24 * k, 14 * k, (150, 150, 150)); self.rect(x + 24 * k, y + 4 * k, 2 * k, 6 * k, (150, 150, 150))
        self.rect(x + 1 * k, y + 1 * k, 22 * k, 12 * k, BLACK)
        self.rect(x + 2 * k, y + 2 * k, max(1, 20 * k * min(100, max(0, pct)) / 100), 10 * k, c)

    def car(self, cx, cy, k, c):
        """A car from behind, 34 wide and 28 high on the grid, centred on cx, cy."""
        for x, y, w, h, col in ((-9, -14, 18, 3, c), (-12, -11, 24, 4, c), (-9, -10, 18, 5, (40, 40, 40)), (-14, -7, 28, 4, c),
                                (-17, -3, 34, 12, c), (-15, 9, 6, 5, (90, 90, 90)), (9, 9, 6, 5, (90, 90, 90)),
                                (-15, -1, 7, 3, RED), (8, -1, 7, 3, RED)):
            self.rect(cx + x * k, cy + y * k, w * k, h * k, col)

    def tri(self, x, y, size, left, c):
        for i in range(int(size)):
            h = (i if left else size - i) * 0.9
            self.rect(x + i, y - h / 2, 1, h, c)


ORANGE, BTN = (240, 120, 30), (45, 45, 45)


def _fit(txt, maxw, maxscale):
    return max(1, min(maxscale, int(maxw / (max(1, len(txt)) * 6))))


KM_PER_MI = 1.609344


def far(km, fmt="%.0f"):
    """A distance in the chosen unit, for example '270 km' or '168 mi'."""
    return fmt % km + " km" if settings.metric(ui.CAR) else fmt % (km / KM_PER_MI) + " mi"


def in_unit(v, s):
    """Speed or speed limit. The car sends both in its own unit; convert only if the driver asked
    for the other one."""
    if v is None: return None
    car, want = s.get("car_kmh", True), settings.metric(s)
    return v if car == want else v * KM_PER_MI if want else v / KM_PER_MI


def render_page(cv, s, p, now):
    W, H = cv.w, cv.h
    u = max(1, int(min(W / 320, H / 240)))               # text grows with the screen
    fit = lambda txt, w, top: _fit(txt, w, top * u)
    cv.rect(0, 0, W, H, BLACK)
    cv.text(ui.PAGES[p], W / 2, H * 0.03, fit(ui.PAGES[p], W * 0.7, 3), WHITE, "c")
    n = len(ui.PAGES)
    for i in range(n):                                  # page dots
        cv.rect(W / 2 + (i - (n - 1) / 2) * 14 * u - 3 * u, H - 8 * u, 6 * u, 6 * u, WHITE if i == p else DIM)
    c = ui.CTRL
    if c is None:
        cv.text("controls not available", W / 2, H * 0.45, 2 * u, DIM, "c"); return
    for name, x, y, w, h in ui.buttons(p, W, H):
        val, on = ui.value_text(name)
        cv.rect(x, y, w, h, BLUE if on else BTN)
        title = ui.TITLES.get(name, name)
        if name in ("temp-", "temp+", "fan-", "fan+"):  # huge + and -
            sc = fit(title, w * 0.6, 9)
            cv.text(title, x + w / 2, y + h / 2 - 3.5 * sc, sc, WHITE, "c")
        elif name in ui.SEATS:                          # title on top, three heat bars below
            sc = fit(title, w * 0.9, 3)
            cv.text(title, x + w / 2, y + h * 0.10, sc, WHITE, "c")
            lv = c.value(name)
            for b in range(3):
                bw = w * 0.6; by = y + h * 0.80 - b * h * 0.17
                cv.rect(x + (w - bw) / 2, by, bw, h * 0.11, ORANGE if b < lv else (70, 70, 70))
        elif val and w > 2.2 * h:                       # wide button: title left, value right
            sc = fit(title, w * 0.45, 3)
            cv.text(title, x + w * 0.05, y + h / 2 - 3.5 * sc, sc, (200, 200, 200), "l")
            sv = fit(val, w * 0.45, 4)
            cv.text(val, x + w * 0.95, y + h / 2 - 3.5 * sv, sv, WHITE, "r")
        elif val:                                       # small title, big value
            sc = fit(title, w * 0.9, 2)
            cv.text(title, x + w / 2, y + h * 0.12, sc, (200, 200, 200), "c")
            sv = fit(val, w * 0.9, 4)
            cv.text(val, x + w / 2, y + h * 0.58 - 3.5 * sv, sv, WHITE, "c")
        else:
            sc = fit(title, w * 0.9, 3)
            cv.text(title, x + w / 2, y + h / 2 - 3.5 * sc, sc, WHITE, "c")
    if p == 1:
        t = c.value("tempL")
        txt = "LO" if t == 0 else "HI" if t == 26 else "%.1f" % ui.temp_c(t) if settings.CONF["temperature"] != "f" else "%d" % round(ui.temp_c(t) * 9 / 5 + 32)
        cv.text(txt, W / 2, H * 0.30, fit(txt, W * 0.40, 6), WHITE, "c")
        cv.text(settings.CONF["temperature"][:1].upper(), W / 2, H * 0.52, 2 * u, DIM, "c")
    if p == 2:
        v = c.value("blower")
        txt = "AUTO" if v == 11 else "OFF" if v == 0 else str(v)
        cv.text(txt, W / 2, H * 0.28, fit(txt, W * 0.40, 8), WHITE, "c")
    if c.msg and now - ui.state["t"] < 2.5:
        sc = fit(c.msg, W * 0.9, 2)
        cv.rect(0, H * 0.42, W, 9 * sc, BLACK)
        cv.text(c.msg, W / 2, H * 0.42 + sc, sc, ORANGE, "c")


def render_info(cv, s, p, now):
    """TRIP, TIRES and HEALTH: read-only pages."""
    W, H = cv.w, cv.h
    u = max(1, int(min(W / 320, H / 240)))               # text grows with the screen
    fit = lambda txt, w, top: _fit(txt, w, top * u)
    cv.rect(0, 0, W, H, BLACK)
    name = ui.PAGES[p]
    cv.text(name, W / 2, H * 0.03, fit(name, W * 0.7, 3), WHITE, "c")
    n = len(ui.PAGES)
    for i in range(n):
        cv.rect(W / 2 + (i - (n - 1) / 2) * 14 * u - 3 * u, H - 8 * u, 6 * u, 6 * u, WHITE if i == p else DIM)
    metric = settings.metric(ui.CAR)
    if name == "TRIP":
        km = s["odo"] - s["trip_odo0"] if "odo" in s and "trip_odo0" in s else None
        mins = int((now - s["trip_t0"]) / 60) if "trip_t0" in s else None
        wh = s.get("trip_wh")
        cells = [("DISTANCE", "--" if km is None else far(km, "%.1f")),
                 ("TIME", "--" if mins is None else "%d:%02d" % (mins // 60, mins % 60)),
                 ("AVERAGE", "--" if not km or km < 0.5 or wh is None else "%d Wh/%s" % ((round(wh / km), "km") if metric else (round(wh / km * KM_PER_MI), "mi"))),
                 ("ENERGY", "--" if wh is None else "%.1f kWh" % (wh / 1000)),
                 ("ODOMETER", "--" if "odo" not in s else far(int(s["odo"]))),
                 ("OUTSIDE", "--" if s.get("out_c") is None else settings.temp(s["out_c"]))]
        if s.get("nav") and s.get("nav_min") is not None:             # a route is set: minutes left
            cells[4:] = [("TIME LEFT", "%d min" % s["nav_min"]), ("ARRIVAL", clock_text(s.get("utc"), s["nav_min"]) or "--")]
    elif name == "HEALTH":
        f = lambda k, fmt: "--" if s.get(k) is None else fmt % s[k]
        deg = lambda k: "--" if s.get(k) is None else settings.temp(s[k])
        cells = [("12V BATTERY", f("v12", "%.1f V")), ("WASHER FLUID", {1: "LOW", 2: "OK"}.get(s.get("washer"), "--")),
                 ("BATT COOLANT", deg("cool_batt")), ("MOTOR COOLANT", deg("cool_motor")),
                 ("POWER NOW", f("power_kw", "%+.0f kW")), ("MAX REGEN", f("max_regen", "%.0f kW"))]
    else:
        cells = []
        for k, t in TIRES:
            b, c = s.get("bar_" + k), s.get("tc_" + k)
            cells.append((t, "--" if b is None else "%d psi" % round(b * 14.504), "" if c is None else settings.temp(c)))
    rows = len(cells) // 2
    g = W * 0.025; bw = (W - 3 * g) / 2; y0 = H * 0.15; bh = (H * 0.93 - y0 - g * (rows - 1)) / rows
    for i, (t, v, *low) in enumerate(cells):
        x, y = g + (i % 2) * (bw + g), y0 + (i // 2) * (bh + g)
        bad = name == "TIRES" and TIRES[i][0] in low_tires(s)
        cv.rect(x, y, bw, bh, (150, 60, 0) if bad else BTN)
        ts = fit(t, bw * 0.9, 2); vs = fit(v, bw * 0.92, 4 if rows == 2 else 3)
        cv.text(t, x + bw / 2, y + bh * 0.12, ts, (170, 170, 170), "c")
        cv.text(v, x + bw / 2, y + bh * (0.52 if low else 0.66) - 3.5 * vs, vs, WHITE, "c")
        if low: cv.text(low[0], x + bw / 2, y + bh * 0.80, max(1, ts), (170, 170, 170), "c")


def render_record(cv, s, p, now):
    """Recording mode: one big START / STOP button and one to mark what you are about to press."""
    W, H = cv.w, cv.h
    u = max(1, int(min(W / 320, H / 240)))
    fit = lambda txt, w, top: _fit(txt, w, top * u)
    cv.rect(0, 0, W, H, BLACK)
    cv.text("RECORD", W / 2, H * 0.03, 3 * u, WHITE, "c")
    n = len(ui.PAGES)
    for i in range(n):
        cv.rect(W / 2 + (i - (n - 1) / 2) * 14 * u - 3 * u, H - 8 * u, 6 * u, 6 * u, WHITE if i == p else DIM)
    r = ui.REC
    on = r is not None and r.on
    if r is None: info = "not available"
    elif on: info = "%d:%02d  %d MESSAGES" % (r.seconds() // 60, r.seconds() % 60, r.frames)
    else: info = r.msg or "SAVES ALL CAR MESSAGES"
    cv.text(info, W / 2, H * 0.48, fit(info, W * 0.92, 2), WHITE if on else (170, 170, 170), "c")
    for name, x, y, w, h in ui.buttons(p, W, H):
        if name == "record": txt, c = ("STOP", RED) if on else ("START", BLUE)
        else: txt, c = ("MARK" if not on or not r.marks else "MARK %d" % r.marks), ((150, 80, 0) if on else BTN)
        cv.rect(x, y, w, h, c)
        sc = fit(txt, w * 0.8, 4)
        cv.text(txt, x + w / 2, y + h * (0.5 if name == "record" else 0.38) - 3.5 * sc, sc, WHITE if on or name == "record" else DIM, "c")
        if name == "mark":
            hint = "TAP JUST BEFORE EACH ACTION"
            cv.text(hint, x + w / 2, y + h * 0.78, fit(hint, w * 0.95, 1), (220, 220, 220) if on else DIM, "c")


TIRES = (("fl", "FRONT L"), ("fr", "FRONT R"), ("rl", "REAR L"), ("rr", "REAR R"))


def low_tires(s):
    """Tires that need a look: under 32 psi, or 3 psi under the average of the other three once
    temperature is evened out (a slow leak shows up here first)."""
    p = {}
    for k, _ in TIRES:
        b, c = s.get("bar_" + k), s.get("tc_" + k)
        if b is None: continue
        p[k] = ((b + 1.013) * 278.15 / ((5 if c is None else c) + 273.15) - 1.013) * 14.504
    out = []
    for k in p:
        rest = [v for j, v in p.items() if j != k]
        if s["bar_" + k] * 14.504 < 32 or (len(rest) == 3 and p[k] < sum(rest) / 3 - 3): out.append(k)
    return out


def warnings(s):
    """Everything worth telling the driver, most urgent first: (text, colour)."""
    out = []
    g, moving = s.get("gear"), (s.get("speed_kph") or 0) > 5
    if s.get("fcw"): out.append(("COLLISION WARNING", RED))
    if s.get("belt") is False and (g in ("D", "R") or moving): out.append(("SEATBELT OFF", RED))
    doors = [n for d, n in (("door_fl", "DRIVER"), ("door_fr", "PASSENGER"), ("door_rl", "REAR L"), ("door_rr", "REAR R")) if s.get(d)]
    if g == "P" and s.get("saved") and doors == ["DRIVER"]: doors = []        # getting out: say unplug instead
    if doors: out.append((doors[0] + " DOOR OPEN" if len(doors) == 1 else "DOORS OPEN", ORANGE))
    if s.get("trunk"): out.append(("TRUNK OPEN", ORANGE))
    if s.get("frunk"): out.append(("FRUNK OPEN", ORANGE))
    if s.get("pass_unbelted") and g in ("D", "R"): out.append(("PASSENGER BELT OFF", ORANGE))
    for k in low_tires(s): out.append((dict(TIRES)[k] + " TIRE LOW", ORANGE))
    if s.get("brake_fluid") == 1: out.append(("BRAKE FLUID LOW", RED))
    if s.get("v12") is not None and s["v12"] < 11.8: out.append(("12V BATTERY LOW", ORANGE))
    if s.get("washer") == 1 and g == "P": out.append(("WASHER FLUID LOW", ORANGE))
    return out


PARK_SHOW_CM, PARK_NEAR_CM = 200, 60                 # show the distance from here, turn it red from here


def parking(s):
    """Text and colour for the nearest object while moving slowly, or None."""
    if settings.CONF["parking"] != "on" or s.get("gear") not in ("D", "R") or (s.get("speed_kph") or 0) > 10:
        return None
    near = [(s[k], name) for k, name in (("park_f", "FRONT"), ("park_r", "REAR")) if s.get(k)]
    if not near or min(near)[0] > PARK_SHOW_CM: return None
    cm, name = min(near)
    size = "%d cm" % cm if settings.metric(s) else "%d in" % round(cm / 2.54)
    return name + " " + size, RED if cm <= PARK_NEAR_CM else ORANGE


class Layout:
    """Where things go on any screen size.

    Everything is designed on a 320x240 grid. `k` scales that grid to the screen; whatever height is
    left over goes between the rows, so the top row stays at the top, the speed in the middle and
    the bottom row at the bottom. Widgets on the left are measured from the left edge, widgets on
    the right from the right edge. On a 320x240 screen all of this adds up to no change at all.

    settings.conf can hide a widget (hide=clock,limit) or nudge it (move_clock=10,-5, in grid units).
    """
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.k = min(W / 320, H / 240)
        self.spare = max(0, H - 240 * self.k)
        self.hidden = {x.strip() for x in settings.CONF.get("hide", "").split(",")}

    def shows(self, name):
        return name not in self.hidden

    def at(self, name, side, row, dx, y):
        """Screen position. side: left / middle / right, row: top / middle / bottom,
        dx: grid units from that side, y: height on the 240 high grid."""
        mx, my = 0, 0
        try: mx, my = (float(v) for v in settings.CONF["move_" + name].split(","))
        except (KeyError, ValueError): pass
        x = {"left": dx * self.k, "middle": self.W / 2 + dx * self.k, "right": self.W - dx * self.k}[side]
        return x + mx * self.k, (y + my) * self.k + self.spare * {"top": 0, "middle": .5, "bottom": 1}[row]


def render(cv, s, now):
    """The dashboard. Top: Autopilot wheel, gears, speed limit. Middle: speed with a turn arrow on
    each side. Below: km/h or a warning, the power bar, then battery, clock and range."""
    W, H = cv.w, cv.h
    ui.CAR = s                                           # the swipe pages need to know the car's units
    p = ui.page()
    if p:
        draw = {"AUTOPILOT": render_autopilot, "RECORD": render_record}.get(ui.PAGES[p]) or (
            render_info if ui.PAGES[p] in ui.INFO else render_page)
        return draw(cv, s, p, now)
    L = Layout(W, H); k = L.k
    S = max(1, int(2 * k))                               # text size of the small lines
    cv.rect(0, 0, W, H, BLACK)
    fresh = now - s.get("t", -9) < 1.0
    g = s.get("gear", "-")
    blink = (now % 0.8) < 0.5
    ap = s.get("ap") if fresh else None
    engaged = ap in (3, 4, 5, 6)

    # ---- top row
    if L.shows("wheel") and (engaged or ap == 2):        # grey = available, blue = engaged
        x, y = L.at("wheel", "left", "top", 36, 34)
        cv.wheel(x, y, k, engaged, s.get("steer", 0.0))
    if L.shows("gear"):
        for i, ch in enumerate("PRND"):
            x, y = L.at("gear", "middle", "top", (i - 1.5) * 38, 18)
            if ch == g: cv.rect(x - 14 * k, y, 27 * k, 32 * k, WHITE)        # current gear: solid block
            cv.text(ch, x, y + 5.5 * k, max(1, int(3 * k)), BLACK if ch == g else DIM, "c")
    v = in_unit(s.get("ui_speed", s.get("speed_kph")), s)
    sl = in_unit(s.get("speed_limit"), s) if fresh else None
    if sl and L.shows("limit"):                          # red number when over it
        x, y = L.at("limit", "right", "top", 66, 12)
        cv.sign(x, y, k, str(round(sl)), (205, 0, 0) if v is not None and v > sl else BLACK)

    # ---- middle
    if L.shows("speed"):
        x, y = L.at("speed", "middle", "middle", 0, 120)
        cv.seg(str(max(0, round(v))) if fresh and v is not None else "--", x, y, 96 * k, WHITE)
    if fresh and blink and L.shows("arrows"):
        if s.get("left") or s.get("ap_blink") == "L": cv.tri(*L.at("arrows", "left", "middle", 14, 120), 30 * k, True, GREEN)
        if s.get("right") or s.get("ap_blink") == "R": cv.tri(*L.at("arrows", "right", "middle", 44, 120), 30 * k, False, GREEN)
    if fresh and g == "D" and L.shows("blindspot"):      # a car beside you: bar down that edge
        y = L.at("blindspot", "left", "middle", 0, 72)[1]
        if s.get("blind_l"): cv.rect(0, y, 7 * k, 96 * k, ORANGE)
        if s.get("blind_r"): cv.rect(W - 7 * k, y, 7 * k, 96 * k, ORANGE)

    # ---- one line under the speed: warnings take turns, then parking distance, then the unit
    warn = warnings(s) if fresh else [("no CAN data", RED)]
    near = parking(s) if fresh else None
    if near and not any(c == RED for _, c in warn): warn = [near]
    if not warn and g == "P" and s.get("saved"): warn = [("SAFE TO UNPLUG", GREEN)]   # log saved, card locked
    if not warn and s.get("recording"): warn = [("RECORDING", ORANGE)]
    txt, c = warn[int(now / 2) % len(warn)] if warn else ("km/h" if settings.metric(s) else "mph", DIM)
    x, y = L.at("line", "middle", "middle", 0, 178)
    cv.text(txt, x, y, S, c, "c")

    # ---- power: from the middle, green to the left = charging, blue to the right = using
    kw = s.get("power_kw")
    if fresh and kw is not None and L.shows("power"):
        half = 110 * k
        x, y = L.at("power", "middle", "bottom", 0, 201)
        cv.rect(x - half, y, 2 * half, 6 * k, (40, 40, 40))
        f = max(-1.0, min(1.0, kw / (35.0 if kw < 0 else 60.0)))             # sized to normal driving
        cv.rect(x + min(0, f) * half, y, abs(f) * half, 6 * k, GREEN if kw < 0 else BLUE)
        cv.rect(x - k, y - 2 * k, 2 * k, 10 * k, WHITE)

    # ---- bottom row
    if s.get("soc") is not None and L.shows("battery"):
        x, y = L.at("battery", "left", "bottom", 8, 219)
        cv.battery(x, y, k, s["soc"])
        cv.text(f"{s['soc']:.0f}%", x + 30 * k, y, S, WHITE)
    clock = clock_text(s.get("utc")) if fresh else None  # from the car's own time broadcast
    if clock and L.shows("clock"):
        x, y = L.at("clock", "middle", "bottom", 0, 219)
        cv.text(clock, x, y, S, (150, 150, 150), "c")
    if s.get("range_km") is not None and L.shows("range"):
        x, y = L.at("range", "right", "bottom", 8, 219)
        cv.text(far(s["range_km"]), x, y, S, WHITE, "r")

    hands_on(cv, s, engaged and blink, k)


def hands_on(cv, s, lit, k):
    """Blue frame around the screen while the car asks for hands on the wheel."""
    if lit and s.get("hands") in (3, 4, 5, 6, 7):
        W, H, t = cv.w, cv.h, 4 * k
        cv.rect(0, 0, W, t, BLUE); cv.rect(0, H - t, W, t, BLUE)
        cv.rect(0, 0, t, H, BLUE); cv.rect(W - t, 0, t, H, BLUE)


# Autopilot's lane change state: is there a lane it could move into on the left, on the right?
# Codes that are not listed (1 no lanes seen, 5 too slow, ...) say nothing about the lanes.
LANES = {6: (True, False), 7: (False, True), 8: (True, True)}
LANES.update({c: (True, False) for c in (9, 11, 13, 15, 22, 23)})     # moving left, or waiting to
LANES.update({c: (False, True) for c in (10, 12, 14, 16, 24, 25)})    # the same to the right
_road = {"t": 0.0, "m": 0.0}                         # makes the lane dashes move with the car


def exit_text(s):
    m = s.get("exit_m")
    if m is None: return None
    far_off = "%d m" % m if settings.metric(s) else "%d ft" % (round(m * 3.28084 / 50) * 50)
    return {"L": "EXIT LEFT ", "R": "EXIT RIGHT "}.get(s.get("exit_side"), "ROAD SPLITS ") + far_off


def render_autopilot(cv, s, p, now):
    """What Autopilot tells us about the road: free lanes, cars in the blind spots and the next exit.
    It does not know the cars ahead or the shape of the road: those are not on this connector."""
    L = Layout(cv.w, cv.h); k = L.k; W, H = cv.w, cv.h
    S = max(1, int(2 * k))
    cv.rect(0, 0, W, H, BLACK)
    fresh = now - s.get("t", -9) < 1.0
    blink = (now % 0.8) < 0.5
    ap = s.get("ap") if fresh else None
    engaged = ap in (3, 4, 5, 6)
    v = in_unit(s.get("ui_speed", s.get("speed_kph")), s) if fresh else None

    # ---- top row: wheel, speed, limit
    if engaged or ap == 2: cv.wheel(*L.at("wheel", "left", "top", 36, 34), k, engaged, s.get("steer", 0.0))
    x, y = L.at("speed", "middle", "top", 0, 34)
    cv.seg(str(max(0, round(v))) if v is not None else "--", x, y, 48 * k, WHITE)
    sl = in_unit(s.get("speed_limit"), s) if fresh else None
    if sl: cv.sign(*L.at("limit", "right", "top", 66, 12), k, str(round(sl)), (205, 0, 0) if v is not None and v > sl else BLACK)

    # ---- the road, seen from behind the car. Lane edges at -3 -1 1 3 half lanes from the middle.
    dt = min(0.5, max(0, now - _road["t"])); _road["t"] = now
    _road["m"] = (_road["m"] + (s.get("speed_kph") or 0) / 3.6 * dt) % 12
    side = LANES.get(s.get("lanes")) if fresh else None
    left, right = side or (False, False)
    cx, top = L.at("road", "middle", "top", 0, 68)
    bottom = L.at("road", "middle", "bottom", 0, 208)[1]
    own = BLUE if engaged else (150, 150, 150)
    edges = [(-1, left or not side, own), (1, right or not side, own)]
    if left: edges.append((-3, False, (130, 130, 130)))
    if right: edges.append((3, False, (130, 130, 130)))
    step, rows = max(1, int(2 * k)), bottom - top
    y = top
    while fresh and y < bottom:
        f = (y - top) / rows                             # 0 far away, 1 at the bumper
        half, t = (9 + 37 * f) * k, max(1, (1.5 + 3 * f) * k)
        ahead = 14 / (f + 0.15)                          # rough distance, so far dashes look shorter
        gap = (ahead + _road["m"]) % 12 > 6
        for e, dashed, c in edges:
            if not (dashed and gap): cv.rect(cx + e * half - t / 2, y, t, step, c)
        y += step

    # ---- cars: you in the middle, orange where the car sees somebody beside you
    cy = bottom - 34 * k
    if fresh:
        lane = 2 * (9 + 37 * (cy - top) / rows) * k
        cv.car(cx, cy, k, WHITE)
        if s.get("blind_l"): cv.car(cx - lane, cy + 8 * k, k, ORANGE)
        if s.get("blind_r"): cv.car(cx + lane, cy + 8 * k, k, ORANGE)
        if blink and (s.get("left") or s.get("ap_blink") == "L"): cv.tri(*L.at("arrows", "left", "middle", 14, 130), 30 * k, True, GREEN)
        if blink and (s.get("right") or s.get("ap_blink") == "R"): cv.tri(*L.at("arrows", "right", "middle", 44, 130), 30 * k, False, GREEN)

    # ---- bottom line: warnings first, then parking, the next exit, then what Autopilot is doing
    warn = warnings(s) if fresh else [("no CAN data", RED)]
    near, out = (parking(s), exit_text(s)) if fresh else (None, None)
    if near and not any(c == RED for _, c in warn): warn = [near]
    if warn: txt, c = warn[int(now / 2) % len(warn)]
    elif out: txt, c = out, WHITE
    elif s.get("lanes") in (9, 10) and engaged: txt, c = "CHANGING LANE", BLUE
    elif engaged: txt, c = ("HOLDING" if v == 0 else "AUTOPILOT ON"), BLUE
    elif ap == 2: txt, c = "AUTOPILOT READY", DIM
    else: txt, c = "AUTOPILOT OFF", DIM
    x, y = L.at("line", "middle", "bottom", 0, 219)
    cv.text(txt, x, y, S, c, "c")
    if fresh and not side and s.get("gear") == "D":      # say so when the car gives no lane information
        x, y = L.at("lanes", "left", "bottom", 8, 190)
        cv.text("LANES", x, y, max(1, int(k)), DIM); cv.text("UNKNOWN", x, y + 9 * k, max(1, int(k)), DIM)
    hands_on(cv, s, engaged and blink, k)


def clock_text(utc, plus_min=0):
    """Car time (UTC) as local 12 hour time, optionally some minutes ahead."""
    if not utc: return None
    try: lt = time.localtime(calendar.timegm(tuple(utc) + (0, 0, 0)) + plus_min * 60)
    except (ValueError, OverflowError, OSError): return None
    return "%d:%02d" % (lt.tm_hour % 12 or 12, lt.tm_min)


def find_fb():
    """Screen number: settings.conf fb=, else /dev/fb1 (small SPI panels), else /dev/fb0."""
    want = settings.CONF.get("fb", "auto")
    for n in (int(want),) if want.isdigit() else (1, 0):
        if os.path.exists(f"/dev/fb{n}"): return n
    return None


def run(st, lock, fbn, fps=12):
    base = f"/sys/class/graphics/fb{fbn}/"
    w, h = map(int, open(base + "virtual_size").read().split(","))
    bpp = int(open(base + "bits_per_pixel").read())
    stride = int(open(base + "stride").read()) if os.path.exists(base + "stride") else w * bpp // 8
    cv = Canvas(w, h, bpp, stride)
    turned = settings.CONF.get("flip") == "on"
    sleeper = power.Sleeper()
    os.system("setterm --cursor off --blank 0 > /dev/tty1 2>/dev/null")
    with open(f"/dev/fb{fbn}", "r+b", buffering=0) as fb:
        while True:
            t = time.monotonic()
            with lock: s = dict(st)
            dark = sleeper.update(s, t, ui.state["t"]) and not s.get("recording")
            ui.CAR = dict(s, asleep=dark)
            if dark != bool(s.get("asleep")):
                with lock: st["asleep"] = dark
            if dark:
                ui.state["page"] = 0
                cv.rect(0, 0, w, h, BLACK)
            else:
                render(cv, s, t)
            # upside-down mount: the whole picture in reverse pixel order
            fb.seek(0); fb.write(flipped(cv) if turned else cv.buf)
            ui.WAKE.wait(0.5 if dark else max(0, 1 / fps - (time.monotonic() - t))); ui.WAKE.clear()


def flipped(cv):
    """The picture turned by 180 degrees."""
    n, out = cv.w * cv.bypp, bytearray(len(cv.buf))
    for y in range(cv.h):
        row = cv.buf[y * cv.stride:y * cv.stride + n]
        o = (cv.h - 1 - y) * cv.stride
        for i in range(cv.bypp): out[o + i:o + n:cv.bypp] = row[n - cv.bypp + i::-cv.bypp]
    return out
