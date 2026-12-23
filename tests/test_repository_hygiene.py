"""Repository hygiene: no metadata in media, no private values in text, and the audit works.

Strings that the audit is built to reject (addresses, paths, host names) are assembled
at run time below so that this file itself stays clean.
"""
from __future__ import annotations

import base64
import importlib.util
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zlib

import pytest

import audit_no_secrets as audit

ROOT = Path(__file__).resolve().parent.parent

BOARD_PHOTOS = [
    "photos/01-board-top-radio-board-H5-side.jpg",
    "photos/02-radio-board-module-side-U13-H4.jpg",
    "photos/03-main-board-underside.jpg",
    "photos/04-board-top-second-angle.jpg",
    "photos/05-garland-lit-from-printed-case.jpg",
    "photos/crops/c1-H5-header-and-H4-labels.jpg",
    "photos/crops/c2-U13-H2-X2-U9-ANT1-H4.jpg",
    "photos/crops/c3-H4-pin-row-module-side.jpg",
    "photos/crops/c4-output-stage-Q1-Q4.jpg",
    "photos/crops/c5-module-gold-pads-numbered.jpg",
]
PNG_FILES = [
    "docs/images/home-assistant-live.png",
    "photos/minimal-solder-wiring-guide.png",
    "enclosure/renders/box-open.png",
    "enclosure/renders/box-closed.png",
    "enclosure/renders/box-front.png",
    "enclosure/renders/box-back.png",
    "enclosure/renders/box-lid.png",
]
STL_FILES = [
    "enclosure/box-tray.stl",
    "enclosure/box-lid-print.stl",
    "enclosure/plate-box.stl",
]

OPTIONAL_FILES: set[str] = set()

# Outside size of the closed enclosure in mm, as stated in the documentation.
ENCLOSURE_SIZE = (84.6, 90.8, 43.8)
LID_PLATE = 2.4


def repo_files(*suffixes: str) -> list[Path]:
    return [p for p in audit.iter_files(ROOT) if p.suffix.lower() in suffixes]


def png_chunks(data: bytes) -> list[bytes]:
    kinds, index = [], 8
    while index < len(data):
        length = struct.unpack(">I", data[index : index + 4])[0]
        kinds.append(data[index + 4 : index + 8])
        index += 12 + length
    return kinds


def png_chunk(kind: bytes, payload: bytes = b"") -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


def tiny_png(extra: bytes = b"") -> bytes:
    """A valid 1 x 1 RGB PNG, with optional extra chunks before IEND."""
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\x10\x20\x30")
    return audit.PNG_SIGNATURE + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", idat) + extra + png_chunk(b"IEND")


def jpeg_segment(marker: int, payload: bytes) -> bytes:
    return bytes((0xFF, marker)) + struct.pack(">H", len(payload) + 2) + payload


def read_stl(path: Path) -> tuple[list[float], list[float], float]:
    """Bounding box (min, max) and volume of a binary STL, standard library only."""
    data = path.read_bytes()
    count = struct.unpack("<I", data[80:84])[0]
    lo, hi, volume = [float("inf")] * 3, [float("-inf")] * 3, 0.0
    for n in range(count):
        v = struct.unpack("<9f", data[84 + 50 * n + 12 : 84 + 50 * n + 48])
        a, b, c = v[0:3], v[3:6], v[6:9]
        for vertex in (a, b, c):
            for axis in range(3):
                lo[axis] = min(lo[axis], vertex[axis])
                hi[axis] = max(hi[axis], vertex[axis])
        volume += (
            a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
        ) / 6.0
    return lo, hi, volume


# ── The files that must be here ──────────────────────────────────────────────


@pytest.mark.parametrize("relative", BOARD_PHOTOS + PNG_FILES + STL_FILES)
def test_expected_media_file_exists(relative):
    assert (ROOT / relative).is_file(), f"{relative} is missing"


def test_core_layout_exists():
    for relative in (
        "README.md", "LICENSE", "pyproject.toml", ".gitignore", ".github/workflows/validate.yml",
        "docs/01-HARDWARE-TEARDOWN.md", "docs/02-STC8H-UART-PROTOCOL.md",
        "docs/03-AIOAFERO-CLOUD-COMPATIBILITY.md", "docs/04-LOCAL-ESPHOME-TAKEOVER.md",
        "esphome/grand-duchess-garland-takeover.yaml", "esphome/secrets.example.yaml",
        "enclosure/README.md", "enclosure/build_enclosure.py",
        "tools/stc8h_protocol.py", "scripts/audit_no_secrets.py", "scripts/generate_wiring_guide.py",
        "tests/test_link_loop.py", "tests/test_privacy_audit.py",
    ):
        assert (ROOT / relative).is_file(), f"{relative} is missing"
    assert (ROOT / "docs" / "images").is_dir()


