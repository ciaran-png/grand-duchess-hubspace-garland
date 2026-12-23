# 02 · The `U13` serial protocol

The complete command set that travels between the stock radio module (`LA02305`) and the lighting
microcontroller `U13` (`STC8H1K08`) in the Grand Duchess garland, model `26LE31027`.

Every frame in this document was either **captured** on the author's unit or is marked **computed**.
Captured frames come from two setups, both with the controller unplugged from mains and its logic powered
at 3.3 V:

- **Stock**: a listen-only serial adapter on header `H2` while the stock radio ran and the plug's button
  was pressed.
- **Takeover**: the radio held in reset (`H5 RST → GND`), commands sent into `H2-2` through `1 kΩ`, and
  `U13`'s reply read on `H2-3`.

A reference implementation is in [`tools/stc8h_protocol.py`](../tools/stc8h_protocol.py), and
[`tests/test_stc8h_protocol.py`](../tests/test_stc8h_protocol.py) holds every captured vector.

## 1. Physical layer

| Item | Value |
|---|---|
| Lines | `H2-2`: host → `U13` (`U13` pin 11, `RxD`). `H2-3`: `U13` → host (`U13` pin 12, `TxD`). `H2-4`: ground |
| Format | `115200` baud, 8 data bits, no parity, 1 stop bit (`8N1`) |
| Levels | 3.3 V logic, idle high. Measured idle: 3.24 V on `H2-2`, 3.04 V on `H2-3` |
| Byte order | Multi-byte fields are little-endian |
| Flow control | None |

## 2. Frame envelope

```text
┌──────┬──────┬──────┬────────┬────────┬───────────────────┬──────────┐
│ 0xAF │ dir  │ cmd  │ len_lo │ len_hi │ payload[len]      │ checksum │
└──────┴──────┴──────┴────────┴────────┴───────────────────┴──────────┘
   0      1      2       3        4       5 … 4+len           5+len
```

| Field | Size | Meaning |
|---|---|---|
| Start | 1 | Always `0xAF` |
| `dir` | 1 | `0x01`: command into `U13`. `0x02`: acknowledgement from `U13` (and the timer-clear frame, section 6) |
| `cmd` | 1 | `0x07` power off, `0x0B` set mode, `0x0C` timer |
| `len` | 2 | Payload length in bytes, little-endian |
| Payload | `len` | Depends on `cmd` |
| Checksum | 1 | Makes the XOR of the whole frame `0x00` |

A frame is `6 + len` bytes long. The frames seen are 6, 10 and 13 bytes.

### Checksum

XOR every byte before the checksum; the result is the checksum. A receiver XORs the whole frame,
checksum included, and accepts it only if the result is `0x00`.

Worked example, Steady Warm White at 100 %:

```text
AF ^ 01 ^ 0B ^ 04 ^ 00 ^ 21 ^ 4E ^ 64 ^ 01  =  AB
frame:  AF 01 0B 04 00 21 4E 64 01 AB          XOR of all ten bytes = 00
```

```python
def xor_checksum(data: bytes) -> int:
    value = 0
    for byte in data:
        value ^= byte
    return value
```

Because `dir` is the only byte that differs between a `0x0B` command and its acknowledgement, the two
checksums always differ by `0x01 ^ 0x02 = 0x03`.

## 3. `Cmd 0x0B`: set effect, brightness and power

Ten bytes. This one command does all the everyday work.

```text
AF 01 0B 04 00 [mode_lo] [mode_hi] [brightness] [power] [checksum]
```

| Payload byte | Field | Values |
|---|---|---|
| 0–1 | Mode | `uint16`, little-endian, `20001..20010` (`0x4E21..0x4E2A`) |
| 2 | Brightness | Percent, `1..100` (`0x01..0x64`) |
| 3 | Power | `0x01` on. The stock radio never sent `0x00` here; it powers off with `Cmd 0x07` |

`U13` answers with the same frame, `dir` changed to `0x02` and the checksum recomputed:

