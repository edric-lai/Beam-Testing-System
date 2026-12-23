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