# Safety

This is a hobby project for a car. Please read this page before you plug it in.

## It starts out listening only

With `tx=off` in `controls.conf`, which is how it ships, the CAN adapter itself is set to listen-only
and the buttons do nothing.

## What happens when you turn the buttons on

With `tx=on` TeslaDash sends three messages that the car's own computer already sends about twice a
second: the climate request (0x2F3), the seat and vehicle request (0x273) and the light and glovebox
request (0x3B3).

- It copies the car's latest message, changes only the thing you tapped, and sends the copy.
- The same messages also carry things like locks, trunk, horn and windows. If any of those is active,
  TeslaDash sends nothing.
- It never sends anything for driving, steering, braking or gears, and I won't add that.
- With `parked_only=on`, which is how it ships, the buttons work only in Park. The glovebox always
  needs Park.
- If you change the same thing from the phone app, TeslaDash lets go of it.
- When the car turns off, when you open your door in Park, or when your seat is empty in Park,
  it lets go of seat heat, mirror heat, defrost and lights.

The tests in `tests/test_control.py` check all of this. That is not a guarantee for your car. **Try every button parked first.**

## While driving

- Mount it so it can't fall, and keep it and its cables away from the pedals, the wheel and the airbags.
- Set things up while parked. Your eyes belong on the road.
- The speed limit comes from the car and can be wrong.
- The blind spot bars and warnings do not replace mirrors and looking. A free lane on the Autopilot page
  does not mean it is safe to move over.
- **Parking distance is experimental and off by default.** I found that signal by comparing it with how far the car
  rolled. It has not been checked with a tape measure, and it can miss things. Never rely on it.
- Check that a missing speedometer or a screen in this spot is legal where you live.

## If something looks wrong

Pull the USB plug of the CAN adapter. The car goes back to its own messages. If the car shows a new
warning, leave TeslaDash unplugged and have it looked at.

## Privacy

- Drive logs stay on the SD card. GPS position, VIN, the battery serial number and the phone key's
  messages are never written. The same goes for [recordings](RECORDING.md).
- The phone page has no password. Anyone on the same Wi-Fi as the Pi can open it and download the logs.
  Use `log=off` if you don't want logs.
