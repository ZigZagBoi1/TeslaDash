"""Draws the steering wheel icon at 120 angles (every 3 degrees) and writes app/wheelart.py.
Own drawing, shaped after the Autosteer symbol in the Model 3 owner's manual.
Run on the PC: the Pi 2 is too slow to draw this smoothly while you steer."""
import base64, math, os, zlib
R, N, SS = 20, 21, 6             # radius, half size of each picture, samples per pixel edge
SIZE = 2 * N + 1


def inside(x, y):
    """Unit wheel, y down, upright."""
    d = math.hypot(x, y)
    if d > 1: return False
    if d > 0.83: return True
    if y < -0.24 + 0.30 * x * x: return False            # open top, crossbar arched upward
    ax, by = abs(x) - 0.13, y - 0.13
    return ax <= 0 or by <= 0 or ax * by < 0.035         # two rounded openings below the crossbar


out = bytearray()
for n in range(120):
    a = math.radians(n * 3); co, si = math.cos(a), math.sin(a)
    for yy in range(-N, N + 1):
        for xx in range(-N, N + 1):
            c = 0
            for i in range(SS):
                for j in range(SS):
                    x, y = (xx + (i + .5) / SS - .5) / R, (yy + (j + .5) / SS - .5) / R
                    c += inside(x * co + y * si, y * co - x * si)
            out.append(round(c * 15 / SS / SS))
txt = base64.b64encode(zlib.compress(bytes(out), 9)).decode()
with open(os.path.join(os.path.dirname(__file__), "..", "app", "wheelart.py"), "w", newline="\n") as f:
    f.write('"""Made by tools/make_wheel.py: coverage (0..15) of the wheel icon at 120 angles."""\n')
    f.write("import base64, zlib\nN, SIZE = %d, %d\nDATA = zlib.decompress(base64.b64decode(\n" % (N, SIZE))
    for i in range(0, len(txt), 100): f.write('    "%s"\n' % txt[i:i + 100])
    f.write("))\n")
print(len(txt), "bytes")
