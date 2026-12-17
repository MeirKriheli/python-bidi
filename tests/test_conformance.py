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

"""Conformance against the official Unicode bidi test file.

The full run is 91,707 cases per implementation and takes a couple of seconds.
Failures that are already known are declared in
``tests/data/conformance/expected_failures.json`` with a ceiling; this test
fails when a bucket grows or when a failure fits no bucket at all.
"""

import pytest

from .conformance_runner import UNEXPLAINED, load_manifest, run_implementation


def _get_display(name):
    if name == "python":
        from bidi.algorithm import get_display
    else:
        from bidi import get_display
    return get_display


@pytest.mark.parametrize("name", ["python", "rust"])
def test_known_failures_do_not_grow(name):
    counts, examples, total = run_implementation(_get_display(name))
    declared = load_manifest()["implementations"][name]

    print(f"\n{name}: {total} cases")
    for reason in sorted(set(counts) | set(declared)):
        ceiling = declared.get(reason, {}).get("ceiling", 0)
        print(f"  {reason:<12} {counts.get(reason, 0):>6} (declared {ceiling:>6})")

    grown = [
        f"{reason}: {count} cases, {declared.get(reason, {}).get('ceiling', 0)} declared"
        for reason, count in counts.items()
        if count > declared.get(reason, {}).get("ceiling", 0)
    ]
    assert not grown, "conformance failures grew: " + "; ".join(grown)

    unexplained = counts.get(UNEXPLAINED, 0)
    assert unexplained == 0, (
        f"{unexplained} failures fit no known bucket, first: "
        + ", ".join(
            " ".join(f"{codepoint:04X}" for codepoint in codepoints)
            for codepoints, _got, _want, _raised in examples[UNEXPLAINED]
        )
    )
