#!/usr/bin/env python3
"""Draw photos/minimal-solder-wiring-guide.png.

The guide shows the five through-hole solder points on the garland's standing
daughterboard (H5 #2, #5, #7 and H2-2, H2-3) and where each wire lands on a
30-pin ESP32 DevKit V1. It is built from two photos in this repository, so the
solder points sit on the real board.

    pip install pillow
    python scripts/generate_wiring_guide.py

Fonts: Arial on macOS, otherwise DejaVu Sans or Liberation Sans. Set
WIRING_GUIDE_FONT and WIRING_GUIDE_FONT_BOLD to use other TrueType files. Text
is laid out for Arial; other fonts can run slightly wide.

The PNG is written with IHDR, IDAT and IEND chunks only (no metadata).
"""
from __future__ import annotations

import os
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scrub_media import clean_png_bytes  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_PNG = ROOT / "photos" / "minimal-solder-wiring-guide.png"
C1_PATH = ROOT / "photos" / "crops" / "c1-H5-header-and-H4-labels.jpg"
P2_PATH = ROOT / "photos" / "02-radio-board-module-side-U13-H4.jpg"

W, H = 2560, 1440
BG = "#0b1524"
BANNER = "#0f5132"
GOLD = "#fde047"
CARD_BG = "#f8fafc"
CARD_BORDER = "#94a3b8"
INK = "#0f172a"
MUTED = "#475569"

COL_RST = "#d97706"   # Wire 1: H5 #2 (RST)    -> ESP32 GND beside 3V3
COL_GND = "#18181b"   # Wire 2: H5 #7 (GND sq) -> ESP32 GND beside VIN
COL_3V3 = "#dc2626"   # Wire 3: H5 #5 (V3.3)   -> ESP32 3V3
COL_TX = "#16a34a"    # Wire 4: H2-2 (U13 RxD) <- 1 kOhm <- ESP32 D25
COL_RX = "#7e22ce"    # Wire 5: H2-3 (U13 TxD) -> ESP32 D26
COL_WARN = "#b91c1c"

