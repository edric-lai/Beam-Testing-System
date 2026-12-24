"""Tests for theoretical analysis summaries and CSV export"""
import csv
import pytest

from beam_testing.io.setup_csv import read_setups_csv
from beam_testing.io.summary_csv import (
    summarize_setup,
    write_theoretical_summary_csv,
)


@pytest.fixture
def setups(tmp_path):
    path = tmp_path / "setups.csv"
    path.write_text(
        "setup_id,span_mm,width_mm,height_mm,E_GPa,load_N,load_position_mm\n"
        "centre,400,36.86,6.65,10,10,200\n"
        "off_centre,400,36.86,6.65,10,10,150\n"
        "unloaded,400,36.86,6.65,10,0,200\n",
        encoding="utf-8",
    )
    return read_setups_csv(path)


def test_centre_load_summary(setups):
    summary = summarize_setup(setups[0])

    assert summary["setup_id"] == "centre"
    assert summary["span_mm"] == pytest.approx(400)
    assert summary["width_mm"] == pytest.approx(36.86)
    assert summary["height_mm"] == pytest.approx(6.65)
    assert summary["E_GPa"] == pytest.approx(10)
    assert summary["load_N"] == pytest.approx(10)
    assert summary["load_position_mm"] == pytest.approx(200)

    I_mm4 = 36.86 * 6.65**3 / 12
    EI_Nm2 = 10e9 * I_mm4 / 1e12
    stress_MPa = 1000 * (6.65 / 2) / I_mm4
    compliance = 0.4**3 / (48 * EI_Nm2) * 1000

    assert summary["second_moment_mm4"] == pytest.approx(I_mm4)
    assert summary["flexural_rigidity_Nm2"] == pytest.approx(EI_Nm2)
    assert summary["reaction_a_N"] == pytest.approx(5)
    assert summary["reaction_b_N"] == pytest.approx(5)
    assert summary["max_shear_N"] == pytest.approx(5)
    assert summary["max_bending_moment_Nm"] == pytest.approx(1)
    assert summary["max_bending_stress_MPa"] == pytest.approx(stress_MPa)
    assert summary["max_bending_strain_microstrain"] == pytest.approx(stress_MPa / 10000 * 1e6)
    assert summary["load_point_deflection_mm"] == pytest.approx(10 * compliance)
    assert summary["max_deflection_mm"] == pytest.approx(10 * compliance)
    assert summary["max_deflection_position_mm"] == pytest.approx(200)
    assert summary["load_point_compliance_mm_per_N"] == pytest.approx(compliance)
    assert summary["load_point_stiffness_N_per_mm"] == pytest.approx(1 / compliance)


def test_off_centre_summary(setups):
    summary = summarize_setup(setups[1])

    assert summary["reaction_a_N"] == pytest.approx(6.25)
    assert summary["reaction_b_N"] == pytest.approx(3.75)
    assert summary["max_shear_N"] == pytest.approx(6.25)
    assert summary["max_bending_moment_Nm"] == pytest.approx(0.9375)
    assert summary["max_deflection_mm"] == pytest.approx(1.357822989)
    assert summary["max_deflection_position_mm"] == pytest.approx(185.9127904)
    assert summary["max_deflection_mm"] > summary["load_point_deflection_mm"]


def test_unloaded_summary(setups):
    summary = summarize_setup(setups[2])

    assert summary["reaction_a_N"] == 0
    assert summary["reaction_b_N"] == 0
    assert summary["max_shear_N"] == 0
    assert summary["max_bending_moment_Nm"] == 0
    assert summary["max_bending_stress_MPa"] == 0
    assert summary["max_bending_strain_microstrain"] == 0
    assert summary["max_deflection_mm"] == 0
    assert summary["load_point_deflection_mm"] == 0
    assert summary["max_deflection_position_mm"] == pytest.approx(200)
    assert summary["load_point_stiffness_N_per_mm"] > 0


def test_write_summary_csv(tmp_path, setups):
    path = tmp_path / "output" / "theoretical_summary.csv"

    write_theoretical_summary_csv(str(path), iter(setups))

    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
    
    assert reader.fieldnames == [
        "setup_id", "span_mm", "width_mm", "height_mm", "E_GPa",
        "load_N", "load_position_mm", "second_moment_mm4",
        "flexural_rigidity_Nm2", "reaction_a_N", "reaction_b_N",
        "max_shear_N", "max_bending_moment_Nm", "max_bending_stress_MPa",
        "max_bending_strain_microstrain", "load_point_deflection_mm",
        "max_deflection_mm", "max_deflection_position_mm",
        "load_point_compliance_mm_per_N", "load_point_stiffness_N_per_mm",
    ]
    assert [row["setup_id"] for row in rows] == [
        "centre", "off_centre", "unloaded"
    ]

    for row, setup in zip(rows, setups):
        expected = summarize_setup(setup)
        for column, value in expected.items():
            if column != "setup_id":
                assert float(row[column]) == pytest.approx(value)


def test_overwrites_existing_summary(tmp_path, setups):
    path = tmp_path / "summary.csv"
    write_theoretical_summary_csv(path, setups)
    write_theoretical_summary_csv(path, setups[:1])

    with path.open(encoding="utf-8", newline="") as file:
        assert len(list(csv.DictReader(file))) == 1


def test_empty_setups(tmp_path):
    path = tmp_path / "summary.csv"

    with pytest.raises(ValueError, match="At least one beam setup"):
        write_theoretical_summary_csv(path, [])
    
    assert not path.exists()


def test_non_finite_summary_preserves_existing_file(tmp_path, setups):
    source = tmp_path / "extreme.csv"
    source.write_text(
        "setup_id,span_mm,width_mm,height_mm,E_GPa,load_N,load_position_mm\n"
        "extreme,400,36.86,6.65,10,1e308,200\n",
        encoding="utf-8",
    )
    extreme = read_setups_csv(source)[0]

    path = tmp_path / "summary.csv"
    write_theoretical_summary_csv(path, setups)
    original = path.read_bytes()

    with pytest.raises(ValueError, match="extreme:.*finite"):
        write_theoretical_summary_csv(path, [setups[0], extreme])
    
    assert path.read_bytes() == original


def test_failed_replacement_preserves_existing_file(tmp_path, setups, monkeypatch):
    path = tmp_path / "summary.csv"
    write_theoretical_summary_csv(path, setups)
    original = path.read_bytes()

    def fail_replace(self, target):
        raise PermissionError("Destination is locked.")
    
    monkeypatch.setattr(type(path), "replace", fail_replace)

    with pytest.raises(PermissionError, match="Destination is locked"):
        write_theoretical_summary_csv(path, setups[:1])
    
    assert path.read_bytes() == original
    assert not list(tmp_path.glob(".beam-summary-*.tmp"))


def test_failed_write_removes_temporary_file(tmp_path, setups, monkeypatch):
    path = tmp_path / "summary.csv"
    write_theoretical_summary_csv(path, setups)
    original = path.read_bytes()

    def fail_writerows(self, rows):
        raise OSError("Write failed.")
    
    monkeypatch.setattr(csv.DictWriter, "writerows", fail_writerows)

    with pytest.raises(OSError, match="Write failed"):
        write_theoretical_summary_csv(path, setups[:1])
    
    assert path.read_bytes() == original
    assert not list(tmp_path.glob(".beam-summary-*.tmp"))