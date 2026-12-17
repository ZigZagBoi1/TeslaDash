"""Reads the touchscreen straight from /dev/input (no libraries).
The PiTFT's STMPE610 is the tested one; any other panel Linux sees as a touchscreen is picked up too.
A horizontal drag is a swipe between pages; a short touch is a tap on a button.
Raw coordinates are mapped to the rotated screen; flip in controls.conf if a tap lands mirrored:
  touch_swap=1  touch_invx=1  touch_invy=0  (measured on this PiTFT at rotate=90)
A swipe fires while the finger is still moving, once it has travelled SWIPE of the width.
Anything that slid too far for a tap but not far enough for a swipe is ignored."""
import glob, os, select, struct, time
import settings, ui

EV_SYN, EV_KEY, EV_ABS, ABS_X, ABS_Y, BTN_TOUCH = 0, 1, 3, 0, 1, 0x14A
FMT = "llHHi"                    # struct input_event on 32-bit ARM
SZ = struct.calcsize(FMT)
SWIPE = 0.12                     # sideways travel (of the width) that turns the page mid-drag
FLICK = 0.05                     # sideways travel that still counts as a swipe when the finger lifts
STILL = 0.05                     # a tap must stay within this; anything in between does nothing
REJOIN = 0.07                    # s: the panel can lose a light finger for a moment mid-swipe
QUIET = 0.35                     # s after a page turn in which taps are ignored


class Gesture:
    """Turns finger down / move / up into ui.swipe or ui.tap. A tap is only sent once the finger
    has been up for REJOIN, so a swipe that briefly loses contact is never read as a tap."""
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.start = self.last = None
        self.far = 0.0; self.fired = False; self.up = None; self.turned = -9.0

    def _swipe(self, dx, t):
        ui.swipe(1 if dx < 0 else -1)                    # right-to-left goes forward
        self.fired = True; self.turned = t

    def down(self, t):
        if self.up is not None and t - self.up <= REJOIN:
            self.up = None; return                       # same gesture, contact came back
        self.poll(t)
        self.start = self.last = None; self.far = 0.0; self.fired = False; self.up = None

    def move(self, x, y, t):
        if self.start is None: self.start = (x, y, t)
        self.last = (x, y)
        dx, dy = x - self.start[0], y - self.start[1]
        self.far = max(self.far, abs(dx), abs(dy))
        if not self.fired and abs(dx) > self.W * SWIPE and abs(dx) > abs(dy): self._swipe(dx, t)

    def lift(self, t):
        self.up = t

    def poll(self, t):
        """Call often: decides what a finished touch was."""
        if self.up is None or t - self.up < REJOIN: return
        up, self.up = self.up, None
        if self.fired or self.start is None: return
        dx, dy = self.last[0] - self.start[0], self.last[1] - self.start[1]
        if abs(dx) > self.W * FLICK and abs(dx) > abs(dy): self._swipe(dx, up)
        elif self.far <= self.W * STILL and up - self.start[2] < 0.8 and self.start[2] - self.turned > QUIET:
            ui.tap(self.start[0], self.start[1], self.W, self.H)


def find_dev():
    for p in sorted(glob.glob("/sys/class/input/event*/device/name")):
        try:
            if "stmpe" in open(p).read().lower():
                return "/dev/input/" + p.split("/")[4]
        except OSError:
            pass
    for p in sorted(glob.glob("/sys/class/input/event*/device/capabilities/key")):
        try:                                     # any other touchscreen: has BTN_TOUCH and an X axis
            words = open(p).read().split(); bits = struct.calcsize("l") * 8
            word = BTN_TOUCH // bits
            key = int(words[-1 - word], 16) >> (BTN_TOUCH % bits) & 1 if len(words) > word else 0
            if key and int(open(p[:-3] + "abs").read().split()[-1], 16) & 1:
                return "/dev/input/" + p.split("/")[4]
        except (OSError, ValueError):
            pass
    return None


def is_pitft(dev):
    try: return "stmpe" in open("/sys/class/input/%s/device/name" % dev.split("/")[-1]).read().lower()
    except OSError: return False


def axis_range(f, axis):
    """Lowest and highest value the panel reports, asked from the driver (EVIOCGABS)."""
    import fcntl
    b = fcntl.ioctl(f, (2 << 30) | (24 << 16) | (0x45 << 8) | (0x40 + axis), bytes(24))
    _, lo, hi, _, _, _ = struct.unpack("6i", b)
    return (lo, hi) if hi > lo else (0, 4095)


def mapper(W, H, conf, pitft, xr=(0, 4095), yr=(0, 4095)):
    """Function from raw touch values to screen pixels. The PiTFT sits turned by 90 degrees, other
    panels usually line up; touch_swap / touch_invx / touch_invy in settings.conf override either."""
    preset = {"touch_swap": "1", "touch_invx": "1", "touch_invy": "0"} if pitft else {}
    swap, invx, invy = (conf.get(k, preset.get(k, "0")) == "1" for k in ("touch_swap", "touch_invx", "touch_invy"))
    if conf.get("flip") == "on": invx, invy = not invx, not invy            # screen mounted upside down

    def to_screen(rx, ry):
        a, b = (rx - xr[0]) / (xr[1] - xr[0]), (ry - yr[0]) / (yr[1] - yr[0])
        x, y = (b, a) if swap else (a, b)
        if invx: x = 1 - x
        if invy: y = 1 - y
        return x * W, y * H
    return to_screen


def run(W, H, conf):
    if conf.get("touch") == "off": return
    while True:
        dev = find_dev()
        if not dev:                              # the PiTFT overlay finds the chip but does not
            os.system("modprobe stmpe_ts 2>/dev/null")   # load the touchscreen driver by itself
            time.sleep(2); continue
        try:
            with open(dev, "rb", buffering=0) as f:
                rx = ry = None; down = False; g = Gesture(W, H)
                pitft = is_pitft(dev)            # its driver reports the full 0..4095, and 0 is noise
                to_screen = mapper(W, H, conf, pitft) if pitft else \
                    mapper(W, H, conf, pitft, axis_range(f, ABS_X), axis_range(f, ABS_Y))
                while True:
                    if g.up is not None and not select.select([f], [], [], 0.02)[0]:
                        g.poll(time.monotonic()); continue
                    ev = f.read(SZ)
                    if not ev or len(ev) < SZ: raise OSError("touch gone")
                    _, _, typ, code, val = struct.unpack(FMT, ev)
                    now = time.monotonic()
                    if typ == EV_ABS and code == ABS_X: rx = val
                    elif typ == EV_ABS and code == ABS_Y: ry = val
                    elif typ == EV_KEY and code == BTN_TOUCH:
                        down = bool(val)
                        g.down(now) if down else g.lift(now)
                    elif typ == EV_SYN and down and rx is not None and ry is not None and (rx and ry or not pitft):
                        g.move(*to_screen(rx, ry), now)
        except OSError:
            time.sleep(1)
