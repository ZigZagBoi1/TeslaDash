# Screens

TeslaDash draws straight to the screen, with no desktop in between. Any screen that Raspberry Pi OS can
use should work.

| Screen | `settings.conf` | Status |
|---|---|---|
| Adafruit PiTFT 2.8 resistive, 320x240 | `screen=pitft28r` | works, this is mine |
| Adafruit PiTFT 2.8 capacitive, 320x240 | `screen=pitft28c` | not tried yet |
| Adafruit PiTFT 3.5 resistive, 480x320 | `screen=pitft35r` | not tried yet |
| HDMI screens | `screen=hdmi` | not tried yet |
| Official Raspberry Pi touch display | `screen=hdmi` | not tried yet |
| Other SPI screens | `screen=overlay:name,option=value` | look up the overlay name for your screen |

## See your size first

```
python tools/preview.py --size 1024x600 --out preview.png
```

Every size from 240x320 up to 1280x400 is tested for widgets that overlap or fall off the edge.

## How the layout works

Everything is designed on a 320x240 grid and scaled up to your screen. Extra width goes between the
left, middle and right. Extra height goes between the top, middle and bottom rows.

In `settings.conf` you can:

- hide things: `hide=clock,limit`
- show only the speed: `hide=wheel,gear,limit,arrows,power,battery,clock,range`
- move things: `move_clock=0,-4` (right, down, in grid units)
- turn it all around: `flip=on`

The names are wheel, gear, limit, speed, arrows, blindspot, power, battery, clock and range. Warnings
can't be hidden.

## Touch

Any touchscreen Linux knows is found by itself. If taps land mirrored or sideways, set `touch_swap`,
`touch_invx` or `touch_invy` to 0 or 1.
