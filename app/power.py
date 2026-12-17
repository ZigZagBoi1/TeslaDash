"""Sleep: when nobody is in the driver's seat the screen goes dark and the Pi idles.

The Pi cannot switch itself fully off and back on, so this saves power but does not replace
unplugging it for a long stay. It wakes by itself when someone sits down, a gear is selected or
the screen is touched.
"""
import glob, time
import settings

TOUCHED_S = 30                     # stay awake this long after a touch


class Sleeper:
    def __init__(self):
        self.after = settings.number("sleep_after", 60)
        self.start = time.monotonic()
        self.away_since = None
        self.asleep = False

    def update(self, s, now, touched):
        """Call on every screen refresh. Returns True while the screen should be dark."""
        silent = now - s.get("t", self.start) > 3
        driving = s.get("gear") in ("R", "N", "D")
        seat = s.get("seat")                           # True, False, or None on a car that does not say
        empty = seat is False or (seat is None and s.get("gear") == "-")
        away = silent or (empty and not driving)
        if not away or now - touched < TOUCHED_S or not self.after:
            self.away_since = None
        elif self.away_since is None:
            self.away_since = now
        asleep = self.away_since is not None and now - self.away_since >= self.after
        if asleep != self.asleep:
            self.asleep = asleep
            hardware(not asleep)
        return asleep


_governor = {}                     # each core's own setting, put back on waking


def hardware(on):
    """Backlight and processor speed. Not every screen has a switchable backlight: that is fine."""
    for p in glob.glob("/sys/class/backlight/*/bl_power"): _write(p, "0" if on else "4")
    for p in glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor"):
        if on:
            if p in _governor: _write(p, _governor[p])
        else:
            try: _governor[p] = open(p).read().strip()
            except OSError: continue
            _write(p, "powersave")


def _write(path, text):
    try:
        with open(path, "w") as f: f.write(text)
    except OSError:
        pass
