"""Cutest Dog Picture Showdown - fix entry program (program/v1).

Ships one fresh AI-generated picture (dog.jpg: corgi puppy laughing
in a yellow teacup) and copies it, unchanged, to the output
directory as entry.png after checking it against the bounty gate.
Deterministic, standard library only, no network, no randomness.

Gate (from the bounty RULES.txt):
  - a whole PNG or JPEG
  - at most 1,048,576 bytes
  - at most 1024 x 1024 pixels
"""

import hashlib
import os
import struct
import sys

SOURCE = "dog.jpg"
DEST = "entry.png"
SIZE_LIMIT = 1_048_576
DIM_LIMIT = 1024


def die(reason):
    print("error: " + reason, file=sys.stderr)
    sys.exit(1)


def jpeg_size(blob):
    """Scan JPEG markers for the first start-of-frame; return (w, h)."""
    if blob[:2] != b"\xff\xd8":
        die("not a JPEG: missing SOI marker")
    i = 2
    while i + 9 <= len(blob):
        if blob[i] != 0xFF:
            die("corrupt JPEG: expected marker at offset %d" % i)
        code = blob[i + 1]
        if code in (0xD9, 0xDA):  # EOI, or SOS: no SOF can follow
            break
        seg_len = struct.unpack(">H", blob[i + 2:i + 4])[0]
        if seg_len < 2 or i + 2 + seg_len > len(blob):
            die("corrupt JPEG: bad segment length")
        if 0xC0 <= code <= 0xCF and code not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", blob[i + 5:i + 9])
            return w, h
        i += 2 + seg_len
    die("corrupt JPEG: no start-of-frame marker found")


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, SOURCE), "rb") as fh:
        blob = fh.read()

    if len(blob) > SIZE_LIMIT:
        die("image is %d bytes, over the 1 MiB gate" % len(blob))
    if blob[:3] != b"\xff\xd8\xff":
        die("image is not a JPEG (bad magic bytes)")

    w, h = jpeg_size(blob)
    if w > DIM_LIMIT or h > DIM_LIMIT:
        die("image is %dx%d, over the 1024x1024 gate" % (w, h))

    # An env var set to an empty string counts as unset, not "here".
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, DEST)

    tmp = dest + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(blob)
    os.replace(tmp, dest)

    with open(dest, "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() != hashlib.sha256(blob).hexdigest():
            die("self-check failed: written file differs from source")

    print("wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
          % (dest, w, h, len(blob), hashlib.sha256(blob).hexdigest()))


if __name__ == "__main__":
    main()
