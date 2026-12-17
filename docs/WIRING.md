# Wiring

```
car, rear of the center console
   |  Tesla to OBD2 cable
   |  OBD2 plug with loose wires
   |  3 wires into the CAN adapter
   |  USB extension cable
Raspberry Pi  ----  micro USB power
```

## 1. The plug in the car

On my 2019 car the connector is behind the panel at the back of the center console, down low where the
rear passengers have their feet. The Tesla to OBD2 cable plugs in there. Nothing gets cut.

The connector changed around January 2019, so check that the cable is sold for your build date.

## 2. Three wires

An OBD2 plug has 16 pins. CAN uses the standard ones:

| OBD2 pin | Goes to on the adapter |
|---|---|
| 6 | CAN_H |
| 14 | CAN_L |
| 5 (signal ground) | GND |

**Go by the pin number, not the wire color.** Colors are different on every pigtail. Find each pin
with a multimeter set to beep: one probe on the pin, the other on the loose wire.

**Pin 16 is 12 V, always on.** It is not used here. Put tape on it and on every other wire you don't use,
each one separately, so they can't touch.

If your adapter has a 120 ohm switch or jumper, leave it off. The car already has its own.

## 3. To the Pi

The wires are short, so a USB extension cable goes from the adapter to the Pi. Keep it under about 3 m.

Power comes from a normal USB port in the center console with a micro USB cable. An undersized supply makes a Pi
restart at random, so use a port or charger that can give 2 A.

## 4. Mounting

Mine hangs by its own cables from a magnetic phone mount, right where the speed used to be. It works,
but it's sketchy. If you design a printed case, please share it.

## Is it connected right?

Wake the car up. If the screen still says **no CAN data**:

1. Swap CAN_H and CAN_L. Nothing breaks when they're the wrong way round, it just stays quiet.
2. Check that the adapter runs candleLight firmware. The SH-C31A ships with it.
3. Plug the adapter straight into the Pi without the extension cable.