def test_license_is_mit():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("MIT License")
    assert "Copyright (c) 2026 ciaran-png" in text


# ── PNG and JPEG metadata ────────────────────────────────────────────────────


@pytest.mark.parametrize("path", repo_files(".png"), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_png_holds_only_ihdr_idat_iend(path):
    data = path.read_bytes()
    assert audit.check_png(data) == []
    kinds = png_chunks(data)
    assert set(kinds) == {b"IHDR", b"IDAT", b"IEND"}
    assert kinds[0] == b"IHDR" and kinds[-1] == b"IEND"
    assert data.endswith(png_chunk(b"IEND"))


@pytest.mark.parametrize("path", repo_files(".jpg", ".jpeg"), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_jpeg_has_no_metadata_segments(path):
    data = path.read_bytes()
    assert audit.check_jpeg(data) == []
    assert data.endswith(b"\xff\xd9")
    for marker in (b"\xff\xe1", b"\xff\xed", b"\xff\xfe"):
        head = data[: data.index(b"\xff\xda")]
        assert marker not in head, f"marker {marker.hex()} found before the scan data"
    for needle in (b"Exif", b"http://ns.adobe.com", b"ICC_PROFILE", b"Photoshop", b"<x:xmpmeta"):
        assert needle not in data


def test_no_image_types_other_than_png_and_jpeg():
    others = [p for p in audit.iter_files(ROOT) if p.suffix.lower() in {".gif", ".webp", ".heic", ".tif", ".tiff", ".bmp", ".svg"}]
    assert others == []


def test_wiring_guide_is_full_size():
    data = (ROOT / "photos/minimal-solder-wiring-guide.png").read_bytes()
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (2560, 1440)


# ── STL files ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("relative", STL_FILES)
def test_stl_header_and_size_are_clean(relative):
    data = (ROOT / relative).read_bytes()
    assert audit.check_stl(data) == []
    header = data[:80]
    assert all(byte == 0 or 32 <= byte < 127 for byte in header)
    for needle in (b"/", b"\\", b"Users", b"home", b"Desktop"):
        assert needle not in header
    triangles = struct.unpack("<I", data[80:84])[0]
    assert triangles > 100
    assert len(data) == 84 + 50 * triangles


def test_stl_outside_size_matches_the_documentation():
    lo, hi, volume = read_stl(ROOT / "enclosure/box-tray.stl")
    size = [round(hi[axis] - lo[axis], 1) for axis in range(3)]
    assert size == [ENCLOSURE_SIZE[0], ENCLOSURE_SIZE[1], round(ENCLOSURE_SIZE[2] - LID_PLATE, 1)]
    assert volume > 0

    lo, hi, volume = read_stl(ROOT / "enclosure/box-lid-print.stl")
    assert [round(hi[axis] - lo[axis], 1) for axis in range(2)] == list(ENCLOSURE_SIZE[:2])
    assert round(lo[2], 2) == 0.0, "the lid must sit flat on the print bed"
    assert volume > 0

    stated = "{} × {} × {} mm".format(*ENCLOSURE_SIZE)
    for relative in ("README.md", "enclosure/README.md"):
        assert stated in (ROOT / relative).read_text(encoding="utf-8"), f"{relative} does not state {stated}"


@pytest.mark.skipif(
    importlib.util.find_spec("manifold3d") is None or importlib.util.find_spec("trimesh") is None,
    reason="manifold3d and trimesh are needed to rebuild the enclosure",
)
def test_enclosure_script_rebuilds_the_shipped_stl(tmp_path):
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "enclosure/build_enclosure.py"), "--out", str(tmp_path)],
        capture_output=True, text=True, timeout=600, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip().splitlines()[-1] == "PROBLEMS 0"
    assert "outside [{}, {}, {}]".format(*ENCLOSURE_SIZE) in result.stdout
    for name in ("box-tray.stl", "box-lid-print.stl", "plate-box.stl"):
        built_lo, built_hi, built_volume = read_stl(tmp_path / name)
        ship_lo, ship_hi, ship_volume = read_stl(ROOT / "enclosure" / name)
        assert built_lo == pytest.approx(ship_lo, abs=0.01)
        assert built_hi == pytest.approx(ship_hi, abs=0.01)
        assert built_volume == pytest.approx(ship_volume, rel=1e-4)
        assert audit.check_stl((tmp_path / name).read_bytes()) == []


