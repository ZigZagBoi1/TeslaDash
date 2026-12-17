"""Starts everything: the CAN reader, the screen, touch, controls, the drive log and the phone page.
Python standard library only. The phone page gets new values about 25 times a second.

On the Pi:           python3 server.py                  (can0, port 80)
On a PC, no car:     python app/server.py --demo --port 8080
On a PC, recording:  python app/server.py --replay drive.csv --port 8080
"""
import argparse, json, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import dash, settings                                     # reuse CAN readers
from decode import decode                       # noqa: F401

PAGE = (Path(__file__).with_name("page.html")).read_bytes()
st, lock = {}, threading.Lock()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/events"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            last = None
            try:
                while True:
                    with lock:
                        s = dict(st)
                    s["age"] = round(time.monotonic() - s.get("t", -99), 2)
                    s.pop("t", None)
                    msg = json.dumps(s, separators=(",", ":"))
                    if msg != last:
                        self.wfile.write(b"data: " + msg.encode() + b"\n\n"); self.wfile.flush(); last = msg
                    time.sleep(0.04)
            except (BrokenPipeError, ConnectionResetError):
                return
        if self.path.startswith("/logs"): return self.logs()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers(); self.wfile.write(PAGE)

    def logs(self):
        import logger, os
        name = self.path[len("/logs"):].strip("/")
        if name and "/" not in name and name.endswith((".jsonl", ".tdr")) and os.path.exists(os.path.join(logger.DIR, name)):
            p = os.path.join(logger.DIR, name)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", "attachment; filename=" + name)
            self.send_header("Content-Length", str(os.path.getsize(p))); self.end_headers()
            with open(p, "rb") as f:
                while True:
                    b = f.read(65536)
                    if not b: break
                    self.wfile.write(b)
            return
        try: fs = sorted((f for f in os.listdir(logger.DIR) if f.endswith((".jsonl", ".tdr"))), reverse=True)
        except OSError: fs = []
        rows = "".join('<li><a href="/logs/%s">%s</a> %.1f MB</li>' % (f, f, os.path.getsize(os.path.join(logger.DIR, f)) / 1e6) for f in fs)
        body = ('<html><body style="font:18px sans-serif;background:#000;color:#ddd">'
                '<h2>Drive logs</h2><ul>%s</ul></body></html>' % (rows or "<li>none yet</li>")).encode()
        self.send_response(200); self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iface", default="can0"); ap.add_argument("--replay")
    ap.add_argument("--demo", action="store_true", help="made-up drive, no car or Pi needed")
    ap.add_argument("--speed", type=float, default=1.0); ap.add_argument("--port", type=int, default=80)
    a = ap.parse_args()
    import demo
    tgt, args = (demo.run, (st, lock)) if a.demo else (dash.replay_reader, (st, lock, a.replay, a.speed)) if a.replay else (dash.can_reader, (st, lock, a.iface))
    def run():
        while True:                             # survive the adapter being unplugged
            try: tgt(*args)
            except Exception as e:
                print("can:", e, flush=True); time.sleep(1)
    threading.Thread(target=run, daemon=True).start()
    if not (a.replay or a.demo):                            # small screen: keep trying, never give up
        import fbdash
        def fbrun():
            while True:
                n = fbdash.find_fb()
                if n is None:
                    time.sleep(1); continue
                try: fbdash.run(st, lock, n)
                except Exception as e: print("screen:", e, flush=True)
                time.sleep(1)
        threading.Thread(target=fbrun, daemon=True).start()

        def controls():                         # extras start after the dashboard is already up
            time.sleep(3)
            try:
                import control, recorder, touch, ui
                ui.REC = recorder.Recorder(st, lock, a.iface)
                ui.CTRL = control.Controller(st, lock, a.iface)
                n = None
                while n is None:
                    n = fbdash.find_fb(); time.sleep(1)
                w, h = map(int, open("/sys/class/graphics/fb%d/virtual_size" % n).read().split(","))
                touch.run(w, h, settings.CONF)
            except Exception as e:
                print("controls:", e, flush=True)
        threading.Thread(target=controls, daemon=True).start()

        def logrun():                           # drive logger, lowest priority, starts last
            time.sleep(10)
            if settings.CONF["log"] == "off": return
            try:
                import logger; logger.run(st, lock, a.iface)
            except Exception as e:
                print("logger:", e, flush=True)
        threading.Thread(target=logrun, daemon=True).start()
    ThreadingHTTPServer(("", a.port), H).serve_forever()

if __name__ == "__main__":
    main()
