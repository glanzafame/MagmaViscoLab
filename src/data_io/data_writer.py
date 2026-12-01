"""Shared tabular export utilities for MagmaViscoLab."""
from pathlib import Path
import pandas as pd
from core.version import APP_NAME, APP_VERSION

EXCEL_FILTER = "Excel workbook (*.xlsx)"
CSV_FILTER = "CSV file (*.csv)"
EXPORT_FILTER = f"{EXCEL_FILTER};;{CSV_FILTER}"
IMPORT_FILTER = "All supported files (*.xlsx *.csv);;Excel files (*.xlsx);;CSV files (*.csv)"


def export_path(filename, selected_filter):
    path = Path(filename)
    suffix = ".csv" if selected_filter == CSV_FILTER else ".xlsx"
    if path.suffix.lower() != suffix:
        path = path.with_suffix(suffix) if path.suffix.lower() in (".xlsx", ".csv") else Path(str(path) + suffix)
    return path


def versioned_parameters(parameters):
    frame = pd.DataFrame(parameters, columns=["Parameter", "Value"])
    frame = frame.loc[~frame["Parameter"].isin(["Software", "Software version"])]
    return pd.concat([pd.DataFrame([( "Software", APP_NAME), ("Software version", APP_VERSION)], columns=["Parameter", "Value"]), frame], ignore_index=True)


def csv_paths(filename):
    path = Path(filename)
    return (path, path.with_name(path.stem + "_parameters.csv"), path.with_name(path.stem + "_samples.csv"))


def write_csv_bundle(filename, results, parameters, samples):
    paths = csv_paths(filename)
    frames = (pd.DataFrame(results), versioned_parameters(parameters), pd.DataFrame(samples))
    for path, frame in zip(paths, frames):
        frame.to_csv(path, index=False, encoding="utf-8-sig", sep=",", decimal=".")
    return paths


def write_excel_workbook(filename, frames, formatter=None):
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        for name, frame in frames.items():
            if name == "Parameters":
                frame = versioned_parameters(frame)
            pd.DataFrame(frame).to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for cell in sheet[1]:
                text = str(cell.value)
                sheet.column_dimensions[cell.column_letter].width = 60 if "Calibration warnings" in text or "calibration note" in text else min(40, max(17, len(text)+3))
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.data_type == "f":
                        cell.data_type = "s"
    if formatter is not None:
        formatter(str(filename))
    return (Path(filename),)