# ── The whole tree passes the audit ──────────────────────────────────────────


def test_repository_passes_the_generic_audit():
    checked, failures = audit.audit_tree(ROOT)
    assert failures == []
    assert checked >= 30


def test_audit_script_exits_zero():
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "scripts/audit_no_secrets.py")],
        capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("AUDIT PASSED")


HA_ACTIONS = {"turn_on", "turn_off", "select_option", "select_next", "select_previous"}


def test_entity_ids_in_the_docs_use_the_generic_device_name():
    pattern = re.compile(r"\b(?:light|select|switch|sensor|binary_sensor|text_sensor|button|number)\.([a-z0-9_]+)\b")
    checked = 0
    for path in [*repo_files(".md"), ROOT / "scripts/generate_wiring_guide.py"]:
        for object_id in pattern.findall(path.read_text(encoding="utf-8")):
            if "_" not in object_id or object_id in HA_ACTIONS:
                continue      # prose, or an action such as light.turn_on, not an entity id
            checked += 1
            assert object_id.startswith("grand_duchess_garland_"), f"{path.name}: {object_id}"
    assert checked >= 5


def test_relative_links_resolve():
    link = re.compile(r"""(?:\]\(|(?:src|href)=")([^)"\s#]+)""")
    for path in repo_files(".md"):
        for target in link.findall(path.read_text(encoding="utf-8")):
            if re.match(r"[a-z][a-z0-9+.-]*:", target):
                continue      # http:, https:, mailto:, github:
            resolved = (path.parent / target).resolve()
            relative = resolved.relative_to(ROOT).as_posix()
            if relative in OPTIONAL_FILES:
                continue
            assert resolved.exists(), f"{path.relative_to(ROOT)} links to missing {target}"


# ── Secrets handling ─────────────────────────────────────────────────────────


def test_example_secrets_are_placeholders_that_validate():
    text = (ROOT / "esphome/secrets.example.yaml").read_text(encoding="utf-8")
    values = dict(re.findall(r'^([a-z_]+): "([^"]*)"$', text, flags=re.M))
    assert set(values) == {"wifi_ssid", "wifi_password", "api_encryption_key", "ota_password"}
    key = base64.b64decode(values["api_encryption_key"], validate=True)
    assert key == bytes(range(32)), "the example key must stay the public 00..1F placeholder"
    assert len(values["wifi_password"]) >= 8


def test_real_secrets_file_is_ignored_and_absent():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "secrets.yaml" in ignore
    assert "!esphome/secrets.example.yaml" in ignore
    assert ".local-*" in ignore
    assert not (ROOT / "esphome/secrets.yaml").exists(), "remove esphome/secrets.yaml before publishing"


def test_workflow_runs_tests_audit_and_esphome():
    text = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
    assert "pytest" in text
    assert "scripts/audit_no_secrets.py" in text
    assert "cp esphome/secrets.example.yaml esphome/secrets.yaml" in text
    assert "esphome config esphome/grand-duchess-garland-takeover.yaml" in text


# ── The audit catches what it should (negative tests) ────────────────────────


def test_audit_accepts_a_clean_png_and_rejects_metadata_chunks():
    assert audit.check_png(tiny_png()) == []
    for kind in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME", b"iCCP", b"pHYs", b"gAMA", b"sRGB", b"cHRM"):
        issues = audit.check_png(tiny_png(png_chunk(kind, b"Comment\x00made at a desk")))
        assert any(kind.decode() in issue for issue in issues), kind


def test_audit_rejects_png_trailing_bytes_bad_crc_and_truncation():
    assert any("trailing" in i for i in audit.check_png(tiny_png() + b"hidden"))
    broken = bytearray(tiny_png())
    broken[-5] ^= 0xFF
    assert any("CRC" in i for i in audit.check_png(bytes(broken)))
    assert audit.check_png(tiny_png()[:-6]) != []
    assert audit.check_png(b"not a png") == ["invalid PNG signature"]


