# 3D-printed two-bay enclosure

A wall-plug case for the modified Grand Duchess garland controller (`26LE31027`). It holds the stock
controller board **and** a 30-pin ESP32 DevKit V1, replaces the factory shell that had to be cut open, and
closes in the ESP32's USB port.

`84.6 × 90.8 × 43.8 mm` closed. A deep tray and a flat lid, held by snap beads and four M3 screws.
Everything drops in from the top.

<p align="center">
  <a href="../photos/05-garland-lit-from-printed-case.jpg"><img src="../photos/05-garland-lit-from-printed-case.jpg" width="820" alt="The garland lit, running from the printed case on an extension cord"></a>
  <br>
  <sub>The sample build, 16 December 2026: garland lit, run from Home Assistant. This print is black PLA for a short, watched test, with the lid hot-glued. Use a flame-rated filament for yours, and keep the case off fabric.</sub>
</p>

> [!WARNING]
> **This case surrounds a 120 V AC mains power supply.**
> - **NEVER plug the controller into 120 V AC mains with the lid off or while open.**
> - **Close any gap above the prong plate before you plug in.** The lid is flat, so if your plate sits low there is an open slot above it, right at the mains end (up to about `4.8 mm`). Cover it with electrical tape or a glued strip.
> - **Tape the five low-voltage wires down in the ESP32 bay.** Nothing on the lid keeps them off the mains end.
> - **NEVER connect USB power to the ESP32 while plugged into AC mains or while the `H5 V3.3` wire is attached.**
> - For a permanent wall build, print in a **UL94 V-0 flame-rated filament (`FR-PC`, `FR-ABS`, or `FR-PETG`)**. Plain `PETG`, `ABS` and `ASA` tolerate heat better than `PLA` (`55–60 °C`) but are typically only `UL94 HB` (not flame-retardant); **PLA is strictly for unpowered, dry test-fitting**.
> - The result is a DIY enclosure, not a certified product, and is for **indoor, dry use only**.

<table>
  <tr>
    <td align="center" width="50%">
      <a href="renders/box-open.png"><img src="renders/box-open.png" width="420" alt="CAD render of the open tray with the garland controller board, its green front cap and the ESP32 in place"></a><br>
      <sub><b>Open tray.</b> Controller board with its stock front cap in the right-hand bay, ESP32 pins-up in the left.</sub>
    </td>
    <td align="center" width="50%">
      <a href="renders/box-closed.png"><img src="renders/box-closed.png" width="300" alt="CAD renders of the closed enclosure from the front and from the back"></a><br>
      <sub><b>Closed</b>, front and back.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="renders/box-front.png"><img src="renders/box-front.png" width="420" alt="CAD render, front: the stock green cap with its white button and threaded output socket"></a><br>
      <sub><b>Front.</b> The stock cap: white button and threaded output socket.</sub>
    </td>
    <td align="center" width="50%">
      <a href="renders/box-back.png"><img src="renders/box-back.png" width="420" alt="CAD render, back: the stock green prong plate with the two wall blades"></a><br>
      <sub><b>Back.</b> The stock prong plate. The blades leave through factory plastic, not through the print.</sub>
    </td>
  </tr>
</table>

These are CAD renders, with simple blocks standing in for the hardware.

## Status

