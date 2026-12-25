import math

import pytest
from build123d import Align, Box, Part, Pos, Rot

from monitor_stand.model import FIT_TEST_WIDTH, StandParams, build_fit_test, build_foot, layout, stability

DEFAULTS = StandParams()


@pytest.fixture(scope="module")
def foot() -> Part:
    return build_foot(DEFAULTS)


def monitor_slab(p: StandParams, thickness: float, lift: float = 0.0, extra_tilt: float = 0.0) -> Part:
    """A block standing in for the monitor's bottom edge, centred on the slot floor.

    ``lift`` raises it off the floor along the slot. ``extra_tilt`` leans it
    further back (positive) or forward (negative) than the slot, in degrees.
    """
    lay = layout(p)
    y = lay.floor_center[0] + lift * lay.up[0]
    z = lay.floor_center[1] + lift * lay.up[1]
    block = Box(p.width + 10, thickness, p.support_height + 20, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return Pos(0, y, z) * Rot(X=-(p.tilt + extra_tilt)) * block


def overlap(a: Part, b: Part) -> float:
    return (a & b).volume


def test_foot_is_one_valid_solid(foot):
    assert foot.is_valid
    assert len(foot.solids()) == 1
    assert foot.volume == pytest.approx(41_940, rel=0.01)


def test_foot_sits_on_the_bed_and_fits_a_small_printer(foot):
    box = foot.bounding_box()
    assert box.min.Z == pytest.approx(0, abs=1e-6)
    assert box.size.X == pytest.approx(DEFAULTS.width, abs=1e-3)
    assert box.size.Y == pytest.approx(DEFAULTS.depth, abs=1e-3)
    assert 30 < box.size.Z < 34
    assert max(box.size.X, box.size.Y, box.size.Z) < 180


def test_monitor_fits_in_the_slot(foot):
    assert overlap(foot, monitor_slab(DEFAULTS, DEFAULTS.monitor_thickness)) == pytest.approx(0, abs=1e-6)


def test_slot_is_no_wider_than_thickness_plus_clearance(foot):
    assert overlap(foot, monitor_slab(DEFAULTS, DEFAULTS.slot_width + 0.2)) > 1


@pytest.mark.parametrize("extra_tilt", [-3, 3])
def test_slot_leans_back_by_the_tilt(foot, extra_tilt):
    assert overlap(foot, monitor_slab(DEFAULTS, DEFAULTS.monitor_thickness, lift=1)) == pytest.approx(0, abs=1e-6)
    leaning = monitor_slab(DEFAULTS, DEFAULTS.monitor_thickness, lift=1, extra_tilt=extra_tilt)
    assert overlap(foot, leaning) > 1


def test_slot_floor_is_perpendicular_and_keeps_material_below(foot):
    lay = layout(DEFAULTS)
    (fy, fz), (by, bz) = lay.floor_front, lay.floor_back
    assert (by - fy) * lay.up[0] + (bz - fz) * lay.up[1] == pytest.approx(0, abs=1e-9)
    assert bz == pytest.approx(DEFAULTS.floor)
    assert foot.is_inside((0, by, DEFAULTS.floor - 0.1))
    above_floor = (lay.floor_center[0] + 0.5 * lay.up[0], lay.floor_center[1] + 0.5 * lay.up[1])
    assert not foot.is_inside((0, *above_floor))


def test_default_stand_is_hard_to_tip_over():
    s = stability(DEFAULTS)
    assert s.front_margin > 35
    assert s.back_margin > 60
    assert s.front_tip_angle > 18
    assert s.back_tip_angle > 28


def test_upright_monitor_matches_a_hand_calculation():
    # With no tilt the slot floor runs from y = 6 (lip thickness) to y = 15.5 at z = 4,
    # so the monitor's centre of mass is at y = 10.75, z = 4 + 225 / 2.
    s = stability(StandParams(tilt=0))
    assert s.center_of_mass == pytest.approx((10.75, 116.5))
    assert s.front_margin == pytest.approx(10.75)
    assert s.back_margin == pytest.approx(99.25)
    assert s.front_tip_angle == pytest.approx(math.degrees(math.atan(10.75 / 116.5)))


@pytest.mark.parametrize(
    "changes",
    [
        {"monitor_thickness": 4.0, "tilt": 0.0},
        {"monitor_thickness": 15.0, "tilt": 30.0, "depth": 140.0},
        {"monitor_thickness": 6.5, "clearance": 0.0, "width": 12.0},
        {"tilt": 25.0, "lip_height": 15.0, "support_height": 45.0, "depth": 150.0},
        {"width": 40.0, "edge_radius": 0.0},
    ],
)
def test_other_settings_build_valid_feet_that_fit(changes):
    p = StandParams(**changes)
    part = build_foot(p)
    assert part.is_valid
    assert len(part.solids()) == 1
    assert overlap(part, monitor_slab(p, p.monitor_thickness)) == pytest.approx(0, abs=1e-6)


def test_fit_test_is_a_small_slice_with_the_same_slot(foot):
    piece = build_fit_test(DEFAULTS)
    box = piece.bounding_box()
    assert piece.is_valid
    assert len(piece.solids()) == 1
    assert box.size.X == pytest.approx(FIT_TEST_WIDTH, abs=1e-3)
    assert box.size.Y < 35
    assert piece.volume < foot.volume / 8
    narrow = StandParams(width=FIT_TEST_WIDTH)
    assert overlap(piece, monitor_slab(narrow, narrow.monitor_thickness)) == pytest.approx(0, abs=1e-6)
    assert overlap(piece, monitor_slab(narrow, narrow.slot_width + 0.2)) > 0.5


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"monitor_thickness": 1.0}, "monitor_thickness"),
        ({"clearance": -0.1}, "clearance"),
        ({"tilt": 40.0}, "tilt"),
        ({"support_height": 8.0}, "support_height"),
        ({"depth": 40.0}, "depth must be at least"),
        ({"tail_height": 15.0, "lip_height": 5.0, "support_height": 10.0}, "below the top of the back support"),
        ({"edge_radius": 1.5}, "edge_radius"),
        ({"tilt": 35.0, "depth": 60.0}, r"would tip backward: depth must be more than \d+ mm"),
    ],
)
def test_rejects_settings_that_cannot_work(changes, message):
    with pytest.raises(ValueError, match=message):
        StandParams(**changes)