def test_audit_rejects_jpeg_metadata_segments():
    clean = (ROOT / BOARD_PHOTOS[6]).read_bytes()
    assert audit.check_jpeg(clean) == []
    cases = {
        0xE1: (b"Exif\x00\x00II*\x00", "APP1"),
        0xED: (b"Photoshop 3.0\x00", "APP13"),
        0xFE: (b"shot on a workbench", "COM"),
        0xE2: (b"ICC_PROFILE\x00\x01\x01", "APP2"),
        0xEE: (b"Adobe\x00", "APP14"),
        0xE5: (b"vendor blob", "APP5"),
    }
    for marker, (payload, name) in cases.items():
        dirty = clean[:2] + jpeg_segment(marker, payload) + clean[2:]
        issues = audit.check_jpeg(dirty)
        assert any(name in issue for issue in issues), (name, issues)
    xmp = clean[:2] + jpeg_segment(0xE1, b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta/>") + clean[2:]
    assert any("APP1" in issue for issue in audit.check_jpeg(xmp))


def test_audit_rejects_jpeg_trailing_bytes_and_truncation():
    clean = (ROOT / BOARD_PHOTOS[6]).read_bytes()
    assert any("trailing" in i for i in audit.check_jpeg(clean + b"\x00appended"))
    assert audit.check_jpeg(clean[:-2]) != []
    assert audit.check_jpeg(b"GIF89a") == ["invalid JPEG header"]


def test_audit_rejects_stl_headers_with_paths_or_hidden_data():
    clean = (ROOT / STL_FILES[0]).read_bytes()
    home = "/Us" + "ers/alice/models/box.stl"
    with_path = home.encode().ljust(80, b"\x00") + clean[80:]
    issues = audit.check_stl(with_path)
    assert any("file path" in i for i in issues) and any("home path" in i for i in issues)

    windows = ("C:" + "\\Us" + "ers\\bob\\box.stl").encode().ljust(80, b" ") + clean[80:]
    assert any("file path" in i for i in audit.check_stl(windows))

    described = b"enclosure tray, units mm".ljust(80, b"\x00") + clean[80:]
    assert audit.check_stl(described) == []

    assert any("does not match" in i for i in audit.check_stl(clean + b"extra"))
    attribute = bytearray(clean)
    attribute[84 + 48] = 0x41
    assert any("attribute" in i for i in audit.check_stl(bytes(attribute)))
    binary_header = b"\x01\x02\xff".ljust(80, b"\x00") + clean[80:]
    assert any("non-printable" in i for i in audit.check_stl(binary_header))


@pytest.mark.parametrize(
    ("label", "line"),
    [
        ("home path", "open(" + "'/Us" + "ers/alice/notes.txt')"),
        ("home path", "/ho" + "me/alice/bench"),
        ("IPv4", "host: 192." + "168.4.20"),
        ("IPv4", "gateway 10." + "0.0.1"),
        ("IPv4", "node 100." + "100.20.30"),
        ("hostname", "ping garland-esp" + ".local"),
        ("hostname", "ssh box.tail1234" + ".ts.net"),
        ("MAC", "wifi " + ":".join(["a4", "cf", "12", "9b", "00", "7e"])),
        ("MAC", "ble " + "-".join(["A4", "CF", "12", "9B", "00", "7F"])),
        ("setup code", "code " + "-".join(["1A2B", "3C4D", "5E6F", "7A8B", "9C0D", "1E2F"])),
        ("device id", "id " + "01234567" + "89abcdef"),
        ("UUID", "uuid " + "-".join(["6f9634c6", "cfa5", "496e", "995c", "af355248d94a"])),
        ("hex key", "key " + ("0f1e2d3c" + "4b5a6978") * 2),
        ("Serial device", "port /dev/" + "cu.usbmodem1234"),
        ("serial port", "flashed on " + "COM" + "7"),
        ("Latitude", "at 40." + "712800, -74." + "006000"),
        ("PEM", "-----BEGIN " + "PRIVATE KEY-----"),
        ("Home-relative path", "see ~" + "/bench/notes.md"),
    ],
)
def test_audit_text_patterns_catch(label, line):
    issues = audit.scan_text(line)
    assert any(label.lower() in issue.lower() for issue in issues), issues


@pytest.mark.parametrize(
    "line",
    [
        "af 01 0b 04 00 21 4e 64 01 ab",
        "AF 02 07 07 00 00 00 00 00 00 00 AA 07",
        "packages: github://ciaran-png/grand-duchess-hubspace-garland/esphome/grand-duchess-garland-takeover.yaml@main",
        "light.grand_duchess_garland_garland at 35 %",
        "ESP-IDF 5.5.6, ESPHome 2026.10.0, Afero 2.6.1.26991",
        "00:00:00:00:00:00 and aa:bb:cc:00:11:22 are synthetic",
        "log\\naa:bb:cc:00:11:22 is still a placeholder after an escaped line break",
        "partition app1 at 0x10000, size 0x1d0000",
        "84.6 × 90.8 × 43.8 mm, 0.834 A, 18 V",
    ],
)
def test_audit_text_patterns_leave_normal_content_alone(line):
    assert audit.scan_text(line) == []


def test_audit_private_values_match_tokens_substrings_and_raw_bytes():
    private = {"porchnet-5g", "my-bench-host", "a4cf129b007e"}
    assert audit.scan_text("ssid: PorchNet-5G", private, generic=False) != []
    assert audit.scan_text("adv 0201061bffA4CF129B007E99", private, generic=False) != []
    assert audit.scan_text("nothing private here", private, generic=False) == []
    issues = audit.scan_text("ssid: PorchNet-5G", private, generic=False)
    assert all("porchnet" not in issue.lower() for issue in issues), "a private value must never be echoed"
    assert audit.scan_bytes_for_private_values(b"\x00\x01MY-BENCH-HOST\x02", private) != []
    assert audit.scan_bytes_for_private_values(b"\x00\x01\x02", private) == []


def test_audit_tree_flags_bad_files(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ok.md").write_text("# fine\n", encoding="utf-8")
    assert audit.audit_tree(tmp_path) == (1, [])

    (tmp_path / "firmware.bin").write_bytes(b"\x00" * 16)
    (tmp_path / "esphome").mkdir()
    (tmp_path / "esphome" / "secrets.yaml").write_text('wifi_password: "x"\n', encoding="utf-8")
    (tmp_path / "esphome" / "secrets.example.yaml").write_text('wifi_password: "placeholder"\n', encoding="utf-8")
    (tmp_path / ".local-capture.txt").write_text("af 01\n", encoding="utf-8")
    (tmp_path / "plate.3mf").write_bytes(b"PK")
    (tmp_path / "clip.mp4").write_bytes(b"\x00\x00\x00\x18ftyp")
    (tmp_path / "shot.png").write_bytes(tiny_png(png_chunk(b"tEXt", b"Software\x00Screenshot")))
    (tmp_path / "notes.md").write_text("router at 192." + "168.1.1\n", encoding="utf-8")
    (tmp_path / "latin.txt").write_bytes(b"caf\xe9")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("ignored\n", encoding="utf-8")

    checked, failures = audit.audit_tree(tmp_path)
    joined = "\n".join(failures)
    assert checked == 10
    for expected in (
        "firmware.bin: forbidden file extension",
        "esphome/secrets.yaml: forbidden file name",
        ".local-capture.txt: local bench scratch file",
        "plate.3mf: forbidden file extension",
        "clip.mp4: unexpected file type",
        "shot.png: PNG holds a 'tEXt' chunk",
        "notes.md:1: Private LAN or CGNAT IPv4 address",
        "latin.txt: not valid UTF-8 text",
    ):
        assert expected in joined, expected
    assert "esphome/secrets.example.yaml:" not in joined
    assert ".git/" not in joined


# ── This repository's settings in the shared audit ──────────────────────────
#
# scripts/audit_no_secrets.py is shared with the sister repositories. Its config block
# keeps the text patterns, the placeholders and the file types of the script this
# repository had before: the tests below fail if a setting is relaxed there, or if an
# update of the shared part accepts more.


@pytest.mark.parametrize(
    ("label", "line"),
    [
        ("MAC", "tag " + ":".join(["00"] * 5 + ["01"])),
        ("MAC", "broadcast " + ":".join(["ff"] * 6)),
        ("read backwards", "tag " + ":".join(["12", "34", "56", "cc", "bb", "aa"])),
        ("joined to a letter", "log\\n" + ":".join(["a4", "cf", "12", "9b", "00", "7e"])),
        ("joined to a letter", "-".join(["A4", "CF", "12", "9B", "00", "7F"]) + "h"),
        ("hex key", "key " + "0" * 32),
        ("Bluetooth base UUID", "service 0000180f" + "-0000-1000-8000-" + "00805f9b34fb"),
    ],
)
def test_audit_reports_what_the_earlier_script_reported(label, line):
    issues = audit.scan_text(line)
    assert any(label.lower() in issue.lower() for issue in issues), issues


def test_audit_has_no_allow_list_beyond_the_two_placeholders():
    assert audit.config_problems() == []
    names = (
        "ALLOWED_ADDRESSES", "ALLOWED_ADDRESS_PREFIXES", "ALLOWED_HEX32", "UUID_CHECK", "UUID_EXEMPT_FILES",
        "PAYLOAD_ADDRESS_RULES",
    )
    assert {name: getattr(audit, name) for name in names} == {
        "ALLOWED_ADDRESSES": {"00:00:00:00:00:00"},
        "ALLOWED_ADDRESS_PREFIXES": ("aa:bb:cc:",),
        "ALLOWED_HEX32": set(),
        "UUID_CHECK": "strict",
        "UUID_EXEMPT_FILES": set(),
        "PAYLOAD_ADDRESS_RULES": [],      # the serial frames documented here carry no address
    }


def test_audit_accepts_only_the_file_types_this_repository_uses():
    forbidden = audit.FORBIDDEN_SUFFIXES | audit.EXTRA_FORBIDDEN_SUFFIXES
    suffixes = (audit.TEXT_SUFFIXES | audit.EXTRA_TEXT_SUFFIXES) - forbidden
    assert suffixes == {".md", ".py", ".yaml", ".yml", ".toml", ".txt", ".json", ".cfg", ".ini"}
    names = {name for name in audit.TEXT_NAMES | audit.EXTRA_TEXT_NAMES if Path(name).suffix not in forbidden}
    assert names == {"LICENSE", ".gitignore", ".gitattributes", ".gitkeep", ".editorconfig"}
    assert not audit.EXTRA_MEDIA_SUFFIXES
    assert not audit.EXTRA_PNG_CHUNKS
    assert audit.RAW_VALUE_MIN == audit.PRIVATE_VALUE_MIN == 4
    for kind in (b"PLTE", b"tRNS"):
        assert any(kind.decode() in issue for issue in audit.check_png(tiny_png(png_chunk(kind, bytes(3)))))
    assert audit.scan_bytes_for_private_values(b"\x00\x01ZQ7K\x02", {"zq7k"}) != []
    skipped_dirs, skipped_names = audit.SKIPPED_DIRS, audit.SKIPPED_NAMES
    assert skipped_dirs == {
        ".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".venv", "venv", ".esphome", "htmlcov",
    }
    assert skipped_names == {".DS_Store", ".git"}


def test_audit_tree_refuses_other_text_types_and_looks_into_other_caches(tmp_path):
    names = [
        "run.sh", "page.html", "app.js", "mod.mjs", "mod.cjs", "style.css", "driver.h", "driver.c", "driver.cpp",
        "fix.patch", "fix.diff", "py.typed", ".coverage", "notes.rst",
    ]
    for name in names:
        (tmp_path / name).write_text("plain words\n", encoding="utf-8")
    caches = [".mypy_cache/cache.json", ".tox/log.txt", "node_modules/package.json"]
    for relative in caches:
        (tmp_path / relative).parent.mkdir()
        (tmp_path / relative).write_text("host 192." + "168.4.20\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ok.md").write_text("# fine\n", encoding="utf-8")

    checked, failures = audit.audit_tree(tmp_path)
    assert checked == len(names) + len(caches) + 1
    assert sorted(failure.split(":", 1)[0] for failure in failures) == sorted(names + caches)
    for relative in caches:
        assert f"{relative}:1: Private LAN or CGNAT IPv4 address" in "\n".join(failures)


def test_audit_tree_skips_the_git_file_of_a_linked_worktree(tmp_path):
    (tmp_path / ".git").write_text("gitdir: /Us" + "ers/alice/garland/.git/worktrees/fix\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ok.md").write_text("# fine\n", encoding="utf-8")
    assert audit.audit_tree(tmp_path) == (1, [])


# ── The command line catches a leak that is made at run time ─────────────────


def test_audit_cli_fails_on_a_leak_built_at_run_time(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("AUDIT_PRIVATE_VALUES", raising=False)
    tree = tmp_path / "tree"
    (tree / "docs").mkdir(parents=True)
    (tree / "docs" / "ok.md").write_text("# fine\n", encoding="utf-8")
    assert audit.main(["--root", str(tree)]) == 0
    assert capsys.readouterr().out.startswith("AUDIT PASSED: 1 files")

    address = ":".join(["a4", "cf", "12", "9b", "00", "7e"])
    code = "-".join(["1A2B", "3C4D", "5E6F", "7A8B", "9C0D", "1E2F"])
    (tree / "docs" / "notes.md").write_text(f"radio {address}\nsetup code {code}\n", encoding="utf-8")
    assert audit.main(["--root", str(tree)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines()[1:] == [
        "AUDIT FAILED (2 issue(s) across 2 files):",
        f"  [FAIL] docs/notes.md:1: Hardware address (MAC) -> '{address}'",
        f"  [FAIL] docs/notes.md:2: Hubspace setup code (24 hex in groups of 4) -> '{code}'",
    ]


def test_audit_script_run_as_in_the_workflow_fails_on_a_leak_built_at_run_time(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/audit_no_secrets.py", tmp_path / "scripts")
    (tmp_path / "docs").mkdir()
    notes = tmp_path / "docs" / "notes.md"
    environment = {name: value for name, value in os.environ.items() if name != "AUDIT_PRIVATE_VALUES"}

    def run_the_workflow_step():
        return subprocess.run(
            [sys.executable, "-B", "scripts/audit_no_secrets.py"],
            cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=120, check=False,
        )

    notes.write_text("# fine\n", encoding="utf-8")
    result = run_the_workflow_step()
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("AUDIT PASSED: 2 files")

    address = ":".join(["a4", "cf", "12", "9b", "00", "7e"])
    notes.write_text(f"radio {address}\n", encoding="utf-8")
    result = run_the_workflow_step()
    assert result.returncode == 1
    assert result.stdout == ""
    assert f"  [FAIL] docs/notes.md:1: Hardware address (MAC) -> '{address}'" in result.stderr


def test_audit_cli_finds_a_private_address_however_it_is_written(tmp_path, capsys):
    pairs = ["a4", "cf", "12", "9b", "00", "7e"]
    values = tmp_path / "values.txt"
    values.write_text(":".join(pairs).upper() + "\n", encoding="utf-8")
    tree = tmp_path / "tree"
    tree.mkdir()
    notations = {
        "bare.md": "".join(pairs),
        "spaced.md": " ".join(pairs).upper(),
        "reversed.md": "".join(reversed(pairs)),
        "payload.md": "0201061bff" + "".join(pairs) + "99",
        "bytes.py": "ADDRESS = bytes([" + ", ".join("0x" + pair for pair in pairs) + "])",
    }
    for name, text in notations.items():
        (tree / name).write_text(text + "\n", encoding="utf-8")
    (tree / "raw.stl").write_bytes(bytes(80) + (1).to_bytes(4, "little") + bytes.fromhex("".join(pairs)) + bytes(44))

    assert audit.main(["--root", str(tree), "--private-values", str(values)]) == 1
    errors = capsys.readouterr().err
    assert errors.startswith(f"AUDIT FAILED ({len(notations) + 1} issue(s) across {len(notations) + 1} files):")
    for name in notations:
        assert f"  [FAIL] {name}:1: matched one of your private values" in errors
    assert "  [FAIL] raw.stl: raw bytes contain one of your private values" in errors
    shown = errors.lower()
    for separator in (":", " ", ", 0x"):
        shown = shown.replace(separator, "")
    assert "".join(pairs) not in shown and "".join(reversed(pairs)) not in shown, "a private value must never be echoed"


def test_audit_cli_refuses_a_private_values_file_inside_the_repository(capsys):
    assert audit.main(["--private-values", str(ROOT / "LICENSE")]) == 2
    assert "outside the repository" in capsys.readouterr().err


def test_load_private_values_skips_short_lines_and_comments(tmp_path):
    values = tmp_path / "values.txt"
    values.write_text("# my values\n\nabc\nPorchNet-5G\n  my-bench-host  \n", encoding="utf-8")
    assert audit.load_private_values(values) == {"porchnet-5g", "my-bench-host"}
