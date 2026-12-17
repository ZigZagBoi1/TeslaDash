"""A made-up drive, for trying TeslaDash on a PC. Nothing here comes from a real car."""
import math, time


def state(t):
    """Car values t seconds into the pretend drive."""
    speed = max(0, 52 + 45 * math.sin(t / 14))
    return {"gear": "D", "ui_speed": round(speed), "speed_kph": speed, "car_kmh": True,
            "speed_limit": 50 if speed < 60 else 100, "power_kw": 38 * math.cos(t / 14),
            "soc": 64, "range_km": 270, "steer": 25 * math.sin(t / 5), "ap": 6 if t % 60 > 30 else 2,
            "lanes": (8, 6, 7)[int(t / 10) % 3] if speed > 45 else 5,
            "exit_m": 300 - int(t % 60) * 20 if t % 60 < 15 else None, "exit_side": "R",
            "left": t % 40 < 6, "right": 20 < t % 40 < 26, "blind_l": 30 < t % 60 < 34,
            "utc": time.gmtime()[:6], "belt": True, "seat": True,
            "odo": 50012.4, "trip_odo0": 50000.0, "trip_wh": 1900, "trip_t0": time.monotonic() - 1300,
            "out_c": 4, "v12": 13.6, "washer": 2, "brake_fluid": 2, "cool_batt": 18, "cool_motor": 24, "max_regen": 60,
            **{"bar_" + k: 2.9 for k in ("fl", "fr", "rl", "rr")}, **{"tc_" + k: 12 for k in ("fl", "fr", "rl", "rr")}}


def run(st, lock):
    t0 = time.monotonic()
    while True:
        now = time.monotonic()
        with lock: st.update(state(now - t0), t=now)
        time.sleep(0.04)
