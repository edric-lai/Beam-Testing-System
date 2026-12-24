"""Tests for CSV setup parsing and input validation"""
import csv
import pytest

from beam_testing.io.setup_csv import read_setups_csv

HEADER = [
    "setup_id", "span_mm", "width_mm", "height_mm",
    "E_GPa", "load_N", "load_position_mm",
]

VALID_ROW = ["centre", "400", "36.86", "6.65", "10", "10", "200"]


def write_csv(tmp_path, rows, header=HEADER):
    """Create a temporary CSV for testing"""
    path = tmp_path / "setups.csv"

    # include a BOM to verify compatibility with Excel UTF-8 CSV exports
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    
    return path


def test_valid_setups(tmp_path):
    path = write_csv(tmp_path, [
        VALID_ROW,
        ["off_centre", "400", "36.86", "6.65", "10", "10", "150"],
    ])

    setups = read_setups_csv(path)
    assert [setup.setup_id for setup in setups] == [
        "centre", "off_centre"
    ]

    solution = setups[0].solution
    assert solution.beam.span_m == pytest.approx(0.4)
    assert solution.beam.width_m == pytest.approx(0.03686)
    assert solution.beam.height_m == pytest.approx(0.00665)
    assert solution.beam.youngs_modulus_pa == pytest.approx(10e9)
    assert solution.load.force_n == pytest.approx(10)
    assert solution.load.position_m == pytest.approx(0.2)

    assert solution.maximum_deflection_m == pytest.approx(0.0014760454)
    assert setups[1].solution.maximum_deflection_m == pytest.approx(0.001357822989)


def test_reordered_columns_and_blank_rows(tmp_path):
    path = write_csv(
        tmp_path,
        [[], list(reversed(VALID_ROW)), [""] * len(HEADER)],
        list(reversed(HEADER)),
    )

    assert read_setups_csv(path)[0].setup_id == "centre"


@pytest.mark.parametrize("header,message", [
    (HEADER[:-1], "Missing required columns"),
    (HEADER + ["span_mm"], "Duplicate column names"),
    (HEADER + ["typo"], "Unsupported columns"),
    (HEADER + [""], "Column names cannot be blank"),
])
def test_invalid_header(tmp_path, header, message):
    with pytest.raises(ValueError, match=message):
        read_setups_csv(write_csv(tmp_path, [], header))


@pytest.mark.parametrize("column,value,message", [
    ("setup_id", "", "setup_id"),
    ("setup_id", "../case", "setup_id"),
    ("span_mm", "", "span_mm"),
    ("span_mm", "abc", "span_mm"),
    ("width_mm", "-10", "width_m"),
    ("height_mm", "nan", "height_mm"),
    ("E_GPa", "inf", "E_GPa"),
    ("E_GPa", "0", "youngs_modulus_pa"),
    ("load_N", "-1", "force_n"),
    ("load_position_mm", "0", "position_m"),
    ("load_position_mm", "400", "between the supports"),
    ("load_position_mm", "500", "between the supports"),
    ("height_mm", "1e-200", "numerical range"),
])
def test_invalid_values(tmp_path, column, value, message):
    row = VALID_ROW.copy()
    row[HEADER.index(column)] = value
    path = write_csv(tmp_path, [row])
    
    with pytest.raises(ValueError, match=f"line 2: .*{message}"):
        read_setups_csv(path)


@pytest.mark.parametrize(
    "row", [VALID_ROW[:-1], VALID_ROW + ["extra"]]
)
def test_incorrect_row_length(tmp_path, row):
    with pytest.raises(ValueError, match="line 2: Expected 7 columns"):
        read_setups_csv(write_csv(tmp_path, [row]))


def test_duplicate_setup_id(tmp_path):
    duplicate = ["CENTRE", *VALID_ROW[1:]]
    path = write_csv(tmp_path, [VALID_ROW, duplicate])

    with pytest.raises(ValueError, match="line 3: Duplicate setup_id"):
        read_setups_csv(path)


def test_blank_legacy_uncertainty(tmp_path):
    path = write_csv(
        tmp_path,
        [VALID_ROW + [""]],
        HEADER + ["span_uncertainty_mm"],
    )

    assert len(read_setups_csv(path)) == 1


def test_populated_legacy_uncertainty(tmp_path):
    path = write_csv(
        tmp_path,
        [VALID_ROW + ["0.1"]],
        HEADER + ["span_uncertainty_mm"],
    )

    with pytest.raises(ValueError, match="Uncertainty column"):
        read_setups_csv(path)


def test_zero_load(tmp_path):
    row = VALID_ROW.copy()
    row[HEADER.index("load_N")] = "0"

    solution = read_setups_csv(
        write_csv(tmp_path, [row])
    )[0].solution

    assert solution.maximum_deflection_m == 0
    assert solution.load_point_stiffness_n_per_m > 0


def test_no_setups(tmp_path):
    with pytest.raises(ValueError, match="No beam setups"):
        read_setups_csv(write_csv(tmp_path, []))


def test_empty_csv(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="header"):
        read_setups_csv(path)


def test_malformed_csv(tmp_path):
    path = tmp_path / "malformed.csv"
    path.write_text(
        ",".join(HEADER) + '\n"unclosed',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid CSV"):
        read_setups_csv(path)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_setups_csv(tmp_path / "missing.csv")