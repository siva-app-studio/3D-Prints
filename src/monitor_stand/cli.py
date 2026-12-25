"""Command line entry point: ``monitor-stand``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .export import export_all
from .model import StandParams, build_foot, stability

LOW_TIP_ANGLE = 12.0
"""Warn when the stand tips over on a slope gentler than this, in degrees."""


def main(argv: list[str] | None = None) -> int:
    d = StandParams()
    parser = argparse.ArgumentParser(
        prog="monitor-stand",
        description="Build the printable files for a portable monitor stand. Sizes are in mm.",
    )
    parser.add_argument("--thickness", type=float, default=d.monitor_thickness,
                        help="monitor thickness at its bottom edge (default %(default)s)")
    parser.add_argument("--clearance", type=float, default=d.clearance,
                        help="added to the thickness to get the slot width (default %(default)s)")
    parser.add_argument("--tilt", type=float, default=d.tilt,
                        help="degrees the screen leans back from vertical (default %(default)s)")
    parser.add_argument("--width", type=float, default=d.width,
                        help="foot width along the monitor's bottom edge (default %(default)s)")
    parser.add_argument("--depth", type=float, default=d.depth,
                        help="foot length from front to back (default %(default)s)")
    parser.add_argument("--lip-height", type=float, default=d.lip_height,
                        help="front wall of the slot, measured along the slot (default %(default)s)")
    parser.add_argument("--support-height", type=float, default=d.support_height,
                        help="back wall of the slot, measured along the slot (default %(default)s)")
    parser.add_argument("--monitor-height", type=float, default=d.monitor_height,
                        help="monitor body height, for the stability estimate (default %(default)s)")
    parser.add_argument("--out", type=Path, default=Path("exports"),
                        help="output folder (default %(default)s)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    try:
        params = StandParams(
            monitor_thickness=args.thickness,
            clearance=args.clearance,
            tilt=args.tilt,
            width=args.width,
            depth=args.depth,
            lip_height=args.lip_height,
            support_height=args.support_height,
            monitor_height=args.monitor_height,
        )
    except ValueError as err:
        parser.error(str(err))

    foot = build_foot(params)
    files = export_all(params, args.out, foot)
    size = foot.bounding_box().size
    s = stability(params)

    print(f"Slot {params.slot_width:.2f} mm wide, leaning back {params.tilt:g}°")
    print(f"Foot {size.X:.0f} x {size.Y:.0f} x {size.Z:.0f} mm, {foot.volume / 1000:.1f} cm³ solid. Print 2.")
    print(f"Stands on slopes up to {s.front_tip_angle:.0f}° forward and {s.back_tip_angle:.0f}° back")
    for path in files.values():
        print(f"  wrote {path}")
    # Leaning the screen back moves its weight away from the front edge; a
    # longer foot moves the back edge away from the weight.
    if s.front_tip_angle < LOW_TIP_ANGLE:
        print("Warning: the stand tips forward easily with these settings. Increase --tilt.", file=sys.stderr)
    if s.back_tip_angle < LOW_TIP_ANGLE:
        print("Warning: the stand tips backward easily with these settings. Increase --depth.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
