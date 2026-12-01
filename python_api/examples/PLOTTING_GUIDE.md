# MagmaViscoLab 1.1 — Python plotting guide

The optional plotting API uses the existing numerical engine and Matplotlib, not the desktop GUI. No model coefficients, calibration limits or default parameters are changed. `plot2d`, `plot3d` and `compare` accept a single `Sample` or an iterable of samples. Names must be unique. Original model selectors and full names are accepted.

## Installation

From the folder containing the new wheel, install the optional extra:

```bash
python -m pip install "magmaviscolab-1.1-py3-none-any.whl[plot]"
```

If MVL 1.1 is already installed, replace it explicitly because the version number is unchanged:

```bash
python -m pip install --force-reinstall --no-deps magmaviscolab-1.1-py3-none-any.whl
python -m pip install matplotlib
```

Restart Python or the notebook kernel. Without Matplotlib, all existing calculation functions remain available. A graphical Matplotlib backend is necessary to display interactive plot windows; for headless execution use `show=False` and save the figure. The script `plotting_examples.py` uses the non-interactive Agg backend.

## 2D plot

```python
import magmaviscolab as mvl
samples = mvl.example()
r = mvl.plot2d(samples, x="Temperature", start=900, stop=1300, step=10,
               melt=mvl.Giordano2008(), show=False)
r.show()
```

The selected samples are plotted together. The output defaults to the most complete viscosity for the supplied models (melt, melt + crystals, melt + vesicles or three phases). If only a crystal or vesicle model is supplied, the output is its relative viscosity. All unspecified physical inputs retain the original values for each sample. No composition is automatically normalised or adjusted to meet a calibration limit.

```python
r = mvl.plot2d(samples[0], x="Crystals", start=6, stop=27, step=1,
               melt="Giordano2008", crystal=mvl.Vona2011(rp=6, gamma=0.1),
               vesicle=mvl.Mader2013(mode="low Ca"),
               fixed={"Temperature":1150, "H2O":1.5, "Vesicles":10},
               calibration="strict", show=False)
```

## 3D plot

```python
r = mvl.plot3d(samples, x="Temperature", y="H2O",
               x_range=(900, 1300, 20), y_range=(0, 5, 0.25),
               melt="Giordano2008", cmap="viridis",
               opacity={"Basalt":0.7, "Andesite":0.85, "Rhyolite":0.65},
               mesh=True, show=False)
r.save("surface.png")
r.show()
```

Each range is `(start, stop, step)`. Two distinct axes with at least two points each are required. Surfaces share the same colour scale; mesh colours identify samples in the legend. Surface cells touching an invalid point are omitted, rather than interpolated. Matplotlib 3D depth sorting may affect the appearance of intersecting transparent surfaces. The exported table retains the full grid, even where a surface cannot be drawn.

## Compare models

```python
r = mvl.compare(samples[0], x="Temperature", start=900, stop=1300, step=10,
                models=[mvl.Giordano2008(), mvl.Shaw1972(), mvl.HuiZhang2007()],
                show=False)
r.show()
```

Compare models of the same phase group. Default outputs are melt viscosity, crystal relative viscosity or vesicle relative viscosity, according to the compared group. Other models may be held fixed when calculating a combined output. Different parameterisations of the same model can be compared, e.g. low and high capillary number.

```python
r = mvl.compare(samples[0], x="Crystals", start=6, stop=27, step=1,
                models=[mvl.Roscoe1952(), mvl.Vona2011(rp=6)],
                melt="Giordano2008", output="melt + crystals",
                calibration="strict", show=False)
r = mvl.compare(samples[0], x="Vesicles", start=0, stop=30, step=1,
                models=[mvl.Mader2013(mode="low Ca"),
                        mvl.Mader2013(mode="high Ca")], show=False)
```

## Variables and outputs

