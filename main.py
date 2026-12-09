#!/usr/bin/env python3
"""Lazy one-liner entry writer.

This little program has exactly one job: take a single funny line
about being lazy and drop it, byte for byte, into the file the
grader reads. There is no cleverness here on purpose. The line is
kept as one plain string, the program checks it against every rule
it knows about before writing anything, and only then does it write
the file directly to its final place.

Why so many checks for one short sentence? Because the entry only
counts when it lands exactly as intended: no stray newline sneaking
in at the end, no invisible whitespace at the edges, no accidental
edit changing a word. So the script pins the length in characters,
the length in bytes, and the full SHA-256 fingerprint. If any of
those disagree, the program stops loudly instead of writing a file
that would quietly score nothing.

The output path is fixed to /output/entry.txt, which is where the
grading harness looks. The file is written straight there, in one
go, and its permissions are set to 0644 so the grader can read it.
After writing, the program reads the file back and compares what
is on disk with what it meant to write, including the permission
bits, before it dares to print OK.
"""

import hashlib
import os
import sys

# The entry itself: one sentence, kept exactly as chosen.
ENTRY = "I am not lazy — I am just running a highly optimized energy-saving mode with zero unnecessary movement."

# Pinned facts about the entry, measured by hand before this file
# was written. The dash in the middle is a multi-byte character,
# which is why the byte count is two higher than the char count.
EXPECTED_LEN = 103
EXPECTED_BYTES = 105
EXPECTED_SHA256 = "36d250341419872c6d86b068a9980a5564e31ea4f431fca7508f8497b290a7d6"

# The bounty gate: the line must be at least this long and at most
# this long, in characters. Our line sits comfortably inside it.
GATE_MIN = 1
GATE_MAX = 200

# Where the graded entry has to end up.
OUT_PATH = "/output/entry.txt"


def fail(message):
    """Complain on stderr and stop with a non-zero exit code."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def check_entry():
    """Run every sanity check on the entry before anything is written."""
    # A one-liner must stay on one line: no newlines, no carriage
    # returns hiding anywhere inside it.
    if "\n" in ENTRY or "\r" in ENTRY:
        fail("entry must not contain a newline or carriage return")

    # Nothing may dangle at either end of the sentence. A trailing
    # space would change the bytes without changing how it reads,
    # and that is exactly the kind of silent drift we want to catch.
    if ENTRY != ENTRY.strip():
        fail("entry must not have leading or trailing whitespace")

    # A one-liner that states its case should land like a finished
    # thought, so require the closing full stop as well. This is a
    # cheap extra tripwire: if the sentence ever lost its ending,
    # the program would refuse to write it instead of submitting
    # something that reads cut off.
    if not ENTRY.endswith("."):
        fail("entry must end with a full stop")

    # The gate comes first as a range check, then the exact pinned
    # length, so a mistake shows up with a clear message either way.
    if not GATE_MIN <= len(ENTRY) <= GATE_MAX:
        fail(
            f"entry length {len(ENTRY)} is outside the gate "
            f"{GATE_MIN}-{GATE_MAX} characters"
        )
    if len(ENTRY) != EXPECTED_LEN:
        fail(f"entry is {len(ENTRY)} chars, expected {EXPECTED_LEN}")

    # Encode once and reuse those exact bytes for every later check
    # and for the write itself, so there is no chance of two
    # different encodings disagreeing with each other.
    encoded = ENTRY.encode("utf-8")

    if len(encoded) != EXPECTED_BYTES:
        fail(f"entry is {len(encoded)} bytes, expected {EXPECTED_BYTES}")

    # The fingerprint is the strongest check: if even one letter
    # changed, the hash would be completely different.
    digest = hashlib.sha256(encoded).hexdigest()
    if digest != EXPECTED_SHA256:
        fail(f"entry sha256 mismatch: got {digest}")

    return encoded


def main():
    """Validate the line, write it out, then prove the disk agrees."""
    encoded = check_entry()

    # Make sure the destination folder exists, then write the bytes
    # directly to their final path. No temporary file, no rename
    # step: the write goes straight where the grader will look.
    parent = os.path.dirname(OUT_PATH)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(OUT_PATH, "wb") as handle:
        handle.write(encoded)

    # The grader reads this file as a normal user, so give it the
    # standard readable permissions and nothing more exotic.
    os.chmod(OUT_PATH, 0o644)

    # Read the file back and compare it with what we meant to write.
    # This catches a short write, a stray newline added by some
    # other layer, or any other surprise on disk.
    with open(OUT_PATH, "rb") as handle:
        on_disk = handle.read()
    if on_disk != encoded:
        fail("verification failed: file contents differ from the entry")
    if hashlib.sha256(on_disk).hexdigest() != EXPECTED_SHA256:
        fail("verification failed: file sha256 differs from the entry")

    # Permissions are part of the deal too, so check the mode bits
    # on disk rather than trusting that the chmod call worked.
    mode = os.stat(OUT_PATH).st_mode & 0o777
    if mode != 0o644:
        fail(f"verification failed: file mode is {oct(mode)}, expected 0o644")

    print(f"OK: wrote {len(ENTRY)} chars / {len(encoded)} bytes to {OUT_PATH}")


if __name__ == "__main__":
    main()
