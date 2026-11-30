"""Cutest Dog Picture Showdown — entry program (program/v1).

Reads the entry picture shipped beside this file (dog.jpg), checks it
against the bounty gate, and writes it to the output directory as
entry.png. Deterministic: the same input always produces the same
bytes. Standard library only; no network, no randomness, no clocks.

Gate (from the bounty RULES.txt):
  - a whole PNG or JPEG
  - at most 1,048,576 bytes
  - at most 1024 x 1024 pixels
"""

import hashlib
import os
import struct
import sys

IMAGE_NAME = "dog.jpg"
OUTPUT_NAME = "entry.png"
MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024


def fail(message):
    """Print an error and exit non-zero so a failed gate is visible."""
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def read_jpeg_dimensions(data):
    """Return (width, height) of a JPEG by scanning for its SOF marker."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        fail("not a JPEG: missing SOI marker")
    pos = 2
    while pos + 9 <= len(data):
        if data[pos] != 0xFF:
            fail("corrupt JPEG: expected marker at offset %d" % pos)
        marker = data[pos + 1]
        if marker == 0xD9:  # EOI
            break
        if marker == 0xDA:  # SOS: image data follows, no SOF after this
            break
        if pos + 4 > len(data):
            fail("corrupt JPEG: truncated segment")
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            fail("corrupt JPEG: bad segment length")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            # Start-of-frame: precision(1) height(2) width(2)
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    fail("corrupt JPEG: no start-of-frame marker found")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(here, IMAGE_NAME)

    with open(source_path, "rb") as handle:
        data = handle.read()

    if len(data) > MAX_BYTES:
        fail("image is %d bytes, over the 1 MiB gate" % len(data))
    if data[0:3] != b"\xff\xd8\xff":
        fail("image is not a JPEG (bad magic bytes)")

    width, height = read_jpeg_dimensions(data)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        fail("image is %dx%d, over the 1024x1024 gate" % (width, height))

    # An env var set to an empty string means "unset", not "here".
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, OUTPUT_NAME)

    # Atomic write: tmp file in the same directory, then rename.
    tmp_path = out_path + ".tmp"
    with open(tmp_path, "wb") as handle:
        handle.write(data)
    os.replace(tmp_path, out_path)

    with open(out_path, "rb") as handle:
        written = handle.read()
    if hashlib.sha256(written).hexdigest() != hashlib.sha256(data).hexdigest():
        fail("self-check failed: written file differs from source")

    print("wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
          % (out_path, width, height, len(data),
             hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