```text
AF 02 0B 04 00 [mode_lo] [mode_hi] [brightness] [power] [checksum]
```

### All ten modes

Commands at 100 %. Every command in this table was captured from the stock radio. The acknowledgement
column says whether that reply was captured or computed from the echo rule.

| Mode | Hex | On the wire | Cloud name | Effect | Command | Acknowledgement | Ack |
|---|---|---|---|---|---|---|---|
| 20001 | `0x4E21` | `21 4E` | `steady-warm-white-mcu` | Steady Warm White | `AF 01 0B 04 00 21 4E 64 01 AB` | `AF 02 0B 04 00 21 4E 64 01 A8` | Captured |
| 20002 | `0x4E22` | `22 4E` | `steady-multi-mcu` | Steady Multi | `AF 01 0B 04 00 22 4E 64 01 A8` | `AF 02 0B 04 00 22 4E 64 01 AB` | Captured |
| 20003 | `0x4E23` | `23 4E` | `twinkle-warm-white-mcu` | Twinkle Warm White | `AF 01 0B 04 00 23 4E 64 01 A9` | `AF 02 0B 04 00 23 4E 64 01 AA` | Captured |
| 20004 | `0x4E24` | `24 4E` | `slow-fade-warm-white-mcu` | Slow Fade Warm White | `AF 01 0B 04 00 24 4E 64 01 AE` | `AF 02 0B 04 00 24 4E 64 01 AD` | Captured |
| 20005 | `0x4E25` | `25 4E` | `slow-fade-multi-mcu` | Slow Fade Multi | `AF 01 0B 04 00 25 4E 64 01 AF` | `AF 02 0B 04 00 25 4E 64 01 AC` | Computed |
| 20006 | `0x4E26` | `26 4E` | `slow-color-variable-mcu` | Slow Color Variable | `AF 01 0B 04 00 26 4E 64 01 AC` | `AF 02 0B 04 00 26 4E 64 01 AF` | Computed |
| 20007 | `0x4E27` | `27 4E` | `fast-flip-mcu` | Fast Flip | `AF 01 0B 04 00 27 4E 64 01 AD` | `AF 02 0B 04 00 27 4E 64 01 AE` | Computed |
| 20008 | `0x4E28` | `28 4E` | `slow-flip-mcu` | Slow Flip | `AF 01 0B 04 00 28 4E 64 01 A2` | `AF 02 0B 04 00 28 4E 64 01 A1` | Computed |
| 20009 | `0x4E29` | `29 4E` | `slow-fade-mcu` | Slow Fade | `AF 01 0B 04 00 29 4E 64 01 A3` | `AF 02 0B 04 00 29 4E 64 01 A0` | Computed |
| 20010 | `0x4E2A` | `2A 4E` | `demo-mcu` | Demo | `AF 01 0B 04 00 2A 4E 64 01 A0` | `AF 02 0B 04 00 2A 4E 64 01 A3` | Captured |

The cloud names are the Hubspace names for the same numbers on the sister Grand Duchess trees
([doc 03](03-AIOAFERO-CLOUD-COMPATIBILITY.md)).

The button on the plug steps through them in this order: Demo (`20010`), then `20001` up to `20009`, then
off, then round again. That matches the function list printed on the product: Demo first, OFF last.

### Continuous 1–100 % dimming

The Hubspace cloud function list for the sister Grand Duchess trees has three brightness presets
([doc 03](03-AIOAFERO-CLOUD-COMPATIBILITY.md)), and in every capture the stock radio sent `0x64` (100 %).
The brightness field is a full byte, though, so the question was whether `U13` takes the values in between.

It does. With the radio in reset, these commands were sent and these replies came back:

