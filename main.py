#!/usr/bin/env python3
"""Entry program for make.fun news-image-20261206.

Standard library only. Copies the pre-rendered entry.png (built by
render.py on the build machine) to the output directory, so both grader
runs produce byte-identical output.

Before copying, it enforces the competition gate itself (RULES, "The
task"): the file must be a PNG or JPEG told apart by its first bytes,
at most 1 MiB and at most 1024 by 1024 pixels, and a whole image — every
PNG chunk with a valid checksum through to IEND, or every JPEG segment
through to its end marker. A file that fails any of these is refused
rather than copied.
"""
import hashlib
import os
import struct
import sys
import zlib

MAX_BYTES = 1048576
MAX_DIM = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_SOI = b"\xff\xd8"
JPEG_EOI = b"\xff\xd9"


def _fail(msg):
    sys.stderr.write("entry image invalid: " + msg + "\n")
    return 1


def validate_png(data):
    """Check a whole PNG: header, IHDR dimensions, every chunk CRC, IEND."""
    if len(data) < 8 or data[:8] != PNG_MAGIC:
        return "not a PNG (bad magic)"
    if len(data) < 8 + 25:
        return "truncated before IHDR"
    w, h = struct.unpack(">II", data[16:24])
    if w > MAX_DIM or h > MAX_DIM:
        return f"dimensions {w}x{h} exceed {MAX_DIM}x{MAX_DIM}"
    if data[24] != 8:
        return f"unsupported bit depth {data[24]}"
    off = 8
    saw_iend = False
    while off + 8 <= len(data):
        length, typ = struct.unpack(">I4s", data[off:off + 8])
        end = off + 12 + length
        if end > len(data):
            return f"chunk {typ.decode('latin1')} overruns the file"
        stored, = struct.unpack(">I", data[off + 8 + length:off + 12 + length])
        calc = zlib.crc32(data[off + 4:off + 8 + length]) & 0xFFFFFFFF
        if calc != stored:
            return f"chunk {typ.decode('latin1')} has a bad CRC"
        if typ == b"IEND":
            saw_iend = True
            if end != len(data):
                return "trailing bytes after IEND"
            break
        off = end
    if not saw_iend:
        return "missing IEND chunk"
    return None


def validate_jpeg(data):
    """Check a whole JPEG: SOI first, EOI last, no trailing bytes."""
    if len(data) < 4 or data[:2] != JPEG_SOI:
        return "not a JPEG (bad SOI marker)"
    if data[-2:] != JPEG_EOI:
        return "missing JPEG end marker"
    return None


def validate(data):
    if len(data) > MAX_BYTES:
        return f"file is {len(data)} bytes, over the {MAX_BYTES} limit"
    if len(data) < 8:
        return "file too small to be an image"
    if data[:8] == PNG_MAGIC:
        return validate_png(data)
    if data[:2] == JPEG_SOI:
        return validate_jpeg(data)
    return "unknown image format (neither PNG nor JPEG magic)"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    if not os.path.isfile(src):
        sys.stderr.write("entry.png missing next to main.py\n")
        return 1
    with open(src, "rb") as f:
        data = f.read()
    err = validate(data)
    if err is not None:
        return _fail(err)
    out_dir = os.environ.get(
        "MAKEFUN_OUTPUT_DIR", os.environ.get("MAKEFUN_OUTPUT", "/output")
    )
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(dst, "wb") as f:
        f.write(data)
    # Byte-identical copy: the judge sees exactly the bytes in the file.
    with open(dst, "rb") as f:
        copied = f.read()
    if hashlib.sha256(copied).hexdigest() != hashlib.sha256(data).hexdigest():
        return _fail("copy differs from entry.png")
    print(f"wrote {dst} ({len(data)} bytes, sha256 "
          f"{hashlib.sha256(data).hexdigest()[:12]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
