# 03 · How the wire codes line up with the Hubspace cloud

The garland's lighting chip takes effect numbers `20001..20010`. Those are not private to this board. They
are the same numbers the Hubspace cloud uses for the sister **Grand Duchess Christmas trees**, and the
open-source library [`aioafero`](https://github.com/Expl0dingBanana/aioafero) already carries them.

This matters in two ways:

- It gives every wire code a published, human-readable name.
- It suggests the garland can be supported on the **cloud** path with a very small change, for owners who
  do not want to open the plug.

## Where the cloud table comes from

`aioafero` is the Python library under the Hubspace integration for Home Assistant. Since version `9.5.0`
its test suite includes a device description for the trees:

| Item | Value |
|---|---|
| File | `tests/v1/device_dumps/light-christmas-tree.json` |
| Added in | `aioafero` pull request #117, "Support brightness-presets lights as dimmers" |
| Device | "Grand Duchess Christmas Tree", Home Decorators Collection |
| Models | `26LE31013`, `26LE31014`, `26LE31015`, `26LE31016`, `26LE31017`, `26LE31018`, `26LE31019`, `26LE31020`, `26LE31021` |

The garland, `26LE31027`, is not in that list.

## The `color-sequence` table

In that file the function `color-sequence` (instance `preset`) is device attribute `6`, with ten values:

| Cloud value name | Attribute 6 value | Garland wire mode (`Cmd 0x0B`) | Bytes on the wire | Name on the garland's label |
|---|---|---|---|---|
| `steady-warm-white-mcu` | `20001` | `20001` | `21 4E` | Steady Warm White |
| `steady-multi-mcu` | `20002` | `20002` | `22 4E` | Steady Multi |
| `twinkle-warm-white-mcu` | `20003` | `20003` | `23 4E` | Twinkling Warm White |
| `slow-fade-warm-white-mcu` | `20004` | `20004` | `24 4E` | Slow Fade Warm White |
| `slow-fade-multi-mcu` | `20005` | `20005` | `25 4E` | Slow Fade Multi |
| `slow-color-variable-mcu` | `20006` | `20006` | `26 4E` | Slow Color Variable |
| `fast-flip-mcu` | `20007` | `20007` | `27 4E` | Fast Flip … |
| `slow-flip-mcu` | `20008` | `20008` | `28 4E` | Slow Flip … |
| `slow-fade-mcu` | `20009` | `20009` | `29 4E` | Slow Fade … |
| `demo-mcu` | `20010` | `20010` | `2A 4E` | Demo |

The first two columns are from `aioafero`. The third and fourth were captured on the garland's own serial
bus while its stock radio drove the lighting chip ([doc 02](02-STC8H-UART-PROTOCOL.md)). The last column
is the function list printed on the garland's plug; the three entries marked "…" run out of frame in the
[photo](../photos/04-board-top-second-angle.jpg).

The `-mcu` suffix says what the teardown found: the effect is run by the device's own microcontroller, not
streamed from the radio.

## The rest of the description

The same file describes the other functions. Each has a counterpart on the garland's wire:

| Cloud function | Attribute | Cloud values | Garland wire |
|---|---|---|---|
| `power` | `1` | `on` = 1, `off` = 0 | On: any `Cmd 0x0B` frame. Off: `Cmd 0x07` |
| `brightness-presets` | `2` | `low` = 33 (range 1–33), `medium` = 66 (34–66), `high` = 100 (67–100) | Brightness byte of `Cmd 0x0B`, `1..100` |
| `color-mode` | `5` | `sequence` = 2 | Not sent. Every mode is a sequence |
| `color-sequence` / `preset` | `6` | `20001..20010` | Mode field of `Cmd 0x0B` |
| `power-off-timer-mcu` | `60` | 0 to 360, in one step of 360 | `Cmd 0x0C`, `0x0168` = 360 minutes |
| `power-on-timer-mcu` | `61` | 0 to 1080, in one step of 1080 | The 18-hour off period (1080 minutes). No separate frame was seen |
| `power-off-timer` | `51` | 0 to 1440 minutes | Not seen on the wire |

Two things stand out.

**Brightness is three presets in the cloud, a full byte on the wire.** The cloud offers `low`, `medium`
and `high`, which land on 33, 66 and 100. `aioafero` maps a requested percentage onto whichever preset
covers it. The lighting chip has no such limit: it acknowledged 15 %, 35 % and 50 % on the bench. The
continuous dimming in this project comes from talking to that chip directly, and it is not available
through the cloud path.

**The timer numbers agree.** The cloud's 360-minute step is the `0x0168` in the timer frame, and 1080
minutes is the 18 hours that the product guide gives as the off period.

## What is established for `26LE31027`, and what is not

| Statement | Basis |
|---|---|
| The garland's lighting chip uses mode numbers `20001..20010` | Captured on the wire |
| Those numbers carry the same ten effects in the same order as the trees' table | The names match the garland's printed function list |
| The garland uses the same radio module as the trees (`LA02305`) | The garland's and the 7.5 ft tree's Use and Care Guides name the same module FCC ID |
| The garland's radio runs the same firmware family | Its boot log: `lightbulb_release_gke-thd_aflib` |
| The cloud describes the garland with the same function list as the trees | **Not confirmed.** The unit examined here was never paired with a Hubspace account, so its cloud description was never read |

So the claim is precise: **the garland's lighting chip speaks the same `20001..20010` `*-mcu` effect table
that `aioafero` lists for `26LE31013`–`26LE31021`.** That its cloud description is identical is a
well-supported inference, not an observation.

## For cloud users

If you own a paired garland and use the Hubspace integration, you can settle the open point without
opening anything:

1. Download the device diagnostics from the Hubspace integration in Home Assistant.
2. Remove ids, addresses and coordinates from the file.
3. Check the device's `model` value, and whether its `color-sequence` function lists the values
   `20001..20010` with the `-mcu` names above.

If it does, supporting the garland upstream is a matter of adding `26LE31027` to the models the library
already knows. That proposal belongs in `aioafero`, with a scrubbed description from a real paired unit
attached.

## Credit

`aioafero` is written and maintained by Expl0dingBanana and contributors, under the MIT License. The table
above quotes value names and numbers from its public test fixture. Nothing in this repository is copied
from the Hubspace app or from Afero's firmware.
