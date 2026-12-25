"""Geometry of the stand foot.

Units are millimetres. X runs along the monitor's bottom edge (the foot's
width), Y runs from front to back (the screen faces -Y), and Z points up.
The foot prints on its flat bottom at Z = 0 and needs no supports.

The foot is a side profile (Y-Z) extruded along X. Going round the profile
from the front: the toe, the flat bottom, the short back end (tail), a long
slope up to the top of the back support, down the slot's back wall, across
the slot floor, up the slot's front wall, over the front lip, and down the
front face to the toe. The slot and the front face lean back by ``tilt``
degrees. The slot floor is perpendicular to the slot, so the monitor's
bottom edge sits flat on it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from build123d import Axis, Box, Part, Plane, Polygon, Pos, Sketch, extrude, fillet

Point = tuple[float, float]
"""A point in the side profile, as (y, z)."""

# Corner rounding in the side profile.
SUPPORT_RADIUS = 3.0
"""Top of the back wall. The monitor's back rests against this round."""
TAIL_RADIUS = 3.0
LIP_RADIUS = 2.0
ENTRY_RADIUS = 1.5
"""Top of the front wall, so the monitor slides in without catching."""
CORNER_RADII = (SUPPORT_RADIUS, TAIL_RADIUS, LIP_RADIUS, ENTRY_RADIUS)
EDGE_RADIUS_GAP = 0.25
"""The side rounding must stay this much below every profile corner radius.
At equal radii the rounding collapses to a point and the mesh gets zero-area
triangles."""
FIT_TEST_WIDTH = 8.0
"""Width of the fit-test slice. Also the narrowest foot allowed."""


@dataclass(frozen=True)
class StandParams:
    """Inputs for one stand foot. Print two feet per monitor."""

    monitor_thickness: float = 9.0
    """Thickness of the monitor's bottom edge, where it sits in the slot."""
    clearance: float = 0.5
    """Added to the monitor thickness to get the slot width."""
    tilt: float = 15.0
    """How far the screen leans back from vertical, in degrees."""
    lip_height: float = 10.0
    """Length of the slot's front wall, measured along the slot."""
    support_height: float = 30.0
    """Length of the slot's back wall, measured along the slot."""
    depth: float = 110.0
    """Foot length from front to back."""
    width: float = 22.0
    """Foot width along the monitor's bottom edge."""
    floor: float = 4.0
    """Thinnest material under the slot."""
    lip_thickness: float = 6.0
    """Thickness of the front lip, measured across the slot."""
    tail_height: float = 5.0
    """Height of the back end of the foot."""
    monitor_height: float = 225.0
    """Height of the monitor body. Used only for the stability estimate."""
    edge_radius: float = 1.0
    """Rounding on the two side outlines."""

    def __post_init__(self) -> None:
        _check_range("monitor_thickness", self.monitor_thickness, 3, 25)
        _check_range("clearance", self.clearance, 0, 2)
        # Up to 35° the slot's front wall overhangs less than 45°, so it prints without supports.
        _check_range("tilt", self.tilt, 0, 35)
        _check_range("lip_height", self.lip_height, 5, 30)
        _check_range("support_height", self.support_height, self.lip_height, 60)
        _check_range("width", self.width, FIT_TEST_WIDTH, 60)
        _check_range("floor", self.floor, 2, 10)
        _check_range("lip_thickness", self.lip_thickness, 4, 15)
        _check_range("tail_height", self.tail_height, 4, 15)
        _check_range("monitor_height", self.monitor_height, 100, 450)
        max_edge = min(self.width / 4, self.tail_height / 4, min(CORNER_RADII) - EDGE_RADIUS_GAP)
        _check_range("edge_radius", self.edge_radius, 0, max_edge)

        top = layout(self).support_top
        min_depth = math.ceil(top[0] + 2 * SUPPORT_RADIUS + 10)
        if self.depth < min_depth:
            raise ValueError(f"depth must be at least {min_depth} mm for these settings, got {self.depth:g}")
        if self.depth > 250:
            raise ValueError(f"depth must be at most 250 mm, got {self.depth:g}")
        if top[1] < self.tail_height + 5:
            raise ValueError("tail_height must be at least 5 mm below the top of the back support")
        com_y = stability(self).center_of_mass[0]
        if self.depth <= com_y:
            raise ValueError(
                f"the monitor would tip backward: depth must be more than {math.ceil(com_y)} mm for these settings"
            )

    @property
    def slot_width(self) -> float:
        return self.monitor_thickness + self.clearance


