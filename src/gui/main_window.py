from copy import deepcopy
from collections import Counter
from pathlib import Path
import math

import pandas as pd

from PySide6.QtCore import Qt, QSize, QByteArray, QPoint
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog,
    QFrame, QHBoxLayout, QHeaderView, QLabel,
    QMainWindow, QMenu, QMessageBox, QProgressDialog,
    QPushButton, QSizePolicy, QTableWidgetItem,
    QVBoxLayout, QWidget,
)
from core.version import APP_NAME, APP_VERSION, APP_DISPLAY_NAME
from core.parameter_limits import PARAMETER_LIMITS
from data_io.data_writer import (IMPORT_FILTER, EXPORT_FILTER, export_path, csv_paths,
                                 write_csv_bundle, write_excel_workbook)
from data_io.input_template import create_input_template
from core.sample_manager import SampleManager
from core.viscosity_engine import ViscosityEngine
from core.calibration_validator import STRICT, WARNING, IGNORE

from gui.panels.composition_panel import CompositionPanel
from gui.panels.models_parameters_panel import ModelsParametersPanel
from gui.panels.physical_panel import PhysicalPanel
from gui.panels.results_panel import ResultsPanel
from gui.panels.sample_panel import SamplePanel

# ==============================================================
# RESOURCES
# ==============================================================

RESOURCES_DIR = Path(__file__).resolve().parents[2] / "resources"


def resource_path(filename):
    return str(RESOURCES_DIR / filename)


# ==============================================================
# MAIN WINDOW
# ==============================================================

