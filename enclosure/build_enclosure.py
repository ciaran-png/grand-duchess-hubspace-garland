#!/usr/bin/env python3
"""Two-bay wall-plug enclosure for the Grand Duchess garland controller and an ESP32 DevKit V1.

A deep tray and a flat snap lid. Everything drops in from the top. One bay holds the
stock controller board with its green front cap and its rear prong plate; the other
holds a 30-pin ESP32 DevKit V1, pins up, with its USB port closed in.

Units are millimetres.
    x  0 at the front (button, light-string socket), rising toward the wall prongs
    y  across: negative is the garland bay, positive is the ESP32 bay
    z  up from the tray floor

Where each number comes from:
    MEASURED  caliper measurement of the sample unit
    PHOTO     read off photographs of the sample unit, good to about 1 mm

Run it to rebuild both STL files and repeat every clearance check:

    pip install manifold3d trimesh numpy     # manifold3d 3.x and 4.x both work
    python enclosure/build_enclosure.py                 # writes next to this file
    python enclosure/build_enclosure.py --out build     # writes somewhere else
    python enclosure/build_enclosure.py --parts build/parts   # also save the hardware stand-ins

The script exits non-zero unless the last line reads "PROBLEMS 0".
"""
from __future__ import annotations

import argparse
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
M, CS = m3.Manifold, m3.CrossSection
SEG = 64                                        # segments in a full circle

# ── Hardware ─────────────────────────────────────────────────────────────────
BL, BW, BT = 70.1, 40.1, 1.15                   # MEASURED garland controller board
CAPL, CAPW, CAPT, CAPR = 50.8, 38.0, 5.1, 6.0   # MEASURED stock front cap (groove proven on a printed fit tray)
PW, PH, PT = 45.0, 32.5, 2.55                   # MEASURED stock rear prong plate
EL, EW, ET, PIN, HDR = 51.8, 28.5, 1.6, 8.2, 2.5  # MEASURED ESP32 DevKit V1, pins up; DuPont sockets stand 14 tall

# ── Shell ────────────────────────────────────────────────────────────────────
H = 43.8                                        # closed height
TOP = 2.4                                       # lid plate thickness
ZT = H - TOP                                    # tray rim
LIP, BGAP, GC = 1.6, 8.2, 0.45                  # front/back lip, board start, board side clearance
Yn, Yp = -28.4, 62.4                            # outer sides

zc = H / 2
caplo = zc - CAPW / 2
zb = caplo + 13.8 - BT - 4.35                   # board underside
zt = zb + BT                                    # board top
yr = CAPL / 2 - 4.8
yl = yr - BW
x0 = BGAP
x1 = x0 + BL
xs = LIP + CAPT + 0.5

# The two fit numbers most likely to differ between units. Adjust and rebuild.
GAPX = 1.8                                      # MEASURED board back edge to the prong plate's inside face: 0 to 2
DROP = 7.1                                      # MEASURED prong plate's lower edge below the board underside: 7.0 to 7.2

xi = x1 + GAPX
xo = xi + PT + 0.35
L = xo + LIP                                    # closed length
pyc = (yl + yr) / 2 + 0.15
pz0 = zb - DROP
pz1 = pz0 + PH
yL, yR = yl - 1.5, 22.2                         # garland bay walls; yR is the divider face
DIV = (22.2, 26.4)                              # divider wall: solid 4.2 mm from XW to the back
XW = 52.0                                       # in front of XW the divider is open for the five wires
bay0, bay1 = DIV[1], Yp - 2.4                   # ESP32 bay
ex0 = 10.8
ey0 = bay1 - 0.6 - EW
ez = 7.6                                        # ESP32 board underside (its metal can hangs 3.3 below)


def rr(w, h, r, cx=0, cy=0):
    """Rounded rectangle cross-section."""
    return CS.batch_hull(
        [CS.circle(r, SEG).translate((cx + a * (w / 2 - r), cy + b * (h / 2 - r))) for a in (-1, 1) for b in (-1, 1)]
    )