@dataclass(frozen=True)
class Layout:
    """Key points of the side profile, as (y, z)."""

    up: Point
    """Unit vector pointing up the slot."""
    across: Point
    """Unit vector across the slot, from the front wall to the back wall."""
    toe: Point
    back: Point
    tail_top: Point
    support_top: Point
    floor_back: Point
    floor_front: Point
    lip_inner: Point
    lip_front: Point

    @property
    def floor_center(self) -> Point:
        """Where the middle of the monitor's bottom edge sits."""
        return _mid(self.floor_front, self.floor_back)

    def outline(self) -> list[Point]:
        """The profile polygon, counter-clockwise when viewed from +X."""
        return [
            self.toe,
            self.back,
            self.tail_top,
            self.support_top,
            self.floor_back,
            self.floor_front,
            self.lip_inner,
            self.lip_front,
        ]


def layout(p: StandParams) -> Layout:
    t = math.radians(p.tilt)
    up = (math.sin(t), math.cos(t))
    across = (math.cos(t), -math.sin(t))
    w = p.slot_width

    # The front face is parallel to the slot and passes through the toe at the
    # origin. The floor's back corner is its lowest point and sits `floor` above Z = 0.
    s = (p.floor + (w + p.lip_thickness) * math.sin(t)) / math.cos(t)
    floor_front = _add(_scale(up, s), _scale(across, p.lip_thickness))
    floor_back = _add(floor_front, _scale(across, w))

    lip_inner = _add(floor_front, _scale(up, p.lip_height))
    lip_front = (lip_inner[1] * math.tan(t), lip_inner[1])
    support_top = _add(floor_back, _scale(up, p.support_height))

    return Layout(
        up=up,
        across=across,
        toe=(0.0, 0.0),
        back=(p.depth, 0.0),
        tail_top=(p.depth, p.tail_height),
        support_top=support_top,
        floor_back=floor_back,
        floor_front=floor_front,
        lip_inner=lip_inner,
        lip_front=lip_front,
    )


def build_profile(p: StandParams) -> Sketch:
    """The rounded side profile, in the Y-Z plane at X = 0."""
    lay = layout(p)
    profile = Plane.YZ * Polygon(*lay.outline())
    for corner, radius in (
        (lay.tail_top, TAIL_RADIUS),
        (lay.support_top, SUPPORT_RADIUS),
        (lay.lip_inner, ENTRY_RADIUS),
        (lay.lip_front, LIP_RADIUS),
    ):
        target = (0, *corner)
        vertex = min(profile.vertices(), key=lambda v: (v.center() - target).length)
        profile = fillet(vertex, radius)
    return profile


def build_foot(p: StandParams) -> Part:
    """One foot, centred on X = 0, sitting on Z = 0."""
    foot = extrude(build_profile(p), amount=p.width / 2, both=True)
    if p.edge_radius > 0:
        sides = foot.faces().filter_by(Axis.X).edges()
        foot = fillet([e for e in sides if e.center().Z > 1e-6], p.edge_radius)
    return foot


def build_fit_test(p: StandParams) -> Part:
    """A narrow slice of the slot, for checking the fit before printing the feet."""
    narrow = replace(p, width=FIT_TEST_WIDTH)
    lay = layout(narrow)
    keep = lay.support_top[0] + SUPPORT_RADIUS + 3
    crop = Pos(0, keep / 2 - 1, 0) * Box(FIT_TEST_WIDTH + 2, keep + 2, 2 * lay.support_top[1])
    return build_foot(narrow) & crop


@dataclass(frozen=True)
class Stability:
    """Static stability of a monitor resting in two feet. Ignores the feet's weight."""

    center_of_mass: Point
    """Monitor centre of mass in the side profile, as (y, z)."""
    front_margin: float
    """Horizontal distance from the centre of mass to the front edge."""
    back_margin: float
    """Horizontal distance from the centre of mass to the back edge."""

    @property
    def front_tip_angle(self) -> float:
        """Degrees the desk can tilt forward before the stand tips over."""
        return math.degrees(math.atan2(self.front_margin, self.center_of_mass[1]))

    @property
    def back_tip_angle(self) -> float:
        """Degrees the desk can tilt back before the stand tips over."""
        return math.degrees(math.atan2(self.back_margin, self.center_of_mass[1]))


def stability(p: StandParams) -> Stability:
    lay = layout(p)
    com = _add(lay.floor_center, _scale(lay.up, p.monitor_height / 2))
    return Stability(center_of_mass=com, front_margin=com[0] - lay.toe[0], back_margin=lay.back[0] - com[0])


def _check_range(name: str, value: float, low: float, high: float) -> None:
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}, got {value:g}")


def _add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def _scale(a: Point, k: float) -> Point:
    return (a[0] * k, a[1] * k)


def _mid(a: Point, b: Point) -> Point:
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
