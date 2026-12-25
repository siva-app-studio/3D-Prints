"""Write the printable files and the preview image."""

from __future__ import annotations

from pathlib import Path

from build123d import Part, export_step, export_stl

from .model import StandParams, build_fit_test, build_foot
from .preview import render_preview

STL_TOLERANCE = 0.01
"""Largest gap between the mesh and the true surface, in mm."""
STL_ANGULAR_TOLERANCE = 0.1
"""Largest angle between neighbouring mesh facets on curves, in radians."""


def export_all(p: StandParams, out_dir: Path, foot: Part | None = None) -> dict[str, Path]:
    """Write the foot, the fit test, and the preview to ``out_dir``.

    Pass ``foot`` to reuse a foot already built from ``p``.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    foot = foot if foot is not None else build_foot(p)
    files = {
        "foot.stl": out_dir / "foot.stl",
        "foot.step": out_dir / "foot.step",
        "fit-test.stl": out_dir / "fit-test.stl",
        "preview.png": out_dir / "preview.png",
    }
    _write_stl(foot, files["foot.stl"])
    if not export_step(foot, files["foot.step"]):
        raise RuntimeError(f"could not write {files['foot.step']}")
    _write_stl(build_fit_test(p), files["fit-test.stl"])
    render_preview(p, foot, files["preview.png"])
    return files


def _write_stl(part: Part, path: Path) -> None:
    if not export_stl(part, path, tolerance=STL_TOLERANCE, angular_tolerance=STL_ANGULAR_TOLERANCE):
        raise RuntimeError(f"could not write {path}")