def exx(cs, a, b):
    """Extrude a (y, z) cross-section along x from a to b."""
    return M.extrude(cs, b - a).transform([[0, 0, 1, a], [1, 0, 0, 0], [0, 1, 0, 0]])


def ez_(cs, a, b):
    """Extrude an (x, y) cross-section along z from a to b."""
    return M.extrude(cs, b - a).translate((0, 0, a))


def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cz(x, y, r, a, b, r2=None):
    """Cylinder (or cone) along z."""
    return M.cylinder(b - a, r, r if r2 is None else r2, SEG).translate((x, y, a))


def cyl_x(y, z, r, a, b):
    """Cylinder along x."""
    return exx(CS.circle(r, SEG).translate((y, z)), a, b)


def B(a0, a1, b0, b1, h0, h1):
    """A block on the garland board: a = in from the prong end, b = in from the CY1 edge, h = above the board."""
    return box(x1 - a1, x1 - a0, yl + b0, yl + b1, zt + h0, zt + h1)


def plan(g, r):
    """Outline of the enclosure, inset by g, corner radius r."""
    return CS.batch_hull(
        [CS.circle(r, SEG).translate((x, y)) for x in (g + r, L - g - r) for y in (Yn + g + r, Yp - g - r)]
    )


SCR = [(14.0, -24.7), (71.5, -24.7), (6.4, bay1 - 3.4), (L - 6.4, bay1 - 3.4)]   # four M3 screw positions


