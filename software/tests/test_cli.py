"""Tests for the command-line interface"""
import csv
import os
import subprocess
import sys
import pytest

from beam_testing.cli import main


@pytest.fixture
def input_csv(tmp_path):
    path = tmp_path / "setups.csv"
    path.write_text(
        "setup_id,span_mm,width_mm,height_mm,E_GPa,load_N,load_position_mm\n"
        "centre,400,36.86,6.65,10,10,200\n"
        "off_centre,400,36.86,6.65,10,10,150\n",
        encoding="utf-8",
    )
    return path


def test_theoretical_cli(tmp_path, input_csv, capsys):
    output = tmp_path / "results with spaces" / "summary.csv"

    assert main([
        "theoretical", "--input", str(input_csv), "--output", str(output)
    ]) == 0

    with output.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    
    assert [row["setup_id"] for row in rows] == ["centre", "off_centre"]
    assert float(rows[0]["max_deflection_mm"]) == pytest.approx(1.4760454)
    captured = capsys.readouterr()
    assert "Analyzed 2 beam setup(s)." in captured.out
    assert str(output) in captured.out
    assert captured.err == ""


def test_default_paths(tmp_path, input_csv, monkeypatch):
    monkeypatch.chdir(tmp_path)
    default_input = tmp_path / "input" / "setups.csv"
    default_input.parent.mkdir()
    default_input.write_bytes(input_csv.read_bytes())

    assert main(["theoretical"]) == 0
    assert (tmp_path / "output" / "theoretical_summary.csv").exists()


def test_missing_input(tmp_path, capsys):
    output = tmp_path / "summary.csv"

    assert main([
        "theoretical", "-i", str(tmp_path / "missing.csv"), "-o", str(output)
    ]) == 1

    assert "Error:" in capsys.readouterr().err
    assert not output.exists()


def test_invalid_csv(tmp_path, capsys):
    source = tmp_path / "invalid.csv"
    source.write_text("setup_id\ncentre\n", encoding="utf-8")
    output = tmp_path / "summary.csv"
    output.write_text("existing results", encoding="utf-8")

    assert main([
        "theoretical", "-i", str(source), "-o", str(output)
    ]) == 1

    assert "Missing required columns" in capsys.readouterr().err
    assert output.read_text(encoding="utf-8") == "existing results"


def test_invalid_encoding(tmp_path, capsys):
    source = tmp_path / "invalid.csv"
    source.write_bytes(b"\xff\xfe\x00")
    output = tmp_path / "summary.csv"

    assert main([
        "theoretical", "-i", str(source), "-o", str(output)
    ]) == 1
    assert "UTF-8" in capsys.readouterr().err
    assert not output.exists()


def test_same_path(input_csv, capsys):
    original = input_csv.read_bytes()
    alias = input_csv.parent / "." / input_csv.name

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(alias)
    ]) == 1
    assert "must be different" in capsys.readouterr().err
    assert input_csv.read_bytes() == original


@pytest.mark.parametrize("link_type", ["hardlink", "symlink"])
def test_input_path_alias(tmp_path, input_csv, capsys, link_type):
    alias = tmp_path / "alias.csv"

    try:
        if link_type == "hardlink":
            os.link(input_csv, alias)
        else:
            alias.symlink_to(input_csv)
    except (OSError, NotImplementedError):
        pytest.skip(f"{link_type} is unavailable on this filesystem")
    
    original = input_csv.read_bytes()
    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(alias)
    ]) == 1
    assert "must be different" in capsys.readouterr().err
    assert input_csv.read_bytes() == original


def test_output_is_directory(tmp_path, input_csv, capsys):
    output = tmp_path / "summary.csv"
    output.mkdir()

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(output)
    ]) == 1
    assert "Error:" in capsys.readouterr().err
    assert output.is_dir()
    assert not list(tmp_path.glob(".beam-summary-*.tmp"))


