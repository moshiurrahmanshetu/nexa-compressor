"""Image Compressor page — UI shell only (Phase 02).

File selection, format and mode controls are functional, but compression
itself is intentionally NOT implemented. The start button stays disabled.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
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

IMAGE_FORMATS = ["JPG", "JPEG", "PNG", "WebP", "AVIF"]


class ImagePage(BasePage):
    page_title = "Image Compressor"
    page_subtitle = "Compress JPG, JPEG, PNG, WebP and AVIF images offline."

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
        files_label = QLabel("Select Images")
        files_label.setObjectName("cardTitle")
        files_label.setStyleSheet("font-size: 15px;")
        layout.addWidget(files_label)

        self.drop_zone = FileDropZone(
            browse_caption="Browse Files",
            file_filter=(
                "Images (*.jpg *.jpeg *.png *.webp *.avif);;All Files (*)"
            ),
            expected_category=FileCategory.IMAGE,
        )
        layout.addWidget(self.drop_zone)

        formats_hint = QLabel(
            "Supported formats: JPG, JPEG, PNG, WebP, AVIF"
        )
        formats_hint.setObjectName("muted")
        layout.addWidget(formats_hint)

        # --- Options row ----------------------------------------------
        options_row = QHBoxLayout()
        options_row.setSpacing(16)

        # Output format
        fmt_box = QFrame()
        fmt_box.setObjectName("card")
        fmt_layout = QVBoxLayout(fmt_box)
        fmt_layout.setContentsMargins(16, 14, 16, 14)
        fmt_layout.setSpacing(8)
        fmt_title = QLabel("Output Format")
        fmt_title.setObjectName("cardTitle")
        fmt_layout.addWidget(fmt_title)
        self.format_combo = QComboBox()
        self.format_combo.addItems(IMAGE_FORMATS)
        fmt_layout.addWidget(self.format_combo)
        options_row.addWidget(fmt_box)

        # Output folder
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

        # --- Compression mode ------------------------------------------
        mode_frame = QFrame()
        mode_frame.setObjectName("card")
        mode_layout = QVBoxLayout(mode_frame)
        mode_layout.setContentsMargins(16, 14, 16, 14)
        mode_layout.setSpacing(8)

        mode_title = QLabel("Compression Mode")
        mode_title.setObjectName("cardTitle")
        mode_layout.addWidget(mode_title)

        modes_row = QHBoxLayout()
        modes_row.setSpacing(20)
        self.mode_standard = QRadioButton("Standard Compression")
        self.mode_target = QRadioButton("Target File Size")
        self.mode_custom = QRadioButton("Custom Compression")
        self.mode_standard.setChecked(True)
        for radio in (self.mode_standard, self.mode_target, self.mode_custom):
            modes_row.addWidget(radio)
        modes_row.addStretch(1)
        mode_layout.addLayout(modes_row)

        mode_note = QLabel(
            "Mode-specific options (quality, target size, advanced settings) "
            "will be configurable in a future phase."
        )
        mode_note.setObjectName("muted")
        mode_note.setWordWrap(True)
        mode_layout.addWidget(mode_note)
        layout.addWidget(mode_frame)

        # --- Start button ------------------------------------------------
        start_row = QHBoxLayout()
        start_row.addStretch(1)

        self.start_button = QPushButton("Start Compression")
        self.start_button.setObjectName("primary")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip(
            "Image compression engine arrives in a future phase."
        )
        start_row.addWidget(self.start_button)
        layout.addLayout(start_row)

        phase_note = QLabel(
            "Image compression is not yet available — this page is the "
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
