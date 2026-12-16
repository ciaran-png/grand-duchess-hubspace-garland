# 01 · Hardware teardown

What is inside the wall plug of the Home Decorators Collection 9 ft. SMART Grand Duchess Twinkling Balsam
Fir LED Garland, model `26LE31027`.

Every claim carries one of three labels:

| Label | Meaning |
|---|---|
| **MEASURED** | Taken on the author's unit with a multimeter or a serial capture |
| **PHOTO** | Read off the photos in [`photos/`](../photos/). Good for markings and layout, not for connections |
| **DOCUMENT** | Stated in a public document: the product's Use and Care Guide, its rating label, or the radio module's manual |

Anything that is reasoning rather than observation is marked **INFERRED**, with what it rests on.

All electrical work was done with the controller **unplugged from mains**. Its logic was powered at 3.3 V
through header `H5` from a current-limited bench source. The mains side of the board was never energised
on the bench.

## 1. The product

| Item | Value | Label |
|---|---|---|
| Product | Home Decorators Collection 9 ft. SMART Grand Duchess Twinkling Balsam Fir LED Garland, Hubspace | DOCUMENT |
| Model | `26LE31027` | DOCUMENT |
| FCC model | `DPSR15-S100`, "Contains Transmitter Module FCC ID: 2AB2Q-LA02305" | DOCUMENT |
| Light string | Rated 18 V DC, two-conductor threaded connector | DOCUMENT |
| Controls | One function button on the plug. It steps through ten functions and off. Held for 10 s it sets a 6 h on / 18 h off timer | DOCUMENT |
| Function list on the shell | Demo, Steady Warm White, Steady Multi, Twinkling Warm White, Slow Fade Warm White, Slow Fade Multi, Slow Color Variable, three more (partly out of frame), OFF | PHOTO, [`04`](../photos/04-board-top-second-angle.jpg) |

## 2. Power supply

The plug is the power supply. There is no separate adapter.

| Item | Value | Label |
|---|---|---|
| Rating label | LED power supply `LT-18V15W`, input 120 V 60 Hz 0.32 A, output **18 V DC 0.834 A** (15 W), Class 2 | DOCUMENT |
| Safety file | UL `E546337` | DOCUMENT |
| Transformer | Yellow, printed `LT-18V15W` and `2605` | PHOTO, [`01`](../photos/01-board-top-radio-board-H5-side.jpg) |
| Mains entry | Two spring clips on the board grip the stubs of the wall blades (`L` and `N`) | PHOTO, `01` |
| Primary side | Tall electrolytic capacitors and a blue Y capacitor `CY1` on top. Bridge rectifier `BD1` and switching controller `U1` underneath | PHOTO, `01`, [`03`](../photos/03-main-board-underside.jpg) |
| Isolation slot | A routed slot in the board beside the transformer | PHOTO, `01`, `03`. INFERRED: added creepage distance between the primary and secondary sides |
| Low-voltage converter | A `4R7` inductor with small ICs in the `U3`/`U4` area, between the button and the transformer | PHOTO, `01`. INFERRED: the step-down converter that makes the 3.3 V logic rail from 18 V |
| 3.3 V rail vs 18 V rail | No continuity between `H5 V3.3` or `H4 V` and the positive leg of the large 18 V output capacitor | MEASURED |

The enclosure is sealed at the factory, with no screws. It was opened by cutting along the seam on the
front flange. The front cap, with the button and the threaded output socket, stays joined to the board by
the two blue output wires.

## 3. Output stage

| Item | Value | Label |
|---|---|---|
| Output | Two blue wires from the board to the threaded socket in the front cap | PHOTO, `01` |
| `Q1`–`Q4` | Four three-lead `SOT-89` transistors beside the output wires. The lower pair is marked `D882H`. The upper pair is not legible | PHOTO, [`c4`](../photos/crops/c4-output-stage-Q1-Q4.jpg) |
| Output capacitor | A tall electrolytic next to `Q1`–`Q4` | PHOTO, `c4` |
| Topology | **INFERRED: a polarity-reversing H-bridge.** Four transistors in two pairs, a two-wire string, effect names that switch between "Warm White" and "Multi", and drive lines labelled `A1 A2 B1 B2` on `H4` all fit a string with two LED groups wired back to back, lit by reversing the polarity and dimmed by PWM. `D882` is an NPN part; the unread pair would be its PNP partner | Not traced by continuity |

