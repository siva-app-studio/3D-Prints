from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from build123d import import_step

from monitor_stand.cli import main
from monitor_stand.export import export_all
from monitor_stand.model import StandParams, build_fit_test, build_foot

STL_RECORD = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attributes", "<u2")])


@pytest.fixture(scope="module")
def exported(tmp_path_factory) -> dict[str, Path]:
    return export_all(StandParams(), tmp_path_factory.mktemp("exports"))


def read_binary_stl(path: Path) -> np.ndarray:
    data = path.read_bytes()
    count = int(np.frombuffer(data, dtype="<u4", count=1, offset=80)[0])
    assert len(data) == 84 + count * STL_RECORD.itemsize
    return np.frombuffer(data, dtype=STL_RECORD, count=count, offset=84)["vertices"].astype(float)


def assert_closed_and_outward(triangles: np.ndarray, expected_volume: float) -> None:
    """Every edge is shared by exactly two triangles that wind in opposite directions."""
    _, ids = np.unique(np.round(triangles.reshape(-1, 3), 4), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    directed = Counter((int(a), int(b)) for tri in ids for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])))
    assert all(n == 1 for n in directed.values()), "an edge is used twice in the same direction"
    assert all((b, a) in directed for a, b in directed), "the mesh has an open edge"

    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    volume = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6
    assert volume == pytest.approx(expected_volume, rel=0.005)


def test_writes_all_files(exported):
    assert sorted(exported) == ["fit-test.stl", "foot.step", "foot.stl", "preview.png"]
    for path in exported.values():
        assert path.stat().st_size > 1000
    assert exported["preview.png"].read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_foot_stl_is_watertight_and_matches_the_model(exported):
    triangles = read_binary_stl(exported["foot.stl"])
    assert_closed_and_outward(triangles, build_foot(StandParams()).volume)
    assert triangles[..., 2].min() == pytest.approx(0, abs=1e-4)


def test_fit_test_stl_is_watertight(exported):
    assert_closed_and_outward(read_binary_stl(exported["fit-test.stl"]), build_fit_test(StandParams()).volume)


def test_step_file_reads_back_as_the_same_solid(exported):
    solid = import_step(exported["foot.step"])
    assert solid.volume == pytest.approx(build_foot(StandParams()).volume, rel=1e-6)


def test_cli_builds_files_for_a_measured_monitor(tmp_path, capsys):
    assert main(["--thickness", "7.6", "--tilt", "12", "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Slot 8.10 mm wide, leaning back 12°" in out
    assert (tmp_path / "foot.stl").is_file()


def test_cli_warns_when_the_stand_tips_easily(tmp_path, capsys):
    # An upright monitor's weight sits almost above the front edge.
    assert main(["--tilt", "0", "--out", str(tmp_path / "upright")]) == 0
    err = capsys.readouterr().err
    assert "tips forward easily" in err and "--tilt" in err
    assert "backward" not in err

    # A steep lean on a short foot puts the weight near the back edge.
    assert main(["--tilt", "35", "--depth", "95", "--out", str(tmp_path / "leaning")]) == 0
    err = capsys.readouterr().err
    assert "tips backward easily" in err and "--depth" in err
    assert "forward" not in err


def test_cli_rejects_impossible_settings(tmp_path, capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--tilt", "50", "--out", str(tmp_path)])
    assert exit_info.value.code == 2
    assert "tilt must be between 0 and 35" in capsys.readouterr().err
    assert not (tmp_path / "foot.stl").exists()
