#!/usr/bin/env python3
"""Entry program for the make.fun news-image-20261206 bounty.

The repository ships a pre-rendered 1024x1024 PNG (entry.png) that sums up
the world news of Sunday 6 December 2026. This program is standard library
only: it checks that image against the competition gate itself, then copies
it to the output directory, and finally re-reads the copy and proves it is
byte-identical to the source, so the two grader runs write the same bytes.

Gate rules enforced here (RULES.txt, "The task"):
  * PNG or JPEG, told apart by the first bytes;
  * at most 1 MiB (1048576 bytes) and at most 1024 by 1024 pixels;
  * a whole image: every PNG chunk with a valid CRC through to IEND, or
    every JPEG segment through to the end marker.
Anything that fails a rule is refused with a message on stderr and a
non-zero exit code instead of being copied.
"""

import hashlib
import os
import struct
import sys
import zlib

MAX_FILE_BYTES = 1048576
MAX_SIDE_PIXELS = 1024

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_START_MARKER = b"\xff\xd8"
JPEG_END_MARKER = b"\xff\xd9"


class ImageProblem(Exception):
    """The entry image breaks one of the competition gate rules."""


def _report(message):
    sys.stderr.write("entry image invalid: " + message + "\n")


def _announce(message):
    sys.stdout.write(message + "\n")


def _png_dimensions(data):
    """Read width, height, bit depth and colour type out of the IHDR chunk.

    Raises ImageProblem when the file ends before IHDR, when the first
    chunk is not a 13-byte IHDR, or when either side is zero or over the
    1024-pixel limit.
    """
    if len(data) < 33:
        raise ImageProblem("file ends before the IHDR chunk")
    chunk_len, chunk_type = struct.unpack(">I4s", data[8:16])
    if chunk_type != b"IHDR" or chunk_len != 13:
        raise ImageProblem("first chunk is not a 13-byte IHDR")
    width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
    if width == 0 or height == 0:
        raise ImageProblem("IHDR carries a zero width or height")
    if width > MAX_SIDE_PIXELS or height > MAX_SIDE_PIXELS:
        raise ImageProblem(
            "image is %dx%d, over the %dx%d limit"
            % (width, height, MAX_SIDE_PIXELS, MAX_SIDE_PIXELS))
    return width, height, depth, colour


def _walk_png_chunks(data):
    """Walk every PNG chunk from offset 8, checking each CRC as it goes.

    Yields (type, data_start, data_end) per chunk. Raises ImageProblem on
    a chunk header cut short by the end of the file, a chunk body that
    overruns the file, a chunk type that is not four ASCII letters, a CRC
    mismatch, a missing IEND chunk, or any bytes after the IEND chunk.
    """
    offset = 8
    saw_iend = False
    while offset < len(data):
        if offset + 8 > len(data):
            raise ImageProblem("file ends inside a chunk header")
        length, ctype = struct.unpack(">I4s", data[offset:offset + 8])
        if not all(65 <= byte <= 90 or 97 <= byte <= 122 for byte in ctype):
            raise ImageProblem("chunk type %r is not four letters" % ctype)
        body_end = offset + 8 + length
        if body_end + 4 > len(data):
            raise ImageProblem(
                "chunk %s overruns the end of the file"
                % ctype.decode("ascii"))
        stored_crc, = struct.unpack(">I", data[body_end:body_end + 4])
        actual_crc = zlib.crc32(data[offset + 4:body_end]) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ImageProblem(
                "chunk %s fails its CRC check" % ctype.decode("ascii"))
        yield ctype, offset + 8, body_end
        offset = body_end + 4
        if ctype == b"IEND":
            saw_iend = True
            break
    if not saw_iend:
        raise ImageProblem("no IEND chunk found")
    if offset != len(data):
        raise ImageProblem("bytes found after the IEND chunk")


PNG_DEPTHS_BY_COLOUR = {
    0: (1, 2, 4, 8, 16),   # greyscale
    2: (8, 16),            # truecolour
    3: (1, 2, 4, 8),       # indexed colour
    4: (8, 16),            # greyscale with alpha
    6: (8, 16),            # truecolour with alpha
}