The takeover never touches this stage. `U13` keeps driving it exactly as before.

## 4. The daughterboard `LD_STC8F HUB_Space-V1.0`

A small board stands upright along one edge of the main board, soldered in through the ten-pin row `H4`.
One face carries header `H5` and the board name. The other carries the radio module, `U13` and header `H2`.

| Ref | What it is | Label |
|---|---|---|
| Silkscreen | `LD_STC8F HUB_Space-V1.0` | PHOTO, [`c1`](../photos/crops/c1-H5-header-and-H4-labels.jpg) |
| Radio module | Leedarson `LA02305`. Edge print: `LA02305`, `IC: 10256A-LA02305`, `FCC ID: 2AB2Q-LA02305` | PHOTO, `01` |
| `U13` | `STC8H1K08-36I-TSSOP20`, the lighting microcontroller | PHOTO, [`c2`](../photos/crops/c2-U13-H2-X2-U9-ANT1-H4.jpg), rotated and contrast-enhanced |
| `X2` | `24.000 MHz` crystal beside `U13` | PHOTO, `c2` |
| `U14` | Two-lead diode between `X2` and the empty `U15` footprint. It feeds `U13` from the 3.3 V rail | PHOTO, `c2`. MEASURED by its voltage drop, section 7 |
| `U15` | Empty three-pad footprint. No regulator is fitted | PHOTO, `c2` |
| `R14` | `0 Ω` link above the `V` label | PHOTO, `c2` |
| `U9`, `ANT1` | Empty 14-pad footprint and an unused printed antenna | PHOTO, `c2`. INFERRED: a second radio option that this build does not use |
| `H5` | Seven unpopulated `2.54 mm` holes | Section 6 |
| `H2` | Four unpopulated `2.54 mm` holes above `U13` | Section 7 |
| `H4` | Ten pins into the main board | Section 8 |

## 5. The radio module: `LA02305`

### Package

The module on this board is the **16-pad edge-finger build**. Its long edges are plain routed board, with
none of the side castellations (pads 17–32) that the flat surface-mount build has (PHOTO, `01`). That
matters for one pin: the ESP32's boot-select pin `GPIO0` is module pad 29, which exists only on the
surface-mount build (DOCUMENT, module manual). On this board it stays under the shield can and reaches no
header.

### What the chip says about itself

With 3.3 V on `H5 V3.3`, the radio prints its boot log on `H5 TX0` at `115200` baud, 8N1 (MEASURED,
listen-only capture). From that log:

| Item | Value |
|---|---|
| SoC | Espressif `ESP32-U4WDH`, silicon revision 3, 160 MHz |
| Flash | 4 MB, in-package, QIO mode at 80 MHz |
| Boot | `rst:0x1 (POWERON_RESET), boot:0x13 (SPI_FAST_FLASH_BOOT)` |
| **Flash encryption** | **Enabled.** `flash encryption is enabled (0 plaintext flashes left)` |
| Firmware | `lightbulb_release_gke-thd_aflib`, compiled Jan 29 2026 |
| Afero version | `2.6.1.26991` |
| Slots | App slot 1, profile slot 1 |
| Second UART | The host UART to `U13` comes up about 1.5 s after reset |

Device ids, radio addresses and the setup code are deliberately left out of this repository.

Partition table, as printed in the boot log:

| Name | Offset | Size |
|---|---|---|
| `app1_header` | `0xf000` | |
| `app1` | `0x10000` | `0x1d0000` |
| `phy_init` | `0x1e0000` | |
| `vhsm` | `0x1e4000` | |
| `coredump` | `0x1e8000` | |
| `app2_header` | `0x1ef000` | |
| `app2` | `0x1f0000` | `0x1d0000` |
| `profiles` | `0x3c0000` | `0x14000` |
| `nvs` | `0x3d4000` | `0x8000` |

Blank sizes were not noted from the log.

Pin clues from the same log: `GPIO34` (`FAC`) is an input with pull-up, `GPIO14` (pad 1) is an output,
`GPIO13` is input and output, and `GPIO26` (pad 3) is an input with pull-up and an interrupt on both edges.

### Why this project does not reflash it

Flash encryption is on and the boot-select pin is not reachable. More to the point, there is no need: the
lighting is done by a second chip that takes plain serial commands. The radio is simply held in reset. Its
flash was never read, written or erased, and it boots normally again as soon as the reset wire is removed.

### Module pads