def test_output_permission_error(tmp_path, input_csv, monkeypatch, capsys):
    output = tmp_path / "summary.csv"

    def fail_write(*args, **kwargs):
        raise PermissionError("Output is not writable.")
    
    monkeypatch.setattr(
        "beam_testing.cli.write_theoretical_summary_csv", fail_write
    )

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(output)
    ]) == 1
    assert "Output is not writable" in capsys.readouterr().err
    assert not output.exists()


@pytest.mark.parametrize("args", [[], ["unknown"], ["theoretical", "--input"]])
def test_invalid_arguments(args, capsys):
    with pytest.raises(SystemExit) as exc:
        main(args)
    
    assert exc.value.code == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize("args", [["--help"], ["theoretical", "--help"]])
def test_help(args, capsys):
    with pytest.raises(SystemExit) as exc:
        main(args)
    
    assert exc.value.code == 0
    assert "usage:" in capsys.readouterr().out


def test_module_entry_point(tmp_path, input_csv):
    output = tmp_path / "summary.csv"
    result = subprocess.run(
        [
            sys.executable, "-m", "beam_testing", "theoretical",
            "-i", str(input_csv), "-o", str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    
    assert result.returncode == 0, result.stderr
    assert "Analyzed 2" in result.stdout
    assert output.exists()


def test_theoretical_cli_plots(tmp_path, input_csv, capsys):
    output = tmp_path / "summary.csv"
    plot_dir = tmp_path / "plots"

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(output),
        "--plot-dir", str(plot_dir),
    ]) == 0

    assert output.exists()
    assert sorted(path.name for path in plot_dir.iterdir()) == [
        "beam_centre.png", "beam_off_centre.png",
    ]
    assert "Saved 2 PNG diagram(s)" in capsys.readouterr().out


def test_plot_input_collision(tmp_path, input_csv, capsys):
    source = tmp_path / "beam_centre.png"
    source.write_bytes(input_csv.read_bytes())
    output = tmp_path / "summary.csv"

    assert main([
        "theoretical", "-i", str(source), "-o", str(output),
        "--plot-dir", str(tmp_path),
    ]) == 1

    assert "Input CSV and plot paths must be different" in capsys.readouterr().err
    assert source.read_bytes() == input_csv.read_bytes()
    assert not output.exists()


def test_plot_output_collision(tmp_path, input_csv, capsys):
    output = tmp_path / "beam_centre.png"
    output.write_bytes(b"existing")

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(output),
        "--plot-dir", str(tmp_path),
    ]) == 1

    assert "Output CSV and plot paths must be different" in capsys.readouterr().err
    assert output.read_bytes() == b"existing"


def test_plot_directory_collision(tmp_path, input_csv, capsys):
    output = tmp_path / "summary.csv"

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(output),
        "--plot-dir", str(output / "plots"),
    ]) == 1

    assert "parent of the plot directory" in capsys.readouterr().err
    assert not output.exists()


def test_plotting_dependency_is_optional(tmp_path, input_csv, monkeypatch, capsys):
    import builtins

    original_import = builtins.__import__

    def mock_import(name, *args, **kwargs):
        if name == "visualization.theoretical":
            raise ModuleNotFoundError("No module named 'matplotlib'", name="matplotlib")
        return original_import(name, *args, **kwargs)
    
    monkeypatch.setattr(builtins, "__import__", mock_import)

    output = tmp_path / "summary.csv"
    args = ["theoretical", "-i", str(input_csv), "-o", str(output)]
    assert main(args) == 0
    assert output.exists()
    output.unlink()

    assert main(args + ["--plot-dir", str(tmp_path / "plots")]) == 1
    assert "Plotting requires Matplotlib" in capsys.readouterr().err
    assert not output.exists()


def test_plot_directory_is_file(tmp_path, input_csv, capsys):
    plot_dir = tmp_path / "plots"
    plot_dir.write_bytes(b"existing file")
    output = tmp_path / "summary.csv"

    assert main([
        "theoretical", "-i", str(input_csv), "-o", str(output),
        "--plot-dir", str(plot_dir),
    ]) == 1
    
    assert "Plot directory is not a directory" in capsys.readouterr().err
    assert plot_dir.read_bytes() == b"existing file"
    assert not output.exists()