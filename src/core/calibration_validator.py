"""MVL calibration assessment, independent of GUI and numerical solvers.

Ranges are taken from the current MVL code and manuscript tables, not an
independent reconstruction of the original experimental datasets.
Input ranges are assessed before calculation; selected output ranges are
assessed after calculation. Physical/mathematical validity remains the
responsibility of the solver.
"""
from dataclasses import dataclass
import math

STRICT = 'strict'
WARNING = 'warning'
IGNORE = 'ignore'
POLICIES = (STRICT, WARNING, IGNORE)


@dataclass(frozen=True)
class Limit:
    label: str
    unit: str
    minimum: float
    maximum: float
    read: object
    lower_inclusive: bool = True

    def check(self, model, sample, parameters):
        value = float(self.read(model, sample, parameters))
        if not math.isfinite(value):
            raise ValueError(f'{self.label} must be finite.')
        lower_ok = value >= self.minimum if self.lower_inclusive else value > self.minimum
        if lower_ok and value <= self.maximum:
            return None
        op = '[' if self.lower_inclusive else '('
        return (f'{model.name}: {self.label} = {value:g} {self.unit}; '
                f'checked range {op}{self.minimum:g}, {self.maximum:g}] {self.unit}.')


def sample_limit(label, unit, lo, hi, attribute):
    return Limit(label, unit, lo, hi, lambda m, s, p: getattr(s, attribute))


def parameter_limit(label, unit, lo, hi, key):
    return Limit(label, unit, lo, hi, lambda m, s, p: p[key] if key in p else m.parameters[key]['default'])


def water(maximum):
    return sample_limit('H₂O', 'wt%', 0, maximum, 'H2O')


def crystals(lo, hi):
    return sample_limit('Crystals', 'vol%', lo, hi, 'crystals')


# Shaw silica and Giordano individual oxide ranges are intentionally deferred
# until their compositional basis is verified. Valdivia 2025's coordinate
# bounds and Mueller's relative consistency proxy guard are not relaxed.
LIMITS = {
    'Shaw (1972)': (water(12),),
    'Hui & Zhang (2007)': (water(12.3), sample_limit('Temperature', '°C', 299.85, math.inf, 'temperature')),
    'Giordano et al. (2008)': (water(8), sample_limit('Temperature', '°C', 245, 1705, 'temperature')),
    'Vetere et al. (2008)': (water(6.2), Limit('Fe²⁺/Fe total', 'fraction', .3, 1, lambda m,s,p: m.calculate_fe_ratio(s), False)),
    'Di Genova et al. (2023)': (Limit('H₂O', 'mol%', 0, 12, lambda m,s,p: m.calculate_water_mol_percent(s)),),
    'Valdivia et al. (2023)': (water(10),),
    'Fanesi et al. (2025)': (water(5),),
    'Valdivia et al. (2025)': (),
    'Dominijanni et al. (2026)': (water(5.18),),
    'Stopponi et al. (2026)': (Limit('Excess alkalis', 'mol%', -.15, 17.93, lambda m,s,p: m.calculate_excess_alkalis(s)),),
    'Roscoe (1952)': (),
    'Krieger & Dougherty (1959)': (),
    'Caricchi et al. (2007)': (crystals(0,80), parameter_limit('Strain rate', 's⁻¹', 1e-7, 10**-.5, 'strain_rate')),
    'Costa et al. (2009)': (crystals(0,80),),
    'Vona et al. (2011)': (crystals(6,27), parameter_limit('Aspect ratio', 'ratio', 5.57,7.25,'rp'), parameter_limit('Strain rate','s⁻¹',.02,4.26,'gamma')),
    'Mueller et al. (2011)': (parameter_limit('Aspect ratio','ratio',.04,22,'rp'),),
    'Faroughi & Huber (2015)': (),
    'Liu et al. (2017)': (),
    'Mackenzie (1950)': (),
    'Pal (2003)': (),
    'Mader et al. (2013)': (),
    'Vona et al. (2016)': (sample_limit('Vesicles','vol%',0,66,'Vesicles'),),
}

