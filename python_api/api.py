"""Public Python interface. All numerical evaluations delegate to ViscosityEngine."""
from collections.abc import Mapping
from copy import deepcopy
import warnings
from .sample_api import Sample
from .core.viscosity_engine import ViscosityEngine
from .core.calibration_validator import NOTES, WARNING

class CalibrationWarning(UserWarning):
    """A finite result lies outside one or more implemented calibration limits."""

class Calculator:
    """Reusable calculator, with explicit model names and optional parameter mappings."""
    def __init__(self, calibration_policy="warning", *, emit_warnings=True):
        self._engine = ViscosityEngine(calibration_policy)
        self.emit_warnings = emit_warnings
        for group, expected in {"melt": 10, "crystal": 8, "vesicle": 4}.items():
            if len(self._engine.get_model_names(group)) != expected:
                raise RuntimeError(f"Incomplete {group} model registry")

    def list_models(self, group=None):
        """Return display names for one group, or a dictionary of all groups."""
        if group is None:
            return {g: self.list_models(g) for g in self._engine.MODEL_MANAGERS}
        return tuple(sorted(self._engine.get_model_names(group)))

    def model_info(self, group, model):
        """Return parameter definitions/defaults and original model metadata."""
        if group not in self._engine.MODEL_MANAGERS:
            raise ValueError(f"Unknown model group: {group}")
        m = getattr(self._engine, self._engine.MODEL_MANAGERS[group]).get_model(model)
        keys = ("parameters", "required_oxides", "required_melt_physical_parameters",
                "fixed_melt_physical_parameters", "computed_fields", "model_parameter_limits",
                "model_physical_limits", "model_composition_limits", "model_output_limits")
        return {"name": m.name, "group": group, **{k: deepcopy(getattr(m,k)) for k in keys if hasattr(m,k)},
                "calibration_note": NOTES.get(m.name, "")}

    def _params(self, group, model, params):
        definitions = self.model_info(group, model).get("parameters", {})
        if params is not None and not isinstance(params, Mapping):
            raise TypeError(f"{group}_parameters must be a mapping")
        params = dict(params or {})
        unknown = set(params) - set(definitions)
        if unknown:
            raise ValueError(f"Unknown parameters for {model}: {sorted(map(str, unknown))}")
        values = {k: deepcopy(v["default"]) for k,v in definitions.items() if "default" in v}
        values.update(params)
        return values

    def calculate(self, sample, *, melt_model=None, crystal_model=None, vesicle_model=None,
                  melt_parameters=None, crystal_parameters=None, vesicle_parameters=None,
                  outputs=None, calibration_policy=None):
        """Calculate selected engine outputs. Defaults to all six outputs."""
        if not isinstance(sample, Sample):
            raise TypeError("sample must be a magmaviscolab.Sample")
        sample = deepcopy(sample).validate()
        outputs = self._engine._normalize_outputs(outputs)
        required = {p for o in outputs for p in self._engine.OUTPUT_PHASES[o]}
        settings = {}
        for group, name, params in (("melt",melt_model,melt_parameters),
                                    ("crystal",crystal_model,crystal_parameters),
                                    ("vesicle",vesicle_model,vesicle_parameters)):
            if group not in required:
                continue
            if name is None:
                raise ValueError(f"Specify {group}_model for the requested outputs")
            settings[group+"_model"] = name
            settings[group+"_parameters"] = self._params(group,name,params)
        if "melt" in required:
            self._engine._validate_comparison_melt_inputs(sample, melt_model)
        if calibration_policy is not None:
            settings["calibration_policy"] = calibration_policy
        result = self._engine.calculate_outputs(sample, settings, outputs)
        if self.emit_warnings and result["calibration"]["policy"] == WARNING:
            for message in result["calibration"]["warnings"]:
                warnings.warn(message, CalibrationWarning, stacklevel=3)
        return result

    def melt_viscosity(self, sample, *, melt_model, melt_parameters=None, calibration_policy=None):
        return self.calculate(sample, melt_model=melt_model, melt_parameters=melt_parameters,
                              calibration_policy=calibration_policy, outputs=("log10_eta_m",))

    def melt_crystal_viscosity(self, sample, *, melt_model, crystal_model,
                               melt_parameters=None, crystal_parameters=None, calibration_policy=None):
        return self.calculate(sample, melt_model=melt_model, crystal_model=crystal_model,
                              melt_parameters=melt_parameters, crystal_parameters=crystal_parameters,
                              calibration_policy=calibration_policy, outputs=("log10_eta_mc",))

    def melt_bubble_viscosity(self, sample, *, melt_model, vesicle_model,
                              melt_parameters=None, vesicle_parameters=None, calibration_policy=None):
        return self.calculate(sample, melt_model=melt_model, vesicle_model=vesicle_model,
                              melt_parameters=melt_parameters, vesicle_parameters=vesicle_parameters,
                              calibration_policy=calibration_policy, outputs=("log10_eta_mb",))

    def magma_viscosity(self, sample, *, melt_model, crystal_model, vesicle_model,
                        melt_parameters=None, crystal_parameters=None, vesicle_parameters=None,
                        calibration_policy=None):
        return self.calculate(sample, melt_model=melt_model, crystal_model=crystal_model,
                              vesicle_model=vesicle_model, melt_parameters=melt_parameters,
                              crystal_parameters=crystal_parameters, vesicle_parameters=vesicle_parameters,
                              calibration_policy=calibration_policy, outputs=("log10_eta_mcb",))


def list_models(group=None):
    return Calculator().list_models(group)


def model_info(group, model):
    return Calculator().model_info(group, model)


def melt_viscosity(sample, *, melt_model, melt_parameters=None, calibration_policy="warning"):
    return Calculator(calibration_policy).melt_viscosity(sample, melt_model=melt_model, melt_parameters=melt_parameters)


def melt_crystal_viscosity(sample, *, melt_model, crystal_model, melt_parameters=None,
                           crystal_parameters=None, calibration_policy="warning"):
    return Calculator(calibration_policy).melt_crystal_viscosity(sample, melt_model=melt_model,
        crystal_model=crystal_model, melt_parameters=melt_parameters, crystal_parameters=crystal_parameters)


def melt_bubble_viscosity(sample, *, melt_model, vesicle_model, melt_parameters=None,
                          vesicle_parameters=None, calibration_policy="warning"):
    return Calculator(calibration_policy).melt_bubble_viscosity(sample, melt_model=melt_model,
        vesicle_model=vesicle_model, melt_parameters=melt_parameters, vesicle_parameters=vesicle_parameters)


def magma_viscosity(sample, *, melt_model, crystal_model, vesicle_model, melt_parameters=None,
                    crystal_parameters=None, vesicle_parameters=None, calibration_policy="warning"):
    return Calculator(calibration_policy).magma_viscosity(sample, melt_model=melt_model,
        crystal_model=crystal_model, vesicle_model=vesicle_model, melt_parameters=melt_parameters,
        crystal_parameters=crystal_parameters, vesicle_parameters=vesicle_parameters)


def calculate_all(sample, *, melt_model, crystal_model, vesicle_model, melt_parameters=None,
                  crystal_parameters=None, vesicle_parameters=None, calibration_policy="warning"):
    return Calculator(calibration_policy).calculate(sample, melt_model=melt_model,
        crystal_model=crystal_model, vesicle_model=vesicle_model, melt_parameters=melt_parameters,
        crystal_parameters=crystal_parameters, vesicle_parameters=vesicle_parameters)