| Test | Sent to `U13` | Received from `U13` | Result |
|---|---|---|---|
| Steady Warm White, **100 %** | `AF 01 0B 04 00 21 4E 64 01 AB` | `AF 02 0B 04 00 21 4E 64 01 A8` | Valid ack |
| Steady Warm White, **50 %** | `AF 01 0B 04 00 21 4E 32 01 FD` | `AF 02 0B 04 00 21 4E 32 01 FE` | Valid ack, `0x32` echoed |
| Twinkle Warm White, **15 %** | `AF 01 0B 04 00 23 4E 0F 01 C2` | `AF 02 0B 04 00 23 4E 0F 01 C1` | Valid ack, `0x0F` echoed |
| Demo, **100 %** | `AF 01 0B 04 00 2A 4E 64 01 A0` | `AF 02 0B 04 00 2A 4E 64 01 A3` | Valid ack |
| Power off (`Cmd 0x07`) | `AF 01 07 07 00 00 00 00 00 00 00 00 AE` | `AF 02 07 07 00 00 00 00 00 00 00 AA 07` | Valid 13-byte ack |

Five of five. These are the five "Step 9A" vectors in the test suite.

The same was then seen end to end from Home Assistant, through the ESPHome config on a soldered harness.
Each action raised the acknowledgement count by exactly one:

| Home Assistant action | Decoded reply from `U13` |
|---|---|
| Light on, Steady Warm White, 100 % | `Mode 20001 @ 100% (ON) [XOR OK]` |
| Brightness to **35 %** | `Mode 20001 @ 35% (ON) [XOR OK]` |
| Effect: Twinkle Warm White | `Mode 20003 @ 35% (ON) [XOR OK]` |
| Effect: Demo | `Mode 20010 @ 35% (ON) [XOR OK]` |
| Light off | `Power OFF (0x07 ACK) [XOR OK]` |

What this proves, and what it does not:

- **Proven:** `U13` accepts brightness values other than the three presets, and echoes back the exact value
  it was given (15, 35, 50, 100).
- **Every whole percent has since been sent.** On wall power, slow fades from 100 to 1 and back to 100 sent
  99 frames each way, one per percent, and `U13` acknowledged all of them. Only the last reply of each fade
  was read value by value.
- **Not measured:** light output. The bench ran at 3.3 V with no 18 V supply, so the string was dark. The
  garland has since been lit at 50 on wall power. That `U13` turns each value into a distinct brightness
  level is expected, and has not been compared level by level.

## 4. `Cmd 0x07`: power off

Thirteen bytes: seven zero payload bytes.

```text
host → U13    AF 01 07 07 00   00 00 00 00 00 00 00   AE
U13  → host   AF 02 07 07 00   00 00 00 00 00 00 AA   07
```

The acknowledgement is not an echo. Its seventh payload byte is `0xAA` and its checksum is `0x07`. What
`0xAA` means is not known; it was the same every time.

The stock radio always follows power-off with the timer-clear frame (section 6), back to back, as one
19-byte burst:

```text
AF 01 07 07 00 00 00 00 00 00 00 00 AE   AF 02 0C 00 00 A1
```

To turn the light back on, send any `Cmd 0x0B` frame.

## 5. `Cmd 0x0C`: the 6 h on / 18 h off timer

Holding the plug's button for 10 seconds makes the stock radio send this ten-byte frame:

```text
AF 01 0C 04 00   01 68 01 00   CE
```

| Payload byte | Value | Meaning |
|---|---|---|
| 0 | `0x01` | Timer enabled |
| 1–2 | `68 01` | `0x0168` = 360 minutes = 6 hours on, little-endian |
| 3 | `0x00` | Not decoded |

Per the product's guide the light then runs 6 hours on and 18 hours off, repeating daily.

Only the 360-minute frame was captured. Other durations were not tried. `U13`'s reply to `Cmd 0x0C` was
not captured either, because the timer frame was sniffed on `H2-2` alone.

## 6. Timer clear

Six bytes, no payload:

```text
AF 02 0C 00 00 A1
```

This is the one frame that travels **into** `U13` with `dir` `0x02`. It was captured on `H2-2`, the
radio-to-`U13` line, directly after the power-off frame. It is reproduced here exactly as seen. The
ESPHome config sends it when the timer switch is turned off.

## 7. Timing

