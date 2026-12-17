# CAN signal reference

Every signal the dashboard reads from a 2019 Model 3 (Intel MCU), tapped listen-only at
500 kbit/s. Bit positions are little-endian (Intel) and were confirmed against real drive
captures from this car, not just a database. Values that read "SNA" (signal not available)
on this bus are left out of the table because they never carry useful data here.

## Signals in use

| ID (hex) | Name | Bits | Formula | Meaning |
|----------|------|------|---------|---------|
| 0x257 | DI_speed | 12..23 | raw * 0.08 - 40 | speed (kph); `ui_speed` at 24..32 is the value the car shows |
| 0x118 | DriveSystemStatus | 21..23 | 1=P 2=R 3=N 4=D | gear |
| 0x132 | HV battery | V 0..15 * 0.01, A 16..31 * -0.1 | V * A / 1000 | power (kW); negative is regen |
| 0x292 | BMS SOC | 10..19 | raw * 0.1 | battery charge (%), reserve included, see below |
| 0x33A | UI range | 0..9 | miles * 1.609 | range (km) |
| 0x3F5 | Front lighting | L 0..1, R 2..3 | non-zero = on | turn-signal lamps |
| 0x3E9 | Autopilot blinker | 8..10 | 1=L 2=R | turn signal asked for by Autopilot |
| 0x39B | DAS_status | state 0..3, hands 42..45, limit 8..12 | see below | self-driving state, hands-on prompt, speed limit |
| 0x318 | System time (UTC) | see below | byte fields | wall-clock time, broadcast by the car |
| 0x129 | SCCM steering angle | 16..29 | raw * 0.1 - 819.2 | steering-wheel angle (deg), + is right |

## 0x39B DAS_status detail

- **autopilotState** (bits 0..3): 0 disabled, 2 available, 3 active, 4 restricted, 5 nav,
  6 FSD, 8 aborting, 14 fault, 15 SNA. Verified on this car: **6 shows while FSD drives**.
- **autopilotHandsOnState** (bits 42..45): 0 not required, 1..2 detected state, 3..7 are the
  escalating "apply light pressure to the wheel" prompts.
- **fusedSpeedLimit** (bits 8..12): raw * 5 gives the posted limit; 0 and 155 mean unknown/none.

## 0x318 system time (UTC)

Byte 0 year (add 2000), byte 1 month, byte 2 second, byte 3 hour, byte 4 day, byte 5 minute.
The dashboard turns this into local time, so the clock is right with no internet or RTC.

## Not available on this bus

- **FSD profile** (Chill / Average / Assertive): a stored setting, not broadcast here.
- **UI alert text** ("FSD may be degraded due to poor visibility" and similar): these are
  interface strings, not decodable CAN values on this interface.

## Control frames (sent by the car's computer, mirrored by `app/control.py`)

All three arrive at about 2 Hz on this car. No checksum or counter.

| ID (hex) | Name | Field | Bits | Values |
|----------|------|-------|------|--------|
| 0x2F3 | UI_hvacRequest | temperature left / right | 0..4 / 8..12 | raw * 0.5 + 15 C (15 to 28) |
| 0x2F3 | UI_hvacRequest | blower | 16..19 | 0 to 11 |
| 0x2F3 | UI_hvacRequest | user power state | 26..28 | 0 off, 1 on |
| 0x2F3 | UI_hvacRequest | recirculation | 20..21 | 0 auto, 1 recirculate, 2 fresh |
| 0x2F3 | UI_hvacRequest | A/C | 22..23 | 0 auto, 1 off, 2 on |
| 0x2F3 | UI_hvacRequest | manual defog | 24..25 | 0 none, 1 defog, 2 defrost |
| 0x2F3 | UI_hvacRequest | rear (second row) | 29..31 | 0 auto, 1 off, 2 low, 3 medium, 4 high |
| 0x273 | UI_vehicleControl | seat heat front left / right | 42..43 / 44..45 | 0 off to 3 high |
| 0x273 | UI_vehicleControl | seat heat rear left / middle / right | 46..47 / 48..49 / 50..51 | 0 off to 3 high |
| 0x273 | UI_vehicleControl | mirror heat | 26 | 0 off, 1 on |
| 0x3B3 | UI_vehicleControl2 | headlight switch | 9..11 | 0 auto, 1 on, 2 parking, 3 off |
| 0x3B3 | UI_vehicleControl2 | glovebox request | 0 | 1 = open (pulse) |

0x273 also carries frunk, lock, horn, power-off and remote-start requests, so it is only ever sent
as an exact copy of the car's latest frame with one field changed. Temperature and fan changes are
visible in this car's captures; seat heat and glovebox were never used in a capture, so those two
rely on the public layout. Try them parked first.

