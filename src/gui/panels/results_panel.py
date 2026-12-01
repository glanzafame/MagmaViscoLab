from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QGroupBox, QHBoxLayout, QLabel,
    QSizePolicy, QVBoxLayout
)


class ResultsPanel(QGroupBox):

    RESULT_BOXES = (
        (
            "Melt viscosity",
            "log₁₀ η<sub>m</sub> (Pa s) = —",
            "melt_label"
        ),
        (
            "Crystal-bearing magma viscosity",
            "η<sub>r,c</sub> = —<br><br>"
            "log₁₀ η<sub>mc</sub> (Pa s) = —",
            "melt_crystal_label"
        ),
        (
            "Vesicle-bearing magma viscosity",
            "η<sub>r,b</sub> = —<br><br>"
            "log₁₀ η<sub>mb</sub> (Pa s) = —",
            "melt_vesicle_label"
        ),
        (
            "Three-phase magma viscosity",
            "log₁₀ η<sub>mcb</sub> (Pa s) = —",
            "three_phase_label"
        )
    )

    # --- Initialization -------------------------------------------

    def __init__(self):
        super().__init__("Results")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        results_layout = QHBoxLayout()
        results_layout.setSpacing(6)

        for title, text, attribute in self.RESULT_BOXES:
            results_layout.addWidget(
                self.create_result_box(title, text, attribute), 1
            )

        layout.addLayout(results_layout, 1)

        self.calibration_box = self.create_calibration_box()
        layout.addWidget(self.calibration_box)
        self.calibration_box.hide()

    # --- Result boxes ---------------------------------------------

    def create_result_box(self, title, text, attribute):

        box = QGroupBox(title)
        box.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Expanding
        )

        layout = QVBoxLayout(box)

        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        label.setStyleSheet(
            "color: black;"
            "font-size: 11pt;"
            "font-weight: normal;"
        )

        setattr(self, attribute, label)

        layout.addStretch()
        layout.addWidget(label)

        return box

    # --- Calibration warning bar ----------------------------------

    def create_calibration_box(self):

        box = QFrame()
        box.setObjectName("calibrationWarning")
        box.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Minimum
        )

        box.setStyleSheet("""
            QFrame#calibrationWarning {
                background-color: #fff4e5;
                border: 1px solid #e6c28a;
                border-radius: 6px;
            }

            QLabel {
                background-color: transparent;
                border: none;
                color: #925500;
            }
        """)

        layout = QHBoxLayout(box)
        layout.setContentsMargins(10, 7, 10, 7)
        layout.setSpacing(10)

        icon = QLabel("⚠")
        icon.setStyleSheet(
            "font-size: 18pt; color: #a86a15;"
        )
        icon.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        layout.addWidget(icon)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(3)

        self.calibration_status_label = QLabel(
            "Outside checked calibration limits"
        )

        self.calibration_status_label.setWordWrap(True)
        self.calibration_status_label.setStyleSheet(
            "font-size: 10pt; font-weight: bold;"
        )

        self.calibration_details_label = QLabel()
        self.calibration_details_label.setWordWrap(True)
        self.calibration_details_label.setStyleSheet(
            "font-size: 9pt; font-weight: normal;"
        )

        self.calibration_details_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.calibration_details_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        text_layout.addWidget(self.calibration_status_label)
        text_layout.addWidget(self.calibration_details_label)

        layout.addLayout(text_layout, 1)

        return box

    # --- Calibration results --------------------------------------

    def update_calibration(self, calibration):
        """Display only actual calibration warnings."""

        self.clear_calibration()

        if not calibration:
            return

        if calibration.get("policy") == "ignore":
            return

        if calibration.get("status") != "outside_calibration":
            return

        warnings = calibration.get("warnings") or []

        messages = list(dict.fromkeys(
            str(message).strip()
            for message in warnings
            if message is not None and str(message).strip()
        ))

        if not messages:
            messages = [
                "One or more models are outside "
                "their checked calibration limits."
            ]

        self.calibration_details_label.setText(
            "\n".join(messages)
        )

        self.calibration_box.show()

    # --- Clear results --------------------------------------------

    def clear_calibration(self):

        self.calibration_details_label.clear()
        self.calibration_box.hide()

    def clear_results(self):

        for _, text, attribute in self.RESULT_BOXES:
            getattr(self, attribute).setText(text)

        self.clear_calibration()