_BOLD_CANDIDATES = (
    os.environ.get("WIRING_GUIDE_FONT_BOLD", ""),
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
_REGULAR_CANDIDATES = (
    os.environ.get("WIRING_GUIDE_FONT", ""),
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def _first_font(candidates: tuple[str, ...]) -> str:
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise SystemExit(
        "No TrueType font found. Set WIRING_GUIDE_FONT and WIRING_GUIDE_FONT_BOLD to .ttf files."
    )


FONT_B = _first_font(_BOLD_CANDIDATES)
FONT_R = _first_font(_REGULAR_CANDIDATES)


def F(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def draw_badge(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, text: str, fill: str, fg: str = "#ffffff", font_size: int = 20):
    d.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill="#ffffff")
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    d.text((cx, cy), text, font=F(font_size, True), fill=fg, anchor="mm")


def draw_pill(d: ImageDraw.ImageDraw, x: int, y: int, text: str, fill: str, fg: str = "#ffffff", font_size: int = 18, pad_x: int = 12, pad_y: int = 6):
    f = F(font_size, True)
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    box = (x, y, x + tw + pad_x * 2, y + th + pad_y * 2)
    d.rounded_rectangle((box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2), radius=9, fill="#ffffff")
    d.rounded_rectangle(box, radius=8, fill=fill)
    d.text((x + pad_x, y + pad_y + th // 2), text, font=f, fill=fg, anchor="lm")
    return box


def draw_wire(d: ImageDraw.ImageDraw, pts, color: str, width: int = 8):
    d.line(pts, fill="#ffffff", width=width + 6, joint="curve")
    d.line(pts, fill=color, width=width, joint="curve")


def render() -> Image.Image:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    # ── Top banner ──
    d.rectangle((0, 0, W, 118), fill=BANNER)
    d.text(
        (40, 18),
        "GRAND DUCHESS GARLAND (26LE31027) + ESP32 DEVKIT V1 — Minimal-Solder Wiring Guide",
        font=F(39, True),
        fill="#ffffff",
    )
    d.text(
        (40, 72),
        "Zero SMD soldering. Zero ground Y-splices. 5 through-hole tacks (H5 #2/#5/#7 + H2-2/H2-3) + 5 female DuPont sockets onto the ESP32.",
        font=F(22, True),
        fill=GOLD,
    )

    # ── Main left card: pictorial wiring map ──
    mc_box = (28, 138, 1736, 1368)
    d.rounded_rectangle(mc_box, radius=18, fill=CARD_BG, outline=CARD_BORDER, width=2)
    d.text(
        (54, 156),
        "1. Complete End-to-End Wiring Map (Garland Daughterboard to 30-Pin ESP32 DevKit V1):",
        font=F(25, True),
        fill=INK,
    )
    d.text(
        (54, 190),
        "SAFETY: Unplug the controller from AC mains AND unplug USB before touching any wire. Solder with fume extraction or good ventilation.",
        font=F(18, True),
        fill=COL_WARN,
    )

    # Bay A: garland daughterboard through-holes (x=52..690, y=244..1034)
    d.rounded_rectangle((52, 244, 690, 1034), radius=14, fill="#ffffff", outline="#cbd5e1", width=2)
    d.text((72, 256), "BAY A: Garland Standing Daughterboard", font=F(21, True), fill=INK)
    d.text((72, 282), "Strip 4 mm, tin the wire, poke it in the hole, tack with solder.", font=F(16, False), fill=MUTED)

    # Top photo in Bay A: H5 header (RST = #2, V3.3 = #5, GND = #7)
    c1_raw = Image.open(C1_PATH).convert("RGB")
    c1_crop = c1_raw.crop((60, 82, 820, 822))  # 760 x 740
    h_a1 = 312
    s1 = h_a1 / c1_crop.height
    w_a1 = int(c1_crop.width * s1)
    c1_img = c1_crop.resize((w_a1, h_a1), Image.Resampling.LANCZOS)
    ix1, iy1 = 72, 312
    im.paste(c1_img, (ix1, iy1))
    d.rectangle((ix1, iy1, ix1 + w_a1, iy1 + h_a1), outline="#94a3b8", width=2)
    draw_pill(d, ix1 + 10, iy1 + 8, "Face A: H5 Header", "#0f172a", font_size=15, pad_x=9, pad_y=4)

    def mh5(xs: float, ys: float):
        return ix1 + int((xs - 60) * s1), iy1 + int((ys - 6) * s1)

    rst_x, rst_y = mh5(255, 242)
    v33_x, v33_y = mh5(306, 476)
    gnd_x, gnd_y = mh5(338, 624)

    # Callouts beside the H5 photo
    d.rounded_rectangle((420, 314, 676, 404), radius=9, fill="#fffbeb", outline=COL_RST, width=3)
    d.text((434, 326), "1  H5 #2 (RST)", font=F(18, True), fill=COL_RST)
    d.text((434, 352), "Holds LA02305 in reset", font=F(15, False), fill=INK)
    d.text((434, 374), "-> GND beside 3V3", font=F(15, True), fill=INK)

    d.rounded_rectangle((420, 418, 676, 508), radius=9, fill="#fef2f2", outline=COL_3V3, width=3)
    d.text((434, 430), "3  H5 #5 (V3.3)", font=F(18, True), fill=COL_3V3)
    d.text((434, 456), "3.3 V OUT of the board!", font=F(15, True), fill=COL_3V3)
    d.text((434, 478), "-> ESP32 3V3", font=F(15, True), fill=INK)

    d.rounded_rectangle((420, 522, 676, 612), radius=9, fill="#f3f4f6", outline=COL_GND, width=3)
    d.text((434, 534), "2  H5 #7 (GND, square)", font=F(18, True), fill=COL_GND)
    d.text((434, 560), "Bend lead away from #5!", font=F(15, True), fill=COL_WARN)
    d.text((434, 582), "-> GND beside VIN", font=F(15, True), fill=INK)

    # Bottom photo in Bay A: H2 header (H2-2 = U13 RxD, H2-3 = U13 TxD)
    p2_raw = Image.open(P2_PATH).convert("RGB")
    x0, y0, cw, ch = 1520, 1325, 620, 560
    p2_crop = p2_raw.crop((x0, y0, x0 + cw, y0 + ch))
    h_a2 = 298
    s2 = h_a2 / ch
    w_a2 = int(cw * s2)
    p2_img = p2_crop.resize((w_a2, h_a2), Image.Resampling.LANCZOS)
    ix2, iy2 = 72, 720
    im.paste(p2_img, (ix2, iy2))
    d.rectangle((ix2, iy2, ix2 + w_a2, iy2 + h_a2), outline="#94a3b8", width=2)
    draw_pill(d, ix2 + 10, iy2 + h_a2 - 36, "Face B: H2 Above U13", "#0f172a", font_size=15, pad_x=9, pad_y=4)

    def mp2(xr: float, yr: float):
        return ix2 + int((xr - x0) * s2), iy2 + int((yr - y0) * s2)

    h2_2 = mp2(1697, 1403)
    h2_3 = mp2(1770, 1403)

    d.rounded_rectangle((420, 728, 676, 828), radius=9, fill="#f0fdf4", outline=COL_TX, width=3)
    d.text((434, 740), "4  H2-2 (2nd hole)", font=F(18, True), fill=COL_TX)
    d.text((434, 766), "U13 RxD (commands in)", font=F(15, False), fill=INK)
    d.text((434, 790), "-> 1 kΩ -> ESP32 D25", font=F(15, True), fill=INK)

    d.rounded_rectangle((420, 846, 676, 946), radius=9, fill="#faf5ff", outline=COL_RX, width=3)
    d.text((434, 858), "5  H2-3 (3rd hole)", font=F(18, True), fill=COL_RX)
    d.text((434, 884), "U13 TxD (0x02 ACKs out)", font=F(15, False), fill=INK)
    d.text((434, 908), "-> direct -> ESP32 D26", font=F(15, True), fill=INK)

    # Bay B: inline 1 kOhm resistor channel (x=720..988, y=244..1034)
    d.rounded_rectangle((720, 244, 988, 1034), radius=14, fill="#fffbeb", outline="#f59e0b", width=2)
    d.text((854, 268), "BAY B: Wire Channel", font=F(20, True), fill="#92400e", anchor="mm")
    d.text((854, 294), "(no breadboard)", font=F(16, True), fill="#b45309", anchor="mm")

    res_y = 656
    d.rounded_rectangle((760, res_y - 26, 948, res_y + 26), radius=10, fill="#b45309", outline="#ffffff", width=3)
    d.text((854, res_y - 4), "1 kΩ Inline", font=F(20, True), fill="#ffffff", anchor="mm")
    d.text((854, res_y + 16), "(heat-shrink it)", font=F(14, False), fill="#fef3c7", anchor="mm")

    d.rounded_rectangle((738, 764, 970, 998), radius=10, fill="#ffffff", outline="#cbd5e1", width=2)
    d.text((854, 788), "Power budget:", font=F(17, True), fill=INK, anchor="mm")
    cap_txt = [
        "The 3.3 V rail was built",
        "for the stock radio's",
        "Wi-Fi peaks. That radio",
        "is held in reset.",
        "Optional: 470 µF across",
        "3V3 and GND if the",
        "leads are over 15 cm.",
    ]
    for i, ln in enumerate(cap_txt):
        d.text((854, 818 + i * 21), ln, font=F(15, i == 3), fill=MUTED, anchor="mm")

    # Bay C: pictorial 30-pin ESP32 DevKit V1 (x=1014..1712, y=244..1034)
    d.rounded_rectangle((1014, 244, 1712, 1034), radius=14, fill="#ffffff", outline="#cbd5e1", width=2)
    d.text((1363, 264), "BAY C: 30-Pin ESP32 DevKit V1 (flash it over USB first)", font=F(21, True), fill=INK, anchor="mm")
    d.text((1363, 290), "Component-side view, USB at the bottom. Go by the printed pin names.", font=F(16, True), fill="#15803d", anchor="mm")

    bx1, by1, bx2, by2 = 1124, 312, 1602, 1024
    d.rounded_rectangle((bx1, by1, bx2, by2), radius=16, fill="#1e3a5f", outline="#0f172a", width=4)
    d.rounded_rectangle((bx1 + 96, by1 + 14, bx2 - 96, by1 + 102), radius=8, fill="#94a3b8", outline="#cbd5e1", width=2)
    d.text(((bx1 + bx2) // 2, by1 + 46), "ESP32-WROOM-32", font=F(18, True), fill="#0f172a", anchor="mm")
    d.text(((bx1 + bx2) // 2, by1 + 72), "ESPHome (OTA updates)", font=F(15, True), fill="#1e293b", anchor="mm")
    d.rounded_rectangle(((bx1 + bx2) // 2 - 54, by2 - 22, (bx1 + bx2) // 2 + 54, by2 + 6), radius=5, fill="#cbd5e1", outline="#334155", width=2)
    d.text(((bx1 + bx2) // 2, by2 - 36), "USB END (never plugged in on the wall)", font=F(14, True), fill="#fde047", anchor="mm")

    en_pins = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
    boot_pins = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]

    lx_pin = bx1 + 26
    rx_pin = bx2 - 26
    py0 = by1 + 128
    pstep = 36

    en_coords = {}
    boot_coords = {}

    used_en = {
        "D25": (COL_TX, "D25 <- H2-2 (via 1k)"),
        "D26": (COL_RX, "D26 <- H2-3 (ACKs)"),
        "GND": (COL_GND, "GND <- H5 #7 (GND)"),
    }
    used_boot = {
        "GND": (COL_RST, "GND <- H5 #2 (RST)"),
        "3V3": (COL_3V3, "3V3 <- H5 #5 (V3.3)"),
    }

    for i, name in enumerate(en_pins):
        py = py0 + i * pstep
        en_coords[name] = (lx_pin, py)
        if name in used_en:
            col, pill_t = used_en[name]
            d.ellipse((lx_pin - 11, py - 11, lx_pin + 11, py + 11), fill=col, outline="#ffffff", width=3)
            draw_pill(d, lx_pin + 20, py - 15, pill_t, col, font_size=15, pad_x=9, pad_y=4)
        else:
            d.ellipse((lx_pin - 6, py - 6, lx_pin + 6, py + 6), fill="#cbd5e1")
            lbl_extra = " (opt KEY)" if name == "D27" else ""
            d.text((lx_pin + 18, py), f"{name}{lbl_extra}", font=F(15, name == "D27"), fill="#93c5fd" if name == "D27" else "#94a3b8", anchor="lm")

    for i, name in enumerate(boot_pins):
        py = py0 + i * pstep
        boot_coords[name] = (rx_pin, py)
        if name in used_boot:
            col, pill_t = used_boot[name]
            d.ellipse((rx_pin - 11, py - 11, rx_pin + 11, py + 11), fill=col, outline="#ffffff", width=3)
            f = F(15, True)
            tw = d.textbbox((0, 0), pill_t, font=f)[2] + 18
            draw_pill(d, rx_pin - 20 - tw, py - 15, pill_t, col, font_size=15, pad_x=9, pad_y=4)
        else:
            d.ellipse((rx_pin - 6, py - 6, rx_pin + 6, py + 6), fill="#cbd5e1")
            d.text((rx_pin - 18, py), name, font=F(15, False), fill="#94a3b8", anchor="rm")

    # ── The five wires, each in its own corridor ──
    bgnd = boot_coords["GND"]
    draw_wire(d, [(rst_x, rst_y), (60, rst_y), (60, 224), (1684, 224), (1684, bgnd[1]), (bgnd[0] + 12, bgnd[1])], COL_RST, width=7)
    draw_badge(d, 1363, 224, 17, "1", COL_RST, font_size=16)

    b3v3 = boot_coords["3V3"]
    draw_wire(d, [(v33_x, v33_y), (40, v33_y), (40, 1054), (1700, 1054), (1700, b3v3[1]), (b3v3[0] + 12, b3v3[1])], COL_3V3, width=7)
    draw_badge(d, 854, 1054, 17, "3", COL_3V3, font_size=16)

    egnd = en_coords["GND"]
    draw_wire(d, [(gnd_x, gnd_y), (gnd_x, 632), (705, 632), (705, 1018), (1084, 1018), (1084, egnd[1]), (egnd[0] - 12, egnd[1])], COL_GND, width=7)
    draw_badge(d, 550, 632, 17, "2", COL_GND, font_size=16)

    ed25 = en_coords["D25"]
    draw_wire(d, [(h2_2[0], h2_2[1]), (h2_2[0], 656), (760, 656)], COL_TX, width=7)
    draw_wire(d, [(948, res_y), (1042, res_y), (1042, ed25[1]), (ed25[0] - 12, ed25[1])], COL_TX, width=7)
    draw_badge(d, 550, 656, 17, "4", COL_TX, font_size=16)

    ed26 = en_coords["D26"]
    draw_wire(d, [(h2_3[0], h2_3[1]), (h2_3[0], 702), (1064, 702), (1064, ed26[1]), (ed26[0] - 12, ed26[1])], COL_RX, width=7)
    draw_badge(d, 854, 702, 17, "5", COL_RX, font_size=16)

    # Solder rings on H5 and H2, drawn over the wire ends
    for px, py, col, sq in [
        (rst_x, rst_y, COL_RST, False),
        (v33_x, v33_y, COL_3V3, False),
        (gnd_x, gnd_y, COL_GND, True),
        (h2_2[0], h2_2[1], COL_TX, False),
        (h2_3[0], h2_3[1], COL_RX, False),
    ]:
        if sq:
            d.rectangle((px - 15, py - 15, px + 15, py + 15), outline="#ffffff", width=5)
            d.rectangle((px - 14, py - 14, px + 14, py + 14), outline=col, width=4)
        else:
            d.ellipse((px - 15, py - 15, px + 15, py + 15), outline="#ffffff", width=5)
            d.ellipse((px - 14, py - 14, px + 14, py + 14), outline=col, width=4)

    # Assembly checklist (y=1072..1352)
    d.rounded_rectangle((52, 1072, 1712, 1352), radius=12, fill="#ecfdf5", outline="#10b981", width=3)
    d.text((76, 1090), "Minimal-Solder Checklist (5 female DuPont sockets onto the ESP32 = no soldering on the ESP32):", font=F(22, True), fill="#065f46")
    chk = [
        "1. Cut one end off 5 female-to-female DuPont jumpers and strip 4 mm of bare wire. Keep the female sockets for the ESP32.",
        "2. H5 through-holes: solder Wire 1 into H5 #2 (RST), Wire 3 into H5 #5 (V3.3, bend lead UP) and Wire 2 into H5 #7 (GND square, bend lead DOWN).",
        "3. H2 through-holes: solder the inline 1 kΩ resistor into Wire 4, then Wire 4 into H2-2 (2nd hole above U13). Solder Wire 5 into H2-3 (3rd hole).",
        "4. Slide the sockets onto the ESP32:  Wire 1 -> GND beside 3V3 · Wire 2 -> GND beside VIN · Wire 4 -> D25 · Wire 5 -> D26.",
        "5. Wire 3 (H5 V3.3 -> ESP32 3V3): leave it OFF while the ESP32 is on USB. Fit it just before closing the enclosure. NEVER USB and wall power together.",
    ]
    for i, ln in enumerate(chk):
        d.text((76, 1134 + i * 40), ln, font=F(18, i in (1, 4)), fill=COL_WARN if i == 4 else INK)

    # ── Right card ──
    rc_box = (1758, 138, 2532, 1368)
    d.rounded_rectangle(rc_box, radius=18, fill=CARD_BG, outline=CARD_BORDER, width=2)

    # What Home Assistant shows
    d.rounded_rectangle((1784, 164, 2506, 560), radius=14, fill="#0f172a", outline="#10b981", width=3)
    d.text((1808, 186), "2. What Home Assistant Shows", font=F(23, True), fill="#4ade80")
    ha_lines = [
        "• Device name: grand-duchess-garland (ESPHome)",
        "• Zero cloud, zero Hubspace account, OTA updates",
        "• Entities:",
        "  - light.grand_duchess_garland_garland",
        "    (smooth 1%–100% dimming + all 10 MCU effects)",
        "  - select.grand_duchess_garland_effect_mode",
        "  - switch.grand_duchess_garland_6h_hardware_timer",
        "  - sensor.grand_duchess_garland_u13_valid_acks",
        "  - sensor.grand_duchess_garland_last_u13_ack",
    ]
    for i, ln in enumerate(ha_lines):
        d.text((1808, 232 + i * 34), ln, font=F(17, i < 3), fill=GOLD if i == 1 else "#e2e8f0")

    # Safe pre-wall low-voltage bench test
    d.rounded_rectangle((1784, 584, 2506, 916), radius=14, fill="#eff6ff", outline="#2563eb", width=3)
    d.text((1808, 606), "3. Safe Pre-Wall Low-Voltage Bench Test", font=F(23, True), fill="#1e3a8a")
    dry_lines = [
        "Controller UNPLUGGED from AC mains the whole time:",
        "• Leave Wire 3 (3V3) OFF the ESP32 3V3 pin.",
        "• Power the ESP32 from USB. Feed H5 V3.3 and GND",
        "  from a current-limited 3.3 V bench supply.",
        "• Toggle the light in Home Assistant and watch",
        "  'U13 Valid ACKs' climb 1-for-1 with 'Frames Sent'.",
        "• Then remove USB and the bench supply, fit Wire 3,",
        "  close the enclosure, and only then plug the",
        "  controller into the wall.",
    ]
    for i, ln in enumerate(dry_lines):
        d.text((1808, 650 + i * 28), ln, font=F(18, i in (1, 6)), fill=INK)

    # Enclosure and mains isolation clearances
    d.rounded_rectangle((1784, 940, 2506, 1344), radius=14, fill="#fffbeb", outline="#d97706", width=2)
    d.text((1808, 962), "4. Enclosure & Mains Isolation Clearances", font=F(22, True), fill="#92400e")
    cal_lines = [
        "• The daughterboard stands upright: leave about",
        "  8 mm above the H2 edge for the wire bend.",
        "• Give the ESP32 its own insulated bay, with",
        "  >= 4 mm of solid wall between the AC primary",
        "  side (BD1 / U1 / prong clips) and that bay.",
        "• Enclose the ESP32 USB port so USB can never",
        "  be plugged in while the controller is on the wall.",
        "• Wall builds: UL94 V-0 flame-rated filament",
        "  (FR-PC / FR-ABS / FR-PETG). Indoor only; PLA = fit test.",
    ]
    for i, ln in enumerate(cal_lines):
        d.text((1808, 1006 + i * 35), ln, font=F(18, i in (3, 5)), fill=COL_WARN if i in (3, 5) else INK)

    # Footer
    d.text(
        (40, 1396),
        "FUTURE UPDATES: wireless OTA only. The ESP32 USB port stays enclosed inside the 3D-printed case.",
        font=F(21, True),
        fill=GOLD,
    )
    return im


def main() -> int:
    image = render()
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    OUT_PNG.write_bytes(clean_png_bytes(image))
    print(f"Saved {OUT_PNG.relative_to(ROOT)} {image.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
