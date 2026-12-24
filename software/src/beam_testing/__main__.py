"""Allow the package to run with python -m beam_testing"""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())