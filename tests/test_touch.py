import common, unittest
import touch, ui


def line(t0, x0, x1, y0, y1, n=8, d=.15):
    return [(t0 + d * i / n, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]


CASES = [
    ("tap", [line(0, 160, 162, 200, 201)], ["tap"]),
    ("shaky tap", [line(0, 160, 172, 200, 192)], ["tap"]),
    ("swipe left over a button", [line(0, 200, 80, 200, 205)], ["next"]),
    ("swipe right", [line(0, 80, 200, 200, 205)], ["back"]),
    ("short flick left", [line(0, 160, 138, 200, 203, 3, .05)], ["next"]),
    ("vertical smear", [line(0, 160, 165, 200, 150)], []),
    ("swipe that loses contact", [line(0, 200, 192, 200, 200, 2, .03), line(.08, 185, 90, 200, 203)], ["next"]),
    ("bounce right after a swipe", [line(0, 200, 80, 200, 200), line(.30, 80, 80, 200, 200, 2, .03)], ["next"]),
    ("two quick taps", [line(0, 160, 160, 200, 200, 2, .05), line(.2, 160, 160, 200, 200, 2, .05)], ["tap", "tap"]),
    ("long press", [line(0, 160, 160, 200, 200, 8, 1.5)], []),
]


class Touch(unittest.TestCase):
    def test_gestures(self):
        log, old = [], (ui.swipe, ui.tap)
        ui.swipe = lambda d: log.append("next" if d > 0 else "back")
        ui.tap = lambda x, y, W, H: log.append("tap")
        try:
            for name, contacts, want in CASES:
                with self.subTest(name):
                    log.clear(); g = touch.Gesture(320, 240)
                    for c in contacts:
                        g.down(c[0][0])
                        for t, x, y in c: g.move(x, y, t)
                        g.lift(c[-1][0] + .01)
                        for i in range(1, 4): g.poll(c[-1][0] + .01 + i * .02)
                    g.poll(99); self.assertEqual(log, want)
        finally: ui.swipe, ui.tap = old

    def test_mapping(self):
        pitft = touch.mapper(320, 240, {}, True)
        self.assertEqual(pitft(0, 4095), (0, 0))                  # raw corner to top left
        self.assertEqual(touch.mapper(320, 240, {"flip": "on"}, True)(0, 4095), (320, 240))
        other = touch.mapper(800, 480, {}, False, (0, 800), (0, 480))
        self.assertEqual(other(400, 120), (400, 120))
        self.assertEqual(touch.mapper(800, 480, {"touch_invx": "1"}, False, (0, 800), (0, 480))(200, 120), (600, 120))


if __name__ == "__main__": unittest.main()