def _check_png_semantics(data, chunks, depth, colour):
    """Check the PNG header fields and chunk rules the walk alone misses.

    The bit depth must be one the colour type allows, compression must be
    0, the filter method must be 0 and interlace must be 0 or 1; an
    indexed-colour image needs a palette before its first image data and
    greyscale images must not carry one; IHDR and PLTE may each appear
    only once, and IEND must carry no data.
    """
    allowed = PNG_DEPTHS_BY_COLOUR.get(colour)
    if allowed is None:
        raise ImageProblem("unknown PNG colour type %d" % colour)
    if depth not in allowed:
        raise ImageProblem(
            "bit depth %d is not allowed for colour type %d"
            % (depth, colour))
    compression, filter_method, interlace = data[26], data[27], data[28]
    if compression != 0:
        raise ImageProblem(
            "unsupported PNG compression method %d" % compression)
    if filter_method != 0:
        raise ImageProblem(
            "unsupported PNG filter method %d" % filter_method)
    if interlace not in (0, 1):
        raise ImageProblem("unsupported PNG interlace method %d" % interlace)
    kinds = [kind for kind, _start, _end in chunks]
    if kinds.count(b"IHDR") != 1:
        raise ImageProblem("PNG must carry exactly one IHDR chunk")
    if kinds.count(b"PLTE") > 1:
        raise ImageProblem("PNG carries more than one PLTE chunk")
    first_idat = kinds.index(b"IDAT")
    if colour == 3 and b"PLTE" not in kinds[:first_idat]:
        raise ImageProblem("indexed-colour PNG has no palette before IDAT")
    if colour in (0, 4) and b"PLTE" in kinds:
        raise ImageProblem(
            "greyscale PNG must not carry a PLTE chunk")
    _type, iend_start, iend_end = chunks[-1]
    if _type != b"IEND" or iend_end != iend_start:
        raise ImageProblem("IEND chunk must be last and carry no data")


def _check_png(data):
    """Validate a whole PNG; return a one-line description for the log."""
    if data[:8] != PNG_SIGNATURE:
        raise ImageProblem("bad PNG signature")
    width, height, depth, colour = _png_dimensions(data)
    chunks = list(_walk_png_chunks(data))
    kinds = [kind for kind, _start, _end in chunks]
    if b"IDAT" not in kinds:
        raise ImageProblem("PNG carries no IDAT image data")
    _check_png_semantics(data, chunks, depth, colour)
    return "PNG %dx%d, bit depth %d, colour type %d, %d chunks" % (
        width, height, depth, colour, len(chunks))


JPEG_SOF_MARKERS = frozenset(
    (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF))
JPEG_STANDALONE_MARKERS = frozenset(
    (0x01,) + tuple(range(0xD0, 0xD8)) + (0xD8, 0xD9))


def _skip_jpeg_scan_data(data, offset):
    """Skip entropy-coded data after a SOS segment header.

    Scan bytes count as data, so 0xFF00 is a stuffed byte, not a marker,
    and restart markers 0xFFD0-0xFFD7 are data too. Returns the offset of
    the 0xFF that starts the next real marker.
    """
    pos = offset
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if marker == 0x00:
            pos += 2
            continue
        if 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        return pos
    raise ImageProblem("scan data runs past the end of the file")


