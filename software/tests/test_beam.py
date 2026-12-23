"""Tests for rectangular beam properties and validation"""
import pytest

from beam_testing.mechanics.beam import RectangularBeam


def test_second_moment_of_area():
    beam = RectangularBeam(0.4, 0.02, 0.03, 10e9)
    assert beam.second_moment_m4 == pytest.approx(4.5e-8)


def test_flexural_rigidity():
    beam = RectangularBeam(0.4, 0.02, 0.03, 10e9)
    assert beam.flexural_rigidity_nm2 == pytest.approx(450.0)


@pytest.mark.parametrize(
    "field",
    ["span_m", "width_m", "height_m", "youngs_modulus_pa"],
)
@pytest.mark.parametrize(
    "invalid_value",
    [0, -1, float("nan"), float("inf"), float("-inf")],
)
def test_invalid_beam_properties(field, invalid_value):
    properties = {
        "span_m": 0.4,
        "width_m": 0.02,
        "height_m": 0.03,
        "youngs_modulus_pa": 10e9,
    }

    properties[field] = invalid_value
    
    with pytest.raises(ValueError, match=field):
        RectangularBeam(**properties)