class MainWindow(QMainWindow):

    RESULT_ATTRIBUTES = (
        "log10_eta_m", "log10_eta_mc",
        "log10_eta_mb", "log10_eta_mcb",
        "eta_r_c", "eta_r_b",
    )

    PHYSICAL_FIELDS = (
        ("Temperature", "temperature", "temperature_edit"),
        ("H₂O", "H2O", "water_edit"),
        ("Crystals", "crystals", "crystals_edit"),
        ("Vesicles", "Vesicles", "vesicles_edit"),
    )

    MODEL_GROUPS = ("melt", "crystal", "vesicle")

    INVALID_STYLE = """
        border: 2px solid red;
        background-color: #ffe6e6;
    """

    # --- Initialization -----------------------------------------

    def __init__(self):
        super().__init__()

        self.data = None
        self.current_sample = None
        self.samples = []

        self.last_calculation_records = []
        self.last_calculation_scope = None
        self.model_comparison_window = None

        self.sample_manager = SampleManager()
        self.viscosity_engine = ViscosityEngine()

        self.sample_panel = SamplePanel()
        self.composition_panel = CompositionPanel()
        self.physical_panel = PhysicalPanel()
        self.models_parameters_panel = ModelsParametersPanel(self)
        self.results_panel = ResultsPanel()

        self.models_parameters_panel.setTitle("")
        self.results_panel.setTitle("")

        self.composition_panel.h2o_changed.connect(
            self.water_changed
        )

        self.physical_panel.water_changed.connect(
            self.update_composition_h2o
        )

        self.setWindowTitle(APP_DISPLAY_NAME)
        self.setWindowIcon(QIcon(resource_path("logo.png")))

        self.resize(1500, 900)
        self.setMinimumSize(1150, 720)
        self.menuBar().hide()

        self.create_interface()
        self.apply_interface_style()

        self.models_parameters_panel.parameters_changed.connect(
            self.invalidate_displayed_results
        )

        self.composition_panel.table.itemChanged.connect(
            self.invalidate_displayed_results
        )

        for _, _, widget_name in self.PHYSICAL_FIELDS:
            getattr(
                self.physical_panel, widget_name
            ).textChanged.connect(self.invalidate_displayed_results)

    # --- Interface helpers --------------------------------------

    @staticmethod
    def create_section_title(text):
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        return label

    @staticmethod
    def sidebar_icon(name, color="#c6dce7"):
        """Render embedded monochrome SVG icons without external resources."""
        shapes = {
            "import": '<path d="M3 7V5h7l2 2h9v12H3z M12 9v7 M9 13l3 3 3-3"/>',
            "template": '<path d="M13 3H5v18h14V9z M13 3v6h6 M12 11v6 M9 14l3 3 3-3"/>',
            "export": '<path d="M5 3h9l5 5v13H5z M14 3v5h5 M12 17v-6 M9 14l3-3 3 3"/>',
            "2d": '<path d="M4 3v17h17 M7 15l4-5 4 3 6-7"/>',
            "3d": '<path d="M12 3l9 5v9l-9 5-9-5V8z M3 8l9 5 9-5 M12 13v9"/>',
            "compare": '<path d="M4 3v17h17 M7 15l4-6 4 4 6-7 M7 18l5-3 4 1 5-3"/>',
            "settings": '<path d="M4 6h16 M4 12h16 M4 18h16"/><circle cx="9" cy="6" r="2" fill="#073c56"/><circle cx="15" cy="12" r="2" fill="#073c56"/><circle cx="10" cy="18" r="2" fill="#073c56"/>',
            "guide": '<path d="M12 5v16 M12 5C9 2 5 3 3 4v15c3-1 6-1 9 2 3-3 6-3 9-2V4c-3-1-6-2-9 1z"/>',
            "about": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6 M12 7h.01"/>',
        }
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
               f'fill="none" stroke="{color}" stroke-width="1.7" '
               f'stroke-linecap="round" stroke-linejoin="round">{shapes[name]}</svg>')
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        pixmap = QPixmap(36, 36)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        pixmap.setDevicePixelRatio(2.0)
        return QIcon(pixmap)

    @staticmethod
    def create_sidebar_button(text, function=None, icon=None):
        button = QPushButton(text)
        button.setObjectName("sidebarButton")
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.TabFocus)
        button.setMinimumHeight(33)
        button.setIconSize(QSize(18, 18))
        if icon:
            button.setIcon(MainWindow.sidebar_icon(icon))
        if function is not None:
            button.clicked.connect(function)
        else:
            button.setEnabled(False)
        return button

    @staticmethod
    def add_sidebar_section(layout, title, separator=True):
        if separator:
            layout.addSpacing(5)
            line = QFrame()
            line.setObjectName("sidebarSeparator")
            line.setFixedHeight(1)
            layout.addWidget(line)
            layout.addSpacing(5)
        label = QLabel(title)
        label.setObjectName("sidebarCategory")
        layout.addWidget(label)

    @staticmethod
    def create_centered_label(text):
        label = QLabel(text)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignCenter)
        return label

    @staticmethod
    def create_logo(filename, width, height):
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)

        label.setMinimumSize(width, height)

        label.setStyleSheet(
            "background-color: transparent;"
            "border: none;"
        )

        path = resource_path(filename)
        pixmap = QPixmap(path)

        if pixmap.isNull():
            print(f"[MVL] Cannot load image: {path}")
            label.setToolTip(f"Cannot load image: {path}")
            return label

        label.setPixmap(
            pixmap.scaled(
                width,
                height,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

        return label

    # --- Main interface -----------------------------------------

    def create_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self.create_sidebar())

        main = QWidget()
        main.setObjectName("mainArea")

        layout = QVBoxLayout(main)
        layout.setContentsMargins(22, 16, 22, 18)
        layout.setSpacing(9)

        # Input
        layout.addWidget(self.create_section_title("Input"))

        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self.sample_panel.samples_list.itemClicked.connect(
            self.show_sample
        )

        for panel in (
            self.sample_panel,
            self.physical_panel,
            self.models_parameters_panel,
            self.results_panel,
        ):
            panel.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Expanding,
            )

        self.composition_panel.setSizePolicy(
            QSizePolicy.Fixed,
            QSizePolicy.Expanding,
        )

        self.configure_composition_panel()

        input_row.addWidget(self.sample_panel, 1)
        input_row.addWidget(self.composition_panel, 0)
        input_row.addWidget(self.physical_panel, 2)

        layout.addLayout(input_row, 3)

        # Models and results
        for title, panel, stretch in (
            ("Models and Parameters",
             self.models_parameters_panel, 2),

            ("Results", self.results_panel, 1),
        ):
            layout.addWidget(self.create_section_title(title))
            layout.addWidget(panel, stretch)

        layout.addLayout(self.create_action_bar())
        root.addWidget(main, 1)

    # --- Sidebar ------------------------------------------------

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(3)

        # Original MVL logo and version.
        logo = self.create_logo("logo.png", 155, 105)
        logo.setMinimumHeight(120)
        layout.addWidget(logo)
        title = self.create_centered_label(f"<b>{APP_NAME} {APP_VERSION}</b>")
        title.setObjectName("sidebarTitle")
        layout.addWidget(title)
        layout.addSpacing(10)

        self.add_sidebar_section(layout, "DATA", separator=False)
        for text, function, icon in (
            ("Import", self.import_data, "import"),
            ("Input template", self.save_input_template, "template"),
            ("Export", self.export_data, "export"),
        ):
            button = self.create_sidebar_button(text, function, icon)
            if icon == "template":
                button.setToolTip("Save an Excel or CSV input template with example samples.")
            layout.addWidget(button)

        self.add_sidebar_section(layout, "ANALYSIS")
        for text, function, icon in (
            ("2D Plot", self.open_plot_window, "2d"),
            ("3D Plot", self.open_3d_plot_window, "3d"),
            ("Compare models", self.open_model_comparison_window, "compare"),
        ):
            layout.addWidget(self.create_sidebar_button(text, function, icon))

        self.add_sidebar_section(layout, "SETTINGS")
        # Keep the selector as an internal state holder for compatibility
        # with the 2D, 3D and model comparison windows.
        self.calibration_selector = QComboBox(sidebar)
        self.calibration_selector.hide()
        for text, policy in (
            ("Strict", STRICT), ("Warning", WARNING), ("Ignore", IGNORE),
        ):
            self.calibration_selector.addItem(text, policy)
        self.calibration_selector.setCurrentIndex(
            self.calibration_selector.findData(
                self.viscosity_engine.calibration_policy
            )
        )
        self.calibration_button = self.create_sidebar_button(
            "Calibration policy", self.show_calibration_menu, "settings"
        )
        layout.addWidget(self.calibration_button)
        self.calibration_selector.currentIndexChanged.connect(
            self.update_calibration_policy
        )
        self.refresh_calibration_tooltip()

        self.add_sidebar_section(layout, "HELP")
        guide = self.create_sidebar_button("User guide", self.open_user_guide, "guide")
        guide.setToolTip("Open the offline MagmaViscoLab user guide.")
        layout.addWidget(guide)
        layout.addWidget(self.create_sidebar_button("About", self.show_about, "about"))
        layout.addStretch(1)
        return sidebar

    # --- Action bar ---------------------------------------------

    def create_action_bar(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 5, 0, 0)
        layout.setSpacing(10)

        self.status_label = QLabel("●  Ready")
        self.status_label.setObjectName("statusLabel")

        layout.addWidget(self.status_label)
        layout.addStretch()

        for text, name, width, function in (
            ("Normalize", "secondaryActionButton",
             140, self.normalize_sample),

            ("Calculate", "calculateButton",
             165, self.calculate_viscosity),

            ("Calculate all samples", "calculateAllButton",
             190, self.calculate_all_samples),
        ):
            button = QPushButton(text)
            button.setObjectName(name)
            button.setMinimumSize(width, 42)
            button.clicked.connect(function)
            layout.addWidget(button)

        return layout

    # --- Interface style ----------------------------------------

    def apply_interface_style(self):
        self.setStyleSheet("""
            QMainWindow, #mainArea {
                background-color: #f4f7f9;
            }

            #sidebar {
                background-color: #073c56;
            }

            #sidebarTitle {
                color: white;
                background: transparent;
                font-size: 14pt;
                font-weight: bold;
                padding: 4px 0;
            }

            #sidebarCategory {
                color: #8fb4c6;
                background: transparent;
                font-size: 9pt;
                font-weight: bold;
                padding: 2px 3px;
            }
            #sidebarSeparator { background-color: #2e6076; border: none; }
            #sidebarButton {
                background-color: transparent;
                color: #eef5f8;
                border: none;
                border-radius: 5px;
                text-align: left;
                padding: 4px 7px;
                font-size: 10pt;
            }
            #sidebarButton:focus { background-color: transparent; border: none; }
            #sidebarButton:hover { background-color: #19556f; color: white; border: none; }
            #sidebarButton:pressed { background-color: transparent; border: none; }
            #sidebarButton:disabled { color: #799bab; background: transparent; border: none; }
            #sidebarCalibrationMenu {
                background-color: #073c56;
                color: #eef5f8;
                border: 1px solid #54859b;
                padding: 4px;
                font-size: 10pt;
            }
            #sidebarCalibrationMenu::item { padding: 7px 22px 7px 25px; }
            #sidebarCalibrationMenu::item:selected { background-color: #19556f; color: white; }

            #sectionTitle {
                color: #18384a;
                font-size: 12.5pt;
                font-weight: bold;
                padding: 3px 2px;
            }

            #statusLabel {
                color: #168c62;
                font-size: 10pt;
                font-weight: bold;
            }

            QGroupBox {
                background-color: white;
                border: 1px solid #d2dde3;
                border-radius: 8px;
                margin-top: 9px;
                padding-top: 9px;
                font-weight: bold;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 11px;
                padding: 0 5px;
                color: #273e4a;
            }

            QLineEdit, QComboBox {
                min-height: 27px;
                background-color: white;
                border: 1px solid #c8d3d9;
                border-radius: 5px;
                padding: 2px 7px;
            }

            QLineEdit:focus, QComboBox:focus {
                border-color: #1380a0;
            }

            QListWidget, QTableWidget {
                background-color: white;
                border: 1px solid #d3dde2;
                border-radius: 5px;
            }

            QListWidget::item {
                padding: 6px;
            }

            QListWidget::item:selected {
                background-color: #dceff6;
                color: #123b4d;
            }

            QPushButton {
                background-color: white;
                color: #30434d;
                border: 1px solid #c5d0d6;
                border-radius: 7px;
                padding: 6px 13px;
            }

            QPushButton:hover {
                background-color: #eef4f6;
                border-color: #9fb2bc;
            }

            #secondaryActionButton {
                background-color: white;
                color: #163f52;
                border: 1px solid #6f9db2;
                font-size: 10pt;
                font-weight: bold;
            }

            #secondaryActionButton:hover {
                background-color: #eaf3f7;
            }

            #calculateButton, #calculateAllButton {
                color: white;
                border: none;
                font-weight: bold;
            }

            #calculateButton {
                background-color: #0785a8;
                font-size: 11pt;
                padding: 8px 24px;
            }

            #calculateButton:hover {
                background-color: #076f8c;
            }

            #calculateAllButton {
                background-color: #075f79;
                font-size: 10.5pt;
                padding: 8px 20px;
            }

            #calculateAllButton:hover {
                background-color: #064d63;
            }
        """)

    # --- Composition table --------------------------------------

    def configure_composition_panel(self):
        table = self.composition_panel.table
        header = table.horizontalHeader()

        header.setSectionResizeMode(QHeaderView.ResizeToContents)
        table.resizeColumnsToContents()

        width = (
            table.verticalHeader().sizeHint().width()
            + sum(
                table.columnWidth(column)
                for column in range(table.columnCount())
            )
            + table.verticalScrollBar().sizeHint().width()
            + table.frameWidth() * 2
            + 28
        )

        self.composition_panel.setFixedWidth(width * 2)

        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setStretchLastSection(False)

        self.update_fluorine_display_label()

    def update_fluorine_display_label(self):
        oxides = list(self.composition_panel.OXIDES)

        if "F2O_1" not in oxides:
            return

        row = oxides.index("F2O_1")
        table = self.composition_panel.table

        for item in (
            table.item(row, 0),
            table.verticalHeaderItem(row),
        ):
            if item is not None:
                item.setText("F₂O₋₁")

    # --- Water synchronization ----------------------------------

    def water_changed(self, value):
        self.physical_panel.water_edit.setText(value)

    def update_composition_h2o(self):
        self.composition_panel.set_h2o(
            self.physical_panel.water_edit.text()
        )

    # --- Calibration policy -------------------------------------

    def refresh_calibration_tooltip(self):
        self.calibration_button.setToolTip(
            f"Current policy: {self.calibration_selector.currentText()}\n\n"
            "Strict: block extrapolation outside checked limits.\n"
            "Warning: allow extrapolation and display warnings.\n"
            "Ignore: disable configurable calibration checks.\n\n"
            "Mandatory physical and mathematical constraints "
            "remain enforced in all modes."
        )

    def show_calibration_menu(self):
        menu = QMenu(self.calibration_button)
        menu.setObjectName("sidebarCalibrationMenu")
        menu.setMinimumWidth(self.calibration_button.width())
        selector = self.calibration_selector
        for index in range(selector.count()):
            active = index == selector.currentIndex()
            action = menu.addAction(
                ("✓  " if active else "     ") + selector.itemText(index)
            )
            action.setData(index)
        position = self.calibration_button.mapToGlobal(
            QPoint(self.calibration_button.width(), 0)
        )
        selected = menu.exec(position)
        if selected is not None:
            selector.setCurrentIndex(int(selected.data()))
        menu.deleteLater()
        self.calibration_button.setDown(False)

    def update_calibration_policy(self, *_):
        policy = self.calibration_selector.currentData()

        self.viscosity_engine.set_calibration_policy(policy)
        self.refresh_calibration_tooltip()
        self.invalidate_displayed_results()

    # --- Results invalidation -----------------------------------

    def invalidate_displayed_results(self, *_):
        self.results_panel.clear_results()

        if hasattr(self, "status_label"):
            self.status_label.setText("●  Ready")

    def reset_calculation_records(self):
        self.last_calculation_records = []
        self.last_calculation_scope = None

    # --- Excel input --------------------------------------------

    @staticmethod
    def format_sample_name(value, excel_row=None):
        row_text = (
            f" in row {excel_row}"
            if excel_row is not None else ""
        )

        if pd.isna(value):
            raise ValueError(
                f"Sample name{row_text} cannot be empty."
            )

        if (
            pd.api.types.is_number(value)
            and not pd.api.types.is_bool(value)
        ):
            number = float(value)

            if not math.isfinite(number):
                raise ValueError(
                    f"Sample name{row_text} must be finite."
                )

            name = (
                str(int(number)) if number.is_integer()
                else format(number, ".15g")
            )

        else:
            name = str(value).strip()

        if not name:
            raise ValueError(
                f"Sample name{row_text} cannot be empty."
            )

        return name

    def normalize_loaded_sample_names(self):
        names = []

        for index, sample in enumerate(self.samples, start=2):
            sample.name = self.format_sample_name(
                sample.name, excel_row=index
            )
            names.append(sample.name)

        duplicates = sorted(
            name for name, count in Counter(names).items()
            if count > 1
        )

        if duplicates:
            raise ValueError(
                "Sample names must be unique. Duplicated name(s): "
                + ", ".join(duplicates) + "."
            )

        if self.data is not None and "Sample" in self.data.columns:
            self.data["Sample"] = [
                self.format_sample_name(value, excel_row=index)
                for index, value in enumerate(
                    self.data["Sample"], start=2
                )
            ]

    def save_input_template(self):
        """Save an Excel or CSV input template without changing loaded data."""
        filename, selected_filter = QFileDialog.getSaveFileName(
            self, "Save input template", "MVL_input_template.xlsx",
            EXPORT_FILTER, options=QFileDialog.DontConfirmOverwrite,
        )
        if not filename:
            return

        try:
            path = export_path(filename, selected_filter)
            if path.exists() and QMessageBox.question(
                self, "Confirm overwrite", f"Replace the existing file?\n\n{path}",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            ) != QMessageBox.Yes:
                return

            create_input_template(path)
            QMessageBox.information(
                self, "Template saved", f"Input template successfully saved:\n\n{path}"
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Template error", f"Unable to save input template.\n\n{error}"
            )

    def import_data(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Import data", "", IMPORT_FILTER
        )

        if not filename:
            return

        previous_samples = self.samples
        previous_data = self.data
        previous_current = self.current_sample

        try:
            self.samples = self.sample_manager.load_data(filename)
            self.data = self.sample_manager.data
            self.data.columns = [str(c).strip() for c in self.data.columns]
            if "Sample" not in self.data.columns:
                raise ValueError("Missing required column: Sample.")

            if not self.samples:
                raise ValueError("The input file contains no samples.")
            self.normalize_loaded_sample_names()

        except Exception as error:
            self.samples = previous_samples
            self.data = previous_data
            self.current_sample = previous_current
            self.sample_manager.samples = previous_samples
            self.sample_manager.data = previous_data

            QMessageBox.critical(
                self, "Import error",
                f"Unable to import data.\n\n{error}",
            )
            return

        self.reset_calculation_records()
        self.results_panel.clear_results()

        sample_list = self.sample_panel.samples_list
        sample_list.clear()

        for sample in self.samples:
            sample_list.addItem(sample.name)

        self.current_sample = (
            self.samples[0] if self.samples else None
        )

        if self.current_sample is not None:
            sample_list.setCurrentRow(0)
            self.show_current_sample()

        self.configure_composition_panel()

        message = f"Loaded {len(self.samples)} samples"

        self.results_panel.melt_label.setText(message)
        self.status_label.setText(f"●  {message}")

    # --- Sample selection ---------------------------------------

    def show_sample(self, item):
        self.current_sample = next(
            (
                sample for sample in self.samples
                if sample.name == item.text()
            ),
            None,
        )

        self.invalidate_displayed_results()
        self.show_current_sample()

    def show_current_sample(self):
        sample = self.current_sample

        if sample is None:
            return

        self.composition_panel.update_table(sample)
        self.update_fluorine_display_label()

        self.physical_panel.set_values(
            temperature=sample.temperature,
            water=sample.H2O,
            crystals=sample.crystals,
            vesicles=sample.Vesicles,
        )

        self.models_parameters_panel.refresh_computed_fields()

    # --- Numeric input ------------------------------------------

    @staticmethod
    def finite_number(value):
        number = float(str(value).replace(",", "."))

        if not math.isfinite(number):
            raise ValueError("Value must be finite.")

        return number

    def highlight_invalid_widget(self, widget):
        widget.setStyleSheet(self.INVALID_STYLE)
        widget.setFocus()
        widget.selectAll()

    def get_numeric_value(self, widget, name):
        try:
            value = self.finite_number(widget.text())

            if not widget.isReadOnly():
                widget.setStyleSheet("")

            return value

        except (TypeError, ValueError, OverflowError):
            self.highlight_invalid_widget(widget)

            QMessageBox.warning(
                self, "Invalid input",
                f"{name} must be a finite numeric value.",
            )
            return None

    def get_table_numeric_value(self, item, name):
        try:
            value = self.finite_number(item.text())

            if value < 0:
                raise ValueError

            return value

        except (TypeError, ValueError, OverflowError):
            QMessageBox.warning(
                self, "Invalid composition value",
                f"{name} must be finite and non-negative.",
            )
            return None

    # --- Input changes ------------------------------------------

    def apply_changes(self):
        if self.current_sample is None:
            return False

        values = {}
        table = self.composition_panel.table

        for row, oxide in enumerate(self.composition_panel.OXIDES):
            item = table.item(row, 1)

            if item is None:
                continue

            value = self.get_table_numeric_value(item, oxide)

            if value is None:
                return False

            values[oxide] = value

        for name, attribute, widget_name in self.PHYSICAL_FIELDS:

            # Water is already read from the composition table
            if attribute == "H2O":
                continue

            widget = getattr(self.physical_panel, widget_name)
            value = self.get_numeric_value(widget, name)

            if value is None:
                return False

            values[attribute] = value

        for attribute, value in values.items():
            setattr(self.current_sample, attribute, value)

        return True

    # --- Composition normalization ------------------------------

    def normalize_sample(self):
        table = self.composition_panel.table

        try:
            values = [
                self.finite_number(table.item(row, 1).text())
                for row in range(table.rowCount())
            ]

            if any(value < 0 for value in values):
                raise ValueError

        except (
            AttributeError, TypeError, ValueError, OverflowError
        ):
            QMessageBox.warning(
                self, "Invalid composition",
                "All composition values must be finite "
                "and non-negative.",
            )
            return

        total = sum(values)

        if not math.isfinite(total) or total <= 0:
            QMessageBox.warning(
                self, "Invalid composition",
                "Composition total must be finite "
                "and greater than zero.",
            )
            return

        previous_state = table.blockSignals(True)

        try:
            for row, value in enumerate(values):
                table.setItem(
                    row, 1,
                    QTableWidgetItem(
                        f"{value / total * 100:.3f}"
                    ),
                )

        finally:
            table.blockSignals(previous_state)

        self.composition_panel.apply_enabled_state()

        oxides = list(self.composition_panel.OXIDES)

        if "H2O" in oxides:
            self.physical_panel.water_edit.setText(
                table.item(oxides.index("H2O"), 1).text()
            )

        self.models_parameters_panel.refresh_computed_fields()
        self.invalidate_displayed_results()

    # --- Physical-parameter validation --------------------------

    @staticmethod
    def parameter_error(name, raw_value):
        try:
            value = float(raw_value)

        except (TypeError, ValueError, OverflowError):
            return f"{name} must be numeric."

        if not math.isfinite(value):
            return f"{name} must be finite."

        minimum, maximum = PARAMETER_LIMITS[name]

        if minimum is not None and value < minimum:
            return (
                f"{name} must be greater than or equal "
                f"to {minimum:g}; current value: {value:g}."
            )

        if maximum is not None and value > maximum:
            return (
                f"{name} must be lower than or equal "
                f"to {maximum:g}; current value: {value:g}."
            )

        return None

    @classmethod
    def get_sample_parameter_error(cls, sample):
        for name, attribute, _ in cls.PHYSICAL_FIELDS:

            error = cls.parameter_error(
                name, getattr(sample, attribute)
            )

            if error:
                return error

        if float(sample.crystals) + float(sample.Vesicles) >= 100:
            return (
                "The sum of crystal and vesicle contents "
                "must be lower than 100 vol.%."
            )

        return None

    def validate_sample_parameters(self, sample):
        for name, attribute, widget_name in self.PHYSICAL_FIELDS:

            widget = getattr(self.physical_panel, widget_name)

            error = self.parameter_error(
                name, getattr(sample, attribute)
            )

            if error:
                self.highlight_invalid_widget(widget)

                QMessageBox.warning(
                    self, "Invalid parameter", error
                )
                return False

            if not widget.isReadOnly():
                widget.setStyleSheet("")

        error = self.get_sample_parameter_error(sample)

        if error:
            QMessageBox.warning(self, "Invalid parameter", error)
            return False

        return True

    # --- Viscosity engine ---------------------------------------

    def calculate_sample(self, sample, settings):
        return self.viscosity_engine.calculate(
            sample=sample,
            melt_model=settings["melt_model"],
            melt_parameters=settings["melt_parameters"],
            crystal_model=settings["crystal_model"],
            crystal_parameters=settings["crystal_parameters"],
            vesicle_model=settings["vesicle_model"],
            vesicle_parameters=settings["vesicle_parameters"],
            calibration_policy=settings.get("calibration_policy"),
        )

    def calculate_and_store(self, sample, settings):
        result = self.calculate_sample(sample, settings)

        record = self.create_calculation_record(
            sample, result, settings
        )

        self.store_calculation_result(sample, result)

        return result, record

    # --- Single-sample calculation ------------------------------

    def calculate_viscosity(self):
        sample = self.current_sample

        if sample is None:
            return

        self.reset_calculation_records()
        self.results_panel.clear_results()

        if not self.apply_changes():
            self.status_label.setText("●  Invalid input")
            return

        if not self.validate_sample_parameters(sample):
            self.status_label.setText("●  Invalid parameter")
            return

        settings = self.models_parameters_panel.get_parameters()

        if settings is None:
            self.status_label.setText("●  Invalid model parameter")
            return

        try:
            result, record = self.calculate_and_store(
                sample, settings
            )

        except Exception as error:
            self.results_panel.clear_results()
            self.status_label.setText("●  Calculation failed")

            QMessageBox.critical(
                self, "Calculation error",
                f"Unable to calculate viscosity.\n\n{error}",
            )
            return

        self.last_calculation_records = [record]
        self.last_calculation_scope = "single"

        self.update_results_panel(result)

        calibration = result.get("calibration") or {}

        suffix = (
            " — calibration warning"
            if calibration.get("status") == "outside_calibration"
            and calibration.get("policy") != IGNORE
            else ""
        )

        self.status_label.setText(
            f"●  Calculated: {sample.name}{suffix}"
        )

    # --- Batch calculation --------------------------------------

    def calculate_all_samples(self):
        if not self.samples:
            QMessageBox.warning(
                self, "No samples",
                "Load at least one sample before calculating.",
            )
            return

        self.reset_calculation_records()
        self.results_panel.clear_results()

        if self.current_sample is not None:
            if not self.apply_changes():
                return

        settings = self.models_parameters_panel.get_parameters()

        if settings is None:
            return

        settings = deepcopy(settings)
        total = len(self.samples)

        progress = QProgressDialog(
            "Calculating viscosities...",
            "Cancel", 0, total, self,
        )

        progress.setWindowTitle("Calculate all samples")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)

        successful_results = {}
        records = []
        errors = []
        warning_samples = []
        cancelled = False

        try:
            for index, sample in enumerate(self.samples, start=1):

                progress.setLabelText(
                    f"Calculating {sample.name} ({index}/{total})..."
                )

                QApplication.processEvents()

                if progress.wasCanceled():
                    cancelled = True
                    break

                try:
                    error = self.get_sample_parameter_error(sample)

                    if error:
                        raise ValueError(error)

                    result, record = self.calculate_and_store(
                        sample, settings
                    )

                    successful_results[sample.name] = result
                    records.append(record)

                    calibration = result.get("calibration") or {}

                    if (
                        calibration.get("policy") != IGNORE
                        and calibration.get("status")
                        == "outside_calibration"
                    ):
                        warning_samples.append((
                            sample.name,
                            calibration.get("warnings") or [],
                        ))

                except Exception as error:
                    errors.append((
                        sample.name,
                        str(error) or type(error).__name__,
                    ))

                progress.setValue(index)

        finally:
            progress.close()

        self.last_calculation_records = records
        self.last_calculation_scope = "all"

        current_name = getattr(self.current_sample, "name", None)

        if current_name in successful_results:
            self.update_results_panel(
                successful_results[current_name]
            )
        else:
            self.results_panel.clear_results()

        completed = len(records)
        attempted = completed + len(errors)

        if cancelled:
            status = f"Cancelled: {completed} sample(s) calculated"

        elif errors:
            status = f"Calculated {completed}/{total} samples"

        else:
            status = f"Calculated all {completed} samples"

        self.status_label.setText(f"●  {status}")

        self.show_batch_summary(
            completed, attempted, total,
            errors, warning_samples, cancelled,
        )

    # --- Batch summary ------------------------------------------

    def show_batch_summary(
        self, completed, attempted, total,
        errors, warning_samples, cancelled,
    ):
        summary = (
            f"Successfully calculated: {completed}\n"
            f"Errors: {len(errors)}"
        )

        if warning_samples:
            summary += (
                "\nOutside checked calibration limits: "
                f"{len(warning_samples)}"
            )

        if cancelled:
            summary += f"\nNot processed: {total - attempted}"

        for heading, entries in (
            ("Errors", errors),
            (
                "Calibration warnings",
                [
                    (
                        name,
                        "; ".join(map(str, warnings))
                        or "Outside checked calibration limits."
                    )
                    for name, warnings in warning_samples
                ],
            ),
        ):
            if not entries:
                continue

            summary += f"\n\n{heading}:\n"

            summary += "\n".join(
                f"• {name}: {message}"
                for name, message in entries[:10]
            )

            if len(entries) > 10:
                summary += f"\n• ...and {len(entries) - 10} more."

        title = (
            "Batch calculation cancelled"
            if cancelled else "Batch calculation completed"
        )

        message_box = (
            QMessageBox.warning
            if errors or warning_samples
            else QMessageBox.information
        )

        message_box(self, title, summary)

    # --- Result storage -----------------------------------------

    def store_calculation_result(self, sample, result):
        for attribute in self.RESULT_ATTRIBUTES:
            setattr(sample, attribute, result[attribute])

        self.update_dataframe_results(sample)

    @classmethod
    def create_calculation_record(cls, sample, result, settings):
        physical_parameters = {
            "Temperature (°C)": sample.temperature,
            "H₂O (wt%)": sample.H2O,
            "Crystals (vol%)": sample.crystals,
            "Vesicles (vol%)": sample.Vesicles,
        }

        sample_inputs = {
            "Sample": str(sample.name),
            **physical_parameters,
        }

        excluded = {
            "name", "temperature", "H2O",
            "crystals", "Vesicles", "calibration",
            *cls.RESULT_ATTRIBUTES,
        }

        attributes = getattr(sample, "__dict__", {})

        sample_inputs.update({
            attribute: value
            for attribute, value in attributes.items()
            if attribute not in excluded
            and (value is None or pd.api.types.is_scalar(value))
        })

        return deepcopy({
            "sample": str(sample.name),
            "result": {
                name: result[name]
                for name in cls.RESULT_ATTRIBUTES
            },
            "calibration": result.get("calibration") or {},
            "physical_parameters": physical_parameters,
            "sample_inputs": sample_inputs,
            "settings": settings,
        })

    # --- Result display -----------------------------------------

    def update_results_panel(self, result):
        green = (
            "font-size:12pt;"
            "color:#228B22;"
            "font-weight:bold;"
        )

        black = (
            "font-size:11pt;"
            "color:black;"
        )

        for label_name, subscript, key, correction, phase in (
            ("melt_label", "m",
             "log10_eta_m", None, None),

            ("melt_crystal_label", "mc",
             "log10_eta_mc", "eta_r_c", "c"),

            ("melt_vesicle_label", "mb",
             "log10_eta_mb", "eta_r_b", "b"),

            ("three_phase_label", "mcb",
             "log10_eta_mcb", None, None),
        ):
            text = ""

            if correction is not None:
                text += (
                    f"<span style='{black}'>"
                    f"η<sub>r,{phase}</sub> = "
                    f"{result[correction]:.3f}"
                    "</span><br><br>"
                )

            text += (
                f"<span style='{green}'>"
                f"log₁₀ η<sub>{subscript}</sub> (Pa s) = "
                f"{result[key]:.3f}"
                "</span>"
            )

            getattr(self.results_panel, label_name).setText(text)

        self.results_panel.update_calibration(
            result.get("calibration")
        )

    # --- Excel export -------------------------------------------

    def export_data(self):
        records = self.last_calculation_records
        if not records:
            QMessageBox.warning(self, "No calculation results",
                                "Run Calculate or Calculate all samples before exporting.")
            return
        filename, selected_filter = QFileDialog.getSaveFileName(
            self, "Export data", "MVL_calculation.xlsx", EXPORT_FILTER)
        if not filename:
            return
        path = export_path(filename, selected_filter)
        targets = csv_paths(path) if path.suffix.lower() == ".csv" else (path,)
        existing = [str(item) for item in targets if item.exists()]
        if existing and QMessageBox.question(
                self, "Confirm overwrite", "Replace existing file(s)?\n\n" + "\n".join(existing),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            paths = (self._write_calculation_csv(path) if path.suffix.lower() == ".csv"
                     else self._write_calculation_excel(path))
            QMessageBox.information(self, "Export completed",
                                    "Saved calculation data:\n\n" + "\n".join(map(str, paths)))
        except Exception as error:
            QMessageBox.critical(self, "Export error", f"Unable to export data.\n\n{error}")

    def get_calculation_source(self):
        return (
            "Calculate all samples"
            if self.last_calculation_scope == "all"
            else "Calculate"
        )

    # --- Excel metadata -----------------------------------------

    def create_export_metadata(self):
        records = self.last_calculation_records
        settings = records[0]["settings"]
        calibration = records[0].get("calibration") or {}

        policy = calibration.get(
            "policy", settings.get("calibration_policy", WARNING)
        )

        assessments = [
            record.get("calibration") or {}
            for record in records
        ]

        metadata = [
            ("Calculation source", self.get_calculation_source()),
            ("Calculated samples", len(records)),
            ("Calibration policy", policy),
            (
                "Outside checked calibration limits",
                sum(
                    item.get("status") == "outside_calibration"
                    for item in assessments
                ),
            ),
            (
                "Calibration not fully assessed",
                sum(
                    item.get("status") == "not_assessed"
                    and item.get("policy") != IGNORE
                    for item in assessments
                ),
            ),
            (
                "Calibration checks disabled",
                sum(
                    item.get("policy") == IGNORE
                    for item in assessments
                ),
            ),
        ]

        for group in self.MODEL_GROUPS:
            metadata.append((
                f"{group.title()} model",
                settings[f"{group}_model"],
            ))

            metadata.extend(
                (f"{group.title()} parameter — {name}", value)
                for name, value in
                settings[f"{group}_parameters"].items()
            )

        metadata.extend([
            (
                "Sample inputs",
                "Samples table contains the input snapshot "
                "used for the exported calculation.",
            ),
            (
                "Calibration information",
                "Calibration status refers only to the "
                "implemented checks and does not guarantee "
                "validity over the full experimental domain.",
            ),
        ])

        return metadata

    # --- Excel sample snapshots ---------------------------------

    def create_export_snapshots(self):
        oxide_names = set(self.composition_panel.OXIDES)
        snapshots = []

        for record in self.last_calculation_records:
            snapshot = {}

            for name, value in record.get("sample_inputs", {}).items():

                if name == "F2O_1":
                    label = "F₂O₋₁ (wt%)"

                elif name in oxide_names:
                    label = f"{name} (wt%)"

                else:
                    label = name

                snapshot[label] = value

            snapshots.append(
                snapshot or {
                    "Sample": record["sample"],
                    **record["physical_parameters"],
                }
            )

        return snapshots

    # --- Excel workbook -----------------------------------------

    def _write_calculation_excel(self, filename):
        used_names = {"parameters", "samples"}
        frames = {}
        for record in self.last_calculation_records:
            name = self.make_export_sheet_name(record["sample"], used_names)
            frames[name] = pd.DataFrame([self.calculation_record_to_export_row(record)])
        frames["Parameters"] = pd.DataFrame(self.create_export_metadata(), columns=["Parameter", "Value"])
        frames["Samples"] = pd.DataFrame(self.create_export_snapshots())
        from gui.plot_window import PlotWindow
        return write_excel_workbook(filename, frames, PlotWindow._format_excel_subscripts)

    def _write_calculation_csv(self, filename):
        rows = [self.calculation_record_to_export_row(record)
                for record in self.last_calculation_records]
        # Input snapshot uses original import column names for round-trip reuse.
        snapshots = []
        for record in self.last_calculation_records:
            row = dict(record["sample_inputs"])
            for label, key in (("Temperature (°C)", "Temperature"), ("H₂O (wt%)", "H2O"),
                               ("Crystals (vol%)", "Crystals"), ("Vesicles (vol%)", "Vesicles")):
                if label in row:
                    row[key] = row.pop(label)
            snapshots.append(row)
        return write_csv_bundle(filename, rows, self.create_export_metadata(), snapshots)

    # --- Excel result rows --------------------------------------

    @staticmethod
    def calculation_record_to_export_row(record):
        result = record["result"]
        calibration = record.get("calibration") or {}
        models = calibration.get("models") or {}

        policy = calibration.get(
            "policy",
            record["settings"].get("calibration_policy", WARNING),
        )

        status = (
            "ignored" if policy == IGNORE
            else calibration.get("status", "not_assessed")
        )

        row = {
            "Sample": record["sample"],

            "Melt viscosity log₁₀ ηm (Pa s)":
                result["log10_eta_m"],

            "Crystal correction factor ηr,c":
                result["eta_r_c"],

            "Crystal-bearing magma viscosity log₁₀ ηmc (Pa s)":
                result["log10_eta_mc"],

            "Vesicle correction factor ηr,b":
                result["eta_r_b"],

            "Vesicle-bearing magma viscosity log₁₀ ηmb (Pa s)":
                result["log10_eta_mb"],

            "Three-phase magma viscosity log₁₀ ηmcb (Pa s)":
                result["log10_eta_mcb"],

            "Status": "OK",
            "Calibration policy": policy,
            "Calibration status": status,

            "Calibration warnings": "\n".join(
                map(str, calibration.get("warnings") or [])
            ),
        }

        for phase in ("melt", "crystal", "vesicle"):
            item = models.get(phase) or {}

            row[f"{phase.title()} calibration status"] = (
                "ignored" if policy == IGNORE
                else item.get("status", "not_assessed")
            )

            row[f"{phase.title()} calibration note"] = (
                item.get("note", "")
            )

        row["Error"] = ""

        return row

    @staticmethod
    def make_export_sheet_name(name, used_names):
        sheet_name = str(name)

        for character in "\\/?*[]:":
            sheet_name = sheet_name.replace(character, "_")

        sheet_name = sheet_name[:31].strip("'") or "Sample"
        original = sheet_name
        counter = 1

        while sheet_name.casefold() in used_names:
            suffix = f"_{counter}"
            sheet_name = original[:31 - len(suffix)] + suffix
            counter += 1

        used_names.add(sheet_name.casefold())

        return sheet_name

    # --- Plot windows -------------------------------------------

    def open_plot_window(self):
        if not self.samples:
            self.results_panel.clear_results()
            self.results_panel.melt_label.setText(
                "No samples loaded"
            )
            return

        from gui.plot_window import PlotWindow

        self.plot_window = PlotWindow(
            samples=self.samples,
            main_window=self,
        )

        self.plot_window.show()

    def open_3d_plot_window(self):
        if self.current_sample is None:
            self.results_panel.clear_results()
            self.results_panel.melt_label.setText(
                "No sample selected"
            )
            return

        from gui.plot3d_window import Plot3DWindow

        self.plot3d_window = Plot3DWindow(
            self.current_sample, self
        )

        self.plot3d_window.show()

    # --- Model comparison ---------------------------------------

    def open_model_comparison_window(self):
        if not self.samples:
            QMessageBox.warning(
                self, "No samples",
                "Load at least one sample before comparing models.",
            )
            return

        if self.current_sample is None:
            QMessageBox.warning(
                self, "No sample selected",
                "Select a sample to compare models.",
            )
            return

        try:
            from gui.model_comparison_window import (
                ModelComparisonWindow
            )

        except ModuleNotFoundError as error:

            if error.name == "gui.model_comparison_window":
                QMessageBox.information(
                    self, "Model comparison not installed",
                    "The model-comparison window "
                    "is not installed yet.\n\n"
                    "Add gui/model_comparison_window.py "
                    "to enable this feature.",
                )

            else:
                QMessageBox.critical(
                    self, "Model comparison import error",
                    "Unable to load the model-comparison window."
                    f"\n\n{error}",
                )

            return

        except Exception as error:
            QMessageBox.critical(
                self, "Model comparison import error",
                "Unable to load the model-comparison window."
                f"\n\n{error}",
            )
            return

        if not self.apply_changes():
            return

        if not self.validate_sample_parameters(self.current_sample):
            return

        try:
            settings = self.models_parameters_panel.get_parameters()

            if settings is None:
                return

            window = ModelComparisonWindow(
                samples=deepcopy(self.samples),
                main_window=self,
                initial_sample_name=self.current_sample.name,
                initial_settings=deepcopy(settings),
            )

        except Exception as error:
            QMessageBox.critical(
                self, "Model comparison error",
                "Unable to open the model-comparison window."
                f"\n\n{error}",
            )
            return

        window.setAttribute(Qt.WA_DeleteOnClose, True)

        window.destroyed.connect(
            lambda _=None, closed_window=window:
            self._clear_model_comparison_window(closed_window)
        )

        previous_window = self.model_comparison_window
        self.model_comparison_window = window

        if previous_window is not None:
            previous_window.close()

        window.show()
        window.raise_()
        window.activateWindow()

        self.status_label.setText(
            f"●  Model comparison: {self.current_sample.name}"
        )

    def _clear_model_comparison_window(self, closed_window):
        if self.model_comparison_window is closed_window:
            self.model_comparison_window = None

    # --- Source DataFrame ---------------------------------------

    def update_dataframe_results(self, sample=None):
        if sample is None:
            sample = self.current_sample

        if self.data is None or sample is None:
            return

        indexes = self.data[
            self.data["Sample"] == sample.name
        ].index

        if len(indexes) == 0:
            return

        index = indexes[0]

        for column in self.RESULT_ATTRIBUTES:
            self.data.loc[index, column] = getattr(sample, column)

    # --- About dialog -------------------------------------------

    def open_user_guide(self):
        from gui.user_guide_window import UserGuideWindow

        if getattr(self, "user_guide_window", None) is None:
            self.user_guide_window = UserGuideWindow(self)
        self.user_guide_window.showNormal() if self.user_guide_window.isMinimized() else self.user_guide_window.show()
        self.user_guide_window.raise_()
        self.user_guide_window.activateWindow()

    def show_about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"About {APP_DISPLAY_NAME}")
        dialog.setWindowIcon(QIcon(resource_path("logo.png")))
        dialog.setModal(True)
        dialog.resize(620, 700)

        dialog.setStyleSheet("""
            QDialog {
                background-color: white;
            }

            QLabel {
                background-color: transparent;
                color: #18384a;
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(18)

        # MVL logo
        layout.addWidget(
            self.create_logo("logo.png", 260, 180)
        )

        layout.addWidget(self.create_centered_label(f"""
            <div align="center">
                <span style="font-size:18pt;font-weight:bold;">
                    {APP_NAME} {APP_VERSION} 
                </span>
                <br><br>
                Scientific software for the calculation and
                visualization of magma and lava viscosity.
                <br>
                Melt viscosity and the rheological contributions
                of crystals and vesicles can be combined
                through selectable models.
            </div>
        """))

        # KLARA logo
        layout.addWidget(
            self.create_logo("klara_logo.png", 220, 140)
        )

        layout.addWidget(self.create_centered_label("""
            <div align="center">
                MagmaViscoLab was developed within
                the research project
                <br>
                <b>
                    KLARA – Kinetics of Lava Flows Crystallization
                </b>
                <br><br>
                funded under the
                FIS2 – Fondo Italiano per la Scienza programme
                <br>
                Project No. FIS-03129
                <br><br>
                University of Catania
                <br>
                Department of Biological, Geological
                and Environmental Sciences
            </div>
        """))

        close_button = QPushButton("Close")
        close_button.setFixedWidth(120)
        close_button.clicked.connect(dialog.accept)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(close_button)
        buttons.addStretch()

        layout.addLayout(buttons)
        dialog.exec()