## Trip, tires and doors (read only)

Values checked against two days of logs from this car (December 2026).

| ID | Signal | Bits | Scale |
|---|---|---|---|
| 0x31F | tire pressure FL, FR, RL, RR | 0, 16, 32, 48 (8 bits each) | 0.025 bar, 0 = sensor asleep |
| 0x31F | tire temperature FL, FR, RL, RR | 8, 24, 40, 56 (8 bits each) | C, minus 40 |
| 0x321 | outside temperature, filtered | 40..47 | 0.5 C, minus 40 |
| 0x3B6 | odometer | 0..31 | 0.001 km |
| 0x102 / 0x103 | left / right door latches, front 0..3, rear 4..7 | | 2 closed, 1 open |
| 0x3D8 | elevation | 0..13 | m |

## Battery percentage, GPS and corrections (checked December 2026)

| ID | Signal | Bits | Notes |
|---|---|---|---|
| 0x292 | charge | 10..19, 0.1 % | equals remaining / full energy, so it INCLUDES the reserve |
| 0x352 page 0 (bits 0..1) | full, remaining energy | 16..31, 32..47 | 0.02 kWh |
| 0x352 page 1 | reserve | 16..31 | 0.02 kWh, 4.02 on this car |
| 0x309 | GPS latitude, longitude | 0..27, 28..55 signed | 1e-6 degrees, 1 Hz. The public layout calls this DAS_object; on this car it is not |
| 0x332 | cell voltage and temperature min / max | paged | lowest and highest cell |
| 0x39B | blind spot left, right | 4..5, 6..7 | 2 Hz |

Screen percentage = (remaining - reserve) / (full - reserve). The car's range reaches 0 at the same point.
GPS is on the bus, so never share a raw recording. The TeslaDash drive log leaves it out.

## Route, parking and seat

| ID | Signal | Bits | How it was checked |
|---|---|---|---|
| 0x238 | route is set | 29 | switched at the start and end of every route in the recordings |
| 0x238 | distance to the next motorway exit | 32..36, 10 m steps, 30 and 31 = none | six countdowns matched the distance driven within about 20 m |
| 0x238 | exit is on the left / right | 38 / 39 | right seen in the recordings, left never |
| 0x39B | lanes free to move into | 46..50: 6 left, 7 right, 8 both, 1 none seen, 5 too slow | codes from the public layout, speeds in the recordings agree |
| 0x3FD page 2 (bits 0..2) | minutes to the destination | 17..23 | counts down to 0 at arrival. The car's own estimate, it was off by up to 30 % |
| 0x23E | distance to the nearest object, cm | 0..8, 500 = nothing | changes about 0.8 to 1 cm per cm rolled in reverse. Forward is less certain. Not checked with a tape measure |
| 0x23E | which side | 32..33 | 1 front, 2 rear |
| 0x3C2 page 0 (bits 0..1) | driver's seat | 50..51 | 2 somebody is sitting there, 1 empty |
| 0x257 | unit of the car's speed | 33 | 1 km/h, 0 mph (the mph side comes from the public layout) |

## Found, but not used yet

Good places to start if you want to add something. These come from my recordings of one car, so check them on yours.

| ID | Signal | Bits | Scale |
|---|---|---|---|
| 0x238 | motorway / road class | 37 / 3..5 | class 1 is the biggest road |
| 0x373 | compass heading | 8..23 | 0.0078125 degrees, only useful while moving |
| 0x332 page 0 (bits 0..1) | battery cell temperature max, min | 16..23, 24..31 | 0.5 C, minus 40 |
| 0x3D2 | lifetime energy out, in | 0..31, 32..63 | 0.001 kWh |
| 0x3FE | brake temperature estimate, front / rear | 12..21 / 32..41 | C, minus 40 |
| 0x266 | rear motor power | 0..10 signed | 0.5 kW |
| 0x383 | cabin temperature, humidity | 1..8 signed, 17..24 | C minus 40, percent |
| 0x339 | lock state | 12..15 | 5 locked, 4 unlocked or door open, 14 in Park, 15 driving |
| 0x3B3 | somebody is in the car | 18 | 1 yes |
| 0x3C2 page 1 (bits 0..1) | left steering wheel button: scroll, press | 16..21 signed, 5..6 | steps, 2 = pressed |
| 0x2D3 | height of the sun | 32..39 signed | degrees |
| 0x353 | cell signal bars (likely) | 42..44 | 2 to 5 seen |

## Looked for and not found

The destination's name or place, kilometers left, turn directions, the shape of the lanes, the cars
around you, traffic lights, camera pictures, the song that is playing, volume, voice commands and
phone calls. They are not on this connector.
