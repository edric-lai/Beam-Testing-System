"""Generate theoretical beam analysis summaries and export them to CSV"""
import csv
import math
from collections.abc import Iterable
from pathlib import Path
from tempfile import NamedTemporaryFile

from .setup_csv import BeamSetup

def summarize_setup(setup: BeamSetup) -> dict[str, str | float]:
    """Return input parameters and analytical results in reporting units.

    Deflection, maximum shear, stress and strain are reported as magnitudes.
    Positions are measured from support A.
    """
    solution = setup.solution
    beam = solution.beam
    load = solution.load
    reactions = solution.reactions

    try:
        values = {
            "span_mm": beam.span_m * 1000,
            "width_mm": beam.width_m * 1000,
            "height_mm": beam.height_m * 1000,
            "E_GPa": beam.youngs_modulus_pa / 1e9,
            "load_N": load.force_n,
            "load_position_mm": load.position_m * 1000,
            "second_moment_mm4": beam.second_moment_m4 * 1e12,
            "flexural_rigidity_Nm2": beam.flexural_rigidity_nm2,
            "reaction_a_N": reactions.a_n,
            "reaction_b_N": reactions.b_n,
            "max_shear_N": max(abs(reactions.a_n), abs(reactions.b_n)),
            "max_bending_moment_Nm": solution.maximum_bending_moment_nm,
            "max_bending_stress_MPa": solution.maximum_bending_stress_pa / 1e6,
            "max_bending_strain_microstrain": (
                solution.maximum_bending_stress_pa
                / beam.youngs_modulus_pa * 1e6
            ),
            "load_point_deflection_mm": abs(solution.deflection_m(load.position_m)) * 1000,
            "max_deflection_mm": solution.maximum_deflection_m * 1000,
            "max_deflection_position_mm": solution.maximum_deflection_position_m * 1000,
            "load_point_compliance_mm_per_N": solution.load_point_compliance_m_per_n * 1000,
            "load_point_stiffness_N_per_mm": solution.load_point_stiffness_n_per_m / 1000,
        }
    except (OverflowError, ZeroDivisionError, ValueError) as exc:
        raise ValueError(
            f"{setup.setup_id}: Cannot calculate theoretical summary."
        ) from exc
    
    for column, value in values.items():
        if not math.isfinite(value):
            raise ValueError(
                f"{setup.setup_id}: {column} must be finite."
            )
    
    return {"setup_id": setup.setup_id, **values}

def write_theoretical_summary_csv(
    path: str | Path,
    setups: Iterable[BeamSetup],
) -> None:
    """Write one summary row per validated setup, preserving input order.

    Summarize and validate all setups before creating directories or opening
    the destination file. Create missing parent directories and overwrite any
    existing file at ``path`` only after writing succeeds.
    """
    path = Path(path)
    rows = [summarize_setup(setup) for setup in setups]

    if not rows:
        raise ValueError("At least one beam setup is required.")
    
    path.parent.mkdir(parents=True, exist_ok=True)

    # write in the destination directory so the replacement is on the same filesystem
    temp_path: Path | None = None
    
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=path.parent,
            prefix=".beam-summary-",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

        # close the temporary file before replacing the destination on Windows
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)