Pad names are from the Leedarson *LA02305 Module User Manual* (DOCUMENT). The row direction was confirmed
by continuity from each pad to `H5` and `H2` (MEASURED). See [`c5`](../photos/crops/c5-module-gold-pads-numbered.jpg);
the note drawn in that picture predates the check.

| Pad | Name | ESP32 pin | Role | Reaches |
|---|---|---|---|---|
| 2 | `GND` | | Ground | `H5 GND`, `H4 G`, `H2-4` |
| 4 | `RX0` | `GPIO3` (`U0RXD`) | Factory serial, into the radio | `H5 RX0` |
| 6 | `TX0` | `GPIO1` (`U0TXD`) | Factory serial, out of the radio. Boot log | `H5 TX0` |
| 8 | `RESET` | `EN` (`CHIP_PU`) | Low holds the radio off | `H5 RST` |
| 10 | `FAC` | `GPIO34` (`VDET_1`) | Factory mode input | `H5 FAC` |
| 12 | `ADC0` | `GPIO36` | Analog input | Not traced |
| 14 | `TX1` | `GPIO27` | Host serial, out of the radio | `H2-2`, `U13` pin 11 |
| 16 | `RX1` | `GPIO25` | Host serial, into the radio | `H2-3`, `U13` pin 12 |

The manual gives the module's supply as 3.0 to 3.6 V and asks for a source good for more than 500 mA,
with peaks of 400 to 450 mA while the radio transmits (DOCUMENT).

## 6. Header `H5`: reset, power and the radio's console

Seven holes on `2.54 mm` pitch, numbered here from the top of the board (far from the main board) down.
The square pad is `GND`. Continuity was measured with the board unpowered (MEASURED).

| # | Label | Connects to | Reading | Notes |
|---|---|---|---|---|
| 1 | `FAC` | Module pad 10 (`GPIO34`) | 0.2 Ω | Factory-mode input. Not used |
| 2 | `RST` | Module pad 8 (`EN`) | 0.2 Ω | **Tie to `GND` to hold the stock radio in reset** |
| 3 | `TX0` | Module pad 6 (`GPIO1`) | 0.2 Ω | Boot log out, `115200` 8N1 |
| 4 | `RX0` | Module pad 4 (`GPIO3`) | 0.1–0.2 Ω | Console in. Not used |
| 5 | `V3.3` | `H4 V` | 0.2 Ω | **The 3.3 V logic rail.** No continuity to `GND` or to the 18 V rail |
| 6 | `GPIO` | Not identified | | Pulled low through 1 kΩ at power-up, the boot mode stayed `0x13`. So it is not `GPIO0`, and no strapping bit moved |
| 7 | `GND` (square) | Module pad 2, `H4 G`, `H2-4` | 0.2 Ω | Common ground |

Rail checks with the board unpowered (MEASURED):

| Between | Result |
|---|---|
| `H5 V3.3` and `H4 V` | 0.2 Ω. One net |
| `H5 V3.3` and `H5 GND` | No continuity. Above 2 kΩ on the 2 kΩ range |
| `H4 V` and `H4 G` | Above 2 kΩ on the 2 kΩ range |
| `H5 V3.3` and the 18 V output capacitor's positive leg | No continuity |
| `H4 V` and the 18 V output capacitor's positive leg | No continuity |

## 7. Header `H2`: the serial bus to `U13`

Four holes on `2.54 mm` pitch in a row above `U13`, numbered here from the left with `U13` below them.
The fourth hole is the square pad. This header is the whole host bus on full-size holes, which is why the
takeover needs no fine soldering.

| # | Pad | Connects to | Continuity | DC level, powered at 3.3 V |
|---|---|---|---|---|
| `H2-1` | Round | `U13` pins 8 and 9 (`VCC`, `ADC VRef+`) | None to `H5 V3.3`: the diode `U14` is in between | **2.95 V** |
| `H2-2` | Round | Module pad 14 (`TX1`, `GPIO27`) and `U13` pin 11 (`P3.0`, `RxD`) | Direct | **3.24 V** idle high |
| `H2-3` | Round | Module pad 16 (`RX1`, `GPIO25`) and `U13` pin 12 (`P3.1`, `TxD`) | Direct | **3.04 V** idle high |
| `H2-4` | Square | Ground | To `H5 GND` | 0.00 V |

