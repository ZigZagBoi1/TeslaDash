"""Hand-written decoders for the few Model 3 frames the dashboard needs.
Bit layouts from opendbc tesla_model3_wardell.dbc (Intel / little-endian)."""

def _u(d, start, size):
    return (int.from_bytes(d, "little") >> start) & ((1 << size) - 1)

def _s(d, start, size):
    v = _u(d, start, size)
    return v - (1 << size) if v & (1 << (size - 1)) else v

import time

GEARS = {1: "P", 2: "R", 3: "N", 4: "D"}

_near = {1: [], 2: []}                                  # recent distances: 1 front, 2 rear


def _park(cm, side, st):
    """0x23E: distance to the nearest object in cm, 500 = nothing. Found by comparing it with how far
    the car rolled. Frames jump between objects, so keep the closest of the last 0.4 s on each side."""
    now = time.monotonic()
    if side in _near and 0 < cm < 500: _near[side].append((now, cm))
    for k, name in ((1, "park_f"), (2, "park_r")):
        _near[k] = [x for x in _near[k] if now - x[0] < 0.4]
        st[name] = min((x[1] for x in _near[k]), default=None)


def decode(arb, d, st):
    """Update dict st in place from one frame. Returns True if something changed."""
    if arb == 0x257 and len(d) >= 5:                    # DI_speed
        raw = _u(d, 12, 12)
        if raw != 4095:
            st["speed_kph"] = raw * 0.08 - 40
        ui = _u(d, 24, 9)
        if ui != 511:
            st["ui_speed"] = ui
            st["car_kmh"] = _u(d, 33, 1) == 1             # unit of the speed and the limit on this car
        return True
    if arb == 0x118 and len(d) >= 3:                    # DriveSystemStatus
        g = GEARS.get(_u(d, 21, 3), "-")
        now = time.monotonic()
        if g == "-":
            st.setdefault("off_t", now)
        elif now - st.pop("off_t", now) > 60:           # car was off for over a minute: new trip
            for k in ("trip_odo0", "trip_wh", "trip_t0"): st.pop(k, None)
        if g != "-": st.setdefault("trip_t0", now)
        st["gear"] = g
        return True
    if arb == 0x132 and len(d) >= 4:                    # HV battery volts / amps
        v = _u(d, 0, 16) * 0.01
        a = _s(d, 16, 16) * -0.1
        st["power_kw"] = kw = v * a / 1000.0
        now = time.monotonic(); dt = now - st.get("kw_t", now); st["kw_t"] = now
        if 0 < dt < 2 and st.get("gear", "-") != "-":
            st["trip_wh"] = st.get("trip_wh", 0.0) + kw * dt / 3.6
        return True
    if arb == 0x292 and len(d) >= 3:                    # BMS state of charge
        # This figure still counts the hidden reserve: the car's own range reaches 0 at about 8 % here.
        # Take the reserve out, so 0 % on the screen means nothing usable is left.
        full, spare = st.get("pack_kwh", 43.8), st.get("reserve_kwh", 4.02)
        raw = _u(d, 10, 10) * 0.1
        st["soc_raw"] = raw
        st["soc"] = max(0.0, (raw / 100 * full - spare) / (full - spare) * 100)
        return True
    if arb == 0x352 and len(d) >= 8:                    # battery energy, alternating pages (0.02 kWh)
        v = _u(d, 16, 16) * 0.02
        if _u(d, 0, 2) == 0 and 30 < v < 110: st["pack_kwh"] = v
        if _u(d, 0, 2) == 1 and 1 < v < 8: st["reserve_kwh"] = v
        return True
    if arb == 0x33A and len(d) >= 7:                    # UI range (miles)
        st["range_km"] = _u(d, 0, 10) * 1.609344
        return True
    if arb == 0x3F5 and len(d) >= 1:                    # front lighting: indicators
        st["left"] = _u(d, 0, 2) != 0
        st["right"] = _u(d, 2, 2) != 0
        return True
    if arb == 0x3E9 and len(d) >= 2:                    # Autopilot blinker request
        st["ap_blink"] = {1: "L", 2: "R"}.get(_u(d, 8, 3), "")
        return True
    if arb == 0x39B and len(d) >= 6:                    # DAS_status (verified on this car: 6 = FSD active)
        st["lanes"] = _u(d, 46, 5) if len(d) >= 7 else None     # Autopilot's lane change state, see LANES in fbdash.py
        st["ap"] = _u(d, 0, 4)
        st["hands"] = _u(d, 42, 4)
        st["blind_l"], st["blind_r"] = _u(d, 4, 2) in (1, 2), _u(d, 6, 2) in (1, 2)   # car beside you
        st["fcw"] = _u(d, 22, 2) == 1
        sl = _u(d, 8, 5) * 5                            # DAS_fusedSpeedLimit, 31 -> NONE, 0 -> unknown
        st["speed_limit"] = sl if 0 < sl < 155 else None
        return True
    if arb == 0x31F and len(d) >= 8:                    # tire pressure (bar) and temperature (C)
        for i, k in enumerate(("fl", "fr", "rl", "rr")):
            if d[2 * i] not in (0, 255):                # 0 / 255 = sensor asleep: keep the last value
                st["bar_" + k] = d[2 * i] * 0.025
                st["tc_" + k] = d[2 * i + 1] - 40 if d[2 * i + 1] < 250 else None
        return True
    if arb == 0x321 and len(d) >= 6:                    # outside temperature, filtered
        if d[5] not in (0, 255): st["out_c"] = d[5] * 0.5 - 40
        a, b = _u(d, 0, 10), _u(d, 10, 11)
        if 0 < a < 1023: st["cool_batt"] = a * 0.125 - 40
        if 0 < b < 2047: st["cool_motor"] = b * 0.125 - 40
        st["brake_fluid"] = _u(d, 22, 2)                # 1 low, 2 normal
        st["washer"] = _u(d, 32, 2)                     # 1 low, 2 normal
        return True
    if arb == 0x3B6 and len(d) >= 4:                    # odometer
        raw = _u(d, 0, 32)
        if raw not in (0, 0xFFFFFFFF):
            st["odo"] = raw * 0.001
            if st.get("gear", "-") != "-": st.setdefault("trip_odo0", st["odo"])
        return True
    if arb in (0x102, 0x103) and len(d) >= 1:           # door latches: 2 = closed, 1 = open
        f, r = ("door_fl", "door_rl") if arb == 0x102 else ("door_fr", "door_rr")
        st[f], st[r] = _u(d, 0, 4) in (1, 5), _u(d, 4, 4) in (1, 5)      # 5 = ajar
        if arb == 0x103 and len(d) >= 8: st["trunk"] = _u(d, 56, 4) in (1, 5)
        return True
    if arb == 0x238 and len(d) >= 5:                    # road data: is a route set, and the next motorway exit
        st["nav"] = _u(d, 29, 1) == 1
        m = _u(d, 32, 5)                                # steps of 10 m, 30 and 31 = nothing within 300 m
        st["exit_m"] = m * 10 if m < 30 else None
        st["exit_side"] = "L" if _u(d, 38, 1) else "R" if _u(d, 39, 1) else None
        return True
    if arb == 0x3FD and len(d) >= 4:                    # page 2: minutes to the destination, the car's estimate
        if _u(d, 0, 3) == 2: st["nav_min"] = _u(d, 17, 7)
        return True
    if arb == 0x23E and len(d) >= 5:                    # parking distance, see _park()
        _park(_u(d, 0, 9), _u(d, 32, 2), st)
        return True
    if arb == 0x3C2 and len(d) >= 7:                    # driver belt and seat switches: 1 open / empty, 2 buckled / occupied
        if _u(d, 0, 2) == 0 and _u(d, 50, 2) in (1, 2): st["seat"] = _u(d, 50, 2) == 2
        if _u(d, 0, 2) == 0 and _u(d, 48, 2) in (1, 2): st["belt"] = _u(d, 48, 2) == 2
        return True
    if arb == 0x3A1 and len(d) >= 5:                    # passenger seat occupied and not buckled
        if _u(d, 0, 1) == 0: st["pass_unbelted"] = _u(d, 34, 2) == 1
        return True
    if arb == 0x261 and len(d) >= 7:                    # 12 V battery (one of several alternating pages)
        v = _u(d, 32, 12) * 0.00544368
        if _u(d, 0, 2) == 1 and _u(d, 49, 1) and 6 < v < 18: st["v12"] = v
        return True
    if arb == 0x252 and len(d) >= 4:                    # what the battery allows right now (kW)
        st["max_regen"], st["max_power"] = _u(d, 0, 16) * 0.01, _u(d, 16, 16) * 0.013
        return True
    if arb == 0x2E1 and len(d) >= 1:                    # frunk latch
        if _u(d, 0, 3) == 0: st["frunk"] = _u(d, 3, 4) in (1, 5)
        return True
    if arb == 0x3D8 and len(d) >= 2:                    # elevation (m)
        st["elev"] = _u(d, 0, 14)
        return True
    if arb == 0x318 and len(d) >= 6:                    # ID318 system time, broadcast by the car (UTC)
        if not (1 <= d[1] <= 12 and 1 <= d[4] <= 31 and d[3] < 24 and d[5] < 60 and d[2] < 60):
            return False                                # seen right after power-up: minute 137
        st["utc"] = (2000 + d[0], d[1], d[4], d[3], d[5], d[2])   # year, month, day, hour, minute, second
        return True
    if arb == 0x129 and len(d) >= 4:                    # SCCM steering-angle sensor
        st["steer"] = _u(d, 16, 14) * 0.1 - 819.2       # degrees, + is right
        return True
    return False
