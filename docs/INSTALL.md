# Install guide

You need the parts from the [README](../README.md#what-you-need) and a computer with an SD card slot.

## The easy way

1. Open [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Choose your Pi, then
   **Raspberry Pi OS (other)**, **Raspberry Pi OS Lite (32-bit)**, then your card.
2. Fill in a username, your own password, your time zone and your Wi-Fi. Turn on SSH if you want to
   log in later.
3. When it's done, take the card out and put it back in. A drive called **bootfs** shows up. If Windows
   offers to format another drive, say no.
4. Unzip the TeslaDash release. Copy **everything inside** `copy-to-sd-card` onto bootfs, so that you end
   up with a `dash` folder and a file called `vendor-data` next to `config.txt`.
5. Open `dash/settings.conf` and set `screen=`. The choices are in the file.
6. Eject the card, put it in the Pi, connect everything and power it on.

The first start takes a few minutes. After that the dashboard comes up by itself at every start. It says **no
CAN data** until the car is awake and connected.

> This copy-only install is new in v0.1.0. I checked it against the Raspberry Pi OS image, but my own Pi
> was set up with an older version of the script. If it doesn't start by itself, use the next section and
> [tell me](../../../issues).

## If it did not start by itself

That happens when the Pi was already started once before you copied the files. Log in with SSH and run:

```
sudo sh /boot/firmware/dash/install.sh
```

## Turning the buttons on

Read [Safety](SAFETY.md). Then open `dash/controls.conf` on the card, change `tx=off` to `tx=on`, and
restart the Pi.

## Updating

Copy the new `dash` files over the old ones, but keep your own `settings.conf` and `controls.conf`. The
Pi picks them up at the next start.

## Phone view

Open `http://` followed by the Pi's address on a phone that is on the same Wi-Fi. In the car you can
let the Pi make its own Wi-Fi: set `hotspot_name` and `hotspot_password` in `settings.conf` before the
first start, then open `http://10.42.0.1`.

## Make the card survive a pulled plug

Pulling power can damage an SD card while it is being written to. TeslaDash only writes for a moment at a
time, and you can lock the rest of the system too. This needs internet the first time:

```
sudo raspi-config nonint do_overlayfs 0 && sudo reboot
```

Use `1` instead of `0` to unlock it again. Your `dash` folder stays editable from a computer either way.

## Something's wrong

| What you see | Try this |
|---|---|
| White or black screen | Check `screen=` in `settings.conf`. Read `dash/install-log.txt` on the card. |
| **no CAN data** | The car is asleep, or see [Wiring](WIRING.md#is-it-connected-right). |
| Taps land in the wrong place | Change the `touch_` lines in `settings.conf`. |
| The picture is upside down | `flip=on` |
| The screen went dark | Touch it. It sleeps a minute after the driver's seat is empty. `sleep_after=0` turns that off. |
| The Pi restarts at random | Use a stronger USB port or charger. |
