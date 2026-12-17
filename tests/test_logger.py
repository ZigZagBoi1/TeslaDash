"""The power cable gets pulled, so the card must be locked except during a save."""
import common, json, os, pathlib, tempfile, threading, unittest
import logger


class Stop(Exception): pass


class Logging(unittest.TestCase):
    def test_one_drive(self):
        clock, mode, saves, hist, st = [100.0], ["rw"], [], [], {}
        real = (logger.DIR, logger._mount, logger._save, logger._sample_bus, logger.time)
        tmp = tempfile.TemporaryDirectory(); logger.DIR = tmp.name
        if not hasattr(os, "sync"): os.sync = lambda: None
        logger._mount = lambda m: (mode.__setitem__(0, m), True)[1]
        logger._sample_bus = lambda iface: {}
        def save(name, lines): saves.append(clock[0]); return real[2](name, lines)
        logger._save = save
        def plan(t): return ("P", 1) if t < 130 else ("D", 1) if t < 1000 else ("P", 1) if t < 1100 else ("P", 0)
        def sleep(_):
            hist.append((clock[0], st.get("gear"), st.get("saved"), mode[0])); clock[0] += 1
            if clock[0] > 1200: raise Stop
            g, live = plan(clock[0]); t = int(clock[0])
            st.update(gear=g, speed_kph=1.0, utc=(2026, 1, 1, 1, t // 60 % 60, t % 60))
            if live: st["t"] = clock[0]
        logger.time = type("T", (), dict(sleep=staticmethod(sleep), monotonic=staticmethod(lambda: clock[0]), time=staticmethod(lambda: clock[0])))
        try:
            with self.assertRaises(Stop): logger.run(st, threading.Lock())
            self.assertTrue(all(h[3] == "ro" for h in hist[1:]), "card left writable")
            self.assertEqual([t for t in saves if 1000 <= t < 1100], [t for t in saves if 1000 <= t <= 1002])
            self.assertTrue(all(h[2] for h in hist if h[1] == "P" and 1003 <= h[0] < 1100), "SAFE TO UNPLUG too late")
            lines = [json.loads(x) for f in pathlib.Path(tmp.name).iterdir() for x in f.read_text().splitlines()]
            self.assertGreaterEqual(len({x["m"] for x in lines if 131 <= x["m"] < 1000}), 866)
        finally:
            logger.DIR, logger._mount, logger._save, logger._sample_bus, logger.time = real; tmp.cleanup()

    def test_private_ids_are_listed(self):
        self.assertEqual({0x309, 0x405, 0x72A} - set(logger.PRIVATE), set())


if __name__ == "__main__": unittest.main()