def tray():
    t = M.batch_hull([ez_(plan(1.0, 3.0), 0, 0.01), ez_(plan(0, 4.0), 1.0, ZT)])
    up = ZT + 5

    # Garland bay
    cut = (
        box(xs, xi + 0.01, yl - GC, yr + GC, zb, up)
        + box(xs, xi + 0.01, yL, yR, zt, up)
        + box(xs, xi + 0.01, yl + 1.3, yr - 1.3, 2.6, zb + 0.1)
    )
    # Wire window through the divider, front part only
    cut += box(xs, XW, yR - 0.01, bay0 + 0.01, zt, up)
    # ESP32 bay; its floor runs up to the board rail
    cut += box(2.4, L - 2.4, bay0, bay1, 2.4, up) + box(xs, XW, yr + GC + 1.2, bay0 + 0.01, 2.4, up)
    # Front window for the stock cap
    win = rr(CAPL - 3.2, CAPW - 3.2, CAPR - 1.6, 0, zc)
    wide = CAPL / 2 - 1.6
    cut += (
        exx(win, -1, LIP + 1)
        + box(-1, LIP + 1, -wide, wide, zc, up)
        + M.batch_hull([exx(rr(CAPL - 0.6, CAPW - 0.6, CAPR - 0.3, 0, zc), -0.01, 0), exx(win, 1.3, 1.31)])
    )
    # Groove that grips the stock cap (the size proven on the fit tray)
    cut += exx(rr(CAPL + 1, CAPW + 1, CAPR - 0.5, 0, zc), LIP, xs) + box(LIP, xs, -CAPL / 2 - 0.5, CAPL / 2 + 0.5, zc, up)
    # Relief under the board edge for the through-hole solder joints
    for a, b in ((18, 28), (38, 55), (56, 70.6)):
        cut += box(x1 - b, x1 - a, yl - GC, yl + 3, zb - 5.2, zb + 0.1)
    # Room for the blue disc capacitor
    cut += box(x1 - 43, x1 - 27, yL - 1.6, yL + 0.5, zt + 0.1, up)
    # Groove for the stock prong plate, and the back window its blades leave through
    cut += box(xi, xo, pyc - PW / 2 - 0.8, pyc + PW / 2 + 0.8, pz0 - 0.8, up) + box(
        xo - 0.1, L + 1, pyc - PW / 2 + 4, pyc + PW / 2 - 4, pz0 + 4, up
    )
    # Vents, ESP32 side only
    for i in range(9):
        cut += box(14 + i * 5.2, 15.8 + i * 5.2, bay1 - 1, Yp + 1, 13, 31)
    t -= cut

    # Front stops for the board
    add = box(xs, x0 - 0.25, yl - 0.6, yl + 6, 2.5, zt) + box(xs, x0 - 0.25, yr - 6, yr + 0.6, 2.5, zt)
    # Shoulder under the board, just ahead of the prong plate
    add += box(xi - 2.6, xi, yL - 0.1, yR + 0.1, 2.5, 7.0)
    add += box(xi - 2.6, xi, yL - 0.1, yl - GC, 2.5, ZT) + box(xi - 2.6, xi, yr + GC, yR + 0.1, 2.5, ZT)
    # Thicker wall where the prong plate groove bites into the divider
    add += box(xi - 3.4, L - 0.5, DIV[0] + 1.6, 28.4, 2, ZT)
    add -= box(xi, xo, pyc - PW / 2 - 0.8, pyc + PW / 2 + 0.8, pz0 - 0.8, up)
    t += add

    # ESP32 corner pads and fences
    def e(a, b, c, d, z):
        return box(a, b, c, d, 2.3, z)

    ex1, ey1 = ex0 + EL, ey0 + EW
    for a in (ex0, ex1 - 3.2):
        for c in (ey0, ey1 - 3.0):
            t += e(a, a + 3.2, c, c + 3.0, ez)
    f = ez + ET + 1.2
    t += (
        e(ex0 - 2, ex0 - 0.4, ey0 + 1, ey0 + 8, f)
        + e(ex0 - 2, ex0 - 0.4, ey1 - 8, ey1 - 1, f)
        + e(ex1 + 0.4, ex1 + 2, ey0 + 1, ey0 + 8, f)
        + e(ex1 + 0.4, ex1 + 2, ey1 - 8, ey1 - 1, f)
    )
    t += (
        e(ex0 + 1, ex0 + 8, ey0 - 2, ey0 - 0.4, f)
        + e(ex1 - 8, ex1 - 1, ey0 - 2, ey0 - 0.4, f)
        + e(ex0 + 1, ex0 + 8, ey1 + 0.4, bay1 + 0.1, f)
        + e(ex1 - 8, ex1 - 1, ey1 + 0.4, bay1 + 0.1, f)
    )

    # Screw bosses on the ESP32 side, then the four M3 pilot bores
    for x, y in SCR[2:]:
        t += (
            cz(x, y, 3.8, 2, ZT)
            + box(min(x, x + (5 if x > 40 else -5)), max(x, x + (5 if x > 40 else -5)), y - 3.8, bay1 + 0.1, 2, ZT)
            + box(x - 3.8, x + 3.8, y, bay1 + 0.1, 2, ZT)
        ) ^ ez_(plan(0.5, 3.5), 0, ZT)
    for x, y in SCR:
        t -= cz(x, y, 1.3, ZT - 13, ZT + 1)

    # Snap grooves along both long sides
    for y, s in ((bay1, 1), (yL, -1)):
        t -= cyl_x(y, ZT - 2.2, 0.55, 24 if s > 0 else 20, 56 if s > 0 else 34)

    pieces = t.decompose()
    return max(pieces, key=lambda p: p.volume()) if sum(p.volume() > 0.5 for p in pieces) == 1 else t


