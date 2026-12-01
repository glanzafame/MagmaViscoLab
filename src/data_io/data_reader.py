"""Unified data reader for MagmaViscoLab."""

from pathlib import Path

from data_io.excel_reader import load_excel
from data_io.csv_reader import load_csv


def load_data(filename):
    extension = Path(filename).suffix.lower()

    if extension == ".xlsx":
        return load_excel(filename)

    if extension == ".csv":
        return load_csv(filename)

    raise ValueError(
        f"Unsupported file format: {extension}. "
        "Supported formats are .xlsx and .csv."
    )