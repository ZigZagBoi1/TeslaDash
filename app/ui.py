"""Swipe pages for a 2.8 inch screen: at most four big buttons per page, large text.
Page 0 is the dashboard; swipe right-to-left to go forward, left-to-right to go back.
Buttons are defined once here and used for both drawing and taps."""
import threading, time

PAGES = ["DASH", "CLIMATE", "FAN", "AIR", "FRONT SEATS", "REAR SEATS", "CAR", "TRIP", "TIRES", "HEALTH", "RECORD", "AUTOPILOT"]
INFO = ("TRIP", "TIRES", "HEALTH")         # read-only pages; one swipe back from the dashboard
STAYS = ("AUTOPILOT",)             # made for driving and shows the speed, so it stays until you swipe
IDLE_BACK = 12.0                 # seconds without a touch before returning to the dashboard
CAR = {}                         # latest car values, set by the screen loop (for units)
CTRL = None                      # control.Controller, set by server.py when controls are available
REC = None                       # recorder.Recorder, set by server.py
state = {"page": 0, "t": 0.0}
WAKE = threading.Event()         # set on every touch so the screen redraws at once

# cycling buttons: name -> (field, [(value, label), ...])
CYCLES = {
    "rearAir": ("rearAir", [(1, "OFF"), (2, "LOW"), (3, "MED"), (4, "HIGH"), (0, "AUTO")]),
    "defog":   ("defog", [(0, "OFF"), (2, "ON")]),
    "recirc":  ("recirc", [(0, "AUTO"), (1, "INSIDE"), (2, "OUTSIDE")]),
    "ac":      ("ac", [(0, "AUTO"), (2, "ON"), (1, "OFF")]),
    "mirrorHeat": ("mirrorHeat", [(0, "OFF"), (1, "ON")]),
    "lights":  ("lights", [(0, "AUTO"), (1, "ON")]),
    "power":   ("hvacOn", [(0, "OFF"), (1, "ON")]),
    "fanAuto": ("blower", [(11, "AUTO")]),
}
TITLES = {"rearAir": "REAR AIR", "defog": "DEFROST", "recirc": "AIR FROM", "ac": "A/C",
          "mirrorHeat": "MIRROR HEAT", "lights": "HEADLIGHTS", "power": "CLIMATE", "fanAuto": "FAN",
          "seatL": "DRIVER", "seatR": "PASSNGR", "seatRL": "LEFT", "seatRC": "MIDDLE", "seatRR": "RIGHT",
          "glove": "GLOVEBOX", "temp-": "-", "temp+": "+", "fan-": "-", "fan+": "+"}
SEATS = ("seatL", "seatR", "seatRL", "seatRC", "seatRR")


def dozing(): return bool(CAR.get("asleep"))


def page():
    stays = PAGES[state["page"]] in STAYS or (PAGES[state["page"]] == "RECORD" and REC is not None and REC.on)
    if state["page"] and not stays and time.monotonic() - state["t"] > (60 if PAGES[state["page"]] in INFO else IDLE_BACK):
        state["page"] = 0
    return state["page"]


def swipe(direction):
    state["page"] = (state["page"] + direction) % len(PAGES)
    state["t"] = time.monotonic()
    WAKE.set()


def temp_c(raw): return 15 + raw * 0.5


def _grid(names, W, H, cols, rows, top=0.16, bottom=0.92):
    g = W * 0.025
    y0, y1 = H * top, H * bottom
    bw = (W - g * (cols + 1)) / cols
    bh = (y1 - y0 - g * (rows - 1)) / rows
    out = []
    for i, n in enumerate(names):
        if n is None: continue
        c, r = i % cols, i // cols
        out.append((n, g + c * (bw + g), y0 + r * (bh + g), bw, bh))
    return out


def buttons(p, W, H):
    """(name, x, y, w, h) in screen pixels."""
    if PAGES[p] == "RECORD":
        return _grid(["record"], W, H, 1, 1, top=0.16, bottom=0.42) + _grid(["mark"], W, H, 1, 1, top=0.60)
    g = W * 0.025
    if p in (1, 2):                                   # big - and + down the sides, value in the middle
        side = W * 0.27
        m, pl = ("temp-", "temp+") if p == 1 else ("fan-", "fan+")
        out = [(m, g, H * 0.16, side, H * 0.50), (pl, W - g - side, H * 0.16, side, H * 0.50)]
        bottom = "power" if p == 1 else "fanAuto"
        out.append((bottom, g, H * 0.70, W - 2 * g, H * 0.22))
        return out
    if p == 3: return _grid(["defog", "recirc", "ac", "rearAir"], W, H, 2, 2)
    if p == 4: return _grid(["seatL", "seatR"], W, H, 2, 1)
    if p == 5: return _grid(["seatRL", "seatRC", "seatRR"], W, H, 3, 1)
    if p == 6:                                        # glovebox full width on top, two below
        top = _grid(["glove"], W, H, 1, 1, bottom=0.50)
        return top + _grid(["lights", "mirrorHeat"], W, H, 2, 1, top=0.54)
    return []


def tap(x, y, W, H):
    state["t"] = time.monotonic()
    if dozing(): WAKE.set(); return None             # the first touch only wakes the screen
    for name, bx, by, bw, bh in buttons(page(), W, H):
        if bx <= x <= bx + bw and by <= y <= by + bh:
            press(name); WAKE.set(); return name
    return None


def press(name):
    if name in ("record", "mark"):
        if REC is not None: REC.toggle() if name == "record" else REC.mark()
        return
    c = CTRL
    if c is None: return
    if name in ("temp-", "temp+"):
        v = max(0, min(26, c.value("tempL") + (1 if name == "temp+" else -1)))
        c.set_many({"tempL": v, "tempR": v})
    elif name in ("fan-", "fan+"):
        cur = c.value("blower")
        cur = 5 if cur in (0, 11) else cur               # from AUTO/OFF, start in the middle
        c.set("blower", max(1, min(10, cur + (1 if name == "fan+" else -1))))
    elif name in SEATS:
        c.set(name, (c.value(name) - 1) % 4)          # Tesla order: 3, 2, 1, off
    elif name == "glove":
        c.set("glove", 1)
    elif name in CYCLES:
        field, seq = CYCLES[name]
        vals = [v for v, _ in seq]
        cur = c.value(field)
        nxt = vals[(vals.index(cur) + 1) % len(vals)] if cur in vals else vals[0]
        c.set(field, nxt)


def value_text(name):
    """(big value text, is the button 'on')"""
    c = CTRL
    if c is None: return "", False
    if name in CYCLES:
        field, seq = CYCLES[name]
        v = c.value(field)
        lab = dict(seq).get(v, str(v))
        if name == "fanAuto": return ("AUTO" if v == 11 else "SET AUTO"), v == 11
        return lab, lab not in ("OFF", "AUTO")
    if name in SEATS:
        v = c.value(name); return "", v > 0
    return "", False
