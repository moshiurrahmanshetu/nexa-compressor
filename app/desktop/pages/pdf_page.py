"""PDF Compressor page — real engine wired in Phase 08."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QCheckBox,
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
from app.desktop.pdf_worker import PDFWorker
from app.desktop.pages.base_page import BasePage
from app.engines.pdf_engine import (
    PDFCompressionSettings,
    PDFPreset,
)
from app.models.file_info import FileCategory
from app.models.pdf import PDFStatus
from app.services.settings_service import SettingsService
from app.utils.formatting import human_readable_size
from app.utils.logging import get_logger

logger = get_logger("pdf_page")

# Page preset key -> engine preset
PRESET_MAP = {
    "recommended": PDFPreset.RECOMMENDED,
    "high": PDFPreset.MAXIMUM,
    "quality": PDFPreset.HIGH_QUALITY,
    "custom": PDFPreset.CUSTOM,
}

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
        self._worker = None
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
        self.drop_zone.results_changed.connect(self._on_results_changed)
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
            "Recommended balances size and safety. High Compression applies "
            "maximum structural optimization. Maximum Quality stays "
            "conservative. Custom exposes stream/object options. Embedded "
            "images are never rasterized or recompressed."
        )
        preset_note.setObjectName("muted")
        preset_note.setWordWrap(True)
        preset_layout.addWidget(preset_note)

        # Custom-only options
        self.custom_box = QFrame()
        custom_layout = QHBoxLayout(self.custom_box)
        custom_layout.setContentsMargins(0, 4, 0, 0)
        custom_layout.setSpacing(16)
        self.custom_streams = QCheckBox("Object streams")
        self.custom_streams.setChecked(True)
        self.custom_flate = QCheckBox("Recompress streams")
        self.custom_flate.setChecked(True)
        self.custom_meta = QCheckBox("Remove document metadata")
        self.custom_meta.setToolTip(
            "Removing metadata may invalidate digital signatures."
        )
        self.custom_images = QCheckBox("Optimize embedded images")
        self.custom_images.setChecked(True)
        self.custom_images.setToolTip(
            "Recompress JPEG/JPEG2000 images inside the PDF."
        )
        custom_layout.addWidget(QLabel("JPEG quality:"))
        self.custom_quality = QSpinBox()
        self.custom_quality.setRange(1, 100)
        self.custom_quality.setValue(80)
        self.custom_quality.setEnabled(self.custom_images.isChecked())
        self.custom_images.toggled.connect(self.custom_quality.setEnabled)
        custom_layout.addWidget(self.custom_quality)
        for w in (self.custom_streams, self.custom_flate, self.custom_meta,
                  self.custom_images):
            custom_layout.addWidget(w)
        custom_layout.addStretch(1)
        self.custom_box.setVisible(False)
        preset_layout.addWidget(self.custom_box)
        for radio in self.preset_group.values():
            radio.toggled.connect(self._on_preset_changed)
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

        # --- Start button + progress -------------------------------------
        start_row = QHBoxLayout()
        start_row.addStretch(1)

        self.start_button = QPushButton("Start Compression")
        self.start_button.setObjectName("primary")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip(
            "Select at least one valid PDF to enable compression."
        )
        self.start_button.clicked.connect(self._start_compression)
        start_row.addWidget(self.start_button)
        layout.addLayout(start_row)

        self.progress_frame = QFrame()
        progress_layout = QVBoxLayout(self.progress_frame)
        progress_layout.setContentsMargins(0, 8, 0, 0)
        progress_layout.setSpacing(6)
        self.progress_bar = QProgressBar()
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
        progress_layout.addWidget(self.open_folder_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.progress_frame.setVisible(False)
        layout.addWidget(self.progress_frame)

        self._output_dir_to_open = ""
        self._last_results = []
        self._on_preset_changed()
        self.drop_zone.results_changed.connect(self._update_start_state)

    # ------------------------------------------------------------------
    def _on_preset_changed(self, *_args) -> None:
        custom = self.preset_group["custom"].isChecked()
        self.custom_box.setVisible(custom)
        self._update_start_state()

    def _on_results_changed(self, _results: list) -> None:
        self._update_start_state()

    def _update_start_state(self) -> None:
        has_valid = bool(self.drop_zone.valid_files)
        running = self._worker is not None
        self.start_button.setEnabled(has_valid and not running)
        if has_valid and not running:
            self.start_button.setToolTip("")
        elif running:
            self.start_button.setToolTip("Compression in progress…")
        else:
            self.start_button.setToolTip(
                "Select at least one valid PDF to enable compression."
            )

    def _build_settings(self) -> PDFCompressionSettings:
        key = next(k for k, r in self.preset_group.items() if r.isChecked())
        return PDFCompressionSettings(
            preset=PRESET_MAP[key],
            object_streams=self.custom_streams.isChecked(),
            recompress_flate=self.custom_flate.isChecked(),
            remove_metadata=self.custom_meta.isChecked(),
            optimize_images=self.custom_images.isChecked(),
            image_quality=self.custom_quality.value(),
        )

    def _start_compression(self) -> None:
        files = self.drop_zone.valid_files
        if not files:
            return
        out_text = self.output_edit.text().strip()
        output_dir = out_text or None
        if self._settings and self._settings.output_dir:
            output_dir = output_dir or self._settings.output_dir

        settings = self._build_settings()
        settings.output_dir = output_dir
        self.start_button.setEnabled(False)
        self.progress_frame.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(files))
        self.progress_bar.setValue(0)
        self.status_label.setVisible(True)
        self.summary_label.setVisible(False)
        self.open_folder_button.setVisible(False)
        self._last_results = []

        worker = PDFWorker(files, settings, output_dir)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_finished)
        worker.signals.failed.connect(self._on_worker_failed)
        self._worker = worker
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().start(worker)
        logger.info("PDF compression started for %d file(s)", len(files))

    def _on_progress(self, done: int, total: int, name: str) -> None:
        self.progress_bar.setValue(done)
        self.status_label.setText(f"Processing {done + 1} of {total}: {name}")

    def _on_finished(self, results: list) -> None:
        self._worker = None
        self._last_results = results
        ok = [r for r in results if r.success]
        failed = [r for r in results if not r.success]
        orig = sum(r.original_size for r in results)
        out = sum(r.output_size for r in ok)
        saved = sum(r.bytes_saved for r in ok)

        lines = [
            f"Processed {len(results)} PDF(s): {len(ok)} succeeded, "
            f"{len(failed)} failed.",
            f"Original: {human_readable_size(orig)}  →  "
            f"Output: {human_readable_size(out)}  "
            f"(saved {human_readable_size(max(saved, 0))}, "
            f"{(saved / orig * 100 if orig else 0):.1f}%).",
        ]
        for r in failed[:5]:
            tag = r.status.value
            lines.append(
                f"{tag}: {r.source_path.name} — {r.error_message}"
            )
        for r in ok:
            detail = []
            if r.images_optimized:
                detail.append(f"{r.images_optimized} image(s) recompressed")
            if r.images_skipped:
                detail.append(f"{r.images_skipped} image(s) skipped")
            if detail:
                lines.append(
                    f"{r.source_path.name}: " + "; ".join(detail)
                    + f" — methods: {', '.join(r.methods)}"
                )
            if r.status == PDFStatus.OUTPUT_LARGER:
                lines.append(
                    f"{r.source_path.name}: output is LARGER than the "
                    "original — keep the source file instead."
                )
            elif r.status == PDFStatus.NO_REDUCTION:
                lines.append(
                    f"{r.source_path.name}: optimized, but no size "
                    "reduction was achieved."
                )
        first_out = next((r.output_path for r in ok if r.output_path), None)
        if first_out:
            self._output_dir_to_open = str(first_out.parent)
            self.open_folder_button.setVisible(True)
        self.summary_label.setText("\n".join(lines))
        self.summary_label.setVisible(True)
        self.status_label.setText("Done.")
        self.progress_bar.setValue(self.progress_bar.maximum())
        self._update_start_state()
        logger.info(
            "PDF compression finished: %d ok, %d failed", len(ok), len(failed)
        )

    def _on_worker_failed(self, message: str) -> None:
        self._worker = None
        self.summary_label.setText(f"Compression failed: {message}")
        self.summary_label.setVisible(True)
        self.status_label.setText("Failed.")
        self._update_start_state()
        logger.error("PDF worker failed: %s", message)

    def _open_output_folder(self) -> None:
        if self._output_dir_to_open:
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(self._output_dir_to_open)
            )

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
