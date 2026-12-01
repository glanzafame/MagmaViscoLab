# MagmaViscoLab 1.1 — desktop and Python distribution

This archive preserves the supplied desktop sources. The original `src/`, `resources/` and `templates/` files have not been changed (Python bytecode caches are omitted). `python_api/` contains the public Python interface, packaging metadata, examples and tests. `tools/build_python.py` generates a namespaced standalone package from the current desktop calculation sources, so the rheological equations have one canonical source.

## Build the standalone wheel

From the root directory, using a new staging path:

```
python tools/build_python.py --out python_build
python -m pip wheel --no-deps ./python_build -w dist
python -m pip install ./dist/magmaviscolab-1.1-py3-none-any.whl
```

The generated source directory is also directly installable with `python -m pip install ./python_build`. Use a new staging directory whenever the desktop core changes. The standalone package requires pandas and openpyxl; it does not require Qt. The desktop launch procedure remains unchanged. The original user guide is copied into the generated source distribution.

## Verification

See `python_api/README.md`. Tests and numerical outputs in `python_api/tests/` were regenerated from the installed wheel based on the supplied full desktop source archive. The 107 benchmark outcomes were identical to those of the original desktop engine. The seven author-calculator comparisons (146 cases) reproduce the earlier results, including the minor Giordano molar-mass discrepancy and calibration endpoint warnings. No scientific implementation was modified.

The build was tested in Python 3.13.5 on Linux, with pandas 2.2.3 available. The simplified interface was also smoke-tested on Windows with Python 3.14.6 before the version-only rebuild. Licence confirmation and publication remain pending. This archive is not an installer for the desktop GUI and is not yet a PyPI release.

For desktop-engine benchmark reproduction, make `src` available on the Python import path before invoking `tools/benchmark_desktop.py` (e.g., in PowerShell: `$env:PYTHONPATH = (Resolve-Path src).Path`). Then run `python tools/benchmark_desktop.py --src src --out desktop_results.csv` with mpmath installed.

## Simplified interface

The new `1.1` wheel adds `load`, `template`, `example`, `models`, `info`, 22 model selectors with explicit signatures, `calculate`, `melt`, `melt_crystals`, `melt_bubbles` and `magma`. See `python_api/README.md` and `python_api/examples/simple.py`. The 124 pytest cases and 107 numerical benchmark tests passed after the extension. Prior external comparisons are retained.

## Optional Python plotting

The wheel now includes `plot2d`, `plot3d`, `compare`, and `PlotResult`. Install the `plot` extra or Matplotlib separately. The scientific core, desktop GUI and existing Python calls remain unchanged. See `python_api/examples/PLOTTING_GUIDE.md` and `plotting_examples.py`. Because the distribution version remains 1.1, force-reinstall the local wheel to replace the previous build. See the plotting test report for the latest verification.
