# MagmaViscoLab 1.1 — Web interface

A Streamlit interface for the original MagmaViscoLab 1.1 Python package. The web application is available at [magmaviscolab.streamlit.app](https://magmaviscolab.streamlit.app/). The Desktop and Python distributions are unchanged. The current Python 1.1 plotting-enabled wheel is included in `vendor/`; its numerical implementation is identical to the earlier web wheel. No rheological equations have been reimplemented in this interface.

## Run locally

Extract this archive and open a terminal in the `MagmaViscoLab_Web` directory (the directory containing `app.py` and `requirements.txt`). Python and Internet access for installing dependencies are required; no Internet connection is needed for the local calculations after dependencies are installed.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Alternatively double-click `install_web.bat` once, then `run_web.bat` to start the app. The environment is separate from the Desktop app and the system Python package. The default local address is http://localhost:8501 (see the terminal for the actual address). Stop with Ctrl+C. If dependencies are not available for your installed Python version, use a separate supported Python interpreter (e.g. 3.13) to create the virtual environment; do not change the working Desktop environment.

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Updating an existing local installation

Stop Streamlit (Ctrl+C in its terminal). Extract this updated archive into a temporary folder, then copy the files inside `MagmaViscoLab_Web` into your existing `MagmaViscoLab_Web` folder, replacing matching files. Do not delete the existing `.venv`. For this combined repository, reinstall the vendor wheel if upgrading from an earlier 1.1 build; the calculation core is unchanged. Start `run_web.bat` again and reset the browser zoom with Ctrl+0 if needed. The application version remains 1.1.

## Workflow

1. **Data:** the three original example samples are loaded at startup. Download the canonical Excel/CSV input template, upload a file, or edit/add/delete rows. Click Apply changes to commit the table. Normalize selected samples explicitly if desired; normalization includes H2O and rounds to three decimal places as in the Desktop GUI. No automatic normalization is performed. The web input requires non-empty, unique sample names.
2. **Models & parameters:** choose the melt, crystal and vesicle models in the sidebar. All 22 models and editable parameters come from the Python API. Model descriptions, equation references, defaults, calibration checks and fixed conditions are drawn from that package. Select Strict, Warning or Ignore.
3. **Calculator:** choose a sample and press Calculate, or Calculate all. The six outputs are log10_eta_m, log10_eta_mc, log10_eta_mb, log10_eta_mcb, eta_r_c and eta_r_b. Logarithmic viscosity is dimensionless (reference viscosity 1 Pa s); relative factors are dimensionless. For models with fixed water content, the explicit checkbox applies the required conditions only to calculation copies, not to the saved samples. Changes are recorded in the full result export. Uncheck it to reject incompatible input instead. Model-dependent computed fields are shown where available.
4. **2D Plot:** choose samples, an output, an X variable and start/end/step. Each sample retains other physical values unless explicitly overridden. Strain-rate axes are available for models with a strain-rate parameter. The web chart supports curve visibility, zoom, hover, labels, line colour/width/dash, logarithmic X where valid, and logarithmic relative-factor Y where valid.
5. **3D Plot:** choose two different X/Y variables, a grid and an output. Choose multiple samples before calculating. All calculated surfaces are shown together by default in one interactive 3D scene. Use **Visible surfaces** or the legend to hide individual surfaces without recalculating. In **Plot appearance**, set opacity for each surface, coloured mesh lines (enabled by default; same palette as Desktop), axis grid, contours and colour scale. The sample legend displays coloured lines matching each mesh, rather than surface colour-scale swatches. A single colourbar covers the finite values of every calculated sample for the selected output, even when a sample is hidden. The interactive chart supports rotation and zoom. Transparency rendering is subject to Plotly/WebGL depth ordering; use the legend or adjust opacity when surfaces overlap. Each grid axis requires at least two points. In both plot pages, an optional checkbox also evaluates all six outputs; the exact point query uses the saved settings, not interpolation.
6. **Compare models:** vary one model family while all other selected models and physical conditions remain fixed. Select models, parameters, samples and an axis. Fixed anhydrous melt models reject hydrous shared inputs; use a shared H2O of zero for a fair comparison with them. Strain-independent models remain constant in a strain-rate comparison. Numerical outputs are independently evaluated, so a blocked model does not erase valid results from other models.
7. **User Guide:** seven new Web-specific workflow chapters and four scientific reference chapters, with the original equation images and bibliography. Download the Web User Guide (PDF) for an offline copy of the seven operational chapters.

## First calculation / parity check

Start with Basalt. Choose Giordano et al. (2008), Vona et al. (2011) with R = 6, alpha = 0.06, strain rate = 0.1 s^-1, and Mader et al. (2013) low Ca. Choose Strict. The expected values are:

| Output | Basalt | Andesite | Rhyolite |
|---|---:|---:|---:|
| log10_eta_m | 1.138614 | 2.760285 | 6.404618 |
| log10_eta_mc | 1.766907 | 3.187072 | 6.666179 |
| log10_eta_mb | 1.184371 | 2.782561 | 6.426894 |
| log10_eta_mcb | 1.812665 | 3.209349 | 6.688456 |
| eta_r_c | 4.249064 | 2.671698 | 1.826256 |
| eta_r_b | 1.111111 | 1.052632 | 1.052632 |

These are software regression cases, not a scientific endorsement of applying the basalt-calibrated Vona model to andesite or rhyolite. Its original default R = 2 is retained and can produce a calibration warning. Calibration checks do not establish full experimental applicability.

## Exports and state

CSV and XLSX exports include actual input compositions, physical conditions, axis values, selected models, parameters, MVL version, status, warnings, errors and the calibration details for each output. The Calculator also offers a compact one-row-per-sample summary. Download results (CSV/XLSX) and Download summary (CSV/XLSX) are distinct direct-download buttons; the Data page uses Download samples. There is no separate preparation step. Use the chart toolbar camera for PNG or download a standalone interactive HTML chart. Graph formatting is web-specific; the complete Desktop publication-layout editor is not reproduced (e.g. vector/PDF export, arbitrary typography, subplot margins and all desktop style controls). Failed evaluations appear as missing values rather than interpolated results. Save data before closing the browser: samples and results are session-scoped, not a permanent cloud database. Saved result snapshots do not silently change after model selections are edited; run again to update them. Changing saved sample data clears calculation snapshots.

The web edition has deliberate resource limits: 10 MB per upload, 200 samples, 20,000 points per 2D axis, 2,000 per 3D axis, and 30,000 individual output evaluations per run. The oxide-total advisory (difference greater than 0.5 wt%) is a web display aid, not a scientific model constraint. A hosted app should be load-tested and its resource limits reviewed before public release. Uploaded data will be processed on the hosting server; do not assume that a publicly hosted instance provides confidential storage. There is no account system in this implementation.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest -q tests
```

The backend tests compare 24 worked reference examples covering all 22 model implementations, both Pal/Mader regimes, 18 multifase results, calibration policies, fixed input constraints, grid evaluations, model comparisons, Plotly figure construction and Excel/CSV import/export. The 52 backend tests passed in Linux Python 3.13 with the exact supplied 1.1 wheel, including multi-surface plots, shared colour limits, mesh, NaN gaps, desktop-style legend and display notation, and unchanged result exports. Streamlit was not available in the build environment, so the included AppTest suite (five tests, including navigation, multi-surface selection and persistence of model settings) was skipped. The web version and subsequent interface updates were tested by the author on Windows, and the application was deployed on Streamlit Community Cloud. Run it locally after installation and manually check the browser interface, chart export and file uploader. The full desktop GUI and web UI have not yet been systematically compared at the interaction level. No new external experimental verification was performed.

## Deploying on Streamlit Community Cloud

Use the root entry point `streamlit_app.py`, root `requirements.txt` and root `.streamlit/config.toml` in the combined repository. Local standalone operation from this `web/` directory still uses `app.py` and its own requirements file. See [release preparation](../docs/RELEASE_CHECKLIST.md). The hosted deployment is available at [magmaviscolab.streamlit.app](https://magmaviscolab.streamlit.app/). Keep the deployed branch available until the application is deliberately migrated.

## Repository layout

- `app.py`: Streamlit pages, input widgets and session state
- `web_core.py`: adapter to the original Python API; calculation snapshots and file I/O
- `charts.py`: Plotly chart construction
- `vendor/`: unchanged MVL 1.1 wheel
- `assets/`: original logo, MVL favicon, Web User Guide and scientific reference chapters
- `tests/`: backend regression tests, reference examples and Streamlit AppTest smoke tests
- `requirements.txt`, `.streamlit/config.toml`: dependency list and web theme
- `install_web.bat`, `run_web.bat`: Windows launch helpers

Citation: use MagmaViscoLab 1.1 and the original model references. The GPLv3 licence is included in the repository and the wheel. The final manuscript citation and version-specific Zenodo DOI will be added when available.

### Display notation
Web output labels follow the Desktop convention `log₁₀ η (Pa s)` with true phase-specific subscripts in graphical labels and cards, descriptive phase names in plain-text widgets and tables, and `η` for relative viscosity. Logarithmic values are dimensionless (Pa s specifies the reference viscosity unit). Internal identifiers and CSV/XLSX column names remain unchanged for compatibility with the Python API.

### Web documentation and downloads revision
The browser tab uses a 64-pixel PNG derived from the supplied MVL logo. Both result export formats download directly, using bounded serialization caching; the saved full data and compact summaries retain the original column names. The calculation engine and vendor wheel are unchanged. When copying the updated folder over a prior installation, old `assets/user_guide` and `assets/MVL_Python_User_Guide.*` files can be deleted; they are no longer used. Never copy a `.venv` between computers.
