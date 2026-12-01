from collections.abc import Mapping
from copy import deepcopy
from inspect import signature
import math

from models.model_manager import ModelManager
from models.corrections.crystal_manager import CrystalManager
from models.corrections.vesicle_manager import VesicleManager

from core.calibration_validator import (
    assess, assess_melt_output, MELT_OUTPUT_MODELS, POLICIES, STRICT, WARNING
)


class ViscosityEngine:
    """Calculate viscosities, assess calibration and compare models."""

    MODEL_MANAGERS = {
        "melt": "melt_manager",
        "crystal": "crystal_manager",
        "vesicle": "vesicle_manager",
    }

    OUTPUT_PHASES = {
        "log10_eta_m": ("melt",),
        "log10_eta_mc": ("melt", "crystal"),
        "log10_eta_mb": ("melt", "vesicle"),
        "log10_eta_mcb": ("melt", "crystal", "vesicle"),
        "eta_r_c": ("crystal",),
        "eta_r_b": ("vesicle",),
    }

    DEFAULT_COMPARISON_OUTPUTS = {
        "melt": ("log10_eta_m",),
        "crystal": ("eta_r_c",),
        "vesicle": ("eta_r_b",),
    }

    SAMPLE_PHYSICAL_ATTRIBUTES = {
        "temperature": ("temperature", "Temperature", "°C"),
        "water": ("H2O", "H₂O", "wt.%"),
        "crystals": ("crystals", "Crystals", "vol.%"),
        "vesicles": ("Vesicles", "Vesicles", "vol.%"),
    }

    # --- Initialization and model managers -------------------------

    def __init__(self, calibration_policy=WARNING):
        self.melt_manager = ModelManager()
        self.crystal_manager = CrystalManager()
        self.vesicle_manager = VesicleManager()
        self.set_calibration_policy(calibration_policy)

    def get_model_names(self, group):
        if group not in self.MODEL_MANAGERS:
            raise ValueError(f"Unknown model group: {group}")

        manager = getattr(self, self.MODEL_MANAGERS[group])
        return tuple(manager.models.keys())

    # --- Calibration management -----------------------------------

    def set_calibration_policy(self, policy):
        """Set the default calibration policy."""
        if policy not in POLICIES:
            raise ValueError(f"Unknown calibration policy: {policy}")

        self.calibration_policy = policy

    @staticmethod
    def _prepare_model_parameters(model, parameters, policy):
        """Prepare parameters without modifying the original settings."""
        params = dict(parameters or {})
        params.pop("allow_extrapolation", None)

        if "allow_extrapolation" in signature(
            model.calculate
        ).parameters:
            params["allow_extrapolation"] = policy != STRICT

        return params

    @staticmethod
    def _summarize_calibration(assessments, policy):
        """Combine calibration assessments for the required phases."""
        warnings = [
            message
            for item in assessments.values()
            for message in item["warnings"]
        ]

        statuses = {
            item["status"] for item in assessments.values()
        }

        if warnings:
            status = "outside_calibration"
        elif not statuses or "not_assessed" in statuses:
            status = "not_assessed"
        else:
            status = "within_checked_limits"

        return {
            "policy": policy,
            "status": status,
            "warnings": warnings,
            "models": assessments,
        }

    # --- Output and physical validation ---------------------------

    @classmethod
    def _normalize_outputs(cls, outputs):
        """Validate requested outputs and preserve their order."""
        if outputs is None:
            return tuple(cls.OUTPUT_PHASES)

        if isinstance(outputs, str):
            outputs = (outputs,)
        else:
            outputs = tuple(outputs)

        if not outputs:
            raise ValueError(
                "Select at least one viscosity output."
            )

        for name in outputs:
            if not isinstance(name, str) or name not in cls.OUTPUT_PHASES:
                raise ValueError(
                    f"Unknown viscosity output: {name}"
                )

        return tuple(dict.fromkeys(outputs))

    @staticmethod
    def _get_correction_factor(result, phase):
        """Extract a positive and finite relative-viscosity factor."""
        value = float(result["relative_viscosity"])

        if not math.isfinite(value) or value <= 0:
            raise ValueError(
                f"Invalid {phase} relative-viscosity factor."
            )

        return value

    @staticmethod
    def _validate_phase_fractions(sample, outputs):
        """Validate phase fractions independently of calibration policy."""
        required_crystals = any(
            key in outputs
            for key in ("log10_eta_mc", "log10_eta_mcb", "eta_r_c")
        )
        required_vesicles = any(
            key in outputs
            for key in ("log10_eta_mb", "log10_eta_mcb", "eta_r_b")
        )

        phi_c = float(sample.crystals) if required_crystals else 0.0
        phi_b = float(sample.Vesicles) if required_vesicles else 0.0

        if required_crystals:
            if not math.isfinite(phi_c) or not 0 <= phi_c <= 100:
                raise ValueError(
                    "Crystal content must be between 0 and 100 vol.%."
                )

        if required_vesicles:
            if not math.isfinite(phi_b) or not 0 <= phi_b <= 100:
                raise ValueError(
                    "Vesicle content must be between 0 and 100 vol.%."
                )

        if "log10_eta_mcb" in outputs and phi_c + phi_b >= 100:
            raise ValueError(
                "The sum of crystal and vesicle contents "
                "must be lower than 100 vol.%."
            )

        if "log10_eta_mc" in outputs and phi_c >= 100:
            raise ValueError(
                "Crystal-bearing magma must contain a melt fraction."
            )

        if "log10_eta_mb" in outputs and phi_b >= 100:
            raise ValueError(
                "Vesicle-bearing magma must contain a melt fraction."
            )

    # --- Complete viscosity calculation ---------------------------

    def calculate(
        self,
        sample,
        melt_model,
        melt_parameters,
        crystal_model,
        vesicle_model,
        crystal_parameters,
        vesicle_parameters,
        calibration_policy=None,
    ):
        """Calculate all viscosities and relative-viscosity factors."""
        settings = {
            "melt_model": melt_model,
            "melt_parameters": melt_parameters,
            "crystal_model": crystal_model,
            "crystal_parameters": crystal_parameters,
            "vesicle_model": vesicle_model,
            "vesicle_parameters": vesicle_parameters,
        }

        if calibration_policy is not None:
            settings["calibration_policy"] = calibration_policy

        return self.calculate_outputs(sample, settings)

    def calculate_outputs(self, sample, settings, outputs=None):
        """Calculate required phases and return calibration metadata."""
        if not isinstance(settings, Mapping):
            raise TypeError("Model settings must be a mapping.")

        outputs = self._normalize_outputs(outputs)

        required = {
            phase
            for output in outputs
            for phase in self.OUTPUT_PHASES[output]
        }

        policy = settings.get(
            "calibration_policy", self.calibration_policy
        )

        if policy not in POLICIES:
            raise ValueError(
                f"Unknown calibration policy: {policy}"
            )

        self._validate_phase_fractions(sample, outputs)

        assessments = {}
        log10_eta_m = eta_r_c = eta_r_b = None

        # --- Melt viscosity ------------------------------------

        if "melt" in required:
            model = self.melt_manager.get_model(
                settings["melt_model"]
            )

            params = self._prepare_model_parameters(
                model,
                settings.get("melt_parameters"),
                policy,
            )

            assessments["melt"] = assess(
                model, sample, params, policy
            )

            # These models have all configurable input limits checked above.
            # Defer Tg and viscosity limits to the central post-check, even
            # in Strict mode; mandatory numerical guards remain in the model.
            if model.name in MELT_OUTPUT_MODELS:
                params["allow_extrapolation"] = True

            melt_result = model.calculate(
                sample, **params
            )

            log10_eta_m = float(melt_result["log10_eta"])

            if not math.isfinite(log10_eta_m):
                raise ValueError(
                    "Invalid melt viscosity result."
                )

            # Output-dependent calibration can only be assessed after
            # evaluating the selected melt equation.
            assessments["melt"] = assess_melt_output(
                model, log10_eta_m, assessments["melt"], policy,
                details=melt_result.get("details"),
            )

        # --- Crystal correction --------------------------------

        if "crystal" in required:
            model = self.crystal_manager.get_model(
                settings["crystal_model"]
            )

            params = self._prepare_model_parameters(
                model,
                settings.get("crystal_parameters"),
                policy,
            )

            assessments["crystal"] = assess(
                model, sample, params, policy
            )

            crystal_result = model.calculate(
                crystal_fraction=sample.crystals / 100.0,
                **params,
            )

            eta_r_c = self._get_correction_factor(
                crystal_result, "crystal"
            )

        # --- Vesicle correction --------------------------------

        if "vesicle" in required:
            model = self.vesicle_manager.get_model(
                settings["vesicle_model"]
            )

            params = self._prepare_model_parameters(
                model,
                settings.get("vesicle_parameters"),
                policy,
            )

            assessments["vesicle"] = assess(
                model, sample, params, policy
            )

            # Vesicle models receive the fraction in vol.%.
            vesicle_result = model.calculate(
                vesicle_fraction=sample.Vesicles,
                **params,
            )

            eta_r_b = self._get_correction_factor(
                vesicle_result, "bubble"
            )

        # --- Viscosity outputs ---------------------------------

        result = {}

        for output in outputs:

            if output == "eta_r_c":
                result[output] = eta_r_c

            elif output == "eta_r_b":
                result[output] = eta_r_b

            else:
                value = log10_eta_m
                phases = self.OUTPUT_PHASES[output]

                if "crystal" in phases:
                    value += math.log10(eta_r_c)

                if "vesicle" in phases:
                    value += math.log10(eta_r_b)

                if not math.isfinite(value):
                    raise ValueError(
                        f"Invalid viscosity result: {output}"
                    )

                result[output] = value

        # --- Calibration metadata ------------------------------

        result["calibration"] = self._summarize_calibration(
            assessments, policy
        )

        return result

    # --- Conditions fixed by a melt model -------------------------

    def _validate_comparison_melt_inputs(self, sample, model_name):
        """Reject inputs incompatible with fixed model conditions."""
        model = self.melt_manager.get_model(model_name)

        fixed = getattr(
            model, "fixed_melt_physical_parameters", {}
        ) or {}

        for parameter, expected in fixed.items():

            attribute, label, unit = (
                self.SAMPLE_PHYSICAL_ATTRIBUTES.get(
                    parameter, (parameter, parameter, "")
                )
            )

            if not hasattr(sample, attribute):
                raise ValueError(
                    f"Cannot check {model_name}: "
                    f"the shared sample has no {label} value."
                )

            expected = float(expected)
            actual = float(getattr(sample, attribute))

            if not math.isfinite(expected) or not math.isfinite(actual):
                raise ValueError(
                    f"{label} must have a finite value "
                    f"for {model_name}."
                )

            if actual != expected:
                suffix = f" {unit}" if unit else ""

                raise ValueError(
                    f"{model_name} requires "
                    f"{label} = {expected:g}{suffix}; "
                    f"the shared sample has "
                    f"{actual:g}{suffix}. "
                    "Use matching shared inputs or omit this model."
                )

    # --- Same-sample model comparison -----------------------------

    def compare_models(
        self,
        sample,
        group,
        models,
        base_settings=None,
        outputs=None,
        calibration_policy=None,
    ):
        """Compare models using independent sample/settings snapshots.

        Successful results include calibration metadata.
        Individual model failures are collected separately.
        """

        if group not in self.MODEL_MANAGERS:
            raise ValueError(
                f"Unknown model group: {group}"
            )

        if not isinstance(models, Mapping):
            raise TypeError(
                "models must map model names to parameter dictionaries."
            )

        if not models:
            raise ValueError(
                "Select at least one model to compare."
            )

        for name in models:
            if not isinstance(name, str) or not name.strip():
                raise ValueError(
                    "Every compared model must have a non-empty name."
                )

        if base_settings is None:
            base_settings = {}

        if not isinstance(base_settings, Mapping):
            raise TypeError(
                "base_settings must be a mapping."
            )

        outputs = self._normalize_outputs(
            self.DEFAULT_COMPARISON_OUTPUTS[group]
            if outputs is None else outputs
        )

        for output in outputs:
            if group not in self.OUTPUT_PHASES[output]:
                raise ValueError(
                    f"{output} does not depend on the {group} model."
                )

        needs_melt = any(
            "melt" in self.OUTPUT_PHASES[key]
            for key in outputs
        )

        sample_snapshot = deepcopy(sample)
        settings_snapshot = deepcopy(dict(base_settings))

        if calibration_policy is not None:
            settings_snapshot["calibration_policy"] = calibration_policy

        policy = settings_snapshot.get(
            "calibration_policy", self.calibration_policy
        )

        if policy not in POLICIES:
            raise ValueError(
                f"Unknown calibration policy: {policy}"
            )

        settings_snapshot["calibration_policy"] = policy

        results, errors = {}, {}

        for model_name, parameters in models.items():

            try:
                if parameters is None:
                    parameters = {}

                if not isinstance(parameters, Mapping):
                    raise TypeError(
                        "Model parameters must be a mapping or None."
                    )

                current_sample = deepcopy(sample_snapshot)
                settings = deepcopy(settings_snapshot)

                settings[f"{group}_model"] = model_name
                settings[f"{group}_parameters"] = deepcopy(
                    dict(parameters)
                )

                if needs_melt:
                    self._validate_comparison_melt_inputs(
                        current_sample,
                        settings["melt_model"],
                    )

                results[model_name] = self.calculate_outputs(
                    current_sample,
                    settings,
                    outputs,
                )

            except Exception as error:
                errors[model_name] = (
                    str(error) or type(error).__name__
                )

        return {
            "group": group,
            "sample_name": str(
                getattr(sample_snapshot, "name", "")
            ),
            "outputs": outputs,
            "results": results,
            "errors": errors,
        }