All readings MEASURED, voltages against `H2-4`. Both data lines idle high and stay under 3.3 V, so a
3.3 V serial adapter or an ESP32 pin can connect to them directly.

- `H2-2` carries commands **into** `U13`.
- `H2-3` carries acknowledgements **out of** `U13`.

## 8. Header `H4`: daughterboard to main board

Ten pins. The silkscreen on the `H5` face reads, left to right, `LED KEY A2 B2 B1 A1 L2 L1 V G` (PHOTO,
`c1`; the two `L` labels are hard to read). From the module face the order is mirrored, `G` at the left
(PHOTO, [`c3`](../photos/crops/c3-H4-pin-row-module-side.jpg)).

| Pin | Finding | Label |
|---|---|---|
| `G` | Ground. 0.2 Ω to `H5 GND` and to module pad 2 | MEASURED |
| `V` | The 3.3 V rail. 0.2 Ω to `H5 V3.3` | MEASURED |
| `KEY` | The button on the plug. It is read by the radio, not by `U13`: every button press shows up as a command from the radio on `H2-2`, and `U13` only ever sends replies. The boot log's both-edge interrupt input on `GPIO26` fits this line | INFERRED from the captures and the boot log. Not traced by continuity |
| `LED` | Indicator LED | INFERRED from the label |
| `A1 A2 B1 B2` | Drive lines for the four output transistors | INFERRED from the labels and section 3 |
| `L1 L2` | Unknown | |

With the radio held in reset its pins float, so `KEY` is free for another controller to read. The ESPHome
config has an optional input for it. That input has not been bench-tested.

## 9. The lighting chip: `U13`

| Item | Value | Label |
|---|---|---|
| Marking | `STC 8H1K08`, `36I-TSSOP20` | PHOTO, `c2` |
| Part | STC Micro `STC8H1K08`, an 8051-core microcontroller in a 20-pin TSSOP, rated for 1.9 to 5.5 V | DOCUMENT, STC8H datasheet |
| Clock | External `24.000 MHz` crystal `X2` on pins 5 and 6 | PHOTO; pin numbers from the datasheet |
| Supply | 2.95 V on pins 8 and 9, taken from the 3.3 V rail through diode `U14` (about 0.35 V drop) | MEASURED at `H2-1` |
| Serial port | UART1: pin 11 (`P3.0`, `RxD`) and pin 12 (`P3.1`, `TxD`) | MEASURED by continuity to `H2-2` and `H2-3` |
| Job | Takes one short command and then runs the chosen effect by itself, driving the output stage | MEASURED: see [doc 02](02-STC8H-UART-PROTOCOL.md) |

The board name says `STC8F`, the fitted chip is an `STC8H`. Nothing was read out of `U13` and nothing was
written to it. This project only sends it the same commands the stock radio sends.

## 10. Signal path

```text
                      3.3 V rail (H5 V3.3 = H4 V)
                              │
        ┌─────────────────────┼──────────────────────┐
        │                     │ U14 (diode)          │
  ┌─────┴──────┐        ┌─────┴──────┐               │
  │  LA02305   │ TX1 ──▶│ RxD        │  A1 A2 B1 B2  │   ┌──────────┐
  │ ESP32-U4WDH│  H2-2  │    U13     │──────────────────▶│ Q1 – Q4  │──▶ two-wire
  │ (Afero)    │ RX1 ◀──│ TxD        │    via H4         │  18 V    │    LED string
  └─────┬──────┘  H2-3  │ STC8H1K08  │                   └──────────┘
        │ EN            └────────────┘
     H5 RST                                 KEY (button) ──▶ LA02305
```

Stock: the cloud or the button tells the radio what to do, the radio sends one frame to `U13`, and `U13`
answers and runs the effect.

Takeover: `H5 RST` is tied to `GND`, so the radio is off and its `TX1` pin floats. An ESP32 drives `H2-2`
through `1 kΩ` and listens on `H2-3`. `U13` cannot tell the difference.

The serial bus, the reset line and the rails in this drawing are measured. The path from `U13` to
`Q1`–`Q4` and the `KEY` line are inferred (sections 3 and 8).

## Sources

- Product Use and Care Guide for model `26LE31027` (The Home Depot).
- The supply's rating label.
- Leedarson *LA02305 Module User Manual*, filed under [FCC ID 2AB2Q-LA02305](https://fccid.io/2AB2Q-LA02305).
- STC Micro *STC8H series* datasheet.
- The author's own measurements and captures, December 2026.
