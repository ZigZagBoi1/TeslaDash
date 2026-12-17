"""What TeslaDash may send to the car. If one of these fails, do not plug it into a car."""
import common, threading, time, unittest
import control

CAR = {0x2F3: bytes.fromhex("8969010400600002"), 0x273: bytes.fromhex("81e11040c8033011"),
       0x3B3: bytes.fromhex("908005308000a880")}


class Recorder(control.Controller):
    """Collects frames instead of sending them."""
    def _tx(self, arb, data): self.sent.append((arb, data))


def make(gear="P", speed=0, **conf):
    control.read_conf = lambda: dict({"tx": "on", "parked_only": "off", "fallback": "off"}, **conf)
    st = {"gear": gear, "speed_kph": speed}
    c = Recorder(st, threading.Lock()); c.sent = []
    for arb in CAR: c.on_frame(arb, CAR[arb])
    return st, c


def field(data, name):
    _, start, length = control.FIELDS[name]
    return control._get(int.from_bytes(data, "little"), start, length)


class Sending(unittest.TestCase):
    def test_off_by_default(self):
        import importlib
        importlib.reload(control)
        self.assertEqual(control.read_conf()["tx"], "off")
        self.assertEqual(control.read_conf()["parked_only"], "on")

    def test_only_the_tapped_field_changes(self):
        for name, value in (("seatL", 3), ("blower", 7), ("lights", 1), ("defog", 2)):
            st, c = make(); c.set(name, value)
            arb, start, length = control.FIELDS[name]
            self.assertTrue(c.sent)
            for a, d in c.sent:
                self.assertEqual(a, arb); self.assertEqual(field(d, name), value)
                diff = int.from_bytes(d, "little") ^ int.from_bytes(CAR[arb], "little")
                self.assertEqual(diff & ~(((1 << length) - 1) << start), 0)

    def test_tx_off_sends_nothing(self):
        st, c = make(tx="off")
        self.assertFalse(c.set("blower", 5)); c.on_frame(0x2F3, CAR[0x2F3]); self.assertEqual(c.sent, [])

    def test_parked_only(self):
        st, c = make("D", 50, parked_only="on")
        self.assertFalse(c.set("blower", 5)); self.assertEqual(c.sent, [])

    def test_glovebox_needs_park(self):
        st, c = make("D", 50); self.assertFalse(c.set("glove", 1))
        st, c = make("P"); c.set("glove", 1); st["gear"] = "D"; c.sent.clear()
        c.on_frame(0x3B3, CAR[0x3B3]); self.assertEqual(c.sent, [])

    def test_silent_when_the_car_is_doing_something_risky(self):
        for arb, fields in control.MUST_BE_ZERO.items():
            for start, length in fields:
                st, c = make()
                busy = int.from_bytes(CAR[arb], "little") | 1 << start
                c.on_frame(arb, busy.to_bytes(8, "little")); c.sent.clear()
                c.set({0x273: "seatL", 0x3B3: "lights"}[arb], 1)
                self.assertEqual(c.sent, [], "%03X bit %d" % (arb, start))

    def test_lets_go_when_changed_elsewhere(self):
        st, c = make(); c.set("blower", 7)
        app = control._put(int.from_bytes(CAR[0x2F3], "little"), 16, 4, 3)
        c.on_frame(0x2F3, app.to_bytes(8, "little")); self.assertNotIn("blower", c.latch)

    def test_kept_through_gear_changes(self):
        st, c = make(); c.set_many({"tempL": 24, "tempR": 24}); c.set("blower", 2)
        for g in "RDNDRDP":
            st["gear"] = g; c.sent.clear(); c.on_frame(0x2F3, CAR[0x2F3])
            self.assertEqual((field(c.sent[-1][1], "tempL"), field(c.sent[-1][1], "blower")), (24, 2))

    def test_car_off_drops_heat(self):
        st, c = make(); c.set("seatL", 3); st["gear"] = "-"; c.sent.clear()
        c.on_frame(0x273, CAR[0x273]); self.assertEqual(c.sent, []); self.assertNotIn("seatL", c.latch)

    def test_driver_door_in_park_drops_heat(self):
        st, c = make(); c.set("seatL", 3); st["door_fl"] = True; c.sent.clear()
        c.on_frame(0x273, CAR[0x273]); self.assertEqual(c.sent, [])

    def test_empty_seat_in_park_drops_heat_after_a_moment(self):
        st, c = make(); c.set("seatL", 3); st["seat"] = False
        c.on_frame(0x273, CAR[0x273]); self.assertIn("seatL", c.latch)
        c.empty_since -= 6; c.on_frame(0x273, CAR[0x273]); self.assertNotIn("seatL", c.latch)

    def test_fallback_only_if_asked(self):
        for mode, expect in (("off", False), ("on", True)):
            st, c = make(fallback=mode); c.set("blower", 4); c.sent.clear()
            c.tpl = {a: (d, t - 10) for a, (d, t) in c.tpl.items()}
            time.sleep(0.8); self.assertEqual(bool(c.sent), expect)


if __name__ == "__main__": unittest.main()