NOTES = {
    'Shaw (1972)': 'Water range is approximate; silica basis requires verification.',
    'Vetere et al. (2008)': 'Composition-specific: Unzen andesite.',
    'Di Genova et al. (2023)': 'Composition-specific: peridotite melts.',
    'Valdivia et al. (2023)': 'Composition-specific: nanolite-free Stromboli basalt.',
    'Fanesi et al. (2025)': 'Composition-specific: Pozzolane Nere tephriphonolite.',
    'Valdivia et al. (2025)': 'Anhydrous AND0–AND100 series; composition not independently assessed.',
    'Dominijanni et al. (2026)': 'Composition-specific: Pollena phonotephrite.',
    'Stopponi et al. (2026)': 'Anhydrous haplogranitic melts.',
    'Costa et al. (2009)': 'Checked model application range, not a universal experimental calibration.',
    'Vona et al. (2011)': 'Experimental ranges from existing model metadata; basaltic magmas.',
}


class CalibrationError(ValueError):
    """Strict policy rejected a point outside checked ranges."""


def assess(model, sample, parameters=None, policy=WARNING):
    """Return structured assessment; never modify inputs or evaluate viscosity."""
    if policy not in POLICIES:
        raise ValueError(f'Unknown calibration policy: {policy}')
    limits = LIMITS.get(model.name, ())
    note = NOTES.get(model.name, '')
    if policy == IGNORE:
        return dict(model=model.name, status='not_assessed', warnings=[], note=note)
    messages = [message for limit in limits
                if (message := limit.check(model, sample, parameters or {})) is not None]
    if messages and policy == STRICT:
        raise CalibrationError('\n'.join(messages))
    status = 'outside_calibration' if messages else ('within_checked_limits' if limits else 'not_assessed')
    return dict(model=model.name, status=status, warnings=messages, note=note)


# Output calibration checks are enabled explicitly for these two models.
# The numerical bounds are read from their own metadata (single source).
MELT_OUTPUT_MODELS = frozenset((
    'Vetere et al. (2008)',
    'Hui & Zhang (2007)',
))


def assess_melt_output(model, log10_eta, assessment, policy=WARNING, *, details=None):
    """Merge post-calculation viscosity checks into the input assessment."""
    if policy not in POLICIES:
        raise ValueError(f'Unknown calibration policy: {policy}')
    if policy == IGNORE or model.name not in MELT_OUTPUT_MODELS:
        return assessment

    value = float(log10_eta)
    if not math.isfinite(value):
        raise ValueError('Melt viscosity result must be finite.')
    messages = []
    if model.name == 'Vetere et al. (2008)' and details is not None:
        temperature = float(details['temperature_K'])
        tg = float(details['Tg_K'])
        if not math.isfinite(temperature) or not math.isfinite(tg):
            raise ValueError('Temperature and Tg must be finite.')
        if temperature <= tg:
            messages.append(
                f'{model.name}: T = {temperature - 273.15:.6g} °C; '
                f'below or at Tg = {tg - 273.15:.6g} °C. '
                'Prediction is an extrapolation below or at the glass transition.'
            )

    lo, hi = model.model_output_limits['log10_eta']
    if (lo is not None and value < lo) or (hi is not None and value > hi):
        if lo is None:
            bounds = f'≤ {hi:g}'
        elif hi is None:
            bounds = f'≥ {lo:g}'
        else:
            bounds = f'[{lo:g}, {hi:g}]'
        messages.append(
            f'{model.name}: log₁₀ηₘ (Pa s) = {value:.4g}; '
            f'checked experimental viscosity range {bounds}.'
        )
    if not messages:
        return assessment
    if policy == STRICT:
        raise CalibrationError('\n'.join(messages))
    return dict(assessment, status='outside_calibration',
                warnings=[*assessment['warnings'], *messages])
