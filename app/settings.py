"""Settings from the SD card. Every value has a default, so a missing file is fine.

Two small text files sit in the card's `dash` folder and can be edited on any computer:
  settings.conf   screen, touch, units, sleep, logging
  controls.conf   whether the Pi may send requests to the car
Lines are name=value, and lines starting with # are notes.
"""
import os

FOLDER = os.environ.get("TESLADASH_CONF", "/boot/firmware/dash")
DEFAULTS = {
    "units": "auto",          # auto = whatever the car uses, or km / mi
    "temperature": "c",       # c or f
    "sleep_after": "60",      # seconds after the driver leaves before the screen goes dark, 0 = never
    "log": "on",              # drive log on the SD card
    "touch": "on",
    "parking": "off",         # nearest object while creeping, see docs/SAFETY.md
}


def load():
    c = dict(DEFAULTS)
    for name in ("controls.conf", "settings.conf"):
        try:
            with open(os.path.join(FOLDER, name), encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        c[k.strip()] = v.strip().lower()
        except OSError:
            pass
    return c


CONF = load()


def number(name, default):
    try: return float(CONF.get(name, default))
    except ValueError: return float(default)


def metric(s):
    """True for km. `auto` follows the unit the car's own speedometer uses."""
    u = CONF["units"]
    return s.get("car_kmh", True) if u == "auto" else u.startswith("k")


def temp(c):
    """Celsius value as text in the chosen unit."""
    return "%d F" % round(c * 9 / 5 + 32) if CONF["temperature"].startswith("f") else "%d C" % round(c)