def lid():
    lid_ = M.batch_hull([ez_(plan(0, 4.0), ZT, H - 1.0), ez_(plan(1.0, 3.0), H - 0.01, H)])
    q = 0.2
    z0 = ZT - 3.6

    # Skirts along both long sides
    lid_ += box(12.5, xi - 5, yL + q, yL + q + 1.5, z0, ZT + 0.1) + box(
        SCR[2][0] + 5, L - 12.4, bay1 - q - 1.5, bay1 - q, z0, ZT + 0.1
    )
    lid_ -= box(x1 - 43.4, x1 - 26.6, yL - 1, yL + 2, z0 - 1, ZT)
    # Snap beads
    lid_ += cyl_x(yL + q, ZT - 2.2, 0.5, 21, 33) + cyl_x(bay1 - q, ZT - 2.2, 0.5, 26, 54)
    lid_ += box(2.4 + q, 2.4 + q + 1.5, CAPL / 2 + 3, bay1 - 9, z0, ZT + 0.1) + box(
        L - 2.4 - q - 1.5, L - 2.4 - q, 30, bay1 - 9, z0, ZT + 0.1
    )
    # Holds the stock cap's top edge, front and back
    wide = CAPL / 2 - 1.6
    lid_ += box(0.8, LIP, -wide + 0.25, wide - 0.25, ZT - 2.1, ZT + 0.1) + box(
        xs + 0.1, xs + 2.0, yL + 0.6, yR - 1, ZT - 4.2, ZT + 0.1
    )
    # Holds the prong plate's top edge
    bw = PW / 2 - 4 - 0.25
    lid_ += (
        box(xo + 0.1, L - 0.2, pyc - bw, pyc + bw, pz1 - 3.6, ZT + 0.1)
        + box(xi - 2.5, xi - 0.1, yl - GC + 0.3, yr + GC - 0.3, pz1 - 3.2, ZT + 0.1)
        + box(xi - 0.1, xo + 0.1, pyc - bw, pyc + bw, pz1 + 0.6, ZT + 0.1)
    )
    # Wire curtain: keeps loose low-voltage wires off the mains end of the board
    lid_ += (
        box(XW + 0.3, XW + 2.1, yL + 2.2, 12.6, 29.2, ZT + 0.1)
        + box(XW + 0.3, XW + 2.1, 5.6, 12.6, zt + 5, ZT + 0.1)
        + box(XW + 0.3, XW + 2.1, 12.5, 19.6, 36, ZT + 0.1)
        + box(XW + 0.3, XW + 2.1, 19.5, yR - 0.3, 29.2, ZT + 0.1)
    )
    lid_ += box(XW + 3, xi - 4, DIV[1] + 0.2, DIV[1] + 1.6, ZT - 3, ZT + 0.1)
    # Two posts that hold the ESP32 down on its pads
    yc = ey0 + EW / 2
    for a, b in ((ex0 + 0.2, ex0 + 1.6), (ex0 + EL - 1.6, ex0 + EL - 0.2)):
        lid_ += box(
            a - (1.6 if a < 30 else 0), b + (0 if a < 30 else 1.6), yc - 3.5, yc + 3.5, ez + ET + 3, ZT + 0.1
        ) + box(a, b, yc - 3.5, yc + 3.5, ez + ET + 0.25, ez + ET + 3.1)
    # Fingers that keep the garland board down
    for xa, xb, ya, yb in (
        (12.3, 16.3, yL + 0.25, yl + 1.2),
        (53.6, 56.6, yL + 0.25, yl + 1.2),
        (60.4, 64.4, yr - 1.2, yR - 0.25),
    ):
        lid_ += box(xa, xb, ya, yb, zt + 0.25, ZT + 0.1)
    # M3 clearance bores and countersinks
    for x, y in SCR:
        lid_ -= cz(x, y, 1.7, ZT - 5, H + 1) + cz(x, y, 1.7, H - 1.5, H + 0.01, 3.2)
    return lid_


