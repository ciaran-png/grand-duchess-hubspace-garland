#!/usr/bin/env python3
"""Re-encode images so they carry pixels and nothing else.

PNG output holds only IHDR, IDAT and IEND chunks. JPEG output holds only the
JFIF header and the tables the decoder needs: no EXIF, XMP, IPTC, ICC profile
or comment. An image that carries a colour profile is converted to sRGB first,
so its colours survive losing the profile. Run it on any image before adding it
to the repository, then let scripts/audit_no_secrets.py confirm the result.

    python scripts/scrub_media.py docs/images/home-assistant-live.png
    python scripts/scrub_media.py --out photos/new.jpg path/to/raw-photo.jpg

Without --out each file is rewritten in place. Needs Pillow.

This strips metadata. It does not look at what the picture shows: cover setup
codes, QR codes and labels yourself before you run it.
"""
from __future__ import annotations

import argparse
import io
from pathlib import Path
import struct
import sys

from PIL import Image

try:
    from PIL import ImageCms
except ImportError:  # Pillow built without LittleCMS
    ImageCms = None

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_KEPT_CHUNKS = (b"IHDR", b"IDAT", b"IEND")
JPEG_QUALITY = 92


def _to_srgb(image: Image.Image) -> Image.Image:
    """Convert an image with an embedded colour profile (Display P3 screenshots,
    phone photos) to sRGB, so that dropping the profile does not shift its colours."""
    profile = image.info.get("icc_profile")
    if not profile or ImageCms is None or image.mode not in ("RGB", "RGBA"):
        return image
    try:
        source = ImageCms.ImageCmsProfile(io.BytesIO(profile))
        return ImageCms.profileToProfile(image, source, ImageCms.createProfile("sRGB"), outputMode=image.mode)
    except (ImageCms.PyCMSError, OSError, ValueError):
        return image


def _fresh_copy(image: Image.Image, mode: str) -> Image.Image:
    """Copy the pixels into a new image object that has no ``info`` at all."""
    converted = _to_srgb(image).convert(mode)
    clean = Image.new(mode, converted.size)
    clean.paste(converted)
    clean.info.clear()
    return clean


def _keep_core_png_chunks(data: bytes) -> bytes:
    out = bytearray(PNG_SIGNATURE)
    index = len(PNG_SIGNATURE)
    while index + 8 <= len(data):
        length = struct.unpack(">I", data[index : index + 4])[0]
        kind = data[index + 4 : index + 8]
        end = index + 12 + length
        if kind in PNG_KEPT_CHUNKS:
            out += data[index:end]
        index = end
        if kind == b"IEND":
            break
    return bytes(out)


def clean_png_bytes(image: Image.Image, flatten: bool = False) -> bytes:
    """Encode ``image`` as a truecolour PNG with IHDR, IDAT and IEND only.

    ``flatten`` drops the alpha channel. A fully opaque alpha channel is
    always dropped.
    """
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    if has_alpha and not flatten:
        rgba = image.convert("RGBA")
        opaque = rgba.getchannel("A").getextrema() == (255, 255)
        clean = _fresh_copy(rgba, "RGB" if opaque else "RGBA")
    else:
        clean = _fresh_copy(image, "RGB")
    buffer = io.BytesIO()
    clean.save(buffer, format="PNG", optimize=True)
    return _keep_core_png_chunks(buffer.getvalue())


def clean_jpeg_bytes(image: Image.Image, quality: int = JPEG_QUALITY) -> bytes:
    """Encode ``image`` as a baseline JPEG with no metadata segments."""
    clean = _fresh_copy(image, "RGB")
    buffer = io.BytesIO()
    clean.save(buffer, format="JPEG", quality=quality, optimize=True, progressive=False)
    return buffer.getvalue()


def scrub(
    source: Path, dest: Path | None = None, quality: int = JPEG_QUALITY, flatten: bool = False
) -> Path:
    """Write a metadata-free copy of ``source`` to ``dest`` (default: in place)."""
    dest = dest or source
    suffix = dest.suffix.lower()
    with Image.open(source) as image:
        image.load()
        if suffix == ".png":
            data = clean_png_bytes(image, flatten)
        elif suffix in (".jpg", ".jpeg"):
            data = clean_jpeg_bytes(image, quality)
        else:
            raise ValueError(f"{dest.name}: only .png, .jpg and .jpeg are supported")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", type=Path, help="images to scrub")
    parser.add_argument("--out", type=Path, help="write here instead of in place (one input only)")
    parser.add_argument("--quality", type=int, default=JPEG_QUALITY, help="JPEG quality (default 92)")
    parser.add_argument("--flatten", action="store_true", help="PNG only: drop the alpha channel")
    args = parser.parse_args(argv)
    if args.out and len(args.files) != 1:
        parser.error("--out takes exactly one input file")
    for source in args.files:
        try:
            written = scrub(source, args.out, args.quality, args.flatten)
        except (OSError, ValueError) as err:
            print(f"error: {err}", file=sys.stderr)
            return 1
        print(f"scrubbed {written} ({written.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
