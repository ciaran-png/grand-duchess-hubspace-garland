<h1 align="center">Grand Duchess Hubspace Garland</h1>

<p align="center">
  <b>Teardown, serial protocol and a local ESPHome takeover. For the people.</b><br>
  <sub>Home Decorators Collection 9 ft. SMART Grand Duchess Twinkling Balsam Fir LED Garland · model <code>26LE31027</code> · Hubspace · sold at The Home Depot</sub>
</p>

<p align="center">
  <a href="esphome/"><img alt="ESPHome: local control" src="https://img.shields.io/badge/ESPHome-local%20control-18BCF2"></a>
  <a href="docs/04-LOCAL-ESPHOME-TAKEOVER.md"><img alt="Home Assistant: zero cloud" src="https://img.shields.io/badge/Home%20Assistant-zero%20cloud-41BDF5"></a>
  <a href="https://github.com/ciaran-png/grand-duchess-hubspace-garland/actions/workflows/validate.yml"><img alt="Tests & Audit" src="https://img.shields.io/github/actions/workflow/status/ciaran-png/grand-duchess-hubspace-garland/validate.yml?branch=main&label=Tests%20%26%20Audit"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2ea44f"></a>
</p>

<p align="center">
  <a href="docs/images/home-assistant-live.png"><img src="docs/images/home-assistant-live.png" width="860" alt="Grand Duchess Garland live in Home Assistant"></a>
</p>

<p align="center">
  <a href="photos/05-garland-lit-from-printed-case.jpg"><img src="photos/05-garland-lit-from-printed-case.jpg" width="860" alt="The garland lit in its box, running from the 3D-printed case"></a>
  <br>
  <sub>First light, 16 December 2026. The case here is a PLA test print, run for a short time and watched. Use flame-rated plastic for yours and keep it off fabric.</sub>
</p>

