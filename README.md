# TeslaDash

**A small speedometer and control screen for the Tesla Model 3, made from a Raspberry Pi.** It reads
the car's own data, so it knows your speed, gear, battery, range, speed limit and more, even when
the big screen is dead.

![TeslaDash hanging in front of a dead Model 3 screen](docs/images/in-the-car.png)

- **Runs on:** a 2019 Model 3 (Intel) with a Raspberry Pi 2 and a 2.8 inch Adafruit screen. That is my car and the only setup I have tested.
- **Reads:** speed, gears, battery, range, turn signals, speed limit, Autopilot, blind spots, doors, belts, tires and more.
- **Can send, if you turn it on:** climate, seat heaters, defrost, headlights, mirror heat and the glovebox.

> [!WARNING]
> This is a hobby project, not a certified car part. It only listens until you switch the buttons on
> yourself. Read [Safety](docs/SAFETY.md) first. You use it at your own risk.

## Why this exists

The screen in my Model 3 died. It could be the harness, the screen or the computer behind it, I
still don't know. The car drives fine, but a Model 3 without its screen has no speedometer, and I
wasn't going to drive around guessing my speed.

So I plugged a $15 Raspberry Pi with a little screen from Facebook Marketplace into the car and got the speed back. Then
I kept looking, and the car is telling you everything: battery, tire pressure, the speed limit, when
somebody is in your blind spot. And you can talk back to it too, so I have my climate buttons back.

I'm also just dead tired of what people charge for this stuff. A rear screen for this car can be $400
to $500, even on AliExpress. A used Pi, a cheap screen, a 3D printed case and some cables should get
you there for a fraction of that, and then it's yours and you can add whatever you want.

When I posted it, people told me they want to take their screen out on purpose and drive with just
this. I get it. Use it for that, for a little instrument cluster behind the wheel, for a rear
screen, or because yours broke like mine did.

It's free. Have fun with it.

## What it looks like

![Dashboard in different situations](docs/images/dashboard.png)

Swipe sideways for the other pages. They go back to the speed by themselves.

![Climate, seats, car, trip, tires and health pages](docs/images/pages.png)

One swipe back from the speed is the Autopilot page: which lanes are free to move into, cars in your
blind spots, and the next motorway exit. The car only gives lanes above about 45 km/h, and the cars
ahead of you are not on this connector.

![Autopilot page with lanes, a car in the blind spot and an exit](docs/images/autopilot.png)

<sub>Pictures made with the preview tool and made-up numbers.</sub>

![TeslaDash at a red light, showing D, the turn signal and Autopilot](docs/images/driving.png)

<sub>Waiting at a light, with an earlier version of the layout.</sub>

## What you need

| Part | What I used | What I paid |
|---|---|---|
| Raspberry Pi | Pi 2 Model B, used | about $15 with the screen |
| Screen | Adafruit PiTFT 2.8 inch, resistive touch | came with the Pi |
| Tesla to OBD2 cable | [this one](https://www.amazon.ca/dp/B0CC4T7XL1) | $29.33 |
| OBD2 male plug with loose wires | [uxcell 16 pin pigtail, 30 cm](https://www.amazon.ca/dp/B07MQSZMWC) | $13.49 |
| USB to CAN adapter | [DSD TECH SH-C31A](https://www.amazon.ca/dp/B0CDGD1FSH) | $24.99 |
| USB extension cable | the one from my Logitech mouse, any will do | |
| microSD card, micro USB cable | whatever you have | |

That's about $83 Canadian for everything, not counting the cables and SD card I already had. The links
are plain links, I don't earn anything from them. Look around for the Pi, people sell
old ones dirt cheap.

Only three wires get connected, and there's nothing to cut or solder in the car:
**[Wiring guide](docs/WIRING.md)**

## Install

1. Write **Raspberry Pi OS Lite (32-bit)** to the SD card with
   [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Set your own username, password and
   Wi-Fi when it asks.
2. Download the zip from [Releases](../../releases) and copy everything inside `copy-to-sd-card` onto the card.
3. Open `dash/settings.conf` on the card and choose your screen.
4. Put the card in the Pi and power it on. The first start takes a few minutes.

More detail, and what to do if the screen stays black: **[Install guide](docs/INSTALL.md)**

### Try it without a car

You only need Python 3.

```
python app/server.py --demo --port 8080
python tools/preview.py --size 800x480
```

The first one gives you the phone view at `http://localhost:8080`. The second draws the dashboard
for any screen size into `preview.png`.

## Other screens and cars

The layout stretches to fit. Corners stay in the corners, the speed stays in the middle, and you can
hide or move anything in `settings.conf`, all the way down to nothing but the speed.

![The dashboard at 800x480, and a speed-only version](docs/images/other-screens.png)

| | Status |
|---|---|
| 2019 Model 3, Intel, with PiTFT 2.8 resistive | works, I drive with it |
| HDMI screens, official Pi touch display, other PiTFTs | should work, nobody has tried yet |
| Other Model 3 and Model Y years | unknown, some signals may be different |
| Other cars | needs its own signal list |

Tried something else? [Tell me](../../issues) and I'll add it here. See [Screens](docs/SCREENS.md).

## Leaving the car

TeslaDash saves its log when you shift into Park and then says **SAFE TO UNPLUG**. A minute after you
get out, the screen goes dark and the Pi slows down. It wakes up when you sit down again.

The Pi still uses a little power while it sleeps, and that comes out of your range in the end. I
unplug mine when I leave.

## Help out

I would love to see what you build: bigger screens, a rear screen, other cars, new pages. Start with
[CONTRIBUTING.md](CONTRIBUTING.md). Every signal I found is written down in
[docs/CAN-SIGNALS.md](docs/CAN-SIGNALS.md), and the RECORD page helps you
[find new ones](docs/RECORDING.md).

If you want to throw me a dime or two so I can fix my car,
[here's my PayPal](https://www.paypal.me/SalwanStudios). Awesome if you do, and no worries if you don't.

## Thanks and license

The signal hunt started with [opendbc](https://github.com/commaai/opendbc) and Josh Wardell's
[model3dbc](https://github.com/joshwardell/model3dbc). [MIT license](LICENSE), see also
[third party notices](THIRD_PARTY_NOTICES.md).

Independent and unofficial. Not affiliated with, endorsed by or sponsored by Tesla, Inc. Tesla and
Model 3 are trademarks of Tesla, Inc. Raspberry Pi is a trademark of Raspberry Pi Ltd.
