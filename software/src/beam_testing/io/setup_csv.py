"""Read and validate beam setup configurations from CSV"""
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

from ..mechanics.beam import RectangularBeam
from ..mechanics.load import PointLoad
from ..mechanics.solver import BeamSolution

REQUIRED_COLUMNS = {
    "setup_id", "span_mm", "width_mm", "height_mm",
    "E_GPa", "load_N", "load_position_mm",
}

# legacy uncertainty columns are accepted only when blank
DEFERRED_COLUMNS = {
    "span_uncertainty_mm", "width_uncertainty_mm",
    "height_uncertainty_mm", "E_uncertainty_GPa",
    "load_position_uncertainty_mm",
}

SETUP_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")

@dataclass(frozen=True)
class BeamSetup:
    """Named beam configuration with its analytical solution"""
    setup_id: str
    solution: BeamSolution

def _read_number(row: dict[str, str], column: str) -> float:
    """Read a finite numeric value with a column-specific error"""
    try:
        value = float(row[column])
    except ValueError as exc:
        raise ValueError(
            f"{column} must contain a number."
        ) from exc
    
    if not math.isfinite(value):
        raise ValueError(f"{column} must be finite.")
    
    return value

def _parse_setup(row: dict[str, str]) -> BeamSetup:
    """Convert a CSV row into a validated beam configuration"""
    setup_id = row["setup_id"].strip()

    if not SETUP_ID_PATTERN.fullmatch(setup_id):
        raise ValueError(
            "setup_id must be 1-64 letters, digits, underscores or hyphens "
            "and start with a letter or digit."
        )
    
    for column in sorted(DEFERRED_COLUMNS & row.keys()):
        if row[column].strip():
            raise ValueError(
                f"Uncertainty column {column} is not supported yet."
            )
    
    beam = RectangularBeam(
        span_m=_read_number(row, "span_mm") / 1000,
        width_m=_read_number(row, "width_mm") / 1000,
        height_m=_read_number(row, "height_mm") / 1000,
        youngs_modulus_pa=_read_number(row, "E_GPa") * 1e9,
    )

    load = PointLoad(
        force_n=_read_number(row, "load_N"),
        position_m=_read_number(row, "load_position_mm") / 1000,
    )

    solution = BeamSolution(beam, load)

    # reject geometries whose basic derived properties overflow or underflow
    try:
        properties = (
            beam.second_moment_m4,
            beam.flexural_rigidity_nm2,
            solution.load_point_compliance_m_per_n,
            solution.load_point_stiffness_n_per_m,
        )
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError(
            "Beam properties exceed the supported numerical range."
        ) from exc
    
    if not all(math.isfinite(value) and value > 0 for value in properties):
        raise ValueError(
            "Beam properties exceed the supported numerical range."
        )
    
    return BeamSetup(setup_id, solution)

def read_setups_csv(path: str | Path) -> list[BeamSetup]:
    """Load validated beam setups, preserving CSV row order"""
    path = Path(path)
    setups: list[BeamSetup] = []
    seen_ids: set[str] = set()

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)

        try:
            header = next(reader, None)
            if not header:
                raise ValueError(f"{path}: CSV must contain a header.")

            columns = [name.strip() for name in header]
            if any(not name for name in columns):
                raise ValueError(f"{path}: Column names cannot be blank.")
            if len(columns) != len(set(columns)):
                raise ValueError(f"{path}: Duplicate column names.")

            missing = REQUIRED_COLUMNS - set(columns)
            if missing:
                raise ValueError(
                    f"{path}: Missing required columns: "
                    f"{', '.join(sorted(missing))}."
                )

            unknown = set(columns) - REQUIRED_COLUMNS - DEFERRED_COLUMNS
            if unknown:
                raise ValueError(
                    f"{path}: Unsupported columns: "
                    f"{', '.join(sorted(unknown))}."
                )

            for values in reader:
                if not any(value.strip() for value in values):
                    continue

                try:
                    if len(values) != len(columns):
                        raise ValueError(
                            f"Expected {len(columns)} columns, "
                            f"got {len(values)}."
                        )

                    row = dict(zip(columns, values))
                    setup = _parse_setup(row)

                    # case-insensitive uniqueness prevents filename collisions
                    key = setup.setup_id.casefold()
                    if key in seen_ids:
                        raise ValueError(
                            f"Duplicate setup_id: {setup.setup_id}."
                        )

                    seen_ids.add(key)
                    setups.append(setup)
                except ValueError as exc:
                    raise ValueError(
                        f"{path}: line {reader.line_num}: {exc}"
                    ) from exc
        except csv.Error as exc:
            raise ValueError(
                f"{path}: line {reader.line_num}: Invalid CSV: {exc}"
            ) from exc

    if not setups:
        raise ValueError(f"{path}: No beam setups found.")

    return setups