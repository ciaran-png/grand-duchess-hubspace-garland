#!/usr/bin/env python3
"""Pre-publish privacy and secret audit for grand-duchess-hubspace-garland.

Exits 1 if ANY file in the repository:

  1. Has a type that does not belong here: firmware or flash dumps, certificates and keys,
     logic-analyser or serial captures, slicer project files, or any file type that is not
     on the short allow-list below.
  2. Is an image that carries anything but pixels. PNG files may hold IHDR, IDAT and IEND
     chunks only, with valid checksums and nothing after IEND. JPEG files may hold the JFIF
     header and decoder tables only: APP1 (EXIF, XMP), APP2 (ICC), APP13 (IPTC), every other
     APPn segment and COM comments are rejected, as are bytes after the end marker.
  3. Is a binary STL whose 80-byte header holds a path, a name or any other text that
     matches a pattern below, whose size disagrees with its triangle count, or whose
     per-triangle attribute bytes are not zero.
  4. Contains, as text: a home-directory or ~/ path, a private LAN or CGNAT IPv4 address, a
     .local or .ts.net hostname, a MAC address, a 24-character Hubspace setup code, a
     16-hex-digit device id, a UUID, a 32-hex-digit key, a serial device path or COM port,
     a latitude/longitude pair, or a PEM header.
  5. Contains any value from your own private-values file (--private-values). Text files
     are checked token by token; every file, binary ones included, is also searched for
     the raw bytes of each value.

Your private values (addresses, ids, hostnames, network names) are never stored in this
script, not even hashed: short values are easy to brute-force from a hash. Keep them in a
file outside the repository, one per line.

    python scripts/audit_no_secrets.py
    python scripts/audit_no_secrets.py --private-values ../my-private-values.txt
"""
from __future__ import annotations

import argparse
import io
import os
from pathlib import Path
import re
import struct
import sys
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_SUFFIXES = {
    # firmware, flash and fuse dumps
    ".bin", ".elf", ".hex", ".uf2", ".img", ".dump",
    # certificates and keys
    ".pem", ".crt", ".cer", ".key", ".der", ".p12", ".pfx",
    # captures and logs
    ".pcap", ".pcapng", ".btsnoop", ".pklg", ".sal", ".sr", ".logicdata", ".jsonl", ".log",
    # slicer and printer projects (they embed machine names and paths)
    ".3mf", ".gcode", ".bgcode",
    # archives
    ".zip", ".tar", ".gz", ".7z",
}

TEXT_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".toml", ".txt", ".json", ".cfg", ".ini"}
TEXT_NAMES = {"LICENSE", ".gitignore", ".gitattributes", ".gitkeep", ".editorconfig"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}

SKIPPED_DIRS = {".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".venv", "venv", ".esphome", "htmlcov"}

# The only file names that may contain the word "secret".
ALLOWED_SECRET_NAMES = {"audit_no_secrets.py", "secrets.example.yaml"}

TEXT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Local user home path", re.compile(r"(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|[A-Za-z]:\\+Users\\+[A-Za-z0-9._-]+)")),
    ("Home-relative path", re.compile(r"(?<![\w.~])~/[A-Za-z0-9._-]+")),
    ("PEM certificate or private key", re.compile(r"-----BEGIN [A-Z0-9 ]+-----")),
    ("Latitude/longitude pair", re.compile(r"[-+]?\d{1,2}\.\d{4,}\s*,\s*[-+]?\d{1,3}\.\d{4,}")),
    (
        "Private LAN or CGNAT IPv4 address",
        re.compile(
            r"\b(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
            r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
            r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})\b"
        ),
    ),
    ("Local mDNS or Tailscale hostname", re.compile(r"\b[a-z0-9][a-z0-9-]{1,40}\.(?:local|ts\.net)\b", re.I)),
    ("Hubspace setup code (24 hex in groups of 4)", re.compile(r"\b(?:[0-9A-F]{4}[ \u2014-]+){5}[0-9A-F]{4}\b")),
    ("Afero device id (16 hex digits)", re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{16}(?![0-9A-Fa-f])")),
    ("Potential 16-byte hex key", re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32}(?![0-9A-Fa-f])")),
    ("Serial device path", re.compile(r"/dev/(?:cu|tty)\.?[A-Za-z0-9_.-]+")),
    ("Windows serial port", re.compile(r"\bCOM\d{1,3}\b")),
]

