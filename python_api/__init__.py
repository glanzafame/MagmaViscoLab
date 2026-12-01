"""MagmaViscoLab standalone numerical API."""
from .sample_api import Sample, OXIDES
from .core.calibration_validator import CalibrationError
from .api import (Calculator, CalibrationWarning, list_models, model_info,
                  melt_viscosity, melt_crystal_viscosity, melt_bubble_viscosity,
                  magma_viscosity, calculate_all)

from .core.version import APP_VERSION
from .simple import (ModelSelection, select, models, info, load, template, example,
                     calculate, melt, melt_crystals, melt_bubbles, magma)
from .selectors import *
from .plotting import PlotResult, plot2d, plot3d, compare
from .selectors import __all__ as _selector_names

__version__ = "1.1"
__all__ = ["Sample", "OXIDES", "Calculator", "CalibrationError", "CalibrationWarning",
           "list_models", "model_info", "melt_viscosity", "melt_crystal_viscosity",
           "melt_bubble_viscosity", "magma_viscosity", "calculate_all", "__version__"]

__all__ += ["ModelSelection", "select", "models", "info", "load", "template", "example", "calculate", "melt", "melt_crystals", "melt_bubbles", "magma"] + _selector_names
__all__ += ["PlotResult", "plot2d", "plot3d", "compare"]
