"""Physical properties of a uniform rectangular beam"""
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class RectangularBeam:
    """Represents a rectangular beam using SI units"""
    span_m: float
    width_m: float
    height_m: float
    youngs_modulus_pa: float

    def __post_init__(self) -> None:
        """Reject invalid physical properties during construction"""
        properties = {
            "span_m": self.span_m,
            "width_m": self.width_m,
            "height_m": self.height_m,
            "youngs_modulus_pa": self.youngs_modulus_pa,
        }

        for name, value in properties.items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(
                    f"{name} must be finite and greater than zero."
                )
            
    @property
    def second_moment_m4(self) -> float:
        """Second moment of area about the centroidal bending axis"""
        return self.width_m * self.height_m**3 / 12
    
    @property
    def flexural_rigidity_nm2(self) -> float:
        """Flexural rigidity, EI, in N*m^2"""
        return self.youngs_modulus_pa * self.second_moment_m4