| Item | Value | Basis |
|---|---|---|
| Frame duration | 10 bytes take about 0.87 ms at `115200` baud | Arithmetic |
| Acknowledgement delay | Under 250 ms | Upper bound only: every reply was there when the bench script looked, 250 ms after sending. Not timed more finely |
| **Gap between commands** | **Wait for the reply, then at least 15 ms after the last command** | What the ESPHome config does. Proven on the finished unit, see below |
| Gap if you do not wait for replies | At least 45 ms | A design margin, not a measured limit. Also used after timer frames, whose reply is unknown |

Measured on the finished unit, on wall power, with the fades running on the ESP32:

| Change | Commands | Acknowledged |
|---|---|---|
| 35 to 60 % over 5 s | 25 | 25 |
| 60 to 100 % over 1.5 s | 40 | 40 |
| 100 % to off over 1.5 s | 70 | 70 |
| Off to 100 % over 1.5 s | 65 | 65 |
| 100 to 1 % over 6 s | 99 | 99 |
| 1 to 100 % over 6 s | 99 | 99 |
| Twinkle, 100 to 35 % over 5 s | 65 | 65 |

So `U13` keeps up with 65 to 70 commands in 1.5 s. How much faster it could go was not tried.

**Not known:** whether `U13` also saves each command in its own memory. Chips like this have a limited number
of memory writes, so it is worth knowing before you run fades non-stop. The ESP32 sends the saved state
itself after a power cut, so it does not depend on `U13` remembering anything.

For reference, the stock radio does not always wait. It sends power-off and timer-clear back to back
(section 4), and once sent two mode frames in a single burst. Whether `U13` acknowledged both was not
captured.

At power-up a single stray `0xFF` was seen on `H2-3` before the first real frame. A receiver should skip
bytes until it finds `0xAF`.

## 8. Receiving

The parser in the ESPHome config, and `split_frames()` in the Python library, work like this:

1. Skip bytes until `0xAF`.
2. Wait for 5 bytes, then read `len`. If `len` is larger than 32, this is noise: skip one byte and resync.
3. Wait for `6 + len` bytes.
4. XOR all of them. If the result is `0x00`, accept the frame and move past it. Otherwise skip one byte
   and resync.

A reply counts as an acknowledgement only if its `dir` is `0x02`.

## 9. Summary of what is known

| Item | Status |
|---|---|
| Envelope and checksum | Verified on every captured frame |
| `Cmd 0x0B`, all ten modes | Commands captured for all ten. Replies captured for `20001`–`20004` and `20010` |
| `Cmd 0x0B` brightness 15, 35, 50, 100 | Acknowledged with the value echoed |
| `Cmd 0x0B` power byte `0x00` | Not seen, not tried |
| `Cmd 0x07` power off and its reply | Captured |
| `Cmd 0x0C` timer on (360 min) and timer clear | Commands captured. Replies not captured. Other durations not tried |
| Other command numbers | None seen. The radio sent nothing else during button use |
| Unsolicited frames from `U13` | None seen. `U13` only replied |

## 10. Using the reference library

```console
$ python tools/stc8h_protocol.py modes
20001  0x4E21  21 4e  steady-warm-white-mcu      Steady Warm White
…
$ python tools/stc8h_protocol.py encode mode 20001 --brightness 50 --ack
af 01 0b 04 00 21 4e 32 01 fd
af 02 0b 04 00 21 4e 32 01 fe
$ python tools/stc8h_protocol.py encode off
af 01 07 07 00 00 00 00 00 00 00 00 ae
$ python tools/stc8h_protocol.py decode "af 01 0c 04 00 01 68 01 00 ce"
af 01 0c 04 00 01 68 01 00 ce  host -> U13: timer enable, 360 minutes on [XOR OK]
```

```python
import stc8h_protocol as garland

frame = garland.encode_mode_frame("slow-fade-multi", brightness=42)
reply = garland.expected_ack(frame)

frames, leftover = garland.split_frames(bytes_from_the_uart)
for f in frames:
    print(f.describe())
```

The library opens no serial port. It only builds and checks bytes, so it runs anywhere Python does.
