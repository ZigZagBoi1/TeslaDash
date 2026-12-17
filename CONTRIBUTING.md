# Helping out

Thanks for even opening this file. Anything helps: telling me your screen works, fixing a typo, or a whole new page.

## Good first things

- Try another screen or another Model 3 or Y and [tell me how it went](../../issues).
- Share a printable case or mount.
- Find out what an unknown signal means, with [recording mode](docs/RECORDING.md).

## The code

Plain Python, standard library only, so there's nothing to install. It has to stay quick on a Pi 2.

| File | What it does |
|---|---|
| `app/server.py` | starts everything, phone page |
| `app/dash.py` | reads the CAN adapter, or plays back a recording |
| `app/decode.py` | turns messages into values like `speed_kph` |
| `app/fbdash.py` | draws the screen |
| `app/ui.py` | the swipe pages and buttons |
| `app/control.py` | sends button presses to the car |
| `app/touch.py`, `power.py`, `logger.py`, `recorder.py`, `settings.py` | touch, sleep, drive log, recording mode, settings |

## Add a value to the screen

1. Decode it in `decode.py` and add its ID to `IDS` in `dash.py`.
2. Draw it in `render()` or on a page in `fbdash.py`. Place it with `L.at(...)` so it works on every screen size.
3. Add it to `demo.py` so people can see it without a car.
4. Write it down in `docs/CAN-SIGNALS.md`, and say how you checked it.

## Before you open a pull request

```
python -m unittest discover -s tests
```

- One thing per pull request, and say which car and screen you tried it on.
- Never put a VIN, GPS position, Wi-Fi password or raw drive log in an issue or pull request.
- Nothing that drives, steers, brakes or shifts. Other new messages to the car need a test and a good explanation.
