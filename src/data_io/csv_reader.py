"""CSV data reader for MagmaViscoLab."""

import csv
import pandas as pd


def load_csv(filename):

    for encoding in ("utf-8-sig", "cp1252", "latin1"):
        try:
            with open(filename, "r", encoding=encoding, newline="") as file:
                sample = file.read(8192)

            break

        except UnicodeDecodeError:
            continue

    else:
        raise ValueError("Unable to read the CSV file encoding.")

    try:
        delimiter = csv.Sniffer().sniff(
            sample, delimiters=",;\t"
        ).delimiter

    except csv.Error:
        raise ValueError("Unable to detect the CSV delimiter.")

    decimal = "," if delimiter == ";" else "."

    return pd.read_csv(
        filename,
        sep=delimiter,
        decimal=decimal,
        encoding=encoding
    )