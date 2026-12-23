"""Tests for shear force and bending moment"""
import pytest

from beam_testing.mechanics.beam import RectangularBeam
from beam_testing.mechanics.load import PointLoad
from beam_testing.mechanics.solver import BeamSolution


@pytest.fixture
def solution():
    beam = RectangularBeam(0.4, 0.02, 0.03, 10e9)
    return BeamSolution(beam, PointLoad(10, 0.15))


@pytest.mark.parametrize(
    "position,expected_shear,expected_moment",
    [
        (0.0, 6.25, 0.0),
        (0.1, 6.25, 0.625),
        (0.15, -3.75, 0.9375),
        (0.25, -3.75, 0.5625),
        (0.4, -3.75, 0.0),
    ],
)
def test_internal_forces(solution, position, expected_shear, expected_moment):
    assert solution.shear_force_n(position) == pytest.approx(expected_shear)
    assert solution.bending_moment_nm(position) == pytest.approx(expected_moment)


def test_shear_jump_at_point_load(solution):
    a = solution.load.position_m
    left = solution.shear_force_n(a, side="left")
    right = solution.shear_force_n(a, side="right")

    assert left == pytest.approx(6.25)
    assert right == pytest.approx(-3.75)
    assert right - left == pytest.approx(-10.0)


def test_maximum_bending_moment(solution):
    assert solution.maximum_bending_moment_nm == pytest.approx(0.9375)


def test_centre_load(solution):
    centre = BeamSolution(solution.beam, PointLoad(10, 0.2))
    assert centre.maximum_bending_moment_nm == pytest.approx(1.0)


def test_zero_load(solution):
    unloaded = BeamSolution(solution.beam, PointLoad(0, 0.15))

    for x in (0.0, 0.15, 0.4):
        assert unloaded.shear_force_n(x) == 0
        assert unloaded.bending_moment_nm(x) == 0


@pytest.mark.parametrize(
    "position", [-0.01, 0.41, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_coordinates(solution, position):
    with pytest.raises(ValueError, match="x_m"):
        solution.shear_force_n(position)
    with pytest.raises(ValueError, match="x_m"):
        solution.bending_moment_nm(position)


def test_invalid_shear_side(solution):
    with pytest.raises(ValueError, match="side"):
        solution.shear_force_n(0.15, side="invalid")


def test_invalid_load(solution):
    with pytest.raises(ValueError, match="between the supports"):
        BeamSolution(solution.beam, PointLoad(10, 0.5))