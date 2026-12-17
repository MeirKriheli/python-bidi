# This file is part of python-bidi
#
# python-bidi is free software: you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""Run the official Unicode bidi conformance file against an implementation.

The data lives in ``tests/data/conformance``:

* ``BidiCharacterTest.txt.gz`` - ``BidiCharacterTest.txt`` from
  https://www.unicode.org/Public/UCD/latest/ucd/ (Unicode 18.0.0), gzipped
  because it is 6.9 MB uncompressed and 392 KB compressed.
* ``BidiMirroring.txt`` - the mirroring pairs, same directory and version.
* ``expected_failures.json`` - the known failures, grouped into buckets, each
  with the issue or the documented reason behind it.

Each case is fed to an implementation's ``get_display()`` and compared with the
visual order the file expects: its reorder field applied to the input, with
rule L4 mirroring applied to every character whose resolved level is odd.

The point is not the absolute number, which is large for both implementations
and explained in the manifest. The point is that a failure outside the known
buckets, or a bucket that grows, is visible.
"""

import collections
import gzip
import json
import pathlib

DATA = pathlib.Path(__file__).parent / "data" / "conformance"
CASE_FILE = DATA / "BidiCharacterTest.txt.gz"
MIRRORING_FILE = DATA / "BidiMirroring.txt"
MANIFEST_FILE = DATA / "expected_failures.json"

# Explicit formatting characters, removed from the display by rule X9.
X9_CHARACTERS = frozenset(
    (0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069)
)

BASE_DIRECTION = {0: "L", 1: "R", 2: None}

# Failure buckets. "unexplained" is the one that must stay at zero.
EXCEPTION = "exception"
MIRRORING = "mirroring"
X9 = "x9"
UNEXPLAINED = "unexplained"


def load_mirroring(path=MIRRORING_FILE):
    """Return the set of codepoints that have a mirroring glyph."""
    mirrored = set()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.split("#")[0].strip()
            if not line:
                continue
            left, right = [field.strip() for field in line.split(";")[:2]]
            mirrored.add(int(left, 16))
            mirrored.add(int(right, 16))
    return mirrored


def load_cases(path=CASE_FILE):
    """Yield ``(codepoints, base direction, levels, reorder)`` per case."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            line = line.split("#")[0].strip()
            if not line:
                continue
            fields = [field.strip() for field in line.split(";")]
            if len(fields) < 5:
                continue
            codepoints = [int(value, 16) for value in fields[0].split()]
            # "x" marks a character removed by X9, which has no level.
            levels = [
                None if value == "x" else int(value) for value in fields[3].split()
            ]
            reorder = [int(value) for value in fields[4].split()]
            yield codepoints, int(fields[1]), levels, reorder


def expected_visual(codepoints, levels, reorder, mirrored):
    """The visual string the conformance file expects for one case."""
    out = []
    for index in reorder:
        codepoint = codepoints[index]
        level = levels[index]
        if level is not None and level % 2 == 1 and codepoint in mirrored:
            codepoint = _MIRROR_PAIRS.get(codepoint, codepoint)
        out.append(chr(codepoint))
    return "".join(out)


def load_mirror_pairs(path=MIRRORING_FILE):
    """Return ``{codepoint: mirrored codepoint}``."""
    pairs = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.split("#")[0].strip()
            if not line:
                continue
            left, right = [field.strip() for field in line.split(";")[:2]]
            pairs[int(left, 16)] = int(right, 16)
    return pairs


_MIRROR_PAIRS = load_mirror_pairs()
_MIRRORED = load_mirroring()


def classify(codepoints, failed, raised):
    """Which bucket a failure belongs to."""
    if raised:
        return EXCEPTION
    if not failed:
        return None
    if any(codepoint in _MIRRORED for codepoint in codepoints):
        return MIRRORING
    if any(codepoint in X9_CHARACTERS for codepoint in codepoints):
        return X9
    return UNEXPLAINED


def run_implementation(get_display, limit=None):
    """Run every case through ``get_display`` and count failures per bucket."""
    counts = collections.Counter()
    examples = collections.defaultdict(list)
    total = 0
    for codepoints, direction, levels, reorder in load_cases():
        total += 1
        if limit is not None and total > limit:
            break
        text = "".join(chr(codepoint) for codepoint in codepoints)
        want = expected_visual(codepoints, levels, reorder, _MIRRORED)
        raised = None
        try:
            got = get_display(text, base_dir=BASE_DIRECTION[direction])
        except Exception as error:  # noqa: BLE001 - a crash is a result here
            got, raised = None, error
        bucket = classify(codepoints, got != want, raised)
        if bucket is None:
            continue
        counts[bucket] += 1
        if len(examples[bucket]) < 3:
            examples[bucket].append((codepoints, got, want, raised))
    return counts, examples, total


def load_manifest(path=MANIFEST_FILE):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main():  # pragma: no cover - developer entry point
    """Print the bucket counts for both implementations."""
    from bidi import get_display as rust_get_display
    from bidi.algorithm import get_display as python_get_display

    manifest = load_manifest()
    for name, get_display in (
        ("python", python_get_display),
        ("rust", rust_get_display),
    ):
        counts, examples, total = run_implementation(get_display)
        print(f"{name}: {total} cases")
        declared = manifest["implementations"][name]
        for reason, count in sorted(counts.items()):
            ceiling = declared.get(reason, {}).get("ceiling", 0)
            mark = "ok" if count <= ceiling else "OVER"
            print(f"  {reason:<12} {count:>6} (declared {ceiling:>6}) {mark}")
        for reason, items in examples.items():
            if reason == UNEXPLAINED:
                for codepoints, got, want, raised in items:
                    print("  unexplained:", " ".join(f"{c:04X}" for c in codepoints))
                    print("    got ", got if raised is None else repr(raised))
                    print("    want", want)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
