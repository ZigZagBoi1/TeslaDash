"""Reads the CAN bus on the Pi, or replays a recording on a PC.

The kernel only hands over the IDs listed here, which is what keeps a Raspberry Pi 2 fast enough.
A signal added in decode.py needs its ID in IDS as well.
"""
import os, socket, struct, time

from decode import decode

IDS = (0x257, 0x118, 0x132, 0x292, 0x33A, 0x3F5, 0x3E9, 0x39B, 0x318, 0x129,
       0x31F, 0x321, 0x3B6, 0x102, 0x103, 0x3D8, 0x261, 0x252, 0x2E1, 0x3C2, 0x3A1, 0x352, 0x23E, 0x238, 0x3FD,
       0x273, 0x2F3, 0x3B3)   # the last three: the car's own control requests, mirrored by control.py
CTRL_IDS = (0x273, 0x2F3, 0x3B3)
SLEEP_IDS = (0x118, 0x3C2, 0x102)      # gear, driver seat, driver door: enough to know when to wake


# ---------------------------------------------------------------- CAN sources
def _ctrl():
    try:
        import ui
        return ui.CTRL
    except Exception:
        return None


def _listen_only():
    try:
        import control
        return control.read_conf().get("tx") != "on"
    except Exception:
        return True


def _bring_up(iface):
    """Fallback if systemd-networkd has not configured a freshly plugged adapter yet."""
    import subprocess
    try:
        if open("/sys/class/net/%s/operstate" % iface).read().strip() == "up":
            return
    except OSError:
        return                                  # not plugged in
    subprocess.run("ip link set %s down; ip link set %s up type can bitrate 500000 listen-only %s"
                   % (iface, iface, "on" if _listen_only() else "off"), shell=True, timeout=5)


def can_reader(st, lock, iface):
    """Raw SocketCAN with kernel filters. Raises OSError when the adapter is missing or goes away;
    the caller retries, so unplugging and replugging the adapter needs no restart."""
    _bring_up(iface)
    s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
    try:
        def listen(ids):
            s.setsockopt(socket.SOL_CAN_RAW, socket.CAN_RAW_FILTER,
                         b"".join(struct.pack("=II", i, 0x7FF) for i in ids))
        listen(IDS); dozing = False
        s.bind((iface,))
        s.settimeout(3)
        fmt = "=IB3x8s"
        while True:
            if bool(st.get("asleep")) != dozing:         # set by the screen loop, see power.py
                dozing = not dozing; listen(SLEEP_IDS if dozing else IDS)
            try:
                cid, dlc, data = struct.unpack(fmt, s.recv(16))
            except socket.timeout:
                if not os.path.exists("/sys/class/net/" + iface):
                    raise OSError("adapter unplugged")
                _bring_up(iface)
                continue
            cid &= 0x7FF
            with lock:
                if decode(cid, data[:dlc], st):
                    st["t"] = time.monotonic()
            if cid in CTRL_IDS:
                c = _ctrl()
                if c is not None:
                    try: c.on_frame(cid, data[:dlc])
                    except Exception: pass
    finally:
        s.close()


def replay_reader(st, lock, path, speed):
    while True:
        t0 = None; w0 = time.monotonic()
        with open(path) as f:
            for line in f:
                p = line.split(",")
                if p[0] != "F":
                    continue
                arb = int(p[3], 16)
                if arb not in IDS:
                    continue
                t = float(p[2])
                if t0 is None:
                    t0 = t
                lag = (t - t0) / speed - (time.monotonic() - w0)
                if lag > 0:
                    time.sleep(lag)
                with lock:
                    if decode(arb, bytes.fromhex(p[6].strip()), st):
                        st["t"] = time.monotonic()
