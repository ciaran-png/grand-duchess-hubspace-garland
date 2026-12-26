# 04 · Local ESPHome takeover, step by step

How to put an ESP32 in the stock radio's seat, prove it on the bench at 3.3 V, and only then close it up
and plug it in.

> [!CAUTION]
> The controller board is a 120 V AC mains power supply.
> - **NEVER plug the controller into 120 V AC mains while open or with the lid off.** Every step up to "Close it up" is done completely unplugged from the wall.
> - **NEVER connect USB power to the ESP32 while `H5 V3.3` is attached or while plugged into AC mains.**
> - **Wait several minutes after unplugging** before opening; treat the tall primary capacitors at the prong end as charged until measured.
> - **Indoor, dry use only** once the welded factory shell is cut open, and print permanent wall enclosures in a **UL94 V-0 flame-rated filament** (`FR-PC`, `FR-ABS`, `FR-PETG`; plain PETG/ABS/ASA are UL94 HB, and PLA is for unpowered dry fit checks only). Read [Mains and electrical safety](../README.md#mains-and-electrical-safety) first.

## How it works

The plug holds a radio module (`LA02305`) and a lighting chip (`U13`). They share a two-wire serial bus
that is broken out on header `H2`. The radio's reset line is broken out on header `H5`.

- Tie **`H5 RST` to `GND`** and the radio stays off, its pins floating. Its flash is not touched.
- Drive **`H2-2`** and listen on **`H2-3`** and you are talking to `U13` exactly as the radio did.

Background: [doc 01](01-HARDWARE-TEARDOWN.md) for the hardware, [doc 02](02-STC8H-UART-PROTOCOL.md) for
the bytes.

## 1. What you need

| Item | Notes |
|---|---|
| ESP32 dev board | A 30-pin ESP32 DevKit V1 fits the enclosure. Any plain ESP32 board runs the config |
| `1 kΩ` resistor | Any small through-hole type, plus heat-shrink to cover it |
| 5 female-to-female DuPont jumpers | One end of each gets cut off |
| Soldering iron, fine solder | The solder points are ordinary `2.54 mm` through-holes |
| Multimeter | For the checks before power |
| 3.3 V bench supply | Current-limited. For the dry run only |
| ESPHome | The Home Assistant add-on or the command line. Verified on `2026.10.0` |
| The [enclosure](../enclosure/README.md) | UL94 V-0 flame-rated filament (`FR-PC` / `FR-ABS` / `FR-PETG`) for wall use; PLA for dry test-fit only |

## 2. Flash the ESP32 first

Do this before any wire is attached, with the ESP32 on its own on a USB cable.

**In the ESPHome dashboard**, add a device and use this as its configuration:

```yaml
substitutions:
  device_name: grand-duchess-garland
  friendly_name: Grand Duchess Garland

packages:
  garland: github://ciaran-png/grand-duchess-hubspace-garland/esphome/grand-duchess-garland-takeover.yaml@main
```

**Or from a clone of this repository:**

```console
$ cd esphome
$ cp secrets.example.yaml secrets.yaml      # then edit secrets.yaml
$ esphome run grand-duchess-garland-takeover.yaml
```

Either way, your `secrets.yaml` needs four entries:

| Key | What it is |
|---|---|
| `wifi_ssid`, `wifi_password` | Your Wi-Fi network |
| `api_encryption_key` | 32 random bytes in base64. The dashboard generates one for you |
| `ota_password` | Any password. It protects wireless updates |

The values you can override under `substitutions`:

| Name | Default | Meaning |
|---|---|---|
| `device_name` | `grand-duchess-garland` | Host name. Entity ids are built from it |
| `friendly_name` | `Grand Duchess Garland` | Name shown in Home Assistant |
| `uart_tx_pin` | `GPIO25` | To `H2-2` through `1 kΩ` |
| `uart_rx_pin` | `GPIO26` | From `H2-3` |
| `button_pin` | `GPIO27` | Optional, to `H4 KEY` through `1 kΩ` |
| `fade_time` | `1500ms` | Fade for on, off and brightness changes. `0s` turns fades off |

When it has booted and joined Wi-Fi, add it in Home Assistant under **Settings > Devices & services**.
Then unplug the USB cable.

## 3. Open the controller

The shell is sealed at the factory and has no screws. It has to be cut along the seam that runs around the
front flange. Cut shallow and work round; the board sits close behind.

The front cap carries the button and the threaded output socket, and stays joined to the board by the two
blue output wires. Do not pull on it.

The radio module's metal can carries a QR code and a setup code. Cover them before you photograph anything.

## 4. Check before you solder

With the board unpowered, confirm your unit matches the one documented here. On a multimeter's continuity
range:

| Probe | Expect |
|---|---|
| `H5 GND` (square, #7) to `H2-4` (square) | Continuity |
| `H5 V3.3` (#5) to `H5 GND` (#7) | **No** continuity |
| `H5 V3.3` (#5) to the positive leg of the large output capacitor | **No** continuity |
| `H5 V3.3` (#5) to `H4 V` | Continuity |

If any of these disagree, stop. Your board is a different revision and this guide does not apply as written.

Hole numbering:

- **`H5`**: seven holes on the face of the daughterboard that carries the board name. From the top:
  `FAC`, `RST`, `TX0`, `RX0`, `V3.3`, `GPIO`, `GND`. The labels are printed beside the holes.
- **`H2`**: four holes on the other face, in a row above the 20-pin chip `U13`. Count from the left with
  `U13` below the row. The fourth hole has a square pad.

## 5. Solder five wires

<p align="center">
  <a href="../photos/minimal-solder-wiring-guide.png"><img src="../photos/minimal-solder-wiring-guide.png" width="900" alt="Wiring guide: five through-hole solder points on the garland daughterboard and their pins on a 30-pin ESP32 DevKit V1"></a>
</p>

Cut one end off each jumper, strip about 4 mm, and tin it. Keep the socket on the other end; it pushes
onto the ESP32's header pins, so nothing is soldered to the ESP32.

| Wire | Solder into | Socket goes onto | Purpose |
|---|---|---|---|
| 1 | `H5 #2` `RST` | ESP32 `GND`, the pin beside `3V3` | Holds the stock radio in reset |
| 2 | `H5 #7` `GND` (square) | ESP32 `GND`, the pin beside `VIN` | Common ground |
| 3 | `H5 #5` `V3.3` | ESP32 `3V3`. **Not yet: leave this socket off** | Powers the ESP32 from the controller |
| 4 | `H2-2`, with the `1 kΩ` resistor in line | ESP32 `D25` (`GPIO25`) | Commands into `U13` |
| 5 | `H2-3` | ESP32 `D26` (`GPIO26`) | Replies from `U13` |

Go by the pin names printed on the ESP32, not by left and right: the board sits pins-up in the enclosure,
which mirrors the usual pinout drawing.

Practical points:

- `H5 #5` and `H5 #7` are two holes apart and carry 3.3 V and ground. Bend the two leads away from each
  other, one up and one down, so they cannot touch.
- Solder the resistor into wire 4 and cover it and both joints with heat-shrink.
- **The reset hold runs through the ESP32.** Wire 1 lands on one ESP32 ground pin and wire 2 on another;
  the ESP32's own ground joins them. If either socket comes off, the stock radio wakes up. The `1 kΩ`
  resistor is what keeps that harmless: it limits the current if the radio and the ESP32 ever drive
  `H2-2` at the same time.
- A dab of hot glue on each socket keeps it seated once everything is proven.

### Optional: the button

The plug's push button reaches the daughterboard on the `H4` pin marked `KEY`. With the radio in reset
nothing reads it. The config has an input for it on `GPIO27`, through `1 kΩ`, that steps through the modes
on each press. It is disabled by default and **has not been bench-tested**: the line's idle level with the
radio off has not been measured. If you try it, check that a press reads "on" in Home Assistant before you
rely on it.

## 6. Dry run on the bench at 3.3 V

This proves the whole chain from Home Assistant to `U13` without any mains voltage. The controller stays
unplugged from the wall throughout.

1. Wires 1, 2, 4 and 5 on the ESP32. **Wire 3's socket stays off the ESP32.**
2. Set a bench supply to **3.3 V** with a current limit. Start low, around 100 mA: the radio is held in
   reset, so only the lighting chip and the rail's own parts draw current. Connect the positive lead to
   the free socket of wire 3, which leads to `H5 V3.3`, and the negative lead to ground. The unused square
   hole `H2-4` is a convenient ground.
3. Plug the ESP32 into USB.
4. In Home Assistant, work through the table and watch the three diagnostic entities. They update once a
   change has settled. A fade is many frames, so what matters is that both counts rise by the **same** number.

| Action in Home Assistant | `Frames Sent` | `U13 Valid ACKs` | `Last U13 ACK` |
|---|---|---|---|
| Turn the light on, effect Steady Warm White, 100 % | +1 | +1 | `Mode 20001 @ 100% (ON) [XOR OK]` |
| Set brightness to 35 % | about +60 | the same | `Mode 20001 @ 35% (ON) [XOR OK]` |
| Set **Effect Mode** to Twinkle Warm White | +1 | +1 | `Mode 20003 @ 35% (ON) [XOR OK]` |
| Set **Effect Mode** to Demo | +1 | +1 | `Mode 20010 @ 35% (ON) [XOR OK]` |
| Turn the light off | about +35 | the same | `Power OFF (0x07 ACK) [XOR OK]` |

The author's soldered harness passed this sequence five for five before fades were added, with one frame per
change.

The garland stays dark during this test. With 3.3 V on the logic rail and no mains there is no 18 V for
the LEDs. The proof is that `U13` answers every command with the right bytes.

If the acknowledgement count does not move:

| Symptom | Look at |
|---|---|
| `Frames Sent` rises by three per change, `U13 Valid ACKs` stays put | Each frame is tried three times and nothing answers: wires 4 and 5 swapped, a cold joint on `H2`, or no ground |
| Nothing rises | The ESP32 is not connected to Home Assistant, or the light is already in the state you asked for. A state that was already sent is not sent again |
| `U13 Valid ACKs` climbs on its own, or the text is garbled | The stock radio is running. Check wire 1 (`RST`) and both ground sockets |
| The bench supply hits its current limit | Disconnect at once and look for a short between `H5 #5` and `H5 #7`. If there is none and the voltage only sags, raise the limit in small steps |
| `U13` seems dead | Measure `H2-1` against `H2-4`. It should read about 2.95 V |

## 7. Close it up

Only when the dry run is clean:

1. Unplug the ESP32's USB cable. Disconnect the bench supply.
2. Push **wire 3's socket onto the ESP32 `3V3` pin**. The ESP32 now takes its power from the controller.
3. Seat both boards in the [enclosure](../enclosure/README.md). Tape the loose wires down on the ESP32 side, fit
   the lid, and cover any gap above the prong plate.
4. Power it up once with **no lights attached**, from a switched power strip, and check that the ESP32 comes
   online. Switch off, screw the garland onto the output socket, and switch back on.

From this point the USB port is closed in and stays that way. **Never connect USB while the `3V3` wire is
on or while the controller is plugged in.**

> [!NOTE]
> **Status of this last step.** It works on the author's unit: closed up, on 120 V, with the ESP32 fed from
> the controller's own 3.3 V rail and the garland lit. That was a run of minutes, and the load on the rail
> was not measured. The rail was built to carry the stock radio, whose manual specifies 400 to 450 mA
> peaks, and that radio is now held off. If your ESP32 resets when
> Wi-Fi is busy, add a `470 µF` capacitor across its `3V3` and `GND` pins, stripe to ground.

On first power-up, check in Home Assistant that the device comes online, that `WiFi Signal` is reasonable,
and that the acknowledgement count follows the frame count as it did on the bench.

## 8. Updating later (OTA)

All later updates go over Wi-Fi.

- **Dashboard:** open the device, choose **Install**, then **Wirelessly**.
- **Command line:** `esphome run your-device.yaml` and choose the over-the-air target when asked.

The update is protected by `ota_password`. If a bad build ever leaves the ESP32 unreachable, the way back is
the safe one, in this order: unplug the controller from the wall, wait, open the enclosure, **pull wire 3
off the `3V3` pin**, and only then connect USB.

## 9. Using it in Home Assistant

Entity ids below assume `device_name: grand-duchess-garland`.

| Entity | Notes |
|---|---|
| `light.grand_duchess_garland_garland` | Brightness 1 to 100 %. Ten effects. On, off and brightness changes fade over `fade_time` (1.5 s), or over the `transition` you give. Picking an effect switches at once |
| `select.grand_duchess_garland_effect_mode` | Same modes as the light's effect list. Selecting one turns the light on |
| `switch.grand_duchess_garland_6h_hardware_timer` | On sends the 6 h timer frame, off sends timer-clear |
| `sensor.grand_duchess_garland_frames_sent` | Counts every frame sent since boot, timer frames included |
| `sensor.grand_duchess_garland_u13_valid_acks` | Counts checksum-valid replies since boot |
| `sensor.grand_duchess_garland_last_u13_ack` | The last reply, decoded |
| `sensor.grand_duchess_garland_wifi_signal` | In dBm |
| `binary_sensor.grand_duchess_garland_plug_mode_button` | Optional, disabled by default |

After a power cut the light comes back in the state it was last in, or off if nothing was saved.

### Automations

On at sunset, dimmed, with a calm effect:

```yaml
automation:
  - alias: "Garland on at sunset"
    triggers:
      - trigger: sun
        event: sunset
        offset: "-00:15:00"
    actions:
      - action: light.turn_on
        target:
          entity_id: light.grand_duchess_garland_garland
        data:
          brightness_pct: 40
          effect: "Slow Fade Warm White"
```

Off at bedtime:

```yaml
automation:
  - alias: "Garland off at 11 pm"
    triggers:
      - trigger: time
        at: "23:00:00"
    actions:
      - action: light.turn_off
        target:
          entity_id: light.grand_duchess_garland_garland
```

A ten-minute fade to off, run entirely on the ESP32 from one command:

```yaml
action: light.turn_off
target:
  entity_id: light.grand_duchess_garland_garland
data:
  transition: 600
```

Dim to a night-light level when the TV starts playing, and come back up afterwards:

```yaml
automation:
  - alias: "Garland dims for a film"
    triggers:
      - trigger: state
        entity_id: media_player.living_room_tv
        to: "playing"
        id: dim
      - trigger: state
        entity_id: media_player.living_room_tv
        from: "playing"
        id: restore
    conditions:
      - condition: state
        entity_id: light.grand_duchess_garland_garland
        state: "on"
    actions:
      - action: light.turn_on
        target:
          entity_id: light.grand_duchess_garland_garland
        data:
          brightness_pct: "{{ 8 if trigger.id == 'dim' else 60 }}"
```

A different effect each day of the week, using the select:

```yaml
automation:
  - alias: "Garland effect of the day"
    triggers:
      - trigger: time
        at: "16:30:00"
    actions:
      - action: select.select_option
        target:
          entity_id: select.grand_duchess_garland_effect_mode
        data:
          option: >-
            {{ ['Steady Warm White', 'Twinkle Warm White', 'Slow Fade Warm White',
                'Steady Multi', 'Slow Fade Multi', 'Slow Color Variable', 'Demo'][now().weekday()] }}
```

Tell me if the link to the lighting chip stops answering. The condition skips the timer switch, because no reply
to a timer frame is known:

```yaml
automation:
  - alias: "Garland link check"
    triggers:
      - trigger: state
        entity_id: sensor.grand_duchess_garland_frames_sent
    conditions:
      - >-
        {{ now() - states.switch.grand_duchess_garland_6h_hardware_timer.last_changed
           > timedelta(seconds=5) }}
    actions:
      - wait_for_trigger:
          - trigger: state
            entity_id: sensor.grand_duchess_garland_u13_valid_acks
        timeout: "00:00:05"
        continue_on_timeout: true
      - if: "{{ wait.trigger is none }}"
        then:
          - action: persistent_notification.create
            data:
              title: "Garland"
              message: "A command went out but the lighting chip did not acknowledge it."
```

Replace `media_player.living_room_tv` with one of your own entities.

## 10. Going back to stock

Unplug the controller, open the enclosure and remove the five wires. Removing wire 1 alone is enough to let
the stock radio boot. Its firmware and pairing data were never touched, so it carries on where it left off.

What does not come back is the factory seal. A controller that has been cut open stays an indoor device.

## 11. Known gaps in the config

- **The timer switch is optimistic.** It shows what was last sent, not what `U13` is doing. `U13`'s reply
  to the timer frames has not been captured. Timer frames count in `Frames Sent`, so that count can run ahead
  of the replies after you use the timer.
- **The light does not follow the timer.** The config never reads the light's state back from `U13`. When the
  timer turns the lights off after 6 hours, `light.grand_duchess_garland_garland` still shows on in Home
  Assistant. This follows from the config; the timer's cycle itself has not been timed on this unit.
- **Light off does not clear the timer.** The stock radio sends timer-clear right after every power-off.
  The config sends only the power-off frame, so turn the timer switch off yourself if you want it cleared.
- **The timer has one length.** Only the 360-minute frame is known.
- **The button input is untested**, as noted above.
- **Brightness is sent as given.** Every percent from 1 to 100 has been sent and acknowledged. Light output
  across the range has not been measured, and near 1 % the single steps may be visible, because the chip takes
  whole percents only.
- **An effect starts without a fade.** ESPHome cannot fade and start an effect in the same action.