| Axis | Unit | General input range |
|---|---|---|
| `Temperature` | °C | 0–2000 |
| `H2O` | wt% | 0–20 |
| `Crystals` | vol% | 0–100 |
| `Vesicles` | vol% | 0–100 |
| `Strain rate` (or `strain_rate`) | s⁻¹ | 10⁻⁷–100 |

These are the general engine limits, not calibration domains. The axis must affect the requested output. Strain rate varies `strain_rate` in Caricchi or `gamma` in Vona; strain-independent models remain constant when compared against those models. Fixed-water models must receive their prescribed H₂O; no automatic drying is performed. In a comparison with a mixture of fixed-water and hydrous models, incompatible points of fixed-water models are retained as invalid. An H₂O sweep with exclusively fixed-water melt models is rejected. Set shared physical conditions with `fixed={...}`; swept variables cannot also be fixed. Both endpoints are included; if the interval is not divisible by step, the last increment is shortened. Descending ranges use a positive step. There is a limit of 100,000 evaluations per function call to guard against accidental huge grids.

| `output` | Quantity |
|---|---|
| `log10_eta_m` or `melt` | log₁₀ ηₘ (Pa s) |
| `log10_eta_mc` or `melt + crystals` | log₁₀ η_mc (Pa s) |
| `log10_eta_mb` or `melt + vesicles` | log₁₀ η_mb (Pa s) |
| `log10_eta_mcb` or `magma` | log₁₀ η_mcb (Pa s) |
| `eta_r_c` or `crystal relative` | Crystal relative viscosity |
| `eta_r_b` or `vesicle relative` | Vesicle relative viscosity |

## Calibration and failures

`calibration="strict"`, `"warning"` (default) or `"ignore"` is applied to every point. Mandatory mathematical constraints always remain active. Default `on_error="gap"` preserves failed points as NaN and records their error messages in the table, emitting a summary warning. `on_error="raise"` stops at the first unsuccessful point. Calibration warnings are recorded per point with a summary Python warning. A finite result does not prove experimental applicability.

## Styling and exporting

All three functions return a `PlotResult` object containing `figure` (Matplotlib Figure), `ax` (Axes), and `data` (pandas DataFrame). Use `show=False` to customise the plot before showing it, or for scripts and notebooks. Default `show=True` calls Matplotlib's display function (it may block until the window closes). Save before showing if the backend closes the figure.

```python
r = mvl.plot2d(samples, x="Temperature", start=900, stop=1300, step=10,
               melt="Giordano2008", colors={"Basalt":"red"},
               styles={"Basalt":{"linestyle":"--", "linewidth":2}},
               title="Melt viscosity", figsize=(9, 6), show=False)
r.ax.set_ylim(0, 10)
r.save("figure.png", dpi=300)
r.save("figure.svg")
r.save("figure.pdf")
r.export("figure_data.csv")
r.export("figure_data.xlsx")
print(r.data[["Sample", "x", "value", "calibration_status", "error"]])
```

For 3D use `mesh_colors={"Basalt":"red"}`, `opacity` (scalar or mapping), `mesh`, `grid`, `legend`, `colorbar`, `cmap`, `elev`, `azim`, `figsize` and `title`. For line plots use `colors`, `styles`, `grid`, `legend`, `log_x`, `figsize` and `title`. Style mappings use the series labels shown in the legend (`Sample · Model` for comparisons). `log_x=True` requires positive X values. `save=` and `export=` may be supplied to any plotting function directly.

The numerical export includes all evaluated X/Y coordinates, compositions, phase fractions, temperatures, model names and parameters, calibration policy/status/warnings/details, errors, output identifier, value and MVL version. Technical column names remain stable; plot labels use Greek symbols and units. The API plots one selected output per call. It does not reproduce every desktop GUI interaction (such as clicking a point to query it); users can inspect `data`, alter the Matplotlib axes, or implement custom interaction in Python.

The bundled examples use representative template compositions for demonstrating syntax, not a claim that every model is calibrated for every composition. Refer to `mvl.info()` and the scientific User Guide before interpretation.
