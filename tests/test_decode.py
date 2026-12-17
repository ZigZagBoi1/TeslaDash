import common, unittest
import decode as module
from decode import decode


def frame(*fields, n=8):
    v = 0
    for start, value in fields: v |= value << start
    return v.to_bytes(n, "little")


class Decode(unittest.TestCase):
    def test_speed_and_gear(self):
        st = {}; decode(0x257, frame((12, 1125), (24, 50), (33, 1)), st); decode(0x118, frame((21, 4)), st)
        self.assertAlmostEqual(st["speed_kph"], 50, places=1); self.assertEqual((st["ui_speed"], st["car_kmh"], st["gear"]), (50, True, "D"))

    def test_seat_and_belt(self):
        st = {}; decode(0x3C2, frame((48, 2), (50, 2)), st); self.assertTrue(st["seat"])
        decode(0x3C2, frame((48, 1), (50, 1)), st); self.assertFalse(st["seat"])

    def test_route(self):
        st = {}; decode(0x238, frame((29, 1)), st); decode(0x3FD, frame((0, 2), (17, 12)), st)
        self.assertEqual((st["nav"], st["nav_min"]), (True, 12))
        decode(0x3FD, frame((0, 1), (17, 99)), st); self.assertEqual(st["nav_min"], 12)

    def test_lanes_and_exit(self):
        st = {}; decode(0x39B, frame((0, 6), (46, 7)), st); self.assertEqual((st["ap"], st["lanes"]), (6, 7))
        decode(0x238, frame((32, 24), (39, 1)), st); self.assertEqual((st["exit_m"], st["exit_side"]), (240, "R"))
        decode(0x238, frame((32, 30)), st); self.assertIsNone(st["exit_m"])

    def test_parking(self):
        module._near.update({1: [], 2: []})
        st = {}; decode(0x23E, frame((0, 85), (32, 2)), st); decode(0x23E, frame((0, 120), (32, 2)), st)
        self.assertEqual((st["park_r"], st["park_f"]), (85, None))

    def test_garbage_never_crashes(self):
        import dash, random
        random.seed(1); st = {}
        for i in dash.IDS:
            for n in range(9):
                for _ in range(60): decode(i, random.randbytes(n), st)


if __name__ == "__main__": unittest.main()
