# MagmaViscoLab 1.1

MagmaViscoLab (MVL) is a scientific tool for calculating the viscosity of silicate melts and multiphase magmas. It provides 10 melt, 8 crystal and 4 vesicle models, with a shared computational engine, model-specific parameters, calibration diagnostics and graphical analysis.

**Release candidate:** this repository contains the Desktop, Python and Web sources. Public distribution links and the version-specific archive DOI will be added after publication.

## Choose an interface

|Interface|Use|Documentation|
|-|-|-|
|Desktop (Windows)|Standalone graphical application, no Python installation required when using the installer|[Desktop User Guide](resources/user_guide/01_introduction.html) · [Windows build](BUILD_WINDOWS.txt)|
|Python|Reproducible calculations, batch workflows, custom plots and integration with other Python software|[Python User Guide (Word)](docs/MVL_Python_User_Guide_1.1.pdf) · [API README](python_api/README.md) · [Plotting guide](python_api/examples/PLOTTING_GUIDE.md)|
|Web|Browser interface with Streamlit and Plotly|[Web User Guide (PDF)](docs/MVL_Web_User_Guide_1.1.pdf) · [Local Web instructions](web/README.md)|

## Desktop

The Windows installer is distributed separately as `MagmaViscoLab\\\_1.1\\\_Setup.exe` through GitHub Releases after publication. For a source installation on Windows, use PowerShell in the repository root:

```powershell
python -m venv .venv
.\\\\.venv\\\\Scripts\\\\python.exe -m pip install -r requirements-windows.txt
.\\\\.venv\\\\Scripts\\\\python.exe src/main.py
```

See [BUILD\_WINDOWS.txt](BUILD_WINDOWS.txt) for PyInstaller and Inno Setup instructions. The current installer uses a separate per-user installation from 1.0.0.

## Python

Install the included local wheel from the repository root:

```bash
python -m pip install ./web/vendor/magmaviscolab-1.1-py3-none-any.whl
```

For plotting, install Matplotlib as well:

```bash
python -m pip install matplotlib
```

Once the package is published on PyPI, `python -m pip install magmaviscolab` will install the public release. The optional plotting extra is named `plot`.

```python
import magmaviscolab as mvl
samples = mvl.example()
results = mvl.melt(samples, model="Giordano2008")
print(results\\\[\\\["Sample", "log10\\\_eta\\\_m"]])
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
python tools/build\\\_python.py --out python\\\_build
python -m pip wheel --no-deps ./python\\\_build -w dist
```

The staging directory must not already exist. See [README\_PYTHON.md](README_PYTHON.md) for additional information. Do not edit generated scientific copies; regenerate the wheel whenever the canonical source changes.

## Web

From the repository root, in a separate Python environment:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit\\\_app.py
```

Windows users can also run `web/install\\\_web.bat` and then `web/run\\\_web.bat`. Never transfer `.venv` directories between machines. The cloud entry point is `streamlit\\\_app.py`; its dependencies and theme are at repository root. Deployment is not yet verified. See [release preparation](docs/RELEASE_CHECKLIST.md).

## Scientific use and verification

Use models within their appropriate chemical, physical and experimental calibration domains. MVL implements only the documented checks available for each model; passing a check is not a guarantee of applicability. The same models and coefficients are used by all three interfaces. Phase fractions are vol%, oxide concentrations wt%, temperature °C. Logarithmic viscosities are dimensionless with reference viscosity 1 Pa s.

The test suite and example scripts are in [python\_api/tests](python_api/tests), [python\_api/examples](python_api/examples) and [web/tests](web/tests). For Python testing, first generate `python\\\_build` and install the package with its test extra, then run tests from that staging directory:

```bash
python tools/build\\\_python.py --out python\\\_build
cd python\\\_build
python -m pip install ".\\\[test]"
python -m pytest -q tests/test\\\_api.py tests/test\\\_simple.py tests/test\\\_plotting.py
python tests/equation\\\_benchmark.py --out benchmark\\\_results.csv
```

Prior external workbook comparison outputs are retained; the original third-party calculators are not redistributed. The comparisons verify numerical implementation and do not independently validate experimental applicability. See [verification record](docs/VERIFICATION_1.1.txt) for the checks performed on this combined source tree.

## Citation and licence

Cite MagmaViscoLab 1.1 and the original rheological model publications. The [citation file](CITATION.cff) is provisional until the existing author metadata and version-specific Zenodo DOI have been checked. The supplied [GPL version 3 licence text](LICENSE) follows the licence indicated on the existing repository; preserve the original licence notices and confirm the exact existing terms before public release.