def _check_jpeg(data):
    """Walk every JPEG segment: SOI first, SOF dimensions, SOS, EOI last.

    Each segment's declared length must fit inside the file, a frame (SOF)
    must appear before the scan (SOS) and give dimensions within the
    1024-pixel limit, and the file must end exactly on the EOI marker with
    no trailing bytes. Returns a one-line description for the log.
    """
    if data[:2] != JPEG_START_MARKER:
        raise ImageProblem("bad JPEG start marker")
    offset = 2
    width = height = None
    saw_scan = False
    segments = 0
    while True:
        if offset + 2 > len(data):
            raise ImageProblem("file ends before the JPEG end marker")
        if data[offset] != 0xFF:
            raise ImageProblem(
                "expected a marker at offset %d, found 0x%02x"
                % (offset, data[offset]))
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset >= len(data):
            raise ImageProblem("file ends inside a marker")
        marker = data[offset]
        offset += 1
        segments += 1
        if marker == 0xD9:
            if not saw_scan or width is None:
                raise ImageProblem(
                    "JPEG ends before any frame or scan data")
            if offset != len(data):
                raise ImageProblem("bytes found after the JPEG end marker")
            return "JPEG %dx%d, %d segments" % (width, height, segments)
        if marker in JPEG_STANDALONE_MARKERS:
            continue
        if offset + 2 > len(data):
            raise ImageProblem(
                "segment 0xFF%02x is cut off before its length" % marker)
        seg_len, = struct.unpack(">H", data[offset:offset + 2])
        if seg_len < 2:
            raise ImageProblem(
                "segment 0xFF%02x declares an impossible length %d"
                % (marker, seg_len))
        if offset + seg_len > len(data):
            raise ImageProblem(
                "segment 0xFF%02x overruns the end of the file" % marker)
        if marker in JPEG_SOF_MARKERS:
            if width is not None:
                raise ImageProblem("JPEG carries two frame headers")
            if seg_len < 6:
                raise ImageProblem("frame segment too short for dimensions")
            _precision, height, width = struct.unpack(
                ">BHH", data[offset + 2:offset + 7])
            if width == 0 or height == 0:
                raise ImageProblem("frame header carries a zero side")
            if width > MAX_SIDE_PIXELS or height > MAX_SIDE_PIXELS:
                raise ImageProblem(
                    "image is %dx%d, over the %dx%d limit"
                    % (width, height, MAX_SIDE_PIXELS, MAX_SIDE_PIXELS))
        if marker == 0xDA:
            if width is None:
                raise ImageProblem("scan data appears before any frame")
            saw_scan = True
            offset = _skip_jpeg_scan_data(data, offset + seg_len)
            continue
        offset += seg_len


def validate_image(data):
    """Gate the raw bytes: size cap first, then dispatch on the magic."""
    if len(data) > MAX_FILE_BYTES:
        raise ImageProblem(
            "file is %d bytes, over the %d-byte limit"
            % (len(data), MAX_FILE_BYTES))
    if len(data) < 8:
        raise ImageProblem("file is too short to be an image")
    if data[:8] == PNG_SIGNATURE:
        return _check_png(data)
    if data[:2] == JPEG_START_MARKER:
        return _check_jpeg(data)
    raise ImageProblem("first bytes match neither PNG nor JPEG")


def _source_bytes():
    """Read entry.png from beside this program; return (path, bytes)."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "entry.png")
    try:
        with open(path, "rb") as handle:
            return path, handle.read()
    except OSError as exc:
        raise ImageProblem("cannot read %s: %s" % (path, exc))


def _output_dir():
    """Where the grader wants the image: env override, else /output."""
    for name in ("MAKEFUN_OUTPUT_DIR", "MAKEFUN_OUTPUT"):
        value = os.environ.get(name)
        if value:
            return value
    return "/output"


def _write_verified(destination, data):
    """Write the bytes out atomically, then re-read and prove the copy.

    The bytes go to a temporary file in the same directory first and are
    moved into place with os.replace, so a failed or interrupted run never
    leaves a half-written entry.png behind; the copy is then re-read and
    compared byte for byte (length and SHA-256) with the source.
    """
    directory = os.path.dirname(destination) or "."
    tmp_path = os.path.join(directory, ".entry.png.tmp")
    try:
        os.makedirs(directory, exist_ok=True)
        with open(tmp_path, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, destination)
        with open(destination, "rb") as handle:
            written = handle.read()
    except OSError as exc:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise ImageProblem("cannot write %s: %s" % (destination, exc))
    if len(written) != len(data):
        raise ImageProblem(
            "copy is %d bytes, source is %d" % (len(written), len(data)))
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        raise ImageProblem("copy differs from entry.png")


def main():
    try:
        source_path, data = _source_bytes()
        description = validate_image(data)
    except ImageProblem as exc:
        _report(str(exc))
        return 1
    destination = os.path.join(_output_dir(), "entry.png")
    try:
        _write_verified(destination, data)
    except ImageProblem as exc:
        _report(str(exc))
        return 1
    digest = hashlib.sha256(data).hexdigest()
    _announce("source: %s" % source_path)
    _announce("validated: %s" % description)
    _announce("wrote %s (%d bytes, sha256 %s)"
              % (destination, len(data), digest))
    _announce("copy verified byte-identical to the source")
    return 0


if __name__ == "__main__":
    sys.exit(main())