> [!CAUTION]
> **This controller plugs straight into a 120 V wall outlet and has mains voltage on its board.**
> Never plug it in while it is open. Never connect USB to the ESP32 while the controller is plugged in.
> Read [Mains and electrical safety](#mains-and-electrical-safety) before you pick up a tool.

## What this is

The garland's wall plug holds two computers. A Wi-Fi radio module talks to the Hubspace cloud, and a small
lighting chip (`U13`) runs the LEDs. The two talk over a plain serial line that the factory left on a
full-size header.

This repository documents that line byte for byte and gives you an ESPHome config that speaks it. An
ESP32 dev board takes the radio's seat, the radio is parked in reset, and Home Assistant drives the garland
over your own Wi-Fi.

| | Stock Hubspace | This takeover |
|---|---|---|
| **Control path** | Phone app → Hubspace cloud → radio | Home Assistant → ESPHome on your LAN |
| **Account** | Hubspace account required | None |
| **Brightness** | Three presets: 33 %, 66 %, 100 % (from the sister trees' cloud list) | Any whole percent from 1 to 100 |
| **Effects** | 10 | The same 10, run by the same chip |
| **Timer** | 6 h on / 18 h off (hold the button 10 s) | The same timer, as a switch |
| **Feedback** | App state, by way of the cloud | Every command is acknowledged by `U13` and counted locally |
| **Stock firmware** | Runs | Untouched and still on the chip. Remove one wire to get it back |

## What you unlock

- **100 % local control.** ESPHome over Wi-Fi with **zero cloud** and **zero Hubspace account**. The
  takeover is a **reversible hardware reset-hold**: `H5 RST → GND` keeps the flash-encrypted `LA02305`
  radio (`ESP32-U4WDH`) silent with its pins floating. Nothing on it is read, written or erased.
- **Continuous 1 %–100 % dimming.** The Hubspace cloud function list for the sister Grand Duchess trees has
  three brightness presets ([doc 03](docs/03-AIOAFERO-CLOUD-COMPATIBILITY.md)). The lighting chip's own
  command (`Cmd 0x0B`) carries brightness as a plain number from 1 to 100, and on the bench the
  `STC8H1K08` accepted and acknowledged every in-between value sent to it (15 %, 35 %, 50 %), echoing
  each one back. [Doc 02](docs/02-STC8H-UART-PROTOCOL.md) has the exact bytes.
- **Smooth fades, run by the ESP32.** On, off and brightness changes fade over 1.5 s, mostly in 1 % steps,
  each one sent as soon as `U13` confirms the last. Set `fade_time` to taste, or give a `transition` in any
  Home Assistant action. On the finished unit, 464 of 464 fade commands were acknowledged.
- **All 10 onboard effects.** Mode codes `20001..20010` (`0x4E21..0x4E2A`), from Steady Warm White to Demo.
- **The 6 h on / 18 h off hardware timer** (`Cmd 0x0C`), as a Home Assistant switch.
- **Live two-way telemetry.** `U13` answers each command with an `0xAF 0x02` frame. The config checks its
  XOR checksum and publishes `Frames Sent`, `U13 Valid ACKs` and `Last U13 ACK`, so you can see the link
  is healthy.
- **Optional physical button.** With the radio in reset, the plug's mode button (`H4 KEY`) is free for the
  ESP32 to read. Included in the config, off by default, and not bench-tested yet.
- **Zero surface-mount soldering.** Five tacks into standard `2.54 mm` through-holes (`H5 #2 RST`,
  `H5 #5 V3.3`, `H5 #7 GND`, `H2-2` via `1 kΩ`, `H2-3`) and five female DuPont sockets onto a 30-pin ESP32
  DevKit V1. The ESP32 is wired to run from the controller's own `3.3 V` rail, so no USB cable hangs
  off the wall.

## Mains and electrical safety

This is not a low-voltage gadget. The board is the garland's 120 V AC to 18 V DC power supply, and its
wall prongs clip directly onto it.

- **NEVER plug the controller into 120 V AC mains while it is open.** Every measurement in this repository was
  made with the board unplugged and powered at 3.3 V from an external low-voltage source (Flipper Zero
  `3V3`). It went on the wall only once the case was closed.
- **NEVER connect USB power to the ESP32 while the `H5 V3.3` wire is connected, or while the controller is
  plugged into AC mains.** Two supplies would fight over one rail, and your computer would be tied to a
  board that is on the wall. The safe order is:
  1. Flash the ESP32 over USB first, with its `3V3` wire **disconnected**.
  2. Prove the link on the bench at 3.3 V ([doc 04](docs/04-LOCAL-ESPHOME-TAKEOVER.md)).
  3. Unplug USB. Connect the `3V3` wire.
  4. Close the insulated [3D-printed enclosure](#3d-printable-two-bay-enclosure). It closes in the ESP32's
     USB port, so USB cannot be plugged in on the wall.
  5. Update over Wi-Fi (OTA) from then on.
- **Wait before you touch.** If the controller has ever been plugged in, leave it unplugged for several
  minutes. The tall capacitors on the mains side can hold a charge.
- **Indoor use only.** The factory shell is welded shut, and cutting it open destroys that enclosure seal
  for good. A modified controller must stay indoors and dry, whatever the garland's box says.
- **Print the real enclosure in flame-rated plastic.** Because the printed housing surrounds a live 120 V AC
  board, use a **UL94 V-0 flame-rated filament (`FR-PC`, `FR-ABS`, or `FR-PETG`)** for a permanent wall build.
  Plain `PETG`, `ABS` and `ASA` handle warmth better than `PLA` (`55–60 °C`), but unrated grades are typically
  only `UL94 HB` (not flame-retardant). **PLA is for unpowered, dry test-fitting only.**
- **You are the safety certification now.** The factory adapter carries Class 2 markings and UL file `E546337`
  as built. Cut open and rewired, it is an uncertified DIY assembly. If you are not comfortable working around
  mains-powered boards, enjoy the teardown and stop there.

## Quick start

You need a 30-pin ESP32 DevKit V1 (any plain ESP32 board works), one `1 kΩ` resistor, five female DuPont
jumpers, a soldering iron, a 3.3 V bench supply for the dry run, and ESPHome (the Home Assistant add-on or
the command line).

[![Open your Home Assistant instance and show the ESPHome add-on.](https://my.home-assistant.io/badges/supervisor_addon.svg)](https://my.home-assistant.io/redirect/supervisor_addon/?addon=5c53de3b_esphome)

1. **Flash the ESP32 first, over USB, with nothing wired to it.** In ESPHome, add a new device and paste
   this. It pulls the whole config from this repository:

   ```yaml
   substitutions:
     device_name: grand-duchess-garland
     friendly_name: Grand Duchess Garland

   packages:
     garland: github://ciaran-png/grand-duchess-hubspace-garland/esphome/grand-duchess-garland-takeover.yaml@main
   ```

   Put `wifi_ssid`, `wifi_password`, `api_encryption_key` and `ota_password` in your ESPHome
   `secrets.yaml` ([example](esphome/secrets.example.yaml)).
2. **Open the unplugged controller** and solder the five wires shown in the
   [wiring guide](#minimal-solder-wiring-guide). Leave the `3V3` wire off the ESP32 for now.
3. **Dry-run it at 3.3 V on the bench**, still unplugged from the wall. Toggle the light in Home Assistant
   and watch `U13 Valid ACKs` rise one-for-one with `Frames Sent` (a fade is many frames).
4. **Unplug USB, fit the `3V3` wire, close the enclosure**, and only then plug the controller into the
   garland and the wall.

Home Assistant finds the new device by itself under **Settings > Devices & services > Discovered**.
Step-by-step detail, with the bench checks, is in [doc 04](docs/04-LOCAL-ESPHOME-TAKEOVER.md).

## Inside the controller

<table>
  <tr>
    <td align="center" width="50%">
      <a href="photos/01-board-top-radio-board-H5-side.jpg"><img src="photos/01-board-top-radio-board-H5-side.jpg" width="420" alt="Top of the controller board: the standing radio daughterboard with header H5, the yellow LT-18V15W transformer, the mains capacitors and prong clips, and the two blue output wires. Setup code covered."></a><br>
      <sub><b>Top side.</b> The radio daughterboard stands upright along one edge, header <code>H5</code> at its left end. The yellow transformer is printed <code>LT-18V15W</code>. Mains comes in at the right through two spring clips. Setup code covered.</sub>
    </td>
    <td align="center" width="50%">
      <a href="photos/02-radio-board-module-side-U13-H4.jpg"><img src="photos/02-radio-board-module-side-U13-H4.jpg" width="420" alt="The other face of the daughterboard: the 20-pin lighting chip U13, header H2 above it, the 24 MHz crystal, the radio module's gold pads and the H4 pin row. Setup code covered."></a><br>
      <sub><b>Daughterboard, module side.</b> <code>U13</code>, the 20-pin lighting chip, sits under the four holes of <code>H2</code>. The radio module's metal can carries the setup code, covered here.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="photos/03-main-board-underside.jpg"><img src="photos/03-main-board-underside.jpg" width="420" alt="Underside of the main board with the bridge rectifier BD1 and the switching controller U1 on the mains side"></a><br>
      <sub><b>Underside.</b> Bridge rectifier <code>BD1</code> and the switching controller <code>U1</code> sit on the mains side, left. The low-voltage side is on the right, by the output wires.</sub>
    </td>
    <td align="center" width="50%">
      <a href="photos/04-board-top-second-angle.jpg"><img src="photos/04-board-top-second-angle.jpg" width="420" alt="Second view of the top side, with the cut-open green shell and its printed function list in the corner"></a><br>
      <sub><b>Second angle.</b> The cut-open shell in the corner still carries the printed function list: Demo, nine effects, then OFF. That is the order the button sends them in.</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="33%">
      <a href="photos/crops/c1-H5-header-and-H4-labels.jpg"><img src="photos/crops/c1-H5-header-and-H4-labels.jpg" width="270" alt="Close-up of header H5 with its seven labelled holes and the board name LD_STC8F HUB_Space-V1.0"></a><br>
      <sub><b><code>H5</code>.</b> Seven holes, top to bottom: <code>FAC RST TX0 RX0 V3.3 GPIO GND</code>. Board name <code>LD_STC8F HUB_Space-V1.0</code>.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/crops/c2-U13-H2-X2-U9-ANT1-H4.jpg"><img src="photos/crops/c2-U13-H2-X2-U9-ANT1-H4.jpg" width="270" alt="Close-up of U13, header H2, the 24.000 MHz crystal X2, diode U14 and the empty U9 and U15 footprints"></a><br>
      <sub><b><code>U13</code> and <code>H2</code>.</b> The <code>STC8H1K08</code>, its <code>24.000 MHz</code> crystal <code>X2</code>, diode <code>U14</code>, and the serial bus on <code>H2</code>.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/crops/c4-output-stage-Q1-Q4.jpg"><img src="photos/crops/c4-output-stage-Q1-Q4.jpg" width="200" alt="Close-up of the four output transistors, two of them marked D882H, beside the blue output wires"></a><br>
      <sub><b>Output stage.</b> Four transistors (<code>Q1</code>–<code>Q4</code>, two marked <code>D882H</code>) feed the two-wire string.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <a href="photos/crops/c5-module-gold-pads-numbered.jpg"><img src="photos/crops/c5-module-gold-pads-numbered.jpg" width="200" alt="The radio module's eight visible gold pads with their numbers and names. Setup code covered."></a><br>
      <sub><b>Module pads.</b> Numbered from the <code>LA02305</code> manual. The note in the picture predates the continuity check that confirmed it. Setup code covered.</sub>
    </td>
    <td align="center" width="33%" colspan="2">
      <a href="photos/crops/c3-H4-pin-row-module-side.jpg"><img src="photos/crops/c3-H4-pin-row-module-side.jpg" width="540" alt="The ten-pin H4 row that joins the daughterboard to the main board, G and V at the left, KEY and LED at the right"></a><br>
      <sub><b><code>H4</code>.</b> Ten pins join the daughterboard to the main board: ground, 3.3 V, the button, the indicator LED and the output-stage drive lines.</sub>
    </td>
  </tr>
</table>

## Minimal-solder wiring guide

<p align="center">
  <a href="photos/minimal-solder-wiring-guide.png"><img src="photos/minimal-solder-wiring-guide.png" width="900" alt="Wiring guide: five through-hole solder points on the garland daughterboard (H5 RST, V3.3 and GND, H2-2 through 1 kilohm, H2-3) and where each wire lands on a 30-pin ESP32 DevKit V1"></a>
  <br>
  <sub>Five through-hole tacks, five DuPont sockets. Click for the full-size image. Drawn by <a href="scripts/generate_wiring_guide.py"><code>scripts/generate_wiring_guide.py</code></a>.</sub>
</p>

| # | Garland point | What it is | ESP32 DevKit V1 pin |
|---|---|---|---|
| 1 | `H5 #2` `RST` | Radio module reset. Tied low, it holds the stock radio off | `GND` (the one beside `3V3`) |
| 2 | `H5 #7` `GND` (square pad) | Common ground | `GND` (the one beside `VIN`) |
| 3 | `H5 #5` `V3.3` | The board's 3.3 V rail, powering the ESP32 | `3V3` |
| 4 | `H2-2` | `U13` serial input (`RxD`) | `D25` (`GPIO25`) through `1 kΩ` |
| 5 | `H2-3` | `U13` serial output (`TxD`) | `D26` (`GPIO26`) |

Using two separate `GND` pins on the ESP32 means no wire has to be spliced. The `1 kΩ` resistor limits the
current if both ends of the line ever drive at once.

## 3D-printable two-bay enclosure

The stock shell is welded shut and has to be cut open, so the modified controller needs a new home.
[`enclosure/`](enclosure/) holds a two-part printable case, `84.6 × 90.8 × 43.8 mm` closed, that takes the
controller board **and** the ESP32 DevKit V1 and still plugs into a wall outlet.

<table>
  <tr>
    <td align="center" width="50%">
      <a href="enclosure/renders/box-open.png"><img src="enclosure/renders/box-open.png" width="420" alt="CAD render of the open tray: the garland controller board in one bay with its green front cap, the ESP32 in the other bay"></a><br>
      <sub><b>Two bays.</b> The controller board drops in with its stock green front cap. The ESP32 sits pins-up in its own bay, with room for the wires.</sub>
    </td>
    <td align="center" width="50%">
      <a href="enclosure/renders/box-closed.png"><img src="enclosure/renders/box-closed.png" width="300" alt="CAD renders of the closed enclosure from the front, showing the stock cap with its button and threaded socket, and from the back, showing the stock prong plate"></a><br>
      <sub><b>Closed.</b> Front: the stock cap, button and threaded socket. Back: the stock prong plate, so the blades leave through factory plastic.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="enclosure/renders/box-front.png"><img src="enclosure/renders/box-front.png" width="420" alt="CAD render of the closed enclosure, front three-quarter view"></a><br>
      <sub><b>Front.</b> Flat snap lid, with holes for four M3 screws.</sub>
    </td>
    <td align="center" width="50%">
      <a href="enclosure/renders/box-back.png"><img src="enclosure/renders/box-back.png" width="420" alt="CAD render of the closed enclosure, rear three-quarter view with the wall prongs"></a><br>
      <sub><b>Back.</b> No opening reaches the ESP32's USB port.</sub>
    </td>
  </tr>
</table>

- A **`4.2 mm` solid divider wall** stands between the mains end of the board and the ESP32 bay. The lid is a
  plain flat plate, so **tape the loose wires down** in the ESP32 bay.
- **Cover any gap above the prong plate** before you plug in. It opens onto the mains end of the board.
- The **ESP32 USB port is closed in**. Once the lid is on, updates are wireless.
- The **stock green front cap and rear prong plate are reused**, each gripped in its own groove.
- For a permanent wall build, use a **UL94 V-0 flame-rated filament** (`FR-PC`, `FR-ABS`, `FR-PETG`); plain `PETG`/`ABS`/`ASA` are `UL94 HB` (not flame-retardant), and `PLA` is for dry test-fitting only. Indoor use only.

These four pictures are CAD renders; the photo at the top is the real one. One complete case has been printed,
closed up and run on the wall. Its lid is held with hot glue, so the snaps and screws are not proven; see
[`enclosure/README.md`](enclosure/README.md) for the files, print settings, assembly and what is still open.

## Home Assistant entities

With the device named `grand-duchess-garland`, Home Assistant shows:

| Entity | What it does |
|---|---|
| `light.grand_duchess_garland_garland` | On, off, brightness in 1 % steps with smooth fades, and the ten effects |
| `select.grand_duchess_garland_effect_mode` | The same ten modes as a dropdown. Picking one turns the light on |
| `switch.grand_duchess_garland_6h_hardware_timer` | Starts or clears the 6 h on / 18 h off timer |
| `sensor.grand_duchess_garland_frames_sent` | Diagnostic. Frames sent to `U13` since boot, timer frames included |
| `sensor.grand_duchess_garland_u13_valid_acks` | Diagnostic. Checksum-valid replies from `U13` since boot |
| `sensor.grand_duchess_garland_last_u13_ack` | Diagnostic. The last reply, decoded: `Mode 20001 @ 35% (ON) [XOR OK]` |
| `sensor.grand_duchess_garland_wifi_signal` | Wi-Fi signal strength |
| `binary_sensor.grand_duchess_garland_plug_mode_button` | Optional `H4 KEY` button input. Disabled by default |

Effects: Steady Warm White, Steady Multi, Twinkle Warm White, Slow Fade Warm White, Slow Fade Multi, Slow
Color Variable, Fast Flip, Slow Flip, Slow Fade, Demo. `U13` runs every animation itself; the ESP32 only
tells it which one.

## Wire protocol at a glance

`115200` baud, 8 data bits, no parity, 1 stop bit, 3.3 V logic, on header `H2`. Every frame is

```text
AF | dir | cmd | len_lo | len_hi | payload … | checksum        XOR of all bytes = 00
```

| Command | Bytes sent to `U13` | `U13` replies |
|---|---|---|
| Set effect, brightness, power (`0x0B`) | `AF 01 0B 04 00 [mode_lo] [mode_hi] [1..100] 01 [xor]` | The same frame with `dir` `02` |
| Example: Steady Warm White at 50 % | `AF 01 0B 04 00 21 4E 32 01 FD` | `AF 02 0B 04 00 21 4E 32 01 FE` |
| Power off (`0x07`) | `AF 01 07 07 00 00 00 00 00 00 00 00 AE` | `AF 02 07 07 00 00 00 00 00 00 00 AA 07` |
| Timer on, 6 h (`0x0C`) | `AF 01 0C 04 00 01 68 01 00 CE` (`0x0168` = 360 min) | Not captured |
| Timer clear (`0x0C`) | `AF 02 0C 00 00 A1` | Not captured |

Wait for each reply before the next frame, as the ESPHome config does, or keep frames `45 ms` apart. The full specification, with every captured vector, is
[doc 02](docs/02-STC8H-UART-PROTOCOL.md). [`tools/stc8h_protocol.py`](tools/stc8h_protocol.py) builds and
decodes the frames:

```console
$ python tools/stc8h_protocol.py encode mode twinkle-warm-white --brightness 15 --ack
af 01 0b 04 00 23 4e 0f 01 c2
af 02 0b 04 00 23 4e 0f 01 c1
$ python tools/stc8h_protocol.py decode "af 02 07 07 00 00 00 00 00 00 00 aa 07"
af 02 07 07 00 00 00 00 00 00 00 aa 07  U13 -> host: power OFF [XOR OK]
```

## Findings at a glance

| Question | Answer | Where |
|---|---|---|
| What is the radio? | Leedarson `LA02305` module: Espressif `ESP32-U4WDH`, revision 3, 4 MB flash, running Afero firmware `2.6.1.26991` | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| Can the radio be reflashed? | Not with plain firmware. Its boot log reports flash encryption enabled with no plaintext flashes left. This project never tries | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| What runs the LEDs? | `U13`, an `STC8H1K08-36I-TSSOP20` microcontroller with a `24 MHz` crystal. It runs all ten effects by itself | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| How do the two talk? | A two-wire serial bus at `115200` baud, broken out on the four-hole header `H2` | [doc 02](docs/02-STC8H-UART-PROTOCOL.md) |
| Is there a debug header? | Yes. `H5`, seven holes: `FAC RST TX0 RX0 V3.3 GPIO GND`. `TX0` prints the radio's boot log | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| Is mains inside the plug? | **Yes.** The board is the 120 V AC to 18 V DC supply | [Safety](#mains-and-electrical-safety) |
| How is the string driven? | Two wires from a four-transistor output stage. The layout fits a polarity-reversing H-bridge; that part is read from photos, not traced | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| Does the Hubspace library know it? | The effect codes are the same ones `aioafero` already lists for the sister Grand Duchess trees | [doc 03](docs/03-AIOAFERO-CLOUD-COMPATIBILITY.md) |
| Local control? | **Yes.** ESPHome on an ESP32, radio held in reset, verified on the bench from Home Assistant | [doc 04](docs/04-LOCAL-ESPHOME-TAKEOVER.md) |

## What is verified, and how

Everything below was done on the author's own unit in December 2026. All but the last two rows were done with
the controller **unplugged from mains** and its logic powered at 3.3 V through `H5`.

| Claim | Evidence |
|---|---|
| Header and pad maps (`H5`, `H2`, `H4 G`/`V`) | Multimeter continuity, board unpowered |
| Radio chip, firmware and flash encryption | The radio's own boot log, read on `H5 TX0` |
| All ten mode commands, power off, timer on and clear | Captured on `H2` while the stock radio drove `U13` |
| `U13` replies to the stock radio | Captured on `H2-3` for five modes |
| Takeover with the radio in reset | 5 of 5 commands acknowledged, sent from a bench serial adapter |
| Brightness between the presets | 15 %, 35 % and 50 % sent; `U13` echoed each value back |
| ESPHome build | Compiled on ESPHome `2026.10.0`, flashed to an ESP32 DevKit V1 |
| Soldered five-wire harness, end to end | 5 of 5 Home Assistant actions acknowledged one-for-one by `U13` |
| Closed case on 120 V, ESP32 fed from the controller's own `3.3 V` rail | ESP32 online over Wi-Fi with no USB; an on and an off command both acknowledged by `U13` |
| Garland lit from Home Assistant | Steady Warm White at 50 %, acknowledged by `U13` and [photographed](photos/05-garland-lit-from-printed-case.jpg) |

**Not verified yet.** These are the honest gaps; treat them as open until you have checked them yourself:

- Long runs. The finished build has run on wall power for minutes, not days. The load on the `3.3 V` rail and
  the temperature inside the case have not been measured.
- How much light each brightness step gives. The garland lights at 50 %, but nobody has measured or compared
  the levels.
- The value in `U13`'s reply for every brightness level. Every percent from 1 to 100 has been sent and
  acknowledged, but only the replies for 15, 35, 50 and 100 and the last reply of each fade were read value
  by value.
- The timer's 6 h / 18 h cycle. The frames are replayed exactly as the stock radio sends them; nobody
  watched the clock.
- The `H4 KEY` button input on the ESP32.
- The enclosure's snap beads and screw bores. The sample's lid is hot-glued.

## Layout

- [`docs/01-HARDWARE-TEARDOWN.md`](docs/01-HARDWARE-TEARDOWN.md): the supply, both boards, every header,
  with the evidence level of each claim.
- [`docs/02-STC8H-UART-PROTOCOL.md`](docs/02-STC8H-UART-PROTOCOL.md): the serial protocol, byte by byte,
  with every captured vector.
- [`docs/03-AIOAFERO-CLOUD-COMPATIBILITY.md`](docs/03-AIOAFERO-CLOUD-COMPATIBILITY.md): how the wire codes
  line up with the Hubspace cloud's names in `aioafero`.
- [`docs/04-LOCAL-ESPHOME-TAKEOVER.md`](docs/04-LOCAL-ESPHOME-TAKEOVER.md): wiring, the 3.3 V bench check,
  OTA updates and Home Assistant automations.
- [`esphome/`](esphome/): the ESPHome config and an example secrets file.
- [`enclosure/`](enclosure/): STL files, CAD renders and the parametric generator for the two-bay case.
- [`tools/stc8h_protocol.py`](tools/stc8h_protocol.py): a pure-Python protocol library and command line.
- [`photos/`](photos/): board photos, close-ups and the wiring guide. Metadata stripped, setup code covered.
- [`scripts/`](scripts/): the pre-publish audit, the image scrubber and the wiring-guide generator.
- [`tests/`](tests/): protocol tests against the captured vectors, and repository hygiene tests.

## Privacy

Nothing here contains a firmware image, a device id, a radio address, a setup code, a network name or
image metadata. Every photo has the setup code covered. All findings come from the author's own hardware.

[`scripts/audit_no_secrets.py`](scripts/audit_no_secrets.py) and the hygiene tests enforce that on every
push: PNG files may hold `IHDR`, `IDAT` and `IEND` chunks only, JPEG files may hold no EXIF, XMP, IPTC, ICC
or comment segments, STL headers are checked for paths, and every text file is scanned for addresses, ids,
host names and home paths. The audit can also check the tree against a private-values file that you keep
outside the repository.

```console
$ pip install -r requirements_test.txt
$ pytest
$ python scripts/audit_no_secrets.py --private-values ../my-private-values.txt
```

Adding a picture? Cover any setup code first, then strip it with
[`scripts/scrub_media.py`](scripts/scrub_media.py) before you commit:

```console
$ pip install pillow
$ python scripts/scrub_media.py docs/images/home-assistant-live.png
```

## Legal

- **Interoperability notice (17 U.S.C. § 1201(f)).** This is an independent work, written from
  observation of the author's own lawfully purchased hardware, for the sole purpose of making a
  user-owned light interoperate with Home Assistant and ESPHome. It contains no vendor source code, no
  firmware, no account credentials and no encryption keys. No technical protection measure is
  circumvented: the stock radio's encrypted flash is never read, modified or bypassed. The radio is held
  in reset and a separate, user-supplied controller speaks an unencrypted serial protocol to the
  lighting chip.
- **Trademarks.** *The Home Depot*, *Home Decorators Collection* and *Hubspace* are trademarks of Home
  Depot Product Authority, LLC or its affiliates. *Afero* is a trademark of Afero, Inc. *Leedarson*, *Espressif*, *ESP32*,
  *STC*, *Home Assistant* and *ESPHome* are trademarks of their respective owners. Product names are used
  only to identify the hardware. This project is not affiliated with, endorsed by or sponsored by any of
  them.
- **No warranty.** Provided as is, under the [MIT License](LICENSE). Opening the controller voids its
  warranty and its safety listing. You work on mains-powered equipment at your own risk.

## Credits

Teardown, protocol decoding, ESPHome config and enclosure by [@ciaran-png](https://github.com/ciaran-png).

The cloud-side names come from [`aioafero`](https://github.com/Expl0dingBanana/aioafero) by Expl0dingBanana,
the library under the Hubspace integration for Home Assistant.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 ciaran-png.
