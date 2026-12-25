"""Tests for theoretical diagram calculations and PNG export"""
import math
import pytest

from matplotlib.figure import Figure
from beam_testing.io.setup_csv import BeamSetup, read_setups_csv
from beam_testing.visualization.theoretical import (
    create_theoretical_figure,
    theoretical_plot_path,
    write_theoretical_plot,
)


@pytest.fixture
def setups(tmp_path):
    path = tmp_path / "setups.csv"
    path.write_text(
        "setup_id,span_mm,width_mm,height_mm,E_GPa,load_N,load_position_mm\n"
        "centre,400,36.86,6.65,10,10,200\n"
        "off_centre,400,36.86,6.65,10,10,150\n"
        "unloaded,400,36.86,6.65,10,0,150\n",
        encoding="utf-8",
    )
    return read_setups_csv(path)


@pytest.mark.parametrize("index,position,reactions,peak_moment", [
    (0, 200, (5, 5), 1),
    (1, 150, (6.25, 3.75), 0.9375),
])
def test_shear_and_moment(setups, index, position, reactions, peak_moment):
    figure = create_theoretical_figure(setups[index])
    shear, moment = figure.axes[:2]
    reaction_a, reaction_b = reactions

    assert len(figure.axes) == 4
    assert shear.lines[0].get_xdata() == pytest.approx(
        [0, 0, position, position, 400, 400]
    )
    assert shear.lines[0].get_ydata() == pytest.approx(
        [0, reaction_a, reaction_a, -reaction_b, -reaction_b, 0]
    )
    assert moment.lines[0].get_xdata() == pytest.approx([0, position, 400])
    assert moment.lines[0].get_ydata() == pytest.approx([0, peak_moment, 0])


@pytest.mark.parametrize("index,position,deflection", [
    (0, 200, -1.4760454006850716),
    (1, 185.9127903555812, -1.3578229892783573),
])
def test_signed_deflection(setups, index, position, deflection):
    figure = create_theoretical_figure(setups[index])
    axis = figure.axes[2]
    curve = axis.lines[0]
    marker = axis.lines[1]
    x = curve.get_xdata()
    y = curve.get_ydata()

    assert x[0] == 0
    assert x[-1] == pytest.approx(400)
    assert y[0] == pytest.approx(0)
    assert y[-1] == pytest.approx(0)
    assert min(y) == pytest.approx(deflection)
    assert all(math.isfinite(v) and v <= 0 for v in y)
    assert marker.get_xdata() == pytest.approx([position])
    assert marker.get_ydata() == pytest.approx([deflection])
    assert position == pytest.approx(x[min(range(len(y)), key=lambda i: y[i])])


@pytest.mark.parametrize("index,magnitude", [
    (0, 368.0888217958397),
    (1, 345.0832704335997),
])
def test_surface_strain(setups, index, magnitude):
    top, bottom = create_theoretical_figure(setups[index]).axes[3].lines[:2]
    assert top.get_ydata() == pytest.approx([0, -magnitude, 0])
    assert bottom.get_ydata() == pytest.approx([0, magnitude, 0])


def test_unloaded_beam(setups):
    figure = create_theoretical_figure(setups[2])
    for axis in figure.axes:
        assert all(value == 0 for value in axis.lines[0].get_ydata())
    assert all(value == 0 for value in figure.axes[3].lines[1].get_ydata())
    assert figure.axes[2].get_legend() is None


def test_plot_path_safe_for_windows(tmp_path, setups):
    setup = BeamSetup("CON", setups[0].solution)
    assert theoretical_plot_path(tmp_path, setup) == tmp_path / "beam_CON.png"


def test_plot_path_rejects_invalid_id(tmp_path, setups):
    setup = BeamSetup("../escape", setups[0].solution)
    with pytest.raises(ValueError, match="Invalid setup_id"):
        theoretical_plot_path(tmp_path, setup)


def test_write_png(tmp_path, setups):
    path = tmp_path / "plots" / "beam_centre.png"
    write_theoretical_plot(path, setups[0])

    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert path.stat().st_size > 1000
    assert not list(path.parent.glob(".beam-plot-*.tmp"))


def test_wrong_file_extension(tmp_path, setups):
    path = tmp_path / "plot.jpg"
    with pytest.raises(ValueError, match="png extension"):
        write_theoretical_plot(path, setups[0])
    assert not path.exists()


def test_failed_render_preserves_existing_plot(tmp_path, setups, monkeypatch):
    path = tmp_path / "plot.png"
    path.write_bytes(b"existing")

    def fail_savefig(*args, **kwargs):
        raise OSError("Rendering failed.")
    
    monkeypatch.setattr(Figure, "savefig", fail_savefig)

    with pytest.raises(OSError, match="Rendering failed"):
        write_theoretical_plot(path, setups[0])
    
    assert path.read_bytes() == b"existing"
    assert not list(tmp_path.glob(".beam-plot-*.tmp"))


def test_failed_replacement_preserves_existing_plot(tmp_path, setups, monkeypatch):
    path = tmp_path / "plot.png"
    path.write_bytes(b"existing")

    def fail_replace(self, target):
        raise PermissionError("Destination is locked.")
    
    monkeypatch.setattr(type(path), "replace", fail_replace)

    with pytest.raises(PermissionError, match="Destination is locked"):
        write_theoretical_plot(path, setups[0])
    
    assert path.read_bytes() == b"existing"
    assert not list(tmp_path.glob(".beam-plot-*.tmp"))


def test_non_finite_plot_data(tmp_path):
    path = tmp_path / "extreme.csv"
    path.write_text(
        "setup_id,span_mm,width_mm,height_mm,E_GPa,load_N,load_position_mm\n"
        "extreme,400,36.86,6.65,10,1e308,200\n",
        encoding="utf-8",
    )
    setup = read_setups_csv(path)[0]
    with pytest.raises(ValueError, match="extreme:.*finite"):
        create_theoretical_figure(setup)