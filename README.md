# Portable Monitor Stand

A 3D-printable stand for portable USB-C monitors. It is two identical feet. Each foot has a slot that holds the monitor's bottom edge and leans the screen back 15°. The model is parametric Python ([build123d](https://github.com/build123d/build123d)). One command turns your monitor's measurements into STL files for your slicer.

![Side view with the monitor in the slot, and a 3D view of one foot](docs/preview.png)

The defaults fit a typical 15.6-inch portable monitor that is 9 mm thick at its bottom edge.

## Build the files

Requires [uv](https://docs.astral.sh/uv/) (`brew install uv`). uv installs Python 3.13 and the dependencies on first run.

```sh
uv sync
uv run monitor-stand --thickness 8.6     # your monitor's thickness in mm
```

The files go to `exports/`:

| File | What it is |
| --- | --- |
| `foot.stl` | One foot. Print two. |
| `fit-test.stl` | An 8 mm slice of the slot, for checking the fit first. Under 5 g of plastic. |
| `foot.step` | The foot as an exact solid, for editing in Fusion, Onshape, or FreeCAD. |
| `preview.png` | The image above, for your settings. |

The command also prints the slot width and how far the stand can be tilted before it tips over.

## Measure and fit

1. Measure the monitor's thickness with calipers, in the bottom 30 mm, where it sits in the slot. If you keep a case or cover on it, measure with it on.
2. Run `uv run monitor-stand --thickness <mm>`.
3. Print `fit-test.stl` and push it onto the monitor's bottom edge. It should slide on by hand and not wobble.
   - Too tight: rerun with `--clearance 0.7` (default 0.5).
   - Too loose: rerun with `--clearance 0.3`.
4. Print two copies of `foot.stl`. Put one foot near each end of the monitor.

## Print settings

These are suggestions. The model has not been test-printed yet.

- PLA or PETG, 0.2 mm layers, 3 walls, 15 to 20% infill.
- Print as exported, flat side down. No supports needed; the steepest overhang is the slot's front wall at the tilt angle (15°).
- Stick small rubber pads under each foot so the stand doesn't slide on the desk.

## Options

All sizes are in mm. Run `uv run monitor-stand --help` for the full list.

| Option | Default | Meaning |
| --- | --- | --- |
| `--thickness` | 9 | Monitor thickness at its bottom edge |
| `--clearance` | 0.5 | Added to the thickness to get the slot width |
| `--tilt` | 15 | Degrees the screen leans back from vertical (0 to 35) |
| `--width` | 22 | Foot width along the monitor's bottom edge |
| `--depth` | 110 | Foot length from front to back. Longer is harder to tip over. |
| `--lip-height` | 10 | Front wall of the slot. It covers this much of the bezel. |
| `--support-height` | 30 | Back wall of the slot, behind the monitor |
| `--monitor-height` | 225 | Monitor height. Only used for the tip-over estimate. |
| `--out` | `exports` | Output folder |

The tip-over estimate assumes the monitor's weight sits at half its height and ignores the feet's own weight. With the defaults, the stand stays up on a slope of up to 20° forward and 31° back. A touchscreen gets pushed backward, so for touch use increase `--depth`.

## Development

```sh
uv run pytest
```

The tests build the feet and check that:
- each part is one valid solid
- a monitor-sized block fits the slot, while a thicker block or a block at the wrong tilt does not
- the STL files are watertight and match the solid's volume
- the STEP file reads back with the same volume
- invalid settings are rejected

The geometry is in `src/monitor_stand/model.py`. After changing the default model, refresh the README image:

```sh
uv run monitor-stand && cp exports/preview.png docs/preview.png
```

Version 0.0.1.
