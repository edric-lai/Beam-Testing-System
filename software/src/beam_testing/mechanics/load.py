"""Single downward point load"""
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class PointLoad:
    """Downward force and its position from support A, in SI units"""
    force_n: float
    position_m: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.force_n) or self.force_n < 0:
            raise ValueError(
                "force_n must be finite and non-negative."
            )
        if not math.isfinite(self.position_m) or self.position_m <= 0:
            raise ValueError(
                "position_m must be finite and greater than zero."
            )