"""Public convenience methods on the original MVL desktop Sample class."""
from collections.abc import Mapping
import math
from .core.sample import Sample as DesktopSample, OXIDES
from .core.parameter_limits import PARAMETER_LIMITS

class Sample(DesktopSample):
    """Desktop Sample with convenience methods for scripted input."""
    @classmethod
    def from_composition(cls, composition: Mapping, *, temperature: float,
                         crystals: float = 0, vesicles: float = 0, name: str = "Sample"):
        """Build from a mapping. Unspecified oxides are zero; no renormalisation."""
        if not isinstance(composition, Mapping):
            raise TypeError("composition must be a mapping of oxide names to wt%")
        unknown = set(composition) - set(OXIDES)
        if unknown:
            raise ValueError(f"Unknown oxide names: {sorted(map(str, unknown))}")
        s = cls(name=name, temperature=temperature, crystals=crystals,
                Vesicles=vesicles, **dict(composition))
        s.validate()
        return s

    def validate(self):
        """Check finite input values and general MVL physical input ranges."""
        for key in (*OXIDES, "temperature", "crystals", "Vesicles"):
            try:
                value = float(getattr(self, key))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{key} must be numeric") from exc
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{key} must be finite and non-negative")
            setattr(self, key, value)
        for key, label in (("temperature", "Temperature"), ("H2O", "H₂O"),
                           ("crystals", "Crystals"), ("Vesicles", "Vesicles")):
            _, maximum = PARAMETER_LIMITS[label]
            if getattr(self, key) > maximum:
                raise ValueError(f"{key} must be between 0 and {maximum}")
        return self
