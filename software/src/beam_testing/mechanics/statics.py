"""Static equilibrium for a simply supported beam"""
from dataclasses import dataclass

from .beam import RectangularBeam
from .load import PointLoad

@dataclass(frozen=True)
class SupportReactions:
    """Upward reaction forces at supports A and B, in newtons"""
    a_n: float
    b_n: float

def calculate_support_reactions(
        beam: RectangularBeam,
        load: PointLoad,
) -> SupportReactions:
    """Calculate support reactions for a singular interior point load"""
    span = beam.span_m
    position = load.position_m

    if position >= span:
        raise ValueError(
            "The point load must lie strictly between the supports."
        )
    
    reaction_a = load.force_n * ((span - position) / span)
    reaction_b = load.force_n * (position / span)

    return SupportReactions(reaction_a, reaction_b)