import common, pathlib, struct, sys, tempfile, threading, time, unittest
import logger, recorder, ui
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import convert_recording


class FakeSocket:
    """Hands out frames as the kernel would."""
    def __init__(self): self.queue = []; self.closed = False
    def send(self, cid, data): self.queue.append(struct.pack("=IB3x8s", cid, len(data), data.ljust(8, b"\0")))
    def recv(self, n):
        if not self.queue: raise BlockingIOError
        return self.queue.pop(0)
    def close(self): self.closed = True


class Recording(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.real = (logger.DIR, logger._mount, logger.free_mb, recorder.SAVE_S, recorder.MAX_S)
        logger.DIR = self.tmp.name; self.mode = []; logger._mount = lambda m: (self.mode.append(m), True)[1]
        logger.free_mb = lambda: 400
        self.st = {"utc": (2026, 1, 1, 12, 0, 0), "saved": True}
        self.r = recorder.Recorder(self.st, threading.Lock()); self.sock = FakeSocket(); self.r._open = lambda: self.sock

    def tearDown(self):
        logger.DIR, logger._mount, logger.free_mb, recorder.SAVE_S, recorder.MAX_S = self.real; self.tmp.cleanup(); ui.REC = None

    def stop(self): self.r.toggle(); self.r._thread.join(5); self.assertFalse(self.r._thread.is_alive())

    def files(self): return list(pathlib.Path(self.tmp.name).glob("*.tdr"))

    def test_records_marks_and_leaves_out_private_messages(self):
        self.r.toggle(); self.assertFalse(self.st["saved"]); self.assertTrue(self.st["recording"])
        self.sock.send(0x257, b"\1\2\3"); self.sock.send(0x3C2, bytes(range(8)))
        for i in logger.PRIVATE: self.sock.send(i, b"secret")
        time.sleep(.1); self.r.mark(); time.sleep(.05); self.sock.send(0x3F5, b"\7"); time.sleep(.05)
        self.stop()
        self.assertEqual(self.r.msg, "SAVED"); self.assertFalse(self.st["recording"]); self.assertTrue(self.sock.closed)
        self.assertEqual(self.mode[-1], "ro")
        data = self.files()[0].read_bytes(); self.assertNotIn(b"secret", data)
        self.assertEqual([(k, x) for k, _, x, _ in convert_recording.rows(data)], [("F", 0x257), ("F", 0x3C2), ("M", 1), ("F", 0x3F5)])
        self.assertEqual([d for k, _, x, d in convert_recording.rows(data) if x == 0x257], [b"\1\2\3"])

    def test_saves_along_the_way(self):
        recorder.SAVE_S = .05; self.r.toggle()
        for _ in range(4): self.sock.send(0x118, b"\1"); time.sleep(.08)
        self.assertGreater(self.files()[0].stat().st_size, 20)       # already on the card before STOP
        self.stop(); self.assertEqual(len(list(convert_recording.rows(self.files()[0].read_bytes()))), 4)

    def test_stops_by_itself(self):
        recorder.MAX_S = .1; self.r.toggle(); self.r._thread.join(5); self.assertFalse(self.r.on); self.assertTrue(self.files())

    def test_problems_are_shown(self):
        logger.free_mb = lambda: 5; self.r.toggle(); self.r._thread.join(5); self.assertEqual(self.r.msg, "CARD IS FULL")
        logger.free_mb = lambda: 400
        def broken(): raise OSError("no such device")
        self.r._open = broken; self.r.toggle(); self.r._thread.join(5)
        self.assertEqual(self.r.msg, "NO CAN ADAPTER"); self.assertFalse(self.st["recording"])

    def test_page(self):
        ui.REC = self.r; page = ui.PAGES.index("RECORD"); ui.state.update(page=page, t=time.monotonic())
        ui.tap(160, 60, 320, 240); self.assertTrue(self.r.on)
        ui.state["t"] -= 999; self.assertEqual(ui.page(), page)      # stays open while recording
        ui.tap(160, 180, 320, 240); self.assertEqual(self.r.marks, 1)
        ui.tap(160, 60, 320, 240); self.r._thread.join(5); self.assertFalse(self.r.on)
        ui.state["t"] -= 999; self.assertEqual(ui.page(), 0)


if __name__ == "__main__": unittest.main()
