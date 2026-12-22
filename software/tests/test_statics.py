"""Tests for point loads and static equilibrium."""
import pytest

from beam_testing.mechanics.beam import RectangularBeam
from beam_testing.mechanics.load import PointLoad
from beam_testing.mechanics.statics import calculate_support_reactions

@pytest.mark.parametrize(
    "force,position,expected_a,expected_b",
    [
        (10.0, 0.2, 5.0, 5.0),
        (10.0, 0.15, 6.25, 3.75),
        (0.0, 0.2, 0.0, 0.0),
    ],
)
def test_support_reactions(force, position, expected_a, expected_b):
    beam = RectangularBeam(0.4, 0.02, 0.03, 10e9)
    reactions = calculate_support_reactions(
        beam, PointLoad(force, position)
    )
    
    assert reactions.a_n == pytest.approx(expected_a)
    assert reactions.b_n == pytest.approx(expected_b)
    assert reactions.a_n + reactions.b_n == pytest.approx(force)


@pytest.mark.parametrize(
    "force", [-1, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_force(force):
    with pytest.raises(ValueError, match="force_n"):
        PointLoad(force, 0.2)


@pytest.mark.parametrize(
    "position", [0, -1, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_position(position):
    with pytest.raises(ValueError, match="position_m"):
        PointLoad(10, position)


@pytest.mark.parametrize("position", [0.4, 0.5])
def test_load_outside_span(position):
    beam = RectangularBeam(0.4, 0.02, 0.03, 10e9)
    with pytest.raises(ValueError, match="between the supports"):
        calculate_support_reactions(beam, PointLoad(10, position))