| Item | State |
|---|---|
| Geometry | Both parts are single watertight solids. They do not overlap each other |
| Clearance checks | Pass in the model: `PROBLEMS 0` (see [What the checks cover](#what-the-checks-cover)) |
| Front-cap groove | **Proven on a printed fit tray** with the real cap |
| Board, cap and prong plate sizes | Measured with calipers on one unit |
| Part heights on the controller board | Read off photographs, good to about 1 mm |
| A complete printed case with the hardware in it | **Built and running** on 120 V, 16 December 2026 (one unit, PLA test print) |
| Prong plate height | Looks higher in the real case than in the model: in the photo it reaches the lid, with no slot showing |
| Snap beads and screw bores | **Not proven.** The sample's lid is held with hot glue |
| Heat over hours of use | **Not measured** |

One build is not many. Print it in cheap filament first, check the fit unpowered, adjust the
two fit numbers below if your unit differs, and only then print the real one.

## Files

| File | Size | What it is |
|---|---|---|
| [`box-tray.stl`](box-tray.stl) | `84.6 × 90.8 × 41.4 mm` | The tray: both bays, the divider, grooves for the front cap and prong plate |
| [`box-lid-print.stl`](box-lid-print.stl) | `84.6 × 90.8 × 6.0 mm` | The flat lid, already turned over to print on its outer face |
| [`plate-box.stl`](plate-box.stl) | `177.2 × 90.8 × 41.4 mm` | Both parts arranged side-by-side on one single print plate (`8 mm` apart) |
| [`build_enclosure.py`](build_enclosure.py) | | Parametric generator and clearance checker (`manifold3d`, `trimesh`) |
| [`renders/`](renders/) | | The pictures on this page |

The STL files are binary, in millimetres, with empty headers.

## Design

**Two bays, one divider.** Looking from the front, the controller board lies in one bay and the ESP32 in
the other.

- The **divider wall is a solid `4.2 mm`** from the middle of the case to the back, alongside the mains
  end of the controller board. In front of that it is open, so the five low-voltage wires can cross from
  the daughterboard to the ESP32.
- Nothing hangs from the lid to keep a loose wire from wandering back over the transformer and the mains
  capacitors. **Tape the wires down** on the ESP32 side.
- In the model, the nearest mains part is `13.2 mm` from anything in the ESP32 bay.

**The stock parts do the sealing.** Two pieces of the factory shell are reused:

- The **green front cap**, with the white button and the threaded socket for the light string, sits in a
  groove at the front. It is still joined to the board by its two blue wires.
- The **green prong plate**, with both wall blades moulded in, drops into a groove at the back and is
  gripped `4 mm` deep at the bottom and on both sides. The flat lid closes the top. The blades reach the
  outside through their original plastic.

**The ESP32 is closed in.** It sits pins-up on four corner pads between low fences, so the DuPont sockets
push straight down onto it. Nothing presses on it from above. There is **no opening for the USB port**:
once the lid is on, the only way to update the ESP32 is over Wi-Fi. About `80 cm³` of the bay is left free
for the wires, the resistor and the sockets.

**Vents** are nine `1.8 mm` slots in the outer wall of the ESP32 bay only. The only opening on the mains side
is the prong plate's window; see the warning above about the slot over a low plate.

**The lid is flat on purpose.** The first one had hold-down posts, a wire curtain and a lip over the prong
plate. On the real build they got in the way and were snapped off, so this one has only a thin rim that
locates it. The old lid is in the [`v0.1.0`](https://github.com/ciaran-png/grand-duchess-hubspace-garland/tree/v0.1.0/enclosure) tag.

<p align="center">
  <a href="renders/box-lid.png"><img src="renders/box-lid.png" width="620" alt="CAD render of the inside of the flat lid: a plain plate with a low rim near the edges"></a>
</p>

**Fixing.** Snap beads on the lid's skirts click into grooves along both long sides. Four M3 screws back
them up: `3.4 mm` clearance holes with countersinks in the lid, `2.6 mm` pilot bores `13 mm` deep in the
tray. M3 × 12 countersunk screws suit that depth; they cut their own thread in the plastic.

## Print settings

The plate was sliced with these settings. Both parts fit one `256 × 256 mm` bed.

| Setting | Value |
|---|---|
| Material | **UL94 V-0 flame-rated (`FR-PC`, `FR-ABS`, `FR-PETG`)** recommended for wall use (plain PETG/ABS/ASA are UL94 HB, not flame-rated; PLA is for dry fit checks only) |
| Nozzle, layer height | `0.4 mm`, `0.20 mm` |
| Wall loops | 3 |
| Infill | 15 % |
| Supports, brim | None |
| Orientation | Tray on its floor. Lid upside down on its outer face, as exported |
| Slicer estimate | About 2 h 10 min and 85 g for both parts at `0.20 mm` layer height. The lid alone is 33 min and 20 g |

## Assembly

Do the [bench dry run](../docs/04-LOCAL-ESPHOME-TAKEOVER.md#6-dry-run-on-the-bench-at-33-v) first. Assemble
with the controller **unplugged from the wall**.

1. **Flash the ESP32 over USB before anything else**, then unplug the USB cable for good.
2. **Push the prong plate onto the board's two spring clips**, so the blade stubs seat in the clips.
3. **Lower the board, the front cap and the prong plate into the tray together.** The cap goes into the
   front groove, the plate into the back groove, and the board comes to rest on its ledges between them.
4. **Set the ESP32 pins-up on its four corner pads**, USB end toward the back wall.
5. **Lead the five wires through the opening in the divider** and push the sockets onto the ESP32 pins:
   `RST` wire to the `GND` beside `3V3`, ground wire to the `GND` beside `VIN`, `H2-2` wire to `D25`,
   `H2-3` wire to `D26`, and last the `V3.3` wire to `3V3`.
6. **Tuck the slack into the ESP32 bay and tape it down.** No wire may lie over the back half of the
   controller board.
7. **Press the lid straight down** until both long sides click, then fit the four M3 screws. The sample has
   hot glue along the seams instead.
8. **Look at the back.** Cover any gap above the prong plate.
9. First power-up: use a switched power strip with **no lights attached**, and wait for the ESP32 to come
   online. Switch off, screw the garland onto the output socket, switch back on.
10. Stay with it. Feel the case after ten minutes, and keep it off beds, rugs and curtains.

If the lid will not close, do not force it. Something is sitting high, most often a DuPont socket or the
wire bend above `H2`.

## Fitting it to your unit

Two numbers near the top of [`build_enclosure.py`](build_enclosure.py) set how the prong plate meets the
board. They are the ones most likely to vary from unit to unit:

| Name | Value | Meaning |
|---|---|---|
| `GAPX` | `1.8` | Gap between the board's back edge and the inside face of the prong plate. Measured 0 to 2 mm |
| `DROP` | `7.1` | How far the prong plate's lower edge sits below the underside of the board. Measured 7.0 to 7.2 mm |

Measure yours, edit, and rebuild:

```console
$ pip install manifold3d trimesh numpy
$ python enclosure/build_enclosure.py
…
PROBLEMS 0
```

The script rewrites the three STL files and exits non-zero unless the checks pass. Add
`--out some/folder` to write elsewhere, or `--parts some/folder` to also save the hardware stand-ins for
your own renders. It runs on `manifold3d` 3.x and 4.x; the shipped files were built with 3.5.

## What the checks cover

`build_enclosure.py` models the hardware as 22 simple volumes (board, transformer, capacitors, fuse,
clips, front cap, prong plate, blades, ESP32, header pins, DuPont sockets and so on) and tests:

1. The tray and the lid are each one watertight solid, and do not intersect each other.
2. No hardware volume intersects the tray or the lid. The nearest gap is reported for each.
3. The controller assembly and the ESP32 can each be lowered straight in, and the lid straight on,
   without a collision at any height.
4. The controller board still clears everything anywhere in its free play: side to side, and from flush
   against the prong plate to 2 mm off it.
5. The prong plate clears its groove through its own free play, all the way up to the lid.

It also reports the free volume in the ESP32 bay and the distance from the mains parts to the ESP32-side
hardware and to the screw bores (`3.7 mm` at the nearest).

A model is only as good as its inputs. The board outline, the cap and the prong plate were measured. The
heights and positions of the parts on the board were read off photographs. That is why the printed test
fit comes before the real print.
