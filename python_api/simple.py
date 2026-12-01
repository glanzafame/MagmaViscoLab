"""User-friendly batch API backed exclusively by the original Calculator."""
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.resources import files, as_file
from pathlib import Path
from copy import deepcopy
import json
import math
from pprint import pformat
import pandas as pd
from .api import Calculator
from .sample_api import Sample, OXIDES
from .model_catalog import CATALOG
from .core.calibration_validator import LIMITS, MELT_OUTPUT_MODELS
from .data_io.data_reader import load_data
from .data_io.input_template import create_input_template

_PARAMETER_HELP = {
    'Krieger1959': {'phi_m': ('Maximum packing fraction (0–1)', 'fraction'), 'intrinsic_viscosity': ('Intrinsic viscosity', 'dimensionless')},
    'Caricchi2007': {'strain_rate': ('Strain rate', 's⁻¹')},
    'Costa2009': {'phi_star': ('Critical solid fraction (0–1)', 'fraction'), 'gamma_exponent': ('Sharpness of rheological transition', 'dimensionless'), 'xi': ('Viscosity near rheological transition', 'dimensionless')},
    'Vona2011': {'rp': ('Crystal aspect ratio R', 'dimensionless'), 'alpha': ('Empirical shear-thinning parameter', 'dimensionless'), 'gamma': ('Strain rate', 's⁻¹')},
    'Mueller2011': {'rp': ('Crystal aspect ratio', 'dimensionless')},
    'Liu2017': {'eta_r_max': ('Maximum relative viscosity', 'dimensionless'), 'k': ('Controls critical solid fraction', 'dimensionless'), 'n': ('Controls onset and shape of rheological transition', 'dimensionless')},
    'Pal2003': {'mode': ('Capillary-number regime', 'choice')},
    'Mader2013': {'mode': ('Capillary-number regime', 'choice')},
    'Vona2016': {'alpha': ('Empirical fitting parameter', 'dimensionless'), 'beta': ('Empirical fitting parameter', 'dimensionless')},
}

@dataclass(frozen=True)
class ModelSelection:
    """A selected model and its explicit overrides; no calculation is performed."""
    alias: str
    _overrides: tuple = ()

    @property
    def parameters(self):
        return dict(self._overrides)

    def __repr__(self):
        return f"{self.alias}({', '.join(f'{k}={v!r}' for k, v in self._overrides)})"


def _alias(name):
    if not isinstance(name, str):
        raise TypeError('Model name must be a string or a model selector.')
    key = name.strip().casefold()
    for a, entry in CATALOG.items():
        if key in (a.casefold(), entry['name'].casefold()):
            return a
    raise ValueError(f'Unknown model {name!r}. Use mvl.models() for available names.')


def _normalize_mode(value):
    if isinstance(value, str):
        modes = {'low ca': 'low Ca (spherical vesicles)', 'high ca': 'high Ca (deformed vesicles)'}
        return modes.get(value.strip().casefold(), value)
    return value


def select(model, **parameters):
    """Create a named model selection. Omitted parameters retain original defaults."""
    alias = _alias(model)
    overrides = {k: v for k, v in parameters.items() if v is not None}
    if 'mode' in overrides:
        overrides['mode'] = _normalize_mode(overrides['mode'])
    return ModelSelection(alias, tuple(overrides.items()))


def models(group=None):
    """Display model aliases grouped into melt, crystal and vesicle columns."""
    groups = ('melt', 'crystal', 'vesicle')
    if group is not None and group not in groups:
        raise ValueError(f'Unknown model group: {group}')
    return pd.DataFrame({g: pd.Series([a for a, e in CATALOG.items() if e['group'] == g], dtype='object')
                         for g in groups if group is None or group == g}).fillna('')


class ModelInfo(dict):
    """Readable console summary, also accessible as a dictionary."""
    def __str__(self):
        lines = [f"{self['alias']} — {self['name']} ({self['group']})", f"Reference: {self['equations']}", self['field_of_application'], '', 'Editable parameters:']
        for k, d in self['parameters'].items():
            lines.append(f"  {k}: {d['description']} [{d['unit']}]; default = {d.get('default')!r}")
            if 'options' in d:
                lines.append('    Options: ' + '; '.join(d['options']))
        if not self['parameters']:
            lines.append('  None (sample inputs only).')
        lines.extend(['', 'Symbols: ' + self['symbols'], '', 'Implemented calibration checks:'])
        for d in self['calibration_checks']:
            lines.append('  ' + d)
        if not self['calibration_checks']:
            lines.append('  No configurable numerical range checks.')
        if self['calibration_note']:
            lines.append('Note: ' + self['calibration_note'])
        if self.get('fixed_melt_physical_parameters'):
            lines.append('Fixed inputs: ' + pformat(self['fixed_melt_physical_parameters']))
        lines.append('The checks do not establish full experimental applicability.')
        return '\n'.join(lines)

    __repr__ = __str__


def info(model):
    """Return documentation, parameters/defaults and actual policy checks."""
    alias = _alias(model.alias if isinstance(model, ModelSelection) else model)
    entry = CATALOG[alias]
    data = Calculator().model_info(entry['group'], entry['name'])
    for k, d in data.get('parameters', {}).items():
        d['description'], d['unit'] = _PARAMETER_HELP.get(alias, {}).get(k, (d.get('label', k), 'see User Guide'))
    checks = []
    for limit in LIMITS.get(entry['name'], ()):
        lo = '≤' if limit.lower_inclusive else '<'
        end = f' ≤ {limit.maximum:g}' if math.isfinite(limit.maximum) else ''
        checks.append(f'{limit.minimum:g} {lo} {limit.label}{end} ({limit.unit})')
    if entry['name'] in MELT_OUTPUT_MODELS:
        lo, hi = data['model_output_limits']['log10_eta']
        checks.append('log10 melt viscosity: ' + (f'≥ {lo:g}; ' if lo is not None else '') + (f'≤ {hi:g}' if hi is not None else ''))
        if alias == 'Vetere2008':
            checks.append('T > Tg (composition-dependent)')
    return ModelInfo({**data, **deepcopy(entry), 'alias': alias, 'calibration_checks': checks})