def parts():
    """Stand-in volumes for the hardware, used only for the clearance checks."""
    d = {}
    d["board"] = box(x0, x1, yl, yr, zb, zt)
    # PHOTO: heights and places of the parts on the garland board
    d["radio board"] = B(12.5, 70.3, 33.6, 37.6, 2, 21.85)
    d["transformer"] = B(24.5, 42.5, 4, 23.5, 0, 14.5)
    d["caps"] = B(3.5, 20.5, 0, 18.5, 0, 18)
    d["output cap"] = B(53, 62, 3, 13, 0, 16)
    d["CY1"] = B(29, 41, -0.5, 4, 1, 9)
    d["fuse"] = B(1.5, 11, 30.5, 38.5, 0, 15)
    d["switch"] = B(62, 68.5, 24, 31.3, 0, 7.3)
    d["plunger"] = exx(CS.circle(1.75, SEG).translate((yr - 12.1, zt + 4.35)), x0 - 2.5, x0 + 2)
    d["solder"] = box(x0 + 1, xi - 3.3, yl + 2.2, yr - 2.2, zb - 4, zb)
    for i, b in enumerate((12.5, 25.1)):
        d[f"clip {i + 1}"] = B(2, 7, b, b + 3, 0, 12)
    d["cap"] = exx(rr(CAPL, CAPW, CAPR, 0, zc), LIP, LIP + CAPT) - exx(rr(41, 28.5, 1, 0, zc), LIP + 2, 20)
    d["white button"] = exx(CS.circle(6.3, SEG).translate((CAPL / 2 - 16.9, caplo + 13.8)), LIP - 0.3, LIP + 0.1)
    pc = (-(CAPL / 2 - 11.4), caplo + 17.8)
    d["post"] = exx(CS.circle(6.25, SEG).translate(pc) - CS.circle(4.9, SEG).translate(pc), LIP - 15, LIP + 0.1)
    d["plug plate"] = box(xi + 0.1, xi + 0.1 + PT, pyc - PW / 2, pyc + PW / 2, pz0, pz1)
    d["blades"] = sum(
        (box(x1 - 5, xo + 17, pyc + s * 6.35 - 0.75, pyc + s * 6.35 + 0.75, zc - 3.175, zc + 3.175) for s in (-1, 1)),
        M(),
    )
    d["esp board"] = box(ex0, ex0 + EL, ey0, ey0 + EW, ez, ez + ET)
    yc = ey0 + EW / 2
    d["esp can"] = (
        box(ex0 + 0.5, ex0 + 26, yc - 9, yc + 9, ez - 3.3, ez)
        + box(ex0 + EL - 7, ex0 + EL + 1, yc - 4.6, yc + 4.6, ez - 3.3, ez)
        + box(ex0 + EL - 8, ex0 + EL - 3.5, yc - 10.8, yc + 10.8, ez - 2, ez)
    )
    d["esp pins"] = sum(
        (box(ex0 + 7, ex0 + 46, y - 1.25, y + 1.25, ez + ET, ez + ET + HDR) for y in (ey0 + 1.6, ey0 + EW - 1.6)), M()
    )
    d["plugs"] = sum(
        (
            box(ex0 + 7, ex0 + 46, y - 1.3, y + 1.3, ez + ET + HDR, ez + ET + HDR + 14)
            for y in (ey0 + 1.6, ey0 + EW - 1.6)
        ),
        M(),
    )
    d["H2 wire bend"] = box(x1 - 38, x1 - 29, yl + 37.6, yl + 46, zt + 12, zt + 25)
    return d


