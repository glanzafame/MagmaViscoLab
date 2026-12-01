# MagmaViscoLab Python — simplified API (1.1)

The Python interface uses the canonical desktop MVL 1.1 scientific sources. The Python distribution uses the same version number (1.1) as desktop MVL. The simplified interface does not change the numerical equations, coefficients or calibration policy. Existing advanced API calls remain supported. Version 1.1 is available on [PyPI](https://pypi.org/project/magmaviscolab/1.1/).

## Installation

From the folder containing the new wheel:

```bash
python -m pip install magmaviscolab-1.1-py3-none-any.whl
```

Requires pandas and openpyxl (for Excel support). No Qt installation is needed. Restart any open Python interpreter or notebook kernel after installing. If replacing a previously installed development wheel with the same or a higher version number, explicitly uninstall it first or use `--force-reinstall --no-deps` if dependencies are already installed.

## Quick start: no composition dictionary required

```python
import magmaviscolab as mvl

samples = mvl.example()  # Basalt, Andesite and Rhyolite: desktop input template
results = mvl.melt(samples, model="Giordano2008")
print(results[["Sample", "log10_eta_m"]].to_string(index=False))
```

## Use your own samples

```python
mvl.template("samples.xlsx")  # or samples.csv; save/edit the generated file
samples = mvl.load("samples.xlsx")
```

`load()` reads the first worksheet of an XLSX workbook or a CSV using the desktop readers. `Sample` and `Temperature` columns are required, names must be unique and non-empty, and missing/blank oxide values and phase fractions default to zero (desktop convention). The temperature must be specified. Oxide concentrations are wt%, temperature °C, crystals/vesicles vol%. Inputs are not automatically normalised. `mvl.example()` returns a fresh list of samples each time. A single `mvl.Sample` or iterable of samples also works with the simplified calculation functions.

## Discover models and their parameters

```python
print(mvl.models())
print(mvl.models("crystal"))
print(mvl.info("Vona2011"))
```

`info()` includes the reference equation numbers, documented field of application, symbols, editable parameter meanings/units/defaults, choices, fixed inputs where present, and a separate list of the implemented calibration checks. Descriptive material is drawn from the included desktop User Guide; the implemented checks are read from the core. The two need not cover the same conditions. Full original names are also accepted by the simplified API. The `ModelInfo` object is dictionary-like, for example `mvl.info("Vona2011")["parameters"]`.

## Select models with defaults or set their parameters

```python
# Default model parameters are taken from the original model registry.
results = mvl.calculate(samples, melt="Giordano2008", crystal="Roscoe1952", vesicle="Mader2013")

# Explicit keyword arguments, with editor autocomplete for the model selectors.
results = mvl.calculate(
    samples,
    melt=mvl.Giordano2008(),
    crystal=mvl.Vona2011(rp=6, alpha=0.06, gamma=0.1),
    vesicle=mvl.Mader2013(mode="low Ca"),
    calibration="strict",
)
print(results[["Sample", "log10_eta_m", "log10_eta_mc", "log10_eta_mb", "log10_eta_mcb"]].to_string(index=False))
results.to_excel("results.xlsx", index=False)
results.to_csv("results.csv", index=False)
```

All 22 models have named selector functions (see `models()`). `Pal2003` and `Mader2013` accept `mode="low Ca"` or `mode="high Ca"`, or the full original option text. `mvl.select("Vona2011", rp=6)` is the equivalent general selector. Omitted keyword arguments use current registry defaults; these defaults are not necessarily within the checked calibration interval (e.g. Vona 2011 defaults to `rp=2`, while its checked interval is 5.57–7.25). No model is silently selected.

## Dedicated viscosity functions

```python
mvl.melt(samples, model="Giordano2008")
mvl.melt_crystals(samples, melt="Giordano2008", crystal=mvl.Vona2011(rp=6))
mvl.melt_bubbles(samples, melt="Giordano2008", vesicle=mvl.Mader2013(mode="high Ca"))
mvl.magma(samples, melt="Giordano2008", crystal=mvl.Vona2011(rp=6), vesicle="Mader2013")
```

These return pandas DataFrames with one row per sample, even for a single sample. `calculate()` returns all six outputs when all three groups are selected, otherwise only outputs supported by the specified groups. The output columns include the inputs, full model names, parameter JSON, calibration policy/status/warnings and detailed calibration metadata, so they are retained in CSV and Excel exports. Logarithmic viscosity is dimensionless (base-10 logarithm of the numerical value in Pa s); relative factors are dimensionless. A batch stops at the first failed calculation, rather than silently skipping samples. `warning` is the default policy; `strict` rejects points outside implemented calibration limits, and `ignore` suppresses configurable calibration checks. Mandatory model constraints remain active.

The separate advanced API (`Sample.from_composition`, `Calculator`, `calculate_all`, `melt_viscosity`, `melt_crystal_viscosity`, `melt_bubble_viscosity`, `magma_viscosity`, `list_models`, `model_info`) is unchanged. It returns the original dictionaries instead of DataFrames. See below for the original documentation and benchmark instructions.

## Verification

Run tests from the generated standalone source directory after installing the wheel, not from the desktop `python_api` template directory:

```bash
python -m pytest -q tests/test_api.py tests/test_simple.py
python tests/equation_benchmark.py --out equation_results.csv
```

The simplified interface and original interface were tested with Python 3.13.5 on Linux: 124 pytest cases (92 pre-existing and 32 new) and 107 equation/policy/integration benchmark cases passed. These counts overlap: the 92 original API cases include the 86 equation-level checks. The simplified interface was also smoke-tested on Windows with Python 3.14.6 before the version-only rebuild. The 146 prior author-calculator results are retained, not newly rerun for this interface-only change.

---

## Original advanced API documentation

# MagmaViscoLab Python API — 1.1

A standalone, GUI-independent Python interface to the 22 MVL rheological models.
The original desktop Sample class is retained; pandas is required for its input conversion.
The public Sample inherits the desktop class and adds convenience methods. No Qt dependency.
The package is generated from the supplied complete MVL 1.1 source tree, with only
internal import names adjusted. Equations, coefficients and calibration limits are unchanged.

## Installation

From the extracted source directory: `python -m pip install .`
Or install the supplied wheel: `python -m pip install magmaviscolab-1.1-py3-none-any.whl`.
Install the published version with `python -m pip install magmaviscolab==1.1`,
or `python -m pip install "magmaviscolab[plot]==1.1"` for optional plotting.
Python >=3.10 is declared based on syntax; automated tests were performed on
Python 3.13 (Linux), with additional installation and functional testing on Windows.

## Quick start

```python
import magmaviscolab as mvl

sample = mvl.Sample.from_composition({
    'SiO2': 49.5, 'TiO2': 1.8, 'Al2O3': 16.5, 'FeO': 9.2,
    'Fe2O3': 2.1, 'MnO': 0.2, 'MgO': 7.5, 'CaO': 9.8,
    'Na2O': 2.5, 'K2O': 0.6, 'P2O5': 0.3, 'H2O': 1.5,
}, temperature=1150, crystals=20, vesicles=10, name='Basalt')

result = mvl.calculate_all(
    sample,
    melt_model='Giordano et al. (2008)',
    crystal_model='Vona et al. (2011)',
    crystal_parameters={'rp': 6.0, 'alpha': 0.06, 'gamma': 0.1},
    vesicle_model='Mader et al. (2013)',
    vesicle_parameters={'mode': 'low Ca (spherical vesicles)'},
    calibration_policy='strict',
)
print(result['log10_eta_mcb'])
print(10 ** result['log10_eta_mcb'])  # Pa s
```

The independent functions `melt_viscosity`, `melt_crystal_viscosity`,
`melt_bubble_viscosity`, and `magma_viscosity` return dictionaries with the requested
quantity and calibration metadata. `calculate_all` returns all six quantities:
`log10_eta_m`, `log10_eta_mc`, `log10_eta_mb`, `log10_eta_mcb`, `eta_r_c`, `eta_r_b`.
Logarithmic values are log10 of viscosity in Pa s; relative factors are dimensionless.
Use `10 ** value` for linear viscosity, subject to floating-point overflow.
No implicit model is selected; omitted model parameters use the original model defaults.

## Model selection and parameters

```python
print(mvl.list_models())
print(mvl.model_info('crystal', 'Vona et al. (2011)')['parameters'])
print(mvl.model_info('vesicle', 'Mader et al. (2013)')['parameters'])
```

Groups: `melt`, `crystal`, `vesicle`. Parameter dictionaries use original source keys.
In particular, Vona 2011 uses `rp` (aspect ratio R), `alpha` and `gamma` (strain rate, s^-1).
The guide in `docs/user_guide/04_viscosity_models.html` provides equations, original
numbering and scientific information; `10_references.html` lists publications.

Oxides are wt%, temperature is °C, crystals and vesicles are vol% (not fractions).
Use `F2O_1` for the fluorine input. Unspecified oxides default to zero; missing
analytical measurements must not be assumed to be zero without scientific justification.
No automatic bulk normalisation is applied; individual solvers perform their original
model-specific conversions. General input checks apply 0–2000 °C, 0–20 wt% water,
and 0–100 vol% for each phase. Three-phase calculations require crystals + vesicles <100.
Dry-only models require zero water; this API rejects incompatible shared inputs.

## Calibration

`strict` rejects points outside implemented limits; `warning` returns valid predictions
with structured warning metadata and emits Python `CalibrationWarning`; `ignore` skips
configurable limits. Mandatory model constraints remain active. The result key
`calibration` contains `policy`, `status`, `warnings`, and per-model assessments.
Not all multidimensional calibration domains are assessed. The original calibration
validator and hard limits are preserved; no new tolerances or molar-mass changes
have been introduced. Some source limits remain mandatory even when extrapolation
is requested. Model metadata is not a guarantee of scientific applicability.

## Repeated calculations

For loops or other packages, reuse `calc = mvl.Calculator('warning')` and call its
methods, or use `calc.calculate(..., outputs=('eta_r_c',))` for a crystal correction
alone. Set `emit_warnings=False` to retain warnings in the result without emitting
Python warnings. The standalone package does not include the desktop GUI. It provides Excel/CSV input/output and optional Matplotlib plotting. See `examples/basic.py`, `examples/temperature_sweep.py` and `examples/plotting_examples.py`.

## Integrated plotting (optional)

Install Matplotlib only if you want to create plots:

```bash
python -m pip install "magmaviscolab-1.1-py3-none-any.whl[plot]"
```

```python
import magmaviscolab as mvl
samples = mvl.example()
r = mvl.plot2d(samples, x="Temperature", start=900, stop=1300, step=10,
               melt=mvl.Giordano2008(), show=False)
r.save("viscosity.png")
r.export("viscosity.csv")
r.show()
```

See [Plotting guide](examples/PLOTTING_GUIDE.md) for `plot3d`, `compare`, all axes and outputs, styling, calibration behaviour and data exports. The functions use the same Calculator and do not modify samples or the desktop core. Matplotlib is imported only when a plot is requested.

## Verification and release status

Run `python -m pip install .[test]` followed by `python -m pytest tests`.
The equation benchmark is separately available in `tests/equation_benchmark.py`.
Run it with `python tests/equation_benchmark.py --out benchmark_results.csv`.
This verifies numerical consistency, not empirical accuracy. Version 1.1 is published
on PyPI. The version-specific Zenodo DOI is pending. Cite the specific MVL version
and original rheological parameterisations; do not use a placeholder DOI as a real citation.

The aggregate calibration status can be `not_assessed` when a selected model
has no implemented configurable checks (e.g. Mader 2013), even in strict mode.
Inspect per-model metadata rather than interpreting this status as a failure.
The HTML guide is included in the source archive, not the wheel. The wheel is a
generated snapshot of the canonical desktop core. Rebuild it after changes to
that core using tools/build_python.py in the combined source repository.
The original desktop files are not edited. The simplified interface was smoke-tested on Windows with Python 3.14.6 before the version-only rebuild.

## Input rows and spreadsheet examples

`Sample.from_dict(row)` uses the original desktop conversion and accepts the
column names in `examples/input_template.csv`. For example:

```python
import csv
with open("examples/input_template.csv", encoding="utf-8-sig") as f:
    samples = [mvl.Sample.from_dict(row) for row in csv.DictReader(f)]
```

Excel support is provided by openpyxl. See the test scripts
for reproducible benchmark commands. Original author workbooks are not redistributed.


## Reproducing author-calculator comparisons

With the seven original workbooks in a directory, run:

```
python tests/spreadsheet_comparison.py --files PATH_TO_WORKBOOKS --out calculator_results
```

The stored results in `tests/author_calculator_results/` were regenerated with the installed wheel. `tests/desktop_results.csv` records the corresponding 107 equation/policy/integration outcomes from the original desktop engine; all outcomes match the installed wheel exactly. Tests are numerical verification rather than empirical validation. The 146 spreadsheet comparisons retain the previously documented Giordano molar-mass discrepancy and calibration boundary warnings.
