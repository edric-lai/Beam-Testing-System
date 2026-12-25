# Beam-Testing-System

A low-cost engineering testing system designed to combine embedded data acquisition, computational beam mechanics, and experimental material characterization.

## Project Objectives

- Simulate the behavior of simply supported beams
- Acquire experimental measurements using electronic sensors
- Process and analyze experimental data using Python
- Compare theoretical predictions with physical measurements
- Estimate material properties such as Young's modulus

## Usage

Requires Python 3.11 or later. From the repository root, activate your virtual environment and install the project.

```powershell
python -m pip install -e ".[dev]"
```

Run theoretical analysis using the sample setups:

```powershell
python -m beam_testing theoretical
```

To specify custom input and output paths:

```powershell
python -m beam_testing theoretical --input input/setups.csv --output output/theoretical_summary.csv
```

The installed `beam-testing` command is equivalent to `python -m beam_testing`. Use `theoretical --help` for command options.

- **Input units:** provide values in millimetres (mm), gigapascals (GPa), and newtons (N)
- **Output format:** generates one summary row per setup, with units labeled in the column headers
- **File handling:** creates missing output directories automatically and overwrites existing output files once a write succeeds

### Theoretical Visualization

Generate theoretical analysis results and diagrams:

```powershell
beam-testing theoretical --plot-dir output/plots
```

Each beam setup produces a PNG containing shear force, bending moment, deflection, and surface strain diagrams.

## Testing

Run the automated test suite:

```powershell
python -m pytest -q
```

## Development Status

This project is currently under development.

## License

MIT License