def load(filename):
    """Read the desktop Excel/CSV input format into a list of Sample objects."""
    frame = load_data(filename)
    frame.columns = [str(c).strip() for c in frame.columns]
    if frame.columns.duplicated().any():
        raise ValueError('Duplicate input column names.')
    if not {'Sample', 'Temperature'}.issubset(frame.columns):
        raise ValueError('Input must contain Sample and Temperature columns. Use mvl.template().')
    if frame.empty:
        raise ValueError('Input contains no samples.')
    if frame['Temperature'].isna().any() or any(not str(x).strip() for x in frame['Temperature']):
        raise ValueError('Temperature must be specified for each sample.')
    samples = [Sample.from_dict(row).validate() for row in frame.to_dict(orient='records')]
    _validate_names(samples)
    return samples


def _validate_names(samples):
    names = [str(s.name).strip() for s in samples]
    if any(not n for n in names) or len(set(names)) != len(names):
        raise ValueError('Sample names must be non-empty and unique.')


def template(filename='samples.xlsx'):
    """Generate the canonical desktop input template (XLSX or CSV)."""
    path = Path(filename)
    create_input_template(path)
    return path


def example():
    """Return the three unmodified desktop template samples."""
    with as_file(files(__package__).joinpath('input_template.csv')) as path:
        return load(path)


def _resolve(calc, group, model):
    spec = model if isinstance(model, ModelSelection) else select(model)
    alias = _alias(spec.alias)
    entry = CATALOG[alias]
    if entry['group'] != group:
        raise ValueError(f'{alias} is a {entry["group"]} model, not a {group} model.')
    params = calc._params(group, entry['name'], spec.parameters)
    definitions = calc.model_info(group, entry['name']).get('parameters', {})
    for k, value in params.items():
        if 'options' in definitions[k] and value not in definitions[k]['options']:
            raise ValueError(f'{alias}.{k} must be one of {definitions[k]["options"]}')
    return entry['name'], params


def _batch(samples, *, melt, crystal=None, vesicle=None, calibration='warning', outputs=None):
    if isinstance(samples, Sample):
        items = [samples]
    else:
        if isinstance(samples, (str, bytes, Mapping, pd.DataFrame)):
            raise TypeError('Pass a Sample or iterable of Samples (use mvl.load for files).')
        items = list(samples)
    if not items or any(not isinstance(s, Sample) for s in items):
        raise ValueError('Pass at least one magmaviscolab.Sample.')
    if len(items) > 1:
        _validate_names(items)
    calc = Calculator(calibration)
    settings = {}
    for group, model in [('melt', melt), ('crystal', crystal), ('vesicle', vesicle)]:
        if model is not None:
            name, params = _resolve(calc, group, model)
            settings[group + '_model'] = name
            settings[group + '_parameters'] = params
    if 'melt_model' not in settings:
        raise ValueError('Specify a melt model.')
    if outputs is None:
        outputs = ['log10_eta_m']
        if crystal is not None:
            outputs += ['log10_eta_mc', 'eta_r_c']
        if vesicle is not None:
            outputs += ['log10_eta_mb', 'eta_r_b']
        if crystal is not None and vesicle is not None:
            outputs = list(calc._engine.OUTPUT_PHASES)
    rows = []
    for sample in items:
        result = calc.calculate(sample, outputs=outputs, **settings)
        meta = result.pop('calibration')
        row = {'Sample': sample.name, **result, 'calibration_policy': meta['policy'],
               'calibration_status': meta['status'], 'calibration_warnings': '\n'.join(meta['warnings']),
               'calibration_details': json.dumps(meta['models'], ensure_ascii=False)}
        row.update({k: json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, dict) else v
                    for k, v in settings.items()})
        # Preserve numerical inputs and exact model settings in CSV/XLSX exports.
        row.update({k: getattr(sample, k) for k in OXIDES})
        row.update(Temperature=sample.temperature, Crystals=sample.crystals, Vesicles=sample.Vesicles)
        rows.append(row)
    return pd.DataFrame(rows)


def calculate(samples, *, melt, crystal=None, vesicle=None, calibration='warning'):
    """Return a DataFrame of all outputs applicable to the selected models."""
    return _batch(samples, melt=melt, crystal=crystal, vesicle=vesicle, calibration=calibration)


def melt(samples, *, model, calibration='warning'):
    """Melt viscosity (one row per sample)."""
    return _batch(samples, melt=model, calibration=calibration, outputs=('log10_eta_m',))


def melt_crystals(samples, *, melt, crystal, calibration='warning'):
    """Melt + crystal viscosity."""
    return _batch(samples, melt=melt, crystal=crystal, calibration=calibration, outputs=('log10_eta_mc',))


def melt_bubbles(samples, *, melt, vesicle, calibration='warning'):
    """Melt + bubble viscosity."""
    return _batch(samples, melt=melt, vesicle=vesicle, calibration=calibration, outputs=('log10_eta_mb',))


def magma(samples, *, melt, crystal, vesicle, calibration='warning'):
    """Three-phase viscosity."""
    return _batch(samples, melt=melt, crystal=crystal, vesicle=vesicle, calibration=calibration, outputs=('log10_eta_mcb',))
