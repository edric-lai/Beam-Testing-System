"""Analytical solution of a simply supported beam with one point load"""
import math
from dataclasses import dataclass, field
from typing import Literal

from .beam import RectangularBeam
from .load import PointLoad
from .statics import SupportReactions, calculate_support_reactions

@dataclass(frozen=True)
class BeamSolution:
    """A beam and its loading conditions with derived support reactions"""
    beam: RectangularBeam
    load: PointLoad
    reactions: SupportReactions = field(init=False)

    def __post_init__(self) -> None:
        reactions = calculate_support_reactions(self.beam, self.load)
        object.__setattr__(self, "reactions", reactions)

    def _validate_position(self, x_m: float) -> None:
        """Require a finite coordinate within the support span"""
        if not math.isfinite(x_m) or not 0 <= x_m <= self.beam.span_m:
            raise ValueError(
                "x_m must be finite and within the beam span."
            )
        
    def shear_force_n(
            self, x_m: float, side: Literal["left", "right"] = "right"
    ) -> float:
        """Internal vertical shear force V(x) at coordinate x_m.

        The point load creates a discontinuity in shear at x = a.
        Use side="left" for the value just before the load (equals R_A) and
        side="right" for the value just after the load (equals -R_B).
        """
        self._validate_position(x_m)
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        
        a = self.load.position_m

        if x_m < a or (x_m == a and side == "left"):
            return self.reactions.a_n
        return -self.reactions.b_n
    
    def bending_moment_nm(self, x_m: float) -> float:
        """Internal bending moment M(x) at coordinate x_m from support A.

        Computed via static equilibrium of a cut beam segment:
        - Left of load (x <= a): M(x) = R_A * x
        - Right of load (x > a): M(x) = R_B * (L - x)
        """
        self._validate_position(x_m)

        if x_m <= self.load.position_m:
            return self.reactions.a_n * x_m
        return self.reactions.b_n * (self.beam.span_m - x_m)
    
    @property
    def maximum_bending_moment_nm(self) -> float:
        """Maximum bending moment, occurring at the applied point load"""
        return self.bending_moment_nm(self.load.position_m)

    def slope_rad(self, x_m: float) -> float:
        """Slope of the deflected beam, dv/dx, in radians at coordinate x_m.

        Derived from integrating the Euler-Bernoulli curvature equation
        EI * (d^2v / dx^2) = M(x) once. Positive values indicate upward
        inclination to the right (counterclockwise rotation).
        """
        self._validate_position(x_m)

        L = self.beam.span_m
        a = self.load.position_m
        b = L - a
        EI = self.beam.flexural_rigidity_nm2

        # left segment (0 <= x <= a): integrate M(x) = R_A * x
        if x_m <= a:
            return self.reactions.a_n * (
                3 * x_m**2 - a * (L + b)
            ) / (6 * EI)
        
        # right segment (a < x <= L): measure d from support B by symmetry
        d = L - x_m
        return self.reactions.b_n * (
            b * (L + a) - 3 * d**2
        ) / (6 * EI)
    
    def deflection_m(self, x_m: float) -> float:
        """Signed vertical displacement in metres at coordinate x_m.
        
        Derived by integrating the Euler-Bernoulli curvature equation
        EI * (d^2v / dx^2) = M(x) twice; downward deflection is negative.
        """
        self._validate_position(x_m)

        L = self.beam.span_m
        a = self.load.position_m
        b = L - a
        EI = self.beam.flexural_rigidity_nm2

        # factored form of (L**2 - b**2 - x_m**2) with L = a + b:
        # eliminates L**2 - b**2 subtraction and factors (a**2 - x_m**2)
        # to reduce floating-point cancellation when b is small or x_m ~ a
        if x_m <= a:
            shape = (a - x_m) * (a + x_m) + 2 * a * b
            return -self.reactions.a_n * x_m * shape / (6 * EI)

        # symmetric factored expression measured from support B
        d = L - x_m
        shape = (b - d) * (b + d) + 2 * a * b
        return -self.reactions.b_n * d * shape / (6 * EI)
    
    @property
    def maximum_deflection_position_m(self) -> float:
        """Position of maximum downward deflection, where slope is zero.
        
        Found where the Euler-Bernoulli slope equals zero (dv/dx = 0), which
        always occurs within the longer segment between the load and a support.
        """
        L = self.beam.span_m
        a = self.load.position_m
        b = L - a

        # an unloaded beam is flat; default to midspan by convention
        if self.load.force_n == 0:
            return L / 2
        
        # when the right segment is longer (a <= b), the formula gives the distance
        # from the right support; subtract from L to measure from the left support
        if a <= b:
            return L - math.sqrt(b * (L + a) / 3)

        # when the left segment is longer (a > b), measure directly from the left support
        return math.sqrt(a * (L + b) / 3)
    
    @property
    def maximum_deflection_m(self) -> float:
        """Maximum downward deflection magnitude |v_max|, in metres"""
        return abs(
            self.deflection_m(self.maximum_deflection_position_m)
        )

    def bending_stress_pa(self, x_m: float, y_m: float) -> float:
        """Signed bending stress at (x, y), in pascals.

        Computed via the Euler-Bernoulli flexure formula: sigma = -M(x) * y/I
        y is measured vertically from the neutral axis (positive upward).
        Positive stress represents tension; negative stress compression.
        """
        half_height = self.beam.height_m / 2

        if not math.isfinite(y_m) or not -half_height <= y_m <= half_height:
            raise ValueError(
                "y_m must be finite and within the beam cross-section."
            )

        moment = self.bending_moment_nm(x_m)
        return -moment * y_m / self.beam.second_moment_m4

    @property
    def maximum_bending_stress_pa(self) -> float:
        """Maximum normal bending stress magnitude |sigma_max|, in pascals.
        
        Occurs at the point load position (x = a) and the outer fibres
        (y = +/- h/2) of the rectangular cross-section.
        """
        return abs(
            self.bending_stress_pa(
                self.load.position_m, self.beam.height_m / 2
            )
        )

    def bending_strain(self, x_m: float, y_m: float) -> float:
        """Signed, dimensionless longitudinal strain from bending.
        
        Computed via uniaxial Hooke's law: epsilon = sigma(x,y) / E
        Positive values indicate tensile elongation; negative values
        indicate compressive shortening.
        """
        return self.bending_stress_pa(
            x_m, y_m
        ) / self.beam.youngs_modulus_pa

    @property
    def load_point_compliance_m_per_n(self) -> float:
        """Downward deflection per newton at the load position"""
        L = self.beam.span_m
        a = self.load.position_m
        b = L - a
        EI = self.beam.flexural_rigidity_nm2

        # uses analytical compliance (independent of force)
        # to avoid division by zero when P = 0
        return (a * b)**2 / (3 * EI * L)

    @property
    def load_point_stiffness_n_per_m(self) -> float:
        """Applied force per metre of downward load-point deflection"""
        return 1 / self.load_point_compliance_m_per_n