def save(m, path):
    """Export a manifold as a binary STL and return the trimesh."""
    me = m.to_mesh()
    t = trimesh.Trimesh(me.vert_properties[:, :3], me.tri_verts, process=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    t.export(path)
    return t


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rebuild the enclosure STL files and repeat the clearance checks.")
    ap.add_argument("--out", type=Path, default=HERE, help="where box-tray.stl and box-lid-print.stl go")
    ap.add_argument("--parts", type=Path, help="also save the assembled lid and the hardware stand-ins here")
    args = ap.parse_args(argv)

    T, Li = tray(), lid()
    d = parts()
    bad = 0
    print("outside", [round(v, 1) for v in (L, Yp - Yn, H)], "zb", zb, "plate z", pz0, pz1, "L", round(L, 2))

    # 1. Both printed parts are single watertight solids that do not overlap each other.
    for n, m in (("box-tray", T), ("box-lid", Li)):
        if n == "box-tray":
            t = save(m, args.out / "box-tray.stl")
        elif args.parts:
            t = save(m, args.parts / "box-lid.stl")
        else:
            me = m.to_mesh()
            t = trimesh.Trimesh(me.vert_properties[:, :3], me.tri_verts, process=True)
        ps = [p for p in m.decompose() if p.volume() > 0.5]
        print(n, "watertight", t.is_watertight, "pieces", [round(p.volume()) for p in ps], "cm3", round(m.volume() / 1000, 1))
        bad += (not t.is_watertight) + (len(ps) != 1)
        if len(ps) > 1:
            print("   ", [np.round(p.bounding_box(), 1).tolist() for p in ps[1:]])
    v = T ^ Li
    print("tray/lid overlap", round(v.volume(), 2), np.round(v.bounding_box(), 1).tolist() if v.volume() > 0.01 else "")
    bad += v.volume() > 0.5

    # 2. No hardware stand-in touches the tray or the lid. Each line: (overlap mm3, nearest gap mm).
    for n, m in d.items():
        if args.parts:
            save(m, args.parts / ("b-" + n.replace(" ", "-") + ".stl"))
        r = []
        for q, s in (("tray", T), ("lid", Li)):
            ov = m ^ s
            r.append((round(ov.volume(), 2), round(m.min_gap(s, 12), 2)))
            if ov.volume() > 0.01:
                bad += 1
                print("  HIT", n, q, round(ov.volume(), 2), np.round(ov.bounding_box(), 1).tolist())
        print(f"{n:14s} tray {r[0]}  lid {r[1]}")

    # 3. Everything can be lowered straight in, and the lid straight on, without a collision.
    wired = sum(
        (
            d[k]
            for k in (
                "board", "radio board", "transformer", "caps", "output cap", "CY1", "fuse", "switch", "plunger",
                "solder", "clip 1", "clip 2", "cap", "white button", "post", "plug plate", "blades",
            )
        ),
        M(),
    )
    esp = sum((d[k] for k in ("esp board", "esp can", "esp pins", "plugs")), M())
    allp = wired + esp
    for h in np.arange(0, 60, 1.0):
        for n, a, b in (("garland drop-in", wired, T), ("esp drop-in", esp, T), ("lid", Li, allp)):
            ov = (a.translate((0, 0, float(h))) ^ b).volume()
            if ov > 0.01:
                bad += 1
                print("  PATH", n, h, round(ov, 2))

    # 4. The board still clears everything anywhere in its free play (2.0 off the prong plate to flush).
    moving = [
        k
        for k in d
        if k in (
            "board", "radio board", "transformer", "caps", "output cap", "CY1", "fuse", "switch", "plunger",
            "solder", "clip 1", "clip 2", "H2 wire bend",
        )
    ]
    near = (  # solder joints close to the CY1 edge of the board
        B(21, 27, 1, 6, -BT - 2.6, -BT) + B(41, 54, 1, 7, -BT - 2.8, -BT) + B(58, 70, 1.5, 4, -BT - 1.2, -BT)
    )
    for dx in (-0.2, 0, 0.6, 1.2, 1.8):
        for dy in (-GC, 0, GC):
            for n, m in [(k, d[k]) for k in moving] + [("near-edge solder", near)]:
                for q, sh in (("tray", T), ("lid", Li)):
                    ov = (m.translate((dx, dy, 0)) ^ sh).volume()
                    if ov > 0.01:
                        bad += 1
                        print("  FLOAT hit", n, q, dx, round(dy, 2), round(ov, 2))
    # 5. The prong plate clears its groove through its own free play.
    for dz in (-0.7, 0, 0.5):
        for dy in (-0.75, 0, 0.75):
            for q, sh in (("tray", T), ("lid", Li)):
                ov = ((d["plug plate"] + d["blades"]).translate((0, dy, dz)) ^ sh).volume()
                if ov > 0.01:
                    bad += 1
                    print("  PLATE hit", q, dy, dz, round(ov, 2))

    bayv = box(2.4, L - 2.4, bay0, bay1, 2.4, ZT - 3.6) - T - Li - allp
    print("free room in the ESP32 bay, cm3", round(bayv.volume() / 1000, 1))
    hv = d["caps"] + d["fuse"] + d["clip 1"] + d["clip 2"] + d["blades"]
    print(
        "120 V parts to ESP32 side", round(hv.min_gap(esp, 60), 1),
        " to screw holes", round(min(hv.min_gap(cz(x, y, 1.5, ZT - 13, H), 60) for x, y in SCR), 1),
    )
    print("PROBLEMS", bad)

    # The lid prints upside down, flat on its outer face.
    save(Li.rotate((180, 0, 0)).translate((0, 0, H)), args.out / "box-lid-print.stl")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