MAC_RE = re.compile(r"(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])")
ALLOWED_MACS = {"00:00:00:00:00:00"}
ALLOWED_MAC_PREFIXES = ("aa:bb:cc:",)

UUID_RE = re.compile(r"\b[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\b")
ALLOWED_UUIDS = {"00000000-0000-0000-0000-000000000000"}

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_ALLOWED_CHUNKS = {b"IHDR", b"IDAT", b"IEND"}

# JPEG markers that carry picture data and nothing else.
_JPEG_TABLE_MARKERS = {
    0xC0, 0xC1, 0xC2,   # SOF0, SOF1, SOF2 frame headers
    0xC4,               # DHT Huffman tables
    0xDB,               # DQT quantisation tables
    0xDD,               # DRI restart interval
    0xE0,               # APP0, the JFIF header
}
_JPEG_NAMED = {0xE1: "APP1 EXIF/XMP", 0xE2: "APP2 ICC profile", 0xED: "APP13 IPTC", 0xEE: "APP14 Adobe", 0xFE: "COM comment"}


def _label(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.name


def scan_text(text: str, private_values: set[str] = frozenset(), generic: bool = True) -> list[str]:
    """Return one issue string per finding in ``text``. Never echoes a private value."""
    issues: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if generic:
            for label, pattern in TEXT_PATTERNS:
                match = pattern.search(line)
                if match:
                    issues.append(f"{lineno}: {label} -> '{match.group(0)}'")
            for match in MAC_RE.finditer(line):
                mac = match.group(0).lower().replace("-", ":")
                if mac not in ALLOWED_MACS and not mac.startswith(ALLOWED_MAC_PREFIXES):
                    issues.append(f"{lineno}: Hardware MAC address -> '{match.group(0)}'")
            for match in UUID_RE.finditer(line):
                if match.group(0).lower() not in ALLOWED_UUIDS:
                    issues.append(f"{lineno}: UUID -> '{match.group(0)}'")
        if private_values:
            low = line.lower()
            hit = any(
                token in private_values or token.strip(".-_:/") in private_values
                for token in re.findall(r"[a-z0-9_.@:/~-]{4,}", low)
            )
            if not hit:
                hit = any(len(value) >= 6 and value in low for value in private_values)
            if hit:
                issues.append(f"{lineno}: matched one of your private values")
    return issues


def scan_bytes_for_private_values(data: bytes, private_values: set[str]) -> list[str]:
    """Search raw bytes for each private value, in any letter case."""
    if not private_values:
        return []
    low = data.lower()
    for value in private_values:
        if value.encode("utf-8", "ignore") in low:
            return ["raw bytes contain one of your private values"]
    return []


def check_png(data: bytes) -> list[str]:
    """PNG must be: signature, IHDR, one or more IDAT, IEND, and nothing else."""
    if not data.startswith(PNG_SIGNATURE):
        return ["invalid PNG signature"]
    issues: list[str] = []
    index = len(PNG_SIGNATURE)
    kinds: list[bytes] = []
    while index < len(data):
        if index + 12 > len(data):
            issues.append("truncated PNG chunk")
            break
        length = struct.unpack(">I", data[index : index + 4])[0]
        kind = data[index + 4 : index + 8]
        end = index + 12 + length
        if end > len(data):
            issues.append("truncated PNG chunk")
            break
        if kind not in PNG_ALLOWED_CHUNKS:
            issues.append(f"PNG holds a {kind.decode('latin-1')!r} chunk (only IHDR, IDAT, IEND are allowed)")
        crc = struct.unpack(">I", data[end - 4 : end])[0]
        if zlib.crc32(data[index + 4 : end - 4]) & 0xFFFFFFFF != crc:
            issues.append(f"PNG {kind.decode('latin-1')!r} chunk has a bad CRC")
        kinds.append(kind)
        index = end
        if kind == b"IEND":
            break
    if not kinds or kinds[0] != b"IHDR" or kinds.count(b"IHDR") != 1:
        issues.append("PNG must start with exactly one IHDR chunk")
    if b"IDAT" not in kinds:
        issues.append("PNG has no IDAT chunk")
    if not kinds or kinds[-1] != b"IEND":
        issues.append("PNG does not end with IEND")
    elif index != len(data):
        issues.append(f"PNG has {len(data) - index} trailing byte(s) after IEND")
    return issues


def check_jpeg(data: bytes) -> list[str]:
    """JPEG may hold the JFIF header, tables and scans only, and must end at EOI."""
    if not data.startswith(b"\xff\xd8"):
        return ["invalid JPEG header"]
    issues: list[str] = []
    index = 2
    size = len(data)
    while True:
        if index + 2 > size or data[index] != 0xFF:
            issues.append("JPEG marker stream is broken or ends without EOI")
            return issues
        marker = data[index + 1]
        if marker == 0xFF:          # fill byte before a marker
            index += 1
            continue
        if marker == 0xD9:          # EOI
            index += 2
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            index += 2
            continue
        if index + 4 > size:
            issues.append("truncated JPEG segment")
            return issues
        seg_len = struct.unpack(">H", data[index + 2 : index + 4])[0]
        payload = data[index + 4 : index + 2 + seg_len]
        if marker == 0xDA:          # SOS: header, then entropy-coded data up to the next real marker
            index += 2 + seg_len
            while index + 1 < size:
                if data[index] == 0xFF and data[index + 1] not in (0x00, 0xFF) and not 0xD0 <= data[index + 1] <= 0xD7:
                    break
                index += 1
            else:
                issues.append("JPEG scan data runs to the end of the file without EOI")
                return issues
            continue
        if marker == 0xE0:
            if not payload.startswith((b"JFIF\x00", b"JFXX\x00")):
                issues.append("JPEG APP0 segment is not a JFIF header")
        elif marker not in _JPEG_TABLE_MARKERS:
            name = _JPEG_NAMED.get(marker)
            if name is None:
                name = f"APP{marker - 0xE0}" if 0xE0 <= marker <= 0xEF else f"0x{marker:02X}"
            issues.append(f"JPEG holds a {name} segment (0xFF{marker:02X})")
        index += 2 + seg_len
    if index != size:
        issues.append(f"JPEG has {size - index} trailing byte(s) after the end marker")
    return issues


def check_stl(data: bytes, private_values: set[str] = frozenset()) -> list[str]:
    """Binary STL: clean 80-byte header, exact size, zeroed attribute bytes."""
    if len(data) < 84:
        return ["STL is shorter than a binary STL header"]
    triangles = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * triangles:
        if data[:5].lower() == b"solid":
            return ["ASCII STL: export it as binary STL so the header can be checked"]
        return [f"binary STL size {len(data)} does not match its {triangles} triangles (hidden trailing data?)"]
    issues: list[str] = []
    header = data[:80]
    if header.strip(b"\x00 ") != b"":
        if any(byte != 0 and not 32 <= byte < 127 for byte in header):
            issues.append("binary STL header holds non-printable bytes")
        text = header.replace(b"\x00", b" ").decode("ascii", errors="replace")
        if "/" in text or "\\" in text:
            issues.append("binary STL header holds a file path")
        issues.extend(f"binary STL header: {i.split(': ', 1)[1]}" for i in scan_text(text, private_values))
    if any(data[84 + 50 * n + 48 : 84 + 50 * n + 50] != b"\x00\x00" for n in range(triangles)):
        issues.append("binary STL has non-zero per-triangle attribute bytes")
    return issues


def check_3mf(data: bytes, private_values: set[str] = frozenset()) -> list[str]:
    """3MF zip container: clean embedded PNG thumbnails and secret-free XML/JSON/G-code."""
    issues: list[str] = []
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return ["3MF is not a valid ZIP container"]
    with zf:
        for info in zf.infolist():
            entry_bytes = zf.read(info.filename)
            lower = info.filename.lower()
            if lower.endswith(".png"):
                issues.extend(f"{info.filename}: {i}" for i in check_png(entry_bytes))
            elif lower.endswith((".xml", ".rels", ".model", ".config", ".json", ".gcode", ".md5")):
                try:
                    entry_text = entry_bytes.decode("utf-8")
                except UnicodeDecodeError:
                    issues.append(f"{info.filename}: not valid UTF-8 inside 3MF")
                    continue
                issues.extend(f"{info.filename}: {i}" for i in scan_text(entry_text, private_values))
            else:
                issues.append(f"{info.filename}: unexpected file type inside 3MF")
            issues.extend(f"{info.filename}: {i}" for i in scan_bytes_for_private_values(entry_bytes, private_values))
    return issues


def audit_file(path: Path, root: Path, private_values: set[str] = frozenset()) -> list[str]:
    """Return every issue for one file, each prefixed with its repository path."""
    label = _label(path, root)
    name = path.name
    suffix = path.suffix.lower()

    if name.startswith(".local-"):
        return [f"{label}: local bench scratch file must live outside the repository"]
    if suffix in FORBIDDEN_SUFFIXES:
        return [f"{label}: forbidden file extension '{suffix}'"]
    if "secret" in name.lower() and name not in ALLOWED_SECRET_NAMES:
        return [f"{label}: forbidden file name containing 'secret' (only secrets.example.yaml may be committed)"]

    data = path.read_bytes()
    issues: list[str] = []
    if suffix in IMAGE_SUFFIXES:
        issues = check_png(data) if suffix == ".png" else check_jpeg(data)
        issues += scan_bytes_for_private_values(data, private_values)
    elif suffix == ".stl":
        issues = check_stl(data, private_values)
        issues += scan_bytes_for_private_values(data, private_values)
    elif suffix == ".3mf":
        issues = check_3mf(data, private_values)
        issues += scan_bytes_for_private_values(data, private_values)
    elif suffix in TEXT_SUFFIXES or name in TEXT_NAMES:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return [f"{label}: not valid UTF-8 text"]
        # This script holds the patterns themselves, so it is checked for private values only.
        is_self = path.resolve() == Path(__file__).resolve()
        issues = scan_text(text, private_values, generic=not is_self)
    else:
        return [f"{label}: unexpected file type '{suffix or name}' (not on the allow-list)"]
    return [f"{label}: {issue}" for issue in issues]


def iter_files(root: Path):
    for path in sorted(root.rglob("*")):
        if path.is_dir() or path.name == ".DS_Store":
            continue
        if SKIPPED_DIRS & set(path.relative_to(root).parts):
            continue
        yield path


def audit_tree(root: Path, private_values: set[str] = frozenset()) -> tuple[int, list[str]]:
    """Audit every file under ``root``. Returns (files checked, issues)."""
    failures: list[str] = []
    checked = 0
    for path in iter_files(root):
        checked += 1
        failures.extend(audit_file(path, root, private_values))
    return checked, failures


def load_private_values(path: Path) -> set[str]:
    """One value per line. Blank lines, # comments and values under 4 characters are skipped."""
    values = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.strip().lower()
        if len(value) >= 4 and not value.startswith("#"):
            values.add(value)
    return values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--private-values",
        default=os.environ.get("AUDIT_PRIVATE_VALUES"),
        help="file kept OUTSIDE the repository, one private value per line",
    )
    args = parser.parse_args(argv)

    private_values: set[str] = set()
    if args.private_values:
        values_path = Path(args.private_values).expanduser().resolve()
        if ROOT in values_path.parents:
            print("the private-values file must live outside the repository", file=sys.stderr)
            return 2
        private_values = load_private_values(values_path)
    else:
        print("note: no --private-values file given; only the generic patterns are checked", file=sys.stderr)

    checked, failures = audit_tree(ROOT, private_values)
    if failures:
        print(f"AUDIT FAILED ({len(failures)} issue(s) across {checked} files):", file=sys.stderr)
        for failure in failures:
            print(f"  [FAIL] {failure}", file=sys.stderr)
        return 1

    print(
        f"AUDIT PASSED: {checked} files, {len(private_values)} private values checked, "
        "0 pattern hits, 0 image metadata, 0 raw binaries."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
