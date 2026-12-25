"""PNG preview: a side view with the monitor in the slot, and a shaded 3D view."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from build123d import Part
from matplotlib.figure import Figure
from matplotlib.patches import Arc, Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from .model import StandParams, build_profile, layout, stability

PLASTIC = np.array([0.95, 0.55, 0.15])
MONITOR_SHOWN = 70.0
"""How much of the monitor to draw in the side view, in mm."""


def render_preview(p: StandParams, foot: Part, path: Path) -> None:
    # A bare Figure renders with Agg and leaves pyplot's global state alone.
    fig = Figure(figsize=(12, 5.2), dpi=110)
    _side_view(fig.add_subplot(1, 2, 1), p)
    _shaded_view(fig.add_subplot(1, 2, 2, projection="3d"), foot)
    fig.suptitle(
        f"Portable monitor stand · slot {p.slot_width:.1f} mm · tilt {p.tilt:g}° · print 2 feet",
        fontsize=13,
    )
    fig.tight_layout()
    fig.savefig(path)


def _side_view(ax, p: StandParams) -> None:
    lay = layout(p)
    wire = build_profile(p).faces()[0].outer_wire()
    outline = [(v.Y, v.Z) for v in wire.positions(deflection=0.02)]
    ax.add_patch(Polygon(outline, closed=True, facecolor=PLASTIC, edgecolor="#7a3d00", linewidth=1.2))

    # The monitor's bottom edge, resting on the middle of the slot floor.
    half = p.monitor_thickness / 2
    (cy, cz), (uy, uz), (ay, az) = lay.floor_center, lay.up, lay.across
    corners = [
        (cy - half * ay + MONITOR_SHOWN * uy, cz - half * az + MONITOR_SHOWN * uz),
        (cy - half * ay, cz - half * az),
        (cy + half * ay, cz + half * az),
        (cy + half * ay + MONITOR_SHOWN * uy, cz + half * az + MONITOR_SHOWN * uz),
    ]
    ax.add_patch(Polygon(corners, closed=False, facecolor="#c9d3df", edgecolor="#3b4a5a", linewidth=1.2))
    label_at = MONITOR_SHOWN * 0.85
    ax.text(
        cy - (half + 2.5) * ay + label_at * uy,
        cz - (half + 2.5) * az + label_at * uz,
        "screen",
        rotation=90 - p.tilt,
        ha="right",
        va="center",
        color="#3b4a5a",
    )

    # Tilt from vertical, marked behind the monitor.
    reach = 45.0
    ax.plot([cy, cy], [cz, cz + reach], linestyle="--", color="#888", linewidth=0.8)
    ax.add_patch(Arc((cy, cz), 2 * reach * 0.8, 2 * reach * 0.8, theta1=90 - p.tilt, theta2=90, color="#555"))
    ax.text(cy + reach * 0.8 * math.sin(math.radians(p.tilt)) + 2, cz + reach * 0.8, f"{p.tilt:g}°", color="#333")

    s = stability(p)
    ax.set_title(
        f"Side view · stands on slopes up to {s.front_tip_angle:.0f}° forward, "
        f"{s.back_tip_angle:.0f}° back",
        fontsize=10,
    )
    ax.set_aspect("equal")
    ax.set_xlim(-8, p.depth + 8)
    ax.set_ylim(-4, max(lay.support_top[1], cz + MONITOR_SHOWN * uz) + 6)
    ax.set_xlabel("front → back (mm)")
    ax.set_ylabel("height (mm)")
    ax.grid(True, linewidth=0.3)


ELEVATION, AZIMUTH = 24.0, -35.0
"""Camera angles for the 3D view, in degrees."""
MAX_FACET = 6.0
"""Facets longer than this (mm) are split so matplotlib draws them in the right order."""


def _shaded_view(ax, foot: Part) -> None:
    vertices, triangles = foot.tessellate(0.05, 0.2)
    points = np.array([tuple(v) for v in vertices])
    faces = _split_long_facets(points[np.array(triangles)])

    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    keep = lengths > 1e-9
    faces, normals = faces[keep], normals[keep] / lengths[keep, None]

    # matplotlib sorts facets by depth one at a time, which goes wrong for a
    # closed solid. Drop the facets that face away from the camera.
    el, az = math.radians(ELEVATION), math.radians(AZIMUTH)
    camera = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    facing = normals @ camera > 0
    faces, normals = faces[facing], normals[facing]

    light = np.array([0.5, -0.6, 0.8]) / math.sqrt(0.5**2 + 0.6**2 + 0.8**2)
    brightness = 0.35 + 0.65 * np.clip(normals @ light, 0, 1)
    colors = np.clip(brightness[:, None] * PLASTIC, 0, 1)

    # Edges in the face colour hide the hairline seams between facets.
    ax.add_collection3d(Poly3DCollection(faces, facecolors=colors, edgecolors=colors, linewidths=0.6))
    low, high = points.min(axis=0), points.max(axis=0)
    ax.set_xlim(low[0], high[0])
    ax.set_ylim(low[1], high[1])
    ax.set_zlim(low[2], high[2])
    ax.set_box_aspect(high - low)
    ax.set_proj_type("ortho")
    ax.view_init(elev=ELEVATION, azim=AZIMUTH)
    ax.set_axis_off()
    ax.set_title("One foot (bottom down, as printed)", fontsize=10)


def _split_long_facets(faces: np.ndarray) -> np.ndarray:
    """Split each triangle at its edge midpoints until no edge is longer than MAX_FACET."""
    done = []
    while len(faces):
        edges = np.stack([faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 1], faces[:, 0] - faces[:, 2]], axis=1)
        long = np.linalg.norm(edges, axis=2).max(axis=1) > MAX_FACET
        done.append(faces[~long])
        a, b, c = faces[long, 0], faces[long, 1], faces[long, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        faces = np.concatenate([
            np.stack([a, ab, ca], axis=1),
            np.stack([ab, b, bc], axis=1),
            np.stack([ca, bc, c], axis=1),
            np.stack([ab, bc, ca], axis=1),
        ])
    return np.concatenate(done)
