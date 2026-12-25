# Tech and commands

- Python 3.13 managed by uv (`.python-version`, `uv.lock`). build123d 0.15 (OpenCascade B-rep) for geometry, matplotlib for the preview image, pytest for tests.
- Run Python only through `uv run`. `/usr/bin/python3` is an Xcode shim and fails while the Xcode license is unaccepted.
- Units are millimetres. X runs along the monitor's bottom edge, Y from front to back (the screen faces -Y), Z up. Parts sit on Z = 0 in print orientation.

Commands from the repo root:
- `uv sync` installs dependencies.
- `uv run monitor-stand [--thickness 8.6 ...]` writes `foot.stl`, `foot.step`, `fit-test.stl`, and `preview.png` to `exports/`.
- `uv run pytest` runs the tests.
- `uvx ruff check --line-length 120 src tests` lints.

Conventions:
- Every dimension comes from `StandParams`. Give new parameters a validated range in `__post_init__`, limited to values the tests have built.
- Geometry changes need tests showing the parts are single valid solids, the STL is watertight, and a monitor-sized block still fits the slot.
- After a geometry change, look at `exports/preview.png`. Refresh `docs/preview.png` when the default model changes.
- `exports/` is build output and is not committed.
- Run the tests before declaring a change done. Printing is manual: report print results as unverified unless the owner confirms them.
- Work for a version goes on a `Version_x.y.z` branch cut from `main`. Commit subjects are imperative and under 72 characters.
