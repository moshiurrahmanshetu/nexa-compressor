"""Image Compressor page — real engine wiring (Phase 04).

File selection/validation comes from ``FileDropZone`` + ``FileScanner``;
actual compression runs in ``CompressionWorker`` (QThreadPool) so the UI
stays responsive. Invalid files remain visible but are never processed.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.desktop.components.drop_zone import FileDropZone
from app.desktop.compression_worker import CompressionWorker
from app.desktop.pages.base_page import BasePage
from app.engines.image_engine import (
    CompressionMode,
    ImageCompressionSettings,
    ImageEngine,
)
from app.models.compression import CompressionResult, CompressionStatus
from app.models.file_info import FileCategory
from app.services.settings_service import SettingsService
from app.utils.formatting import human_readable_size
from app.utils.logging import get_logger

logger = get_logger("image_page")

_IMAGE_FORMATS = ["JPG", "JPEG", "PNG", "WebP", "AVIF"]
_OUTPUT_LABELS = {
    "original": "Original Format",
    "jpg": "JPG",
    "png": "PNG",
    "webp": "WebP",
    "avif": "AVIF",
}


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
        self._bg_color = QColor("#FFFFFF")
        self._worker = None
        self._build()
        self._update_start_state()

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
        self.drop_zone.results_changed.connect(self._on_results_changed)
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
        fmt_box = self._card()
        fmt_layout = fmt_box.layout()
        fmt_title = QLabel("Output Format")
        fmt_title.setObjectName("cardTitle")
        fmt_layout.addWidget(fmt_title)
        self.format_combo = QComboBox()
        self._populate_output_formats()
        fmt_layout.addWidget(self.format_combo)
        options_row.addWidget(fmt_box)

        # Output folder
        out_box = self._card()
        out_layout = out_box.layout()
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
        mode_frame = self._card()
        mode_layout = mode_frame.layout()

        mode_title = QLabel("Compression Mode")
        mode_title.setObjectName("cardTitle")
        mode_layout.addWidget(mode_title)

        modes_row = QHBoxLayout()
        modes_row.setSpacing(20)
        self.mode_standard = QRadioButton("Standard Compression")
        self.mode_target = QRadioButton("Target File Size")
        self.mode_custom = QRadioButton("Custom Compression")
        self.mode_standard.setChecked(True)
        # Target-size compression is Phase 05 — visible but disabled.
        self.mode_target.setEnabled(False)
        self.mode_target.setToolTip("Available in a future phase.")
        for radio in (self.mode_standard, self.mode_target, self.mode_custom):
            modes_row.addWidget(radio)
        modes_row.addStretch(1)
        mode_layout.addLayout(modes_row)

        custom_row = QHBoxLayout()
        custom_row.setSpacing(10)
        custom_row.addWidget(QLabel("Quality (1–100, lossy formats):"))
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(1, 100)
        self.quality_spin.setValue(85)
        self.quality_spin.setEnabled(False)
        custom_row.addWidget(self.quality_spin)

        bg_label = QLabel("JPEG background:")
        custom_row.addWidget(bg_label)
        self.bg_button = QPushButton()
        self._update_bg_button()
        self.bg_button.setFixedSize(56, 26)
        self.bg_button.setToolTip(
            "Background color used when converting transparent images to JPEG"
        )
        self.bg_button.clicked.connect(self._pick_background)
        custom_row.addWidget(self.bg_button)
        custom_row.addStretch(1)
        mode_layout.addLayout(custom_row)

        self.mode_standard.toggled.connect(self._on_mode_changed)
        self.mode_custom.toggled.connect(self._on_mode_changed)

        mode_note = QLabel(
            "Standard uses per-format defaults (JPEG/WebP q85, AVIF q65, "
            "PNG lossless). Custom applies your quality to lossy formats — "
            "PNG stays lossless. Target File Size arrives in a future phase."
        )
        mode_note.setObjectName("muted")
        mode_note.setWordWrap(True)
        mode_layout.addWidget(mode_note)
        layout.addWidget(mode_frame)

        # --- Progress ----------------------------------------------------
        self.progress_frame = self._card()
        progress_layout = self.progress_frame.layout()
        progress_layout.setContentsMargins(16, 12, 16, 12)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%v / %m")
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        self.status_label.setVisible(False)
        progress_layout.addWidget(self.status_label)

        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setVisible(False)
        progress_layout.addWidget(self.summary_label)

        self.open_folder_button = QPushButton("Open Output Folder")
        self.open_folder_button.setObjectName("ghostButton")
        self.open_folder_button.setVisible(False)
        self.open_folder_button.clicked.connect(self._open_output_folder)
        progress_layout.addWidget(
            self.open_folder_button, alignment=Qt.AlignmentFlag.AlignLeft
        )
        layout.addWidget(self.progress_frame)

        # --- Start button ------------------------------------------------
        start_row = QHBoxLayout()
        start_row.addStretch(1)

        self.start_button = QPushButton("Start Compression")
        self.start_button.setObjectName("primary")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip(
            "Select at least one valid image to enable compression."
        )
        self.start_button.clicked.connect(self._start_compression)
        start_row.addWidget(self.start_button)
        layout.addLayout(start_row)

        self.phase_note = QLabel(
            "Only files marked Valid are processed; invalid entries are "
            "skipped. Originals are never modified."
        )
        self.phase_note.setObjectName("muted")
        self.phase_note.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.phase_note)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _card() -> QFrame:
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        return frame

    def _populate_output_formats(self) -> None:
        available = set(ImageEngine.supported_output_formats())
        for key in _OUTPUT_LABELS:
            self.format_combo.addItem(_OUTPUT_LABELS[key], key)
        # Disable formats whose encoder is unavailable.
        for i in range(self.format_combo.count()):
            key = self.format_combo.itemData(i)
            if key != "original" and key.upper() not in available:
                item = self.format_combo.model().item(i)
                if item is not None:
                    item.setEnabled(False)

    def _on_results_changed(self, _results: list) -> None:
        self._update_start_state()

    def _update_start_state(self) -> None:
        has_valid = bool(self.drop_zone.valid_files)
        self.start_button.setEnabled(has_valid)
        if has_valid:
            self.start_button.setToolTip("")
        else:
            self.start_button.setToolTip(
                "Select at least one valid image to enable compression."
            )

    def _on_mode_changed(self) -> None:
        custom = self.mode_custom.isChecked()
        self.quality_spin.setEnabled(custom)
        # PNG is lossless — quality does not apply.
        out_key = self.format_combo.currentData()
        png_only = out_key == "png"
        self.quality_spin.setEnabled(custom and not png_only)
        if custom and png_only:
            self.quality_spin.setToolTip(
                "PNG is lossless — quality does not apply."
            )
        else:
            self.quality_spin.setToolTip("")

    def _update_bg_button(self) -> None:
        self.bg_button.setStyleSheet(
            f"background-color: {self._bg_color.name()}; "
            "border: 1px solid #888; border-radius: 4px;"
        )

    def _pick_background(self) -> None:
        from PySide6.QtWidgets import QColorDialog

        color = QColorDialog.getColor(
            self._bg_color, self, "JPEG background color"
        )
        if color.isValid():
            self._bg_color = color
            self._update_bg_button()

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

    # ------------------------------------------------------------------
    # Compression run
    # ------------------------------------------------------------------
    def _build_settings(self) -> ImageCompressionSettings:
        if self.mode_custom.isChecked():
            mode = CompressionMode.CUSTOM
        else:
            mode = CompressionMode.STANDARD
        return ImageCompressionSettings(
            mode=mode,
            quality=self.quality_spin.value(),
            output_format=self.format_combo.currentData() or "original",
            background_color=self._bg_color.name(),
        )

    def _start_compression(self) -> None:
        files = self.drop_zone.valid_files
        if not files:
            return

        out_text = self.output_edit.text().strip()
        settings = self._build_settings()
        output_dir = Path(out_text) if out_text else None

        self.start_button.setEnabled(False)
        self.progress_frame.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(files))
        self.progress_bar.setValue(0)
        self.status_label.setVisible(True)
        self.summary_label.setVisible(False)
        self.open_folder_button.setVisible(False)
        self._last_results: list[CompressionResult] = []

        worker = CompressionWorker(files, settings, output_dir)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_finished)
        worker.signals.failed.connect(self._on_worker_failed)
        self._worker = worker
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().start(worker)
        logger.info("Image compression started for %d file(s)", len(files))

    def _on_progress(self, done: int, total: int, name: str) -> None:
        self.progress_bar.setValue(done)
        self.status_label.setText(f"Processing {done + 1} of {total}: {name}")

    def _on_finished(self, results: list) -> None:
        self._last_results = results
        ok = [r for r in results if r.success]
        failed = [r for r in results if not r.success]

        orig = sum(r.original_size for r in results)
        out = sum(r.output_size for r in ok)
        saved = sum(r.bytes_saved for r in ok)

        lines = [
            f"Processed {len(results)} file(s): {len(ok)} succeeded, "
            f"{len(failed)} failed.",
            f"Original: {human_readable_size(orig)}  →  "
            f"Output: {human_readable_size(out)}  "
            f"(saved {human_readable_size(max(saved, 0))}).",
        ]
        for r in failed[:5]:
            lines.append(f"Failed: {r.source_path.name} — {r.error_message}")
        if len(failed) > 5:
            lines.append(f"…and {len(failed) - 5} more failure(s).")

        no_reduction = [
            r for r in ok if r.bytes_saved <= 0
        ]
        if no_reduction:
            lines.append(
                f"Note: {len(no_reduction)} output(s) were not smaller "
                "than the original."
            )

        first_out = next((r.output_path for r in ok if r.output_path), None)
        if first_out:
            lines.append(f"Output folder: {first_out.parent}")
            self._output_dir_to_open = str(first_out.parent)
            self.open_folder_button.setVisible(True)

        self.summary_label.setText("\n".join(lines))
        self.summary_label.setVisible(True)
        self.status_label.setText("Done.")
        self.progress_bar.setValue(self.progress_bar.maximum())
        self._update_start_state()
        logger.info(
            "Image compression finished: %d ok, %d failed", len(ok), len(failed)
        )

    def _on_worker_failed(self, message: str) -> None:
        self.summary_label.setText(f"Compression failed: {message}")
        self.summary_label.setVisible(True)
        self.status_label.setText("Failed.")
        self._update_start_state()
        logger.error("Compression worker failed: %s", message)

    def _open_output_folder(self) -> None:
        target = getattr(self, "_output_dir_to_open", None)
        if target:
            QDesktopServices.openUrl(QUrl.fromLocalFile(target))
