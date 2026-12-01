# Changelog

## 1.1

### Desktop
- Extended rheological model documentation, equations, parameters and calibration ranges.
- Strict, Warning and Ignore calibration policies.
- Excel and CSV input/output; multiple-sample calculations, 2D and 3D plots, and model comparison.
- Updated Windows build and installer configuration; version-specific per-user installation.

### Python
- Installable `magmaviscolab` package, independent of Qt.
- Simplified and Advanced APIs with all 22 rheological models, sample loading, templates and batch calculations.
- Optional Matplotlib plotting: `plot2d`, `plot3d`, `compare`, figure/data export.
- Model metadata, calibration diagnostics, examples and regression tests.

### Web
- Streamlit interface with calculation, data editing, normalisation, model selection, 2D/3D plots, multiple surfaces, model comparison and downloads.
- Shared 3D colour scale, coloured meshes and sample legend, improved notation, MVL favicon, Web User Guide.

### Verification and limitations
- Scientific source files preserved. The three front ends share the same computational implementation.
- Prior equation benchmark: 107 outcomes; 146 prior comparisons against original author spreadsheets. These are numerical checks, not independent experimental validation.
- Minor numerical differences in Giordano molar masses and calibration boundary rounding remain as previously documented.
- Streamlit Community Cloud deployment and PyPI publication completed; Windows installer built and tested. GitHub release assets, version-specific Zenodo DOI and remaining installer dependency-licence checks are pending.

## 1.0.0

Previous published Desktop release. See the existing GitHub release history.
