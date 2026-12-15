"""PDF Compressor page — UI shell only (Phase 02).

File selection, presets and output folder controls are functional, but PDF
compression is intentionally NOT implemented. Start stays disabled.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from app.desktop.components.drop_zone import FileDropZone
from app.desktop.pages.base_page import BasePage
from app.models.file_info import FileCategory
from app.services.settings_service import SettingsService

PDF_PRESETS = [
    ("recommended", "Recommended"),
    ("high", "High Compression"),
    ("quality", "Maximum Quality"),
    ("custom", "Custom"),
]


class PdfPage(BasePage):
    page_title = "PDF Compressor"
    page_subtitle = "Reduce PDF file sizes with smart presets."

    def __init__(
        self,
        settings: SettingsService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        layout = self.content_layout

        # --- File selection ------------------------------------------
        files_label = QLabel("Select PDFs")
        files_label.setObjectName("cardTitle")
        files_label.setStyleSheet("font-size: 15px;")
        layout.addWidget(files_label)

        self.drop_zone = FileDropZone(
            browse_caption="Browse PDFs",
            file_filter="PDF Documents (*.pdf);;All Files (*)",
            expected_category=FileCategory.PDF,
        )
        layout.addWidget(self.drop_zone)

        # --- Presets + output ----------------------------------------
        options_row = QHBoxLayout()
        options_row.setSpacing(16)

        preset_box = QFrame()
        preset_box.setObjectName("card")
        preset_layout = QVBoxLayout(preset_box)
        preset_layout.setContentsMargins(16, 14, 16, 14)
        preset_layout.setSpacing(8)

        preset_title = QLabel("Compression Preset")
        preset_title.setObjectName("cardTitle")
        preset_layout.addWidget(preset_title)

        self.preset_group: dict[str, QRadioButton] = {}
        presets_row = QHBoxLayout()
        presets_row.setSpacing(16)
        for key, caption in PDF_PRESETS:
            radio = QRadioButton(caption)
            radio.setObjectName(f"preset_{key}")
            if key == "recommended":
                radio.setChecked(True)
            self.preset_group[key] = radio
            presets_row.addWidget(radio)
        presets_row.addStretch(1)
        preset_layout.addLayout(presets_row)

        preset_note = QLabel(
            "Presets balance file size against readability. Custom options "
            "arrive with the PDF engine in a future phase."
        )
        preset_note.setObjectName("muted")
        preset_note.setWordWrap(True)
        preset_layout.addWidget(preset_note)
        options_row.addWidget(preset_box, stretch=1)

        out_box = QFrame()
        out_box.setObjectName("card")
        out_layout = QVBoxLayout(out_box)
        out_layout.setContentsMargins(16, 14, 16, 14)
        out_layout.setSpacing(8)
        out_title = QLabel("Output Folder")
        out_title.setObjectName("cardTitle")
        out_layout.addWidget(out_title)
        out_row = QHBoxLayout()
        out_row.setSpacing(8)
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("Same folder as source (default)")
        self.output_edit.setReadOnly(True)
        if self._settings and self._settings.output_dir:
            self.output_edit.setText(self._settings.output_dir)
        out_row.addWidget(self.output_edit, stretch=1)
        browse_btn = QPushButton("Browse…")
        browse_btn.setObjectName("ghostButton")
        browse_btn.clicked.connect(self._browse_output)
        out_row.addWidget(browse_btn)
        out_layout.addLayout(out_row)
        options_row.addWidget(out_box, stretch=1)

        layout.addLayout(options_row)

        # --- Start button ------------------------------------------------
        start_row = QHBoxLayout()
        start_row.addStretch(1)

        self.start_button = QPushButton("Start Compression")
        self.start_button.setObjectName("primary")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip(
            "PDF compression engine arrives in a future phase."
        )
        start_row.addWidget(self.start_button)
        layout.addLayout(start_row)

        phase_note = QLabel(
            "PDF compression is not yet available — this page is the "
            "interface shell for an upcoming phase."
        )
        phase_note.setObjectName("muted")
        phase_note.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(phase_note)

    # ------------------------------------------------------------------
    def _browse_output(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        directory = QFileDialog.getExistingDirectory(
            self, "Select Output Folder", self.output_edit.text() or ""
        )
        if directory:
            self.output_edit.setText(directory)
            if self._settings:
                self._settings.output_dir = directory
                self._settings.save()
