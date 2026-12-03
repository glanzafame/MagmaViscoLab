# MagmaViscoLab 1.1

MagmaViscoLab (MVL) is a scientific tool for calculating the viscosity of silicate melts and multiphase magmas. It provides 10 melt, 8 crystal and 4 vesicle models, with a shared computational engine, model-specific parameters, calibration diagnostics and graphical analysis.

**Version 1.1:** the Python package is available on [PyPI](https://pypi.org/project/magmaviscolab/1.1/) and the web application is available on [Streamlit Community Cloud](https://magmaviscolab.streamlit.app/). The Windows installer has been built and tested and will be attached to the GitHub release. 

## Choose an interface

| Interface | Access | Use | Documentation |
| --- | --- | --- | --- |
| Desktop (Windows) | [GitHub Releases](https://github.com/glanzafame/MagmaViscoLab/releases) (1.1 installer pending) | Standalone graphical application, no Python installation required when using the installer | [Desktop User Guide (HTML; also available within the application)](resources/user_guide/01_introduction.html) · [Windows build](BUILD_WINDOWS.txt) |
| Python | [PyPI](https://pypi.org/project/magmaviscolab/1.1/) | Reproducible calculations, batch workflows, custom plots and integration with other Python software | [Python User Guide (PDF)](docs/MVL_Python_User_Guide_1.1.pdf) · [API README](python_api/README.md) · [Plotting guide](python_api/examples/PLOTTING_GUIDE.md) |
| Web | [Launch MVL Web](https://magmaviscolab.streamlit.app/) | Browser interface with Streamlit and Plotly | [Web User Guide (PDF)](docs/MVL_Web_User_Guide_1.1.pdf) · [Local Web instructions](web/README.md) |

## Desktop

The Windows installer (`MagmaViscoLab_1.1_Setup.exe`) does not require a separate Python installation. For a source installation on Windows, use PowerShell in the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\.venv\Scripts\python.exe src/main.py
```

See [BUILD_WINDOWS.txt](BUILD_WINDOWS.txt) for PyInstaller and Inno Setup instructions. The current installer installs version 1.1 separately from version 1.0.0, using a per-user installation.

## Python

Install version 1.1 from PyPI:

```bash
python -m pip install magmaviscolab==1.1
```

To include the optional plotting dependencies:

```bash
python -m pip install "magmaviscolab[plot]==1.1"
```

Alternatively, install the included local wheel from the repository root:

```bash
python -m pip install ./web/vendor/magmaviscolab-1.1-py3-none-any.whl
```

For plotting, install Matplotlib as well (optional):

```bash
python -m pip install matplotlib
```

```python
import magmaviscolab as mvl
samples = mvl.example()
results = mvl.melt(samples, model="Giordano2008")
print(results[["Sample", "log10_eta_m"]])
```

```python
result = mvl.plot2d(samples, x="Temperature", start=900, stop=1300,
                    step=10, melt=mvl.Giordano2008(), show=False)
result.save("viscosity.png", dpi=300)
result.export("viscosity.csv")
```

Relative file paths are resolved against the current working directory. Use a writable directory and close Excel files before overwriting them.

The standalone Python source distribution is generated from the canonical Desktop sources:

```bash
python tools/build_python.py --out python_build
python -m pip wheel --no-deps ./python_build -w dist
```

The staging directory must not already exist. See [README_PYTHON.md](README_PYTHON.md) for additional information. Do not edit generated scientific copies; regenerate the wheel whenever the canonical source changes.

## Web

[Open MagmaViscoLab Web](https://magmaviscolab.streamlit.app/) directly in a browser. No local Python installation is required.

For local use, run the following commands from the repository root in a separate Python environment:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Windows users can also run `web/install_web.bat` and then `web/run_web.bat`. Never transfer `.venv` directories between machines. The cloud entry point is `streamlit_app.py`; its dependencies and theme are at repository root. The application has been tested locally on Windows and deployed on Streamlit Community Cloud. 

## Scientific use and verification

Use models within their appropriate chemical, physical and experimental calibration domains. MVL implements only the documented checks available for each model; passing a check is not a guarantee of applicability. The same models and coefficients are used by all three interfaces. Phase fractions are vol%, oxide concentrations wt%, temperature °C. Logarithmic viscosities are dimensionless with reference viscosity 1 Pa s.

The combined repository verification recorded 157 passing Python API tests, 107 passing numerical benchmark cases and 52 passing Web backend tests on Linux (Python 3.13.5). The Streamlit AppTest suite was skipped in that environment. Additional installation and functional testing was performed on Windows, including compilation and testing of the Desktop installer and installation of the Python package from TestPyPI and PyPI.

The test suite and example scripts are in [python_api/tests](python_api/tests), [python_api/examples](python_api/examples) and [web/tests](web/tests). For Python testing, first generate `python_build` and install the package with its test extra, then run tests from that staging directory:

```bash
python tools/build_python.py --out python_build
cd python_build
python -m pip install ".[test]"
python -m pytest -q tests/test_api.py tests/test_simple.py tests/test_plotting.py
python tests/equation_benchmark.py --out benchmark_results.csv
```

Results from 146 prior comparisons against seven original author calculators are retained; these comparisons were not repeated during assembly of the combined repository, and the original third-party calculators are not redistributed. The comparisons verify numerical implementation and do not independently validate experimental applicability. See [verification record](docs/VERIFICATION_1.1.txt) for the checks performed on this combined source tree.

## Citation and licence

Report the exact software version, all selected rheological models, any non-default parameters and the calibration policy. Cite the original publications, not just MVL. For example: 
Melt viscosity was calculated using Giordano et al. (2008, Eq. 1), with crystal and vesicle corrections following Vona et al. (2011, Eq. 23) and Mader et al. (2013, Eq. 28 for the low-Ca regime), respectively, in MagmaViscoLab (version 1.1). The crystal aspect ratio was 6, α = 0.06, and strain rate = 0.1 s⁻¹; the Strict calibration policy was selected. 
Use the final archived software citation and manuscript citation once they are available. A provisional software citation format is: Lanzafame, G. (2026). MagmaViscoLab (Version 1.1) [10.5281/zenodo.22725866]. 
