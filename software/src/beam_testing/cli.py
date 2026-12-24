"""Command-line interface for beam testing and analysis"""
import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .io.setup_csv import read_setups_csv
from .io.summary_csv import write_theoretical_summary_csv

def _validate_paths(input_path: Path, output_path: Path) -> None:
    """Prevent the output from replacing the input, including path aliases"""
    try:
        same_path = input_path.resolve() == output_path.resolve()
    except RuntimeError as exc:
        raise ValueError("Cannot resolve input or output path.") from exc
    
    if same_path or (
        input_path.exists()
        and output_path.exists()
        and input_path.samefile(output_path)
    ):
        raise ValueError("Input and output CSV paths must be different.")

def _build_parser() -> argparse.ArgumentParser:
    """Configure the command and its arguments"""
    parser = argparse.ArgumentParser(
        prog="beam-testing",
        description="Beam testing and experimental analysis system.",
        allow_abbrev=False,
    )
    commands = parser.add_subparsers(dest="command", required=True)

    theoretical = commands.add_parser(
        "theoretical",
        help="Calculate and export theoretical beam results.",
        description="Read beam setups and generate a theoretical summary CSV.",
        allow_abbrev=False,
    )
    theoretical.add_argument(
        "-i", "--input",
        type=Path,
        default=Path("input/setups.csv"),
        help="Input setup CSV (default: %(default)s).",
    )
    theoretical.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("output/theoretical_summary.csv"),
        help="Output summary CSV; replaces an existing file (default: %(default)s).",
    )

    theoretical.set_defaults(handler=_run_theoretical)
    return parser

def _run_theoretical(args: argparse.Namespace) -> int:
    """Run the theoretical analysis pipeline"""
    try:
        _validate_paths(args.input, args.output)
        setups = read_setups_csv(args.input)
        write_theoretical_summary_csv(args.output, setups)
    except UnicodeDecodeError:
        print(
            f"Error: {args.input}: Input CSV must use UTF-8 encoding.",
            file=sys.stderr,
        )
        return 1
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    
    print(f"Analyzed {len(setups)} beam setup(s).")
    print(f"Summary saved to: {args.output}")
    return 0

def main(argv: Sequence[str] | None = None) -> int:
    """Run a CLI command and return an exit status.
    
    Exit status 0 indicates success, 1 indicates a processing error.
    argparse handles invalid command syntax with exit status 2.
    """
    args = _build_parser().parse_args(argv)
    return args.handler(args)