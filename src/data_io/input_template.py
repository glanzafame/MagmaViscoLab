"""Generate input templates for MagmaViscoLab."""

from pathlib import Path

import pandas as pd

from core.sample import OXIDES


def create_input_template(filename):

    columns = [
        "Sample",
        *OXIDES,
        "Temperature",
        "Crystals",
        "Vesicles",
    ]

    samples = [
        [
            "Basalt",
            49.5, 1.8, 16.5, 9.2, 2.1, 0.2, 7.5,
            9.8, 2.5, 0.6, 0.3, 0.0, 1.5, 0.0,
            1150, 20, 10,
        ],
        [
            "Andesite",
            58.2, 0.9, 17.2, 5.5, 1.8, 0.1, 3.2,
            6.5, 3.5, 1.8, 0.3, 0.0, 2.0, 0.0,
            1050, 15, 5,
        ],
        [
            "Rhyolite",
            73.5, 0.2, 13.5, 1.5, 0.5, 0.05, 0.3,
            1.2, 4.1, 4.5, 0.05, 0.0, 1.5, 0.0,
            850, 10, 5,
        ],
    ]

    frame = pd.DataFrame(samples, columns=columns)
    extension = Path(filename).suffix.lower()

    if extension == ".csv":
        frame.to_csv(
            filename,
            index=False,
            encoding="utf-8-sig",
            sep=",",
            decimal=".",
        )

    elif extension == ".xlsx":
        with pd.ExcelWriter(
            filename, engine="openpyxl"
        ) as writer:

            frame.to_excel(
                writer,
                sheet_name="Samples",
                index=False,
            )

            sheet = writer.sheets["Samples"]
            sheet.freeze_panes = "B2"
            sheet.auto_filter.ref = sheet.dimensions

            for cells in sheet.iter_cols(
                min_row=1, max_row=1
            ):
                cell = cells[0]
                sheet.column_dimensions[
                    cell.column_letter
                ].width = max(12, len(str(cell.value)) + 4)

    else:
        raise ValueError(
            f"Unsupported template format: {extension}"
        )