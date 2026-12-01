"""Sample definition and input conversion for MagmaViscoLab."""

from copy import deepcopy
from dataclasses import asdict, dataclass
import math
import pandas as pd


OXIDES = (
    "SiO2", "TiO2", "Al2O3", "FeO", "Fe2O3", "MnO", "MgO",
    "CaO", "Na2O", "K2O", "P2O5", "Cr2O3", "H2O", "F2O_1"
)


@dataclass
class Sample:

    # --- Sample identification and composition ---

    name: str = ""

    SiO2: float = 0.0
    TiO2: float = 0.0
    Al2O3: float = 0.0
    FeO: float = 0.0
    Fe2O3: float = 0.0
    MnO: float = 0.0
    MgO: float = 0.0
    CaO: float = 0.0
    Na2O: float = 0.0
    K2O: float = 0.0
    P2O5: float = 0.0
    Cr2O3: float = 0.0
    H2O: float = 0.0
    F2O_1: float = 0.0

    # --- Physical properties ---

    temperature: float = 1200.0
    crystals: float = 0.0
    Vesicles: float = 0.0

    # --- Calculated viscosities and correction factors ---

    log10_eta_m: float | None = None
    log10_eta_mc: float | None = None
    log10_eta_mb: float | None = None
    log10_eta_mcb: float | None = None
    eta_r_c: float | None = None
    eta_r_b: float | None = None

    # --- Object utilities ---

    def copy(self):
        return deepcopy(self)

    def to_dict(self):
        return asdict(self)

    # --- Input conversion ---

    @staticmethod
    def _numeric_value(data, key, default=0.0):

        value = data.get(key, default)

        if pd.isna(value):
            return float(default)

        if isinstance(value, str):
            value = value.strip().replace(",", ".")

            if not value:
                return float(default)

        try:
            value = float(value)

        except (ValueError, TypeError, OverflowError) as error:
            raise ValueError(
                f"Invalid numeric value in column '{key}': {value}"
            ) from error

        if not math.isfinite(value):
            raise ValueError(
                f"Non-finite numeric value in column '{key}'."
            )

        return value

    # --- Construction from imported data ---

    @classmethod
    def from_dict(cls, data):
        """Create a sample from an Excel or CSV row."""

        data = {
            str(key).strip(): value
            for key, value in data.items()
        }

        name = data.get("Sample", "")

        if pd.isna(name):
            name = ""
        elif isinstance(name, float) and name.is_integer():
            name = str(int(name))
        else:
            name = str(name).strip()

        return cls(
            name=name,
            **{
                oxide: cls._numeric_value(data, oxide)
                for oxide in OXIDES
            },
            temperature=cls._numeric_value(
                data, "Temperature", 1200.0
            ),
            crystals=cls._numeric_value(
                data, "Crystals", 0.0
            ),
            Vesicles=cls._numeric_value(
                data, "Vesicles", 0.0
            )
        )