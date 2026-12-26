#!/usr/bin/env python3
"""Inner Peace, Outer Fluff.

Entry for make.fun's "One Image: Dog Pretending It Never Touched the
Sofa Cushion": a golden retriever meditates in a prayer pose on the
exploded remains of a sofa cushion, eyes closed in bliss, fluff piled
around it like a lotus and balanced on its head like a cloud. It has
clearly achieved enlightenment. The cushion has achieved entropy.

Running this file validates the bundled picture against the contest
gate (whole JPEG, 1024x1024, at most 1 MiB) and delivers it to
/output/entry.png through a staging file, then reads the delivered
copy back and checks its sha256 against the source.
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(HERE, "artwork.jpg")
TARGET = "/output/entry.png"
MAX_BYTES = 1048576
EDGE = 1024


def jpeg_size(blob):
    """Read the frame dimensions out of a JPEG byte string.

    Walks the marker segments, refusing truncated or nonsensical
    segment lengths instead of wandering off the end of the file.
    """
    if len(blob) < 4 or blob[:2] != b"\xff\xd8":
        raise ValueError("artwork.jpg does not open like a JPEG")
    if blob[-2:] != b"\xff\xd9":
        raise ValueError("artwork.jpg has no end-of-image marker; truncated?")
    pos = 2
    while pos + 3 < len(blob):
        if blob[pos] != 0xFF:
            raise ValueError("JPEG segment trail lost at %d" % pos)
        marker = blob[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height = int.from_bytes(blob[pos + 5:pos + 7], "big")
            width = int.from_bytes(blob[pos + 7:pos + 9], "big")
            return width, height
        seg = int.from_bytes(blob[pos + 2:pos + 4], "big")
        if seg < 2 or pos + 2 + seg > len(blob):
            raise ValueError("JPEG segment at %d claims %d bytes" % (pos, seg))
        pos += 2 + seg
    raise ValueError("no frame header found in artwork.jpg")


def check_gate(blob):
    """Refuse anything the sealed scorer would refuse."""
    if not blob:
        raise SystemExit("artwork.jpg is empty; the dog meditated it away")
    width, height = jpeg_size(blob)
    if (width, height) != (EDGE, EDGE):
        raise SystemExit("picture is %dx%d, gate wants 1024x1024" % (width, height))
    if len(blob) > MAX_BYTES:
        raise SystemExit("picture is %d bytes, gate allows %d" % (len(blob), MAX_BYTES))
    return width, height


def deliver(blob):
    """Write via a staging file so a crash never leaves half a dog."""
    folder = os.path.dirname(TARGET)
    os.makedirs(folder, exist_ok=True)
    staging = os.path.join(folder, ".entry-staging")
    with open(staging, "wb") as out:
        out.write(blob)
        out.flush()
        os.fsync(out.fileno())
    os.replace(staging, TARGET)


def verify(blob):
    """Read the delivered copy back and compare digests."""
    with open(TARGET, "rb") as fh:
        delivered = fh.read()
    want = hashlib.sha256(blob).hexdigest()
    got = hashlib.sha256(delivered).hexdigest()
    if got != want:
        raise SystemExit("delivered copy differs from artwork.jpg")
    return got


def main():
    with open(PICTURE, "rb") as fh:
        blob = fh.read()
    width, height = check_gate(blob)
    deliver(blob)
    digest = verify(blob)
    print("entry written to %s (%dx%d, %d bytes, sha256 %s)"
          % (TARGET, width, height, len(blob), digest[:16]))
    print("the cushion is gone; the peace remains")
    return 0


if __name__ == "__main__":
    sys.exit(main())
