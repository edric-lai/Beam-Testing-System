"""Generate static diagrams from analytical beam solutions"""
import math
from pathlib import Path
from tempfile import NamedTemporaryFile
from textwrap import fill

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from ..io.setup_csv import BeamSetup, SETUP_ID_PATTERN

DEFLECTION_SAMPLE_COUNT = 201

def theoretical_plot_path(directory: str | Path, setup: BeamSetup) -> Path:
    """Return a safe PNG filename for a validated setup ID"""
    if not SETUP_ID_PATTERN.fullmatch(setup.setup_id):
        raise ValueError(f"Invalid setup_id: {setup.setup_id!r}.")
        
    # the prefix also avoids Windows reserved filenames such as CON and NUL
    return Path(directory) / f"beam_{setup.setup_id}.png"

def create_theoretical_figure(setup: BeamSetup) -> Figure:
    """Plot signed shear, moment, deflection and surface bending strain.

    Positions are measured from support A. Downward displacement and
    compressive strain are negative; tensile strain is positive.
    """
    solution = setup.solution
    span = solution.beam.span_m
    load_position = solution.load.position_m
    half_height = solution.beam.height_m / 2

    try:
        max_position = solution.maximum_deflection_position_m

        # include the point load and exact maximum deflection location
        sample_positions = {
            span * (i / (DEFLECTION_SAMPLE_COUNT - 1))
            for i in range(DEFLECTION_SAMPLE_COUNT)
        }
        positions = sorted(sample_positions | {load_position, max_position})
        x_mm = [x * 1000 for x in positions]

        # duplicate the load/support coordinates to show exact shear jumps
        shear_x_mm = [
            0, 0, load_position * 1000, load_position * 1000,
            span * 1000, span * 1000,
        ]
        shear_n = [
            0,
            solution.shear_force_n(0),
            solution.shear_force_n(load_position, side="left"),
            solution.shear_force_n(load_position, side="right"),
            solution.shear_force_n(span),
            0,
        ]

        # moment and surface strain are piecewise linear
        corners = [0, load_position, span]
        corners_mm = [x * 1000 for x in corners]
        moment_nm = [solution.bending_moment_nm(x) for x in corners]
        deflection_mm = [solution.deflection_m(x) * 1000 for x in positions]
        top_strain = [
            solution.bending_strain(x, half_height) * 1e6 for x in corners
        ]
        bottom_strain = [
            solution.bending_strain(x, -half_height) * 1e6 for x in corners
        ]
        max_position_mm = max_position * 1000
        max_deflection_mm = solution.deflection_m(max_position) * 1000
    except (OverflowError, ZeroDivisionError, ValueError) as exc:
        raise ValueError(
            f"{setup.setup_id}: Cannot calculate theoretical diagrams."
        ) from exc
    
    for values in (
        x_mm, shear_x_mm, shear_n, corners_mm, moment_nm, deflection_mm,
        top_strain, bottom_strain, [max_position_mm, max_deflection_mm],
    ):
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"{setup.setup_id}: Plot data must be finite.")
    
    # use the non-interactive Agg canvas so there is no GUI dependency
    figure = Figure(figsize=(9, 10), layout="constrained")
    FigureCanvasAgg(figure)
    shear, moment, deflection, strain = figure.subplots(4, 1, sharex=True)

    figure.suptitle(
        f"{fill(setup.setup_id, width=40)}\n{solution.load.force_n:g} N at "
        f"{load_position * 1000:g} mm",
    )

    shear.plot(shear_x_mm, shear_n, color="#17569b")
    shear.set_ylabel("Shear (N)")

    moment.plot(corners_mm, moment_nm, color="#ad5d13")
    moment.set_ylabel("Moment (N·m)")

    deflection.plot(x_mm, deflection_mm, color="#247c60")
    if solution.load.force_n > 0:
        deflection.plot(
            max_position_mm, max_deflection_mm, "o",
            color="#247c60", label="Maximum downward deflection",
        )
        deflection.legend(loc="best", fontsize="small")
    deflection.set_ylabel("Deflection (mm)")

    strain.plot(corners_mm, top_strain, label="Top surface", color="#b94444")
    strain.plot(corners_mm, bottom_strain, label="Bottom surface", color="#17569b")
    strain.set_ylabel("Strain (µε)")
    strain.set_xlabel("Position from support A (mm)")
    strain.legend(loc="best", fontsize="small")

    for axis in figure.axes:
        axis.axhline(0, color="0.5", linewidth=0.7)
        axis.axvline(
            load_position * 1000, color="0.4", linestyle="--", linewidth=0.8,
        )
        axis.set_xlim(0, span * 1000)
        axis.grid(True, alpha=0.25)
    
    return figure


def write_theoretical_plot(path: str | Path, setup: BeamSetup) -> None:
    """Save a PNG diagram, replacing its destination only after rendering"""
    path = Path(path)
    if path.suffix.lower() != ".png":
        raise ValueError("Theoretical plot output must use a .png extension.")
    
    figure = create_theoretical_figure(setup)
    temp_path: Path | None = None
    
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=".beam-plot-",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = Path(file.name)
            figure.savefig(file, format="png", dpi=150)
        
        temp_path.replace(path)
    finally:
        figure.clear()
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)