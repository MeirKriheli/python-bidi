Changelog
==========

.. :changelog:

Unreleased
----------

* Rust implementation: omit explicit embedding and override controls (LRE, RLE, LRO, RLO and PDF) from ``get_display()`` output. Preserve boundary neutrals, including ZWJ, ZWNJ and soft hyphen.

0.7.0
-----

Backwards incompatible changes!

* Dropped Python 3.10 support; it is end-of-life and the patched development dependencies require Python 3.11+.
* Rust implementation: apply UAX #9 Rule L4 (mirroring) for characters in RTL runs, matching the Python implementation.
* Rust and Python implementations: apply UAX #9 Rule L3 to keep combining marks attached to their base character when reordering RTL runs.
* Added PyPy 8 wheels: PyPy 8.0 (Python 3.11/3.12, ``pp80``) and PyPy 8.1 (Python 3.12, ``pp81``) on Linux x86_64/i686, macOS x86_64/ARM64, and Windows x64.
* Added Windows ARM64 wheels for CPython 3.11–3.15.
* CI: Build macOS ARM64 wheels on macOS 15, replacing the unsupported macOS 14 runner.
* CI: Build Linux x86 wheels on manylinux_2_28 using Ubuntu 24.04 (avoiding Ubuntu 26.04's Docker seccomp issue for i386 containers), and disable fail-fast for Linux builds so one architecture failure does not cancel the rest.
* Updated development dependencies to address security advisories.
* CI: Publish releases with PyPI Trusted Publishing and PEP 740 attestations, attach checksums/SBOMs/source metadata to GitHub Releases, pin build tooling and actions, and verify the third-party notice against Cargo.lock.
* CI: Updated GitHub Actions to Node.js 24-compatible releases and added Dependabot updates for GitHub Actions.
* Refreshed locked development dependencies and transitive Rust crates.

0.6.12
------

* Added standard and free-threaded Python 3.15 wheel support.
* Bumped PyO3 to 0.30.0.
* Addressed security vulnerabilities in development dependencies; Python 3.9 support was dropped because the patched dependencies require Python 3.10+.

0.6.11
------

* Bump pyo3 to 0.29.0, drop unsupported 3.13t [Damian Dimmich]

0.6.10
------

* CI: Windows wheel job builds standard cp313/cp314 wheels reliably by running maturin twice (standard Python first, then 3.13t/3.14t), working around ``win_amd64`` picking only free-threaded 3.13/3.14 when all interpreters share ``PATH`` [Meir Kriheli]

0.6.9
-----

* Rust extension declares ``gil_used = false`` so it runs under free-threaded (no-GIL) Python [Meir Kriheli]
* Added concurrent stress test for ``get_display`` under free-threaded builds [Meir Kriheli]
* CI: optional cp313t/cp314t wheel builds when setup-python provides those interpreters; free-threaded test job prefers 3.14t with 3.13t fallback [Meir Kriheli]
* CI: Intel macOS wheels now built on macOS 15 (replacing macOS 13) [Meir Kriheli]
* Use ``uv`` for nox virtualenvs; add ``uv.lock`` and document uv-based dev setup in README and CONTRIBUTING [Meir Kriheli]
* Set ``requires-python = ">=3.9"`` explicitly in ``pyproject.toml`` [Meir Kriheli]

0.6.8
-----

* Added missing 3.14 build for Linux (Jonathan Duncan)

0.6.7
-----

* Added generate-import-lib for windows [Meir Kriheli]
* Removed pypy3.9 and pypy3.10 from build, removed by pyo3 [Meir Kriheli]
* Added 3.14 and pypy3.11 to targets [Meir Kriheli]
* Bumped pyo3 to 0.27.1 [Meir Kriheli]


0.6.6
-----

* Upgraded to macos-13 runner (as 12 is not available anymore).


0.6.5
-----

* Revert "Added pypy3.11 to build"


0.6.4
-----

* Added pypy3.11 to build
* Removed pypy3.8 from build, not suppurted
* Bumped pyo3 to 0.23.3, drops pypy3.7 and pypy3.8
* Bumped unicode-bidi to 0.3.18  closes #28


0.6.3
-----

* Updated pyo3 to 0.22.4
* Python 3.13 wheels are finally working

0.6.2
-----

* Added check-latest to the build

0.6.1
-----

* Bumped to build Python 3.13 wheels

0.6.0
-----

* Added implemention selection (Python or Rust) to pybidi cli,
  respecting backward comapt
* Restored older algorithm, supports both implementations closes #25
* Modernize and simplify Python code (Thanks Christian Clauss)

0.5.2
-----

* Added get_base_level backward compat
* docstring cleanup

0.5.1
-------

* Added compat for older import, closes #23
* Updated copyrights


0.5.0
-----

Backwards incompatible changes!

* Switched to using Rust based unicode-bidi using PyO3
* Dropped Python < 3.9 support
* Removed "upper_is_rtl"
* Import of ``get_display`` changed to ``from bidi import get_display``


0.4.2
-----

* Type Fixes, thanks jwilk


0.4.1
-----

* Merged Fix for mixed RTL and numbers, Thanks Just van Rossum

0.4.0
-----

* Move to cookiecutter template
* Python 3 support (py2.6, 2.7, 3.3, 3.4 and pypy)
* Better docs
* Travis integration
* Tox tests
* PEP8 cleanup

0.3.4
------

* Remove extra newline in console script output

0.3.3
------

* Implement overriding base paragraph direction
* Allow overriding base direction in pybidi console script
* Fix returning display in same encoding

0.3.2
------

* Test for surrogate pairs
* Fix indentation in documentations
* Specify license in setup.py

0.3.1
-----

* Added missing description
* docs/INSTALL.rst

0.3
---

* Apply bidi mirroring
* Move to back function based implementation

0.2
---

* Move the algorithm to a class based implementation

0.1
---

* Initial release
