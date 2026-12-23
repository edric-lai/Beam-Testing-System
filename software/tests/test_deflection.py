"""Tests for Euler-Bernoulli beam slope and deflection"""
import math
import pytest

from beam_testing.mechanics.beam import RectangularBeam
from beam_testing.mechanics.load import PointLoad
from beam_testing.mechanics.solver import BeamSolution


@pytest.fixture
def beam():
    return RectangularBeam(0.4, 0.03686, 0.00665, 10e9)


def test_centre_load_deflection(beam):
    L = beam.span_m
    EI = beam.flexural_rigidity_nm2
    P = 10
    solution = BeamSolution(beam, PointLoad(P, L / 2))
    expected = P * L**3 / (48 * EI)

    assert solution.deflection_m(L / 2) == pytest.approx(-expected)
    assert solution.maximum_deflection_m == pytest.approx(expected)
    assert solution.maximum_deflection_position_m == pytest.approx(L / 2)


def test_centre_load_slope(beam):
    L = beam.span_m
    EI = beam.flexural_rigidity_nm2
    P = 10
    solution = BeamSolution(beam, PointLoad(P, L / 2))
    expected = P * L**2 / (16 * EI)

    assert solution.slope_rad(0) == pytest.approx(-expected)
    assert solution.slope_rad(L / 2) == pytest.approx(0, abs=1e-12)
    assert solution.slope_rad(L) == pytest.approx(expected)


@pytest.mark.parametrize("a", [0.1, 0.15, 0.2, 0.25, 0.3])
def test_support_boundary_conditions(beam, a):
    solution = BeamSolution(beam, PointLoad(10, a))

    assert solution.deflection_m(0) == 0
    assert solution.deflection_m(beam.span_m) == 0


@pytest.mark.parametrize("a", [0.1, 0.15, 0.2, 0.25, 0.3])
def test_load_point_deflection(beam, a):
    L = beam.span_m
    EI = beam.flexural_rigidity_nm2
    P = 10
    solution = BeamSolution(beam, PointLoad(P, a))
    expected = P * a**2 * (L - a)**2 / (3 * EI * L)

    assert solution.deflection_m(a) == pytest.approx(-expected)


@pytest.mark.parametrize("a", [0.1, 0.15, 0.2, 0.25, 0.3])
def test_continuity_at_load(beam, a):
    solution = BeamSolution(beam, PointLoad(10, a))
    right = math.nextafter(a, beam.span_m)

    assert solution.deflection_m(a) == pytest.approx(
        solution.deflection_m(right), abs=1e-12
    )
    assert solution.slope_rad(a) == pytest.approx(
        solution.slope_rad(right), abs=1e-12
    )


def test_off_centre_maximum_deflection(beam):
    solution = BeamSolution(beam, PointLoad(10, 0.15))
    x = solution.maximum_deflection_position_m

    assert x == pytest.approx(0.18591279035558125)
    assert solution.maximum_deflection_m == pytest.approx(0.001357822989)
    assert solution.slope_rad(x) == pytest.approx(0, abs=1e-12)
    assert solution.maximum_deflection_m > abs(solution.deflection_m(0.15))


def test_mirrored_load(beam):
    L = beam.span_m
    left = BeamSolution(beam, PointLoad(10, 0.15))
    right = BeamSolution(beam, PointLoad(10, L - 0.15))

    assert left.maximum_deflection_m == pytest.approx(
        right.maximum_deflection_m
    )
    assert left.maximum_deflection_position_m == pytest.approx(
        L - right.maximum_deflection_position_m
    )


def test_zero_load(beam):
    solution = BeamSolution(beam, PointLoad(0, 0.15))

    for x in (0, 0.1, 0.15, 0.4):
        assert solution.deflection_m(x) == 0
        assert solution.slope_rad(x) == 0

    assert solution.maximum_deflection_m == 0
    assert solution.maximum_deflection_position_m == beam.span_m / 2


@pytest.mark.parametrize(
    "x", [-0.01, 0.41, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_coordinates(beam, x):
    solution = BeamSolution(beam, PointLoad(10, 0.15))

    with pytest.raises(ValueError, match="x_m"):
        solution.deflection_m(x)
    with pytest.raises(ValueError, match="x_m"):
        solution.slope_rad(x)