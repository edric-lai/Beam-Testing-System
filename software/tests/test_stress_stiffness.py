"""Tests for bending stress, strain, compliance and stiffness"""
import pytest

from beam_testing.mechanics.beam import RectangularBeam
from beam_testing.mechanics.load import PointLoad
from beam_testing.mechanics.solver import BeamSolution


@pytest.fixture
def beam():
    return RectangularBeam(0.4, 0.03686, 0.00665, 10e9)


@pytest.mark.parametrize("a,expected_moment", [
    (0.2, 1.0),
    (0.15, 0.9375),
    (0.25, 0.9375),
])
def test_bending_stress(beam, a, expected_moment):
    solution = BeamSolution(beam, PointLoad(10, a))
    c = beam.height_m / 2

    expected = 6 * expected_moment / (
        beam.width_m * beam.height_m**2
    )

    assert solution.bending_stress_pa(a, c) == pytest.approx(-expected)
    assert solution.bending_stress_pa(a, -c) == pytest.approx(expected)
    assert solution.maximum_bending_stress_pa == pytest.approx(expected)


def test_stress_at_supports_and_neutral_axis(beam):
    solution = BeamSolution(beam, PointLoad(10, 0.15))
    c = beam.height_m / 2

    assert solution.bending_stress_pa(0, c) == 0
    assert solution.bending_stress_pa(beam.span_m, c) == 0
    assert solution.bending_stress_pa(0.15, 0) == 0


@pytest.mark.parametrize("x,expected_moment", [
    (0.1, 0.625),
    (0.25, 0.5625),
])
def test_stress_along_beam(beam, x, expected_moment):
    solution = BeamSolution(beam, PointLoad(10, 0.15))

    expected = 6 * expected_moment / (
        beam.width_m * beam.height_m**2
    )

    assert solution.bending_stress_pa(
        x, -beam.height_m / 2
    ) == pytest.approx(expected)


def test_bending_strain(beam):
    solution = BeamSolution(beam, PointLoad(10, 0.2))
    c = beam.height_m / 2

    expected_moment = 1.0
    expected = 6 * expected_moment / (
        beam.width_m * beam.height_m**2 * beam.youngs_modulus_pa
    )

    assert solution.bending_strain(0.2, c) == pytest.approx(-expected)
    assert solution.bending_strain(0.2, -c) == pytest.approx(expected)
    assert solution.bending_strain(0.2, 0) == 0


def test_centre_load_compliance(beam):
    solution = BeamSolution(beam, PointLoad(10, beam.span_m / 2))
    expected = beam.span_m**3 / (48 * beam.flexural_rigidity_nm2)

    assert solution.load_point_compliance_m_per_n == pytest.approx(expected)
    assert solution.load_point_stiffness_n_per_m == pytest.approx(1 / expected)


@pytest.mark.parametrize("a", [0.15, 0.25])
def test_off_centre_compliance(beam, a):
    solution = BeamSolution(beam, PointLoad(10, a))
    expected = abs(solution.deflection_m(a)) / 10

    assert solution.load_point_compliance_m_per_n == pytest.approx(expected)
    assert solution.load_point_stiffness_n_per_m == pytest.approx(1 / expected)


@pytest.mark.parametrize("force", [0, 1, 10])
def test_stiffness_independent_of_force(beam, force):
    a = 0.15
    solution = BeamSolution(beam, PointLoad(force, a))
    reference = BeamSolution(beam, PointLoad(10, a))

    assert solution.load_point_stiffness_n_per_m == pytest.approx(
        reference.load_point_stiffness_n_per_m
    )
    assert abs(solution.deflection_m(a)) == pytest.approx(
        force * solution.load_point_compliance_m_per_n
    )


def test_zero_load_stress(beam):
    solution = BeamSolution(beam, PointLoad(0, 0.15))

    assert solution.maximum_bending_stress_pa == 0
    assert solution.bending_strain(0.15, beam.height_m / 2) == 0
    assert solution.load_point_stiffness_n_per_m > 0


@pytest.mark.parametrize(
    "y", [-0.01, 0.01, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_fibre_coordinates(beam, y):
    solution = BeamSolution(beam, PointLoad(10, 0.15))

    with pytest.raises(ValueError, match="y_m"):
        solution.bending_stress_pa(0.15, y)


@pytest.mark.parametrize(
    "x", [-0.01, 0.41, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_axial_coordinates(beam, x):
    solution = BeamSolution(beam, PointLoad(10, 0.15))
    
    with pytest.raises(ValueError, match="x_m"):
        solution.bending_stress_pa(x, 0)