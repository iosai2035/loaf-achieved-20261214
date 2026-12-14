#!/usr/bin/env python3
"""Validate the shipped entry.png and copy it to the output directory.

Gates (from the competition brief): PNG format, at most 1024x1024,
at most 1 MiB. The copy is byte-identical to the shipped file.
Standard library only; no network.
"""

import binascii
import hashlib
import os
import struct
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_DIMENSION = 1024
MAX_BYTES = 1024 * 1024  # 1 MiB


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    return 1


def read_dimensions(data):
    """Return (width, height) from the IHDR chunk, or None if malformed."""
    # 8-byte magic, then IHDR: 4-byte length, b"IHDR", width, height, ...
    if len(data) < 24 or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main():
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    if not source.is_file():
        return fail(f"entry.png not found next to main.py ({source})")

    data = source.read_bytes()
    if not data.startswith(PNG_MAGIC):
        return fail("entry.png is not a PNG (bad magic bytes)")
    if len(data) > MAX_BYTES:
        return fail(f"entry.png is {len(data)} bytes, over the 1 MiB limit")

    # Structural sanity: the IHDR CRC must match, and the file must end
    # with a complete IEND chunk (guards against a truncated upload).
    if len(data) < 33:
        return fail("entry.png is too short to hold a complete IHDR chunk")
    ihdr_crc_stored = struct.unpack(">I", data[29:33])[0]
    if binascii.crc32(data[12:29]) & 0xFFFFFFFF != ihdr_crc_stored:
        return fail("entry.png IHDR chunk fails its CRC check")
    if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
        return fail("entry.png does not end with an IEND chunk (truncated?)")

    dimensions = read_dimensions(data)
    if dimensions is None:
        return fail("entry.png has no readable IHDR chunk")
    width, height = dimensions
    if width == 0 or height == 0:
        return fail(f"entry.png has invalid dimensions {width}x{height}")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        return fail(
            f"entry.png is {width}x{height}, over the "
            f"{MAX_DIMENSION}x{MAX_DIMENSION} limit"
        )

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    destination.write_bytes(data)

    copied = destination.read_bytes()
    if copied != data:
        return fail("copied entry.png differs from the shipped file")

    digest = hashlib.sha256(data).hexdigest()
    print(f"entry.png: {width}x{height}, {len(data)} bytes")
    print(f"sha256: {digest}")
    print(f"copied to: {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
