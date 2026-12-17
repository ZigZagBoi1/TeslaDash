# Recording mode

The car sends thousands of messages a second and most of them are still a mystery. The RECORD page
saves all of them, so you can find out which one changes when you press something.

## Make a recording

Do this parked, somewhere safe.

1. Swipe to **RECORD** (two swipes back from the speed) and tap **START**.
2. Wait 10 seconds without touching anything.
3. Tap **MARK**, then do one thing, for example press the horn.
4. Wait about 10 seconds and go to the next one. Write down what you did for each number.
5. Tap **STOP** and wait for **SAVED** before you unplug anything.

It stops by itself after 10 minutes, which is about 27 MB. It saves every 30 seconds, so a pulled plug
costs you half a minute at most.

## Look at it

The files are in `logs` on the SD card, or at `/logs` on the phone page, and start with `rec-`.

```
python tools/convert_recording.py rec-20260101-120000.tdr
```

That makes a CSV. Lines with `F` are messages (time, time, ID, 0, length, data) and lines with `M` are your marks.
[SavvyCAN](https://www.savvycan.com/) and the files from [opendbc](https://github.com/commaai/opendbc) help a lot with
the rest.

## Before you share one

GPS position, VIN, the battery serial number and the phone key's messages are left out. A recording still shows when
and how you drove, and there can be things in it nobody has recognized yet. Share what you found, not the whole file.
