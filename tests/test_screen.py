"""Draws every page on many screen sizes and checks nothing overlaps or falls off."""
import common, itertools, time, unittest
import demo, fbdash as F, power, settings, ui

SIZES = [(320, 240), (480, 320), (800, 480), (1024, 600), (1280, 400), (240, 320), (480, 800)]


class FakeControls:
    msg = ""
    def value(self, field): return 2


class Boxes(F.Canvas):
    """Remembers the box around each widget."""
    def __init__(self, *a): super().__init__(*a); self.boxes = []; self.cur = None
    def rect(self, x, y, w, h, c):
        if self.cur is not None: self.cur.append((x, y, x + w, y + h))
        super().rect(x, y, w, h, c)
    def _widget(self, name, draw, a):
        if self.cur is not None: return draw(*a)
        self.cur = []; draw(*a); b = self.cur; self.cur = None
        if b: self.boxes.append((name, min(i[0] for i in b), min(i[1] for i in b), max(i[2] for i in b), max(i[3] for i in b)))
    def text(self, *a): self._widget("text " + a[0], super().text, a)
    def seg(self, *a): self._widget("speed", super().seg, a)
    def tri(self, *a): self._widget("arrow", super().tri, a)
    def car(self, *a): self._widget("car", super().car, a)
    def battery(self, *a): self._widget("battery", super().battery, a)
    def sign(self, *a): self._widget("sign", super().sign, a)


class Screen(unittest.TestCase):
    def setUp(self):
        ui.CTRL = FakeControls(); self.conf = dict(settings.CONF); ui.state["page"] = 0
    def tearDown(self):
        ui.CTRL = None; settings.CONF.clear(); settings.CONF.update(self.conf); ui.state["page"] = 0

    def test_dashboard_fits_every_size(self):
        now = 4000.1
        for (W, H), speed, limit, door in itertools.product(SIZES, (0, 111, 188, 200), (None, 50, 110), (False, True)):
            cv = Boxes(W, H, 16)
            F.render(cv, dict(demo.state(3), t=now, ui_speed=speed, speed_kph=speed, speed_limit=limit, door_fr=door,
                              left=True, right=True, ap=1, soc=100, range_km=488), now)
            for n, x0, y0, x1, y1 in cv.boxes:
                self.assertTrue(x0 >= -1 and y0 >= -1 and x1 <= W + 1 and y1 <= H + 1, (W, H, n))
            for a, b in itertools.combinations(cv.boxes, 2):
                hit = a[1] < b[3] - 1 and b[1] < a[3] - 1 and a[2] < b[4] - 1 and b[2] < a[4] - 1
                self.assertFalse(hit, (W, H, a, b))

    def test_autopilot_page_fits(self):
        now, page = 4000.1, ui.PAGES.index("AUTOPILOT")
        for (W, H), lanes, out, speed in itertools.product(SIZES, (None, 1, 5, 6, 7, 8, 9, 31), (None, 290), (0, 188)):
            ui.state.update(page=page, t=time.monotonic()); cv = Boxes(W, H, 16)
            F.render(cv, dict(demo.state(3), t=now, lanes=lanes, exit_m=out, exit_side="R", ui_speed=speed, ap=1,
                              blind_l=True, blind_r=True, left=False, right=False), now)
            for n, x0, y0, x1, y1 in cv.boxes:
                self.assertTrue(x0 >= -1 and y0 >= -1 and x1 <= W + 1 and y1 <= H + 1, (W, H, n))
            for a, b in itertools.combinations(cv.boxes, 2):
                hit = a[1] < b[3] - 1 and b[1] < a[3] - 1 and a[2] < b[4] - 1 and b[2] < a[4] - 1
                self.assertFalse(hit, (W, H, a, b))

    def test_autopilot_page_stays_until_swiped(self):
        ui.state.update(page=ui.PAGES.index("AUTOPILOT"), t=time.monotonic() - 999); self.assertNotEqual(ui.page(), 0)
        ui.state.update(page=ui.PAGES.index("CLIMATE"), t=time.monotonic() - 999); self.assertEqual(ui.page(), 0)
        ui.swipe(-1); self.assertEqual(ui.PAGES[ui.page()], "AUTOPILOT")          # one swipe back from the speed

    def test_exit_text(self):
        self.assertEqual(F.exit_text({"exit_m": 240, "exit_side": "R"}), "EXIT RIGHT 240 m")
        self.assertEqual(F.exit_text({"exit_m": 240, "exit_side": "R", "car_kmh": False}), "EXIT RIGHT 800 ft")
        self.assertIsNone(F.exit_text({"exit_m": None}))

    def test_every_page_draws(self):
        for (W, H), page, bpp in itertools.product(SIZES, range(len(ui.PAGES)), (16, 24, 32)):
            ui.state.update(page=page, t=time.monotonic())
            F.render(F.Canvas(W, H, bpp), dict(demo.state(1), t=10.0, nav=True, nav_min=12), 10.0)

    def test_empty_car(self):
        for page in range(len(ui.PAGES)):
            ui.state.update(page=page, t=time.monotonic()); F.render(F.Canvas(320, 240, 16), {}, 10.0)

    def test_flip_twice_is_the_same(self):
        cv = F.Canvas(320, 240, 16, 700); F.render(cv, dict(demo.state(1), t=10.0), 10.0)
        again = F.Canvas(320, 240, 16, 700); again.buf = F.flipped(cv)
        self.assertNotEqual(again.buf, cv.buf); self.assertEqual(F.flipped(again), cv.buf)

    def test_units(self):
        settings.CONF["units"] = "mi"; s = {"car_kmh": True}
        self.assertEqual(round(F.in_unit(100, s)), 62); self.assertEqual(F.far(100), "62 mi")
        settings.CONF["units"] = "auto"
        self.assertEqual(F.in_unit(100, s), 100); self.assertEqual(F.in_unit(62, {"car_kmh": False}), 62)

    def test_parking_is_opt_in(self):
        s = {"gear": "R", "speed_kph": 2, "park_r": 45}
        settings.CONF["parking"] = "off"; self.assertIsNone(F.parking(s))
        settings.CONF["parking"] = "on"; self.assertEqual(F.parking(s)[0], "REAR 45 cm")
        self.assertIsNone(F.parking(dict(s, speed_kph=30)))


class Sleep(unittest.TestCase):
    def test_sleep_and_wake(self):
        seen, old = [], power.hardware
        power.hardware = seen.append
        try:
            z = power.Sleeper(); z.start = 0
            def run(a, b, touch=-99, **s): return [z.update(dict(s, t=t), t, touch) for t in range(a, b)][-1]
            self.assertFalse(run(100, 130, gear="P", seat=True))
            self.assertFalse(run(130, 185, gear="P", seat=False))
            self.assertTrue(run(185, 200, gear="P", seat=False))          # a minute after leaving
            self.assertFalse(run(200, 201, gear="P", seat=True))          # back in the seat
            self.assertFalse(run(201, 400, gear="D", seat=False))         # never while in gear
            self.assertTrue(run(400, 500, gear="-", seat=False))
            self.assertFalse(run(500, 501, touch=500, gear="-", seat=False))
            self.assertEqual(seen, [False, True, False, True])
        finally: power.hardware = old


if __name__ == "__main__": unittest.main()
