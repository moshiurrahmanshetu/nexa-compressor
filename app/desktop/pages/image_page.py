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
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.desktop.batch_worker import BatchWorker, FolderScanWorker
from app.desktop.components.drop_zone import FileDropZone
from app.desktop.compression_worker import CompressionWorker
from app.desktop.pages.base_page import BasePage
from app.engines.image_engine import (
    CompressionMode,
    ImageCompressionSettings,
    ImageEngine,
)
from app.models.batch import FileJob, JobStatus
from app.models.compression import CompressionResult, CompressionStatus
from app.models.file_info import FileCategory
from app.services.batch_processor import BatchProcessor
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
        self._batch_worker = None
        self._jobs: list[FileJob] = []
        self._job_rows: dict[str, int] = {}
        self._last_results: list[CompressionResult] = []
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
            allow_folders=True,
        )
        self.drop_zone.results_changed.connect(self._on_results_changed)
        self.drop_zone.folders_dropped.connect(self._on_folders_dropped)
        layout.addWidget(self.drop_zone)

        # --- Import controls -------------------------------------------
        import_row = QHBoxLayout()
        import_row.setSpacing(10)
        add_folder_btn = QPushButton("Add Folder…")
        add_folder_btn.setObjectName("ghostButton")
        add_folder_btn.clicked.connect(self._add_folders_dialog)
        import_row.addWidget(add_folder_btn)

        self.recursive_check = QCheckBox("Include subfolders (recursive)")
        self.recursive_check.setChecked(True)
        import_row.addWidget(self.recursive_check)

        import_row.addSpacing(16)
        import_row.addWidget(QLabel("Output layout:"))
        self.org_combo = QComboBox()
        self.org_combo.addItem("Single output folder", False)
        self.org_combo.addItem("Preserve folder structure", True)
        import_row.addWidget(self.org_combo)
        import_row.addStretch(1)
        layout.addLayout(import_row)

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
        for radio in (self.mode_standard, self.mode_target, self.mode_custom):
            modes_row.addWidget(radio)
        modes_row.addStretch(1)
        mode_layout.addLayout(modes_row)

        # --- Target size controls (Phase 05) ------------------------------
        self.target_widget = QWidget()
        self.target_widget.setVisible(False)
        self.target_row = QHBoxLayout(self.target_widget)
        self.target_row.setSpacing(10)
        self.target_row.setContentsMargins(0, 4, 0, 0)

        self.target_value = QDoubleSpinBox()
        self.target_value.setRange(0.1, 999999.0)
        self.target_value.setDecimals(1)
        self.target_value.setValue(100.0)
        self.target_value.setSuffix("")
        self.target_row.addWidget(self.target_value)

        self.target_unit = QComboBox()
        self.target_unit.addItems(["KB", "MB"])
        self.target_row.addWidget(self.target_unit)

        self.target_min_q = QSpinBox()
        self.target_min_q.setRange(1, 100)
        self.target_min_q.setValue(10)
        self.target_min_q.setToolTip("Lowest quality the search may use")
        self.target_row.addWidget(QLabel("min q"))
        self.target_row.addWidget(self.target_min_q)

        self.target_max_q = QSpinBox()
        self.target_max_q.setRange(1, 100)
        self.target_max_q.setValue(95)
        self.target_max_q.setToolTip("Highest quality the search may use")
        self.target_row.addWidget(QLabel("max q"))
        self.target_row.addWidget(self.target_max_q)

        self.target_info = QLabel(
            "Exact targets can't be guaranteed — the engine reports the "
            "best achievable result honestly."
        )
        self.target_info.setObjectName("muted")
        self.target_row.addWidget(self.target_info, stretch=1)
        mode_layout.addWidget(self.target_widget)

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
        self.mode_target.toggled.connect(self._on_mode_changed)

        mode_note = QLabel(
            "Standard uses per-format defaults (JPEG/WebP q85, AVIF q65, "
            "PNG lossless). Custom applies your quality to lossy formats — "
            "PNG stays lossless. Target File Size searches for the highest "
            "quality that fits your requested size."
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

        # --- Batch job table ---------------------------------------------
        jobs_label = QLabel("Batch Jobs")
        jobs_label.setObjectName("cardTitle")
        jobs_label.setStyleSheet("font-size: 15px;")
        layout.addWidget(jobs_label)

        self.job_table = QTableWidget(0, 7)
        self.job_table.setHorizontalHeaderLabels(
            ["File", "Format", "Size", "Status", "Output", "Saved", "Error"]
        )
        self.job_table.setMinimumHeight(140)
        self.job_table.setMaximumHeight(240)
        self.job_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.job_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.job_table.verticalHeader().setVisible(False)
        self.job_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        for col in range(1, 7):
            self.job_table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        layout.addWidget(self.job_table)

        # --- Batch controls ----------------------------------------------
        controls_row = QHBoxLayout()
        controls_row.setSpacing(8)

        self.start_button = QPushButton("Start Batch")
        self.start_button.setObjectName("primary")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip(
            "Add at least one valid image to enable compression."
        )
        self.start_button.clicked.connect(self._start_compression)
        controls_row.addWidget(self.start_button)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("ghostButton")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self._cancel_batch)
        controls_row.addWidget(self.cancel_button)

        self.retry_button = QPushButton("Retry Failed")
        self.retry_button.setObjectName("ghostButton")
        self.retry_button.setEnabled(False)
        self.retry_button.clicked.connect(self._retry_failed)
        controls_row.addWidget(self.retry_button)

        self.preview_button = QPushButton("Preview Result")
        self.preview_button.setObjectName("ghostButton")
        self.preview_button.setEnabled(False)
        self.preview_button.setToolTip(
            "Select a completed job in the table to preview it."
        )
        self.preview_button.clicked.connect(self._open_preview)
        controls_row.addWidget(self.preview_button)

        self.job_table.itemSelectionChanged.connect(self._on_job_selection)

        self.clear_completed_button = QPushButton("Clear Completed")
        self.clear_completed_button.setObjectName("ghostButton")
        self.clear_completed_button.clicked.connect(self._clear_completed)
        controls_row.addWidget(self.clear_completed_button)

        controls_row.addStretch(1)
        layout.addLayout(controls_row)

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
        self._sync_jobs()

    def _update_start_state(self) -> None:
        has_pending = any(j.status == JobStatus.PENDING for j in self._jobs)
        settings_ok = True
        if self.mode_target.isChecked():
            settings_ok = self._build_settings().validate() is None
        running = self._batch_worker is not None
        self.start_button.setEnabled(has_pending and settings_ok and not running)
        self.cancel_button.setEnabled(running)
        self.retry_button.setEnabled(
            any(j.status == JobStatus.FAILED for j in self._jobs)
            and not running
        )
        if self.start_button.isEnabled():
            self.start_button.setToolTip("")
        elif has_pending:
            self.start_button.setToolTip(
                "Fix the target size settings to enable compression."
            )
        else:
            self.start_button.setToolTip(
                "Add at least one valid image to enable compression."
            )

    def _on_mode_changed(self) -> None:
        custom = self.mode_custom.isChecked()
        target = self.mode_target.isChecked()

        # Quality spinner: Custom mode only, and not for PNG-only output.
        out_key = self.format_combo.currentData()
        png_only = out_key == "png"
        self.quality_spin.setEnabled(custom and not png_only)
        if custom and png_only:
            self.quality_spin.setToolTip(
                "PNG is lossless — quality does not apply."
            )
        else:
            self.quality_spin.setToolTip("")

        # Target controls visible only in Target File Size mode.
        self.target_widget.setVisible(target)
        self._update_start_state()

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
        if self.mode_target.isChecked():
            mode = CompressionMode.TARGET_SIZE
        elif self.mode_custom.isChecked():
            mode = CompressionMode.CUSTOM
        else:
            mode = CompressionMode.STANDARD
        return ImageCompressionSettings(
            mode=mode,
            quality=self.quality_spin.value(),
            output_format=self.format_combo.currentData() or "original",
            background_color=self._bg_color.name(),
            target_size_value=self.target_value.value(),
            target_size_unit=self.target_unit.currentText(),
            min_quality=self.target_min_q.value(),
            max_quality=self.target_max_q.value(),
        )

    # ------------------------------------------------------------------
    # Batch job management
    # ------------------------------------------------------------------
    @staticmethod
    def _job_key(path: Path) -> str:
        import os

        try:
            return os.path.normcase(str(path.resolve()))
        except OSError:
            return os.path.normcase(str(path))

    def _sync_jobs(self) -> None:
        """Mirror VALID drop-zone results into the batch job list.

        Pending file-origin jobs whose files left the selection are
        removed; folder-imported and finished jobs are preserved.
        """
        valid_keys = {
            self._job_key(r.path)
            for r in self.drop_zone.results
            if r.is_valid
        }
        self._jobs = [
            j
            for j in self._jobs
            if not (
                j.origin == "file"
                and j.status == JobStatus.PENDING
                and self._job_key(j.path) not in valid_keys
            )
        ]
        existing = {self._job_key(j.path) for j in self._jobs}
        for result in self.drop_zone.results:
            if not result.is_valid:
                continue
            key = self._job_key(result.path)
            if key in existing:
                continue
            job = FileJob(path=result.path, rel_parent=None, origin="file")
            self._jobs.append(job)
            existing.add(key)
        self._refresh_all_job_rows()
        self._update_start_state()

    def _on_folders_dropped(self, folders: list) -> None:
        self._scan_folders(list(folders))

    def _add_folders_dialog(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        folders, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Folders",
            "",
            "Folders (*)",
            options=__import__(
                "PySide6.QtWidgets", fromlist=["QFileDialog"]
            ).QFileDialog.Option.ShowDirsOnly
            | __import__(
                "PySide6.QtWidgets", fromlist=["QFileDialog"]
            ).QFileDialog.Option.DontResolveSymlinks,
        )
        if folders:
            self._scan_folders([Path(f) for f in folders])

    def _scan_folders(self, folders: list) -> None:
        worker = FolderScanWorker(folders, self.recursive_check.isChecked())
        worker.signals.finished.connect(self._on_folder_scan_done)
        worker.signals.failed.connect(
            lambda m: self.status_label.setText(f"Folder scan failed: {m}")
        )
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().start(worker)
        self.status_label.setText("Scanning folders…")
        self.status_label.setVisible(True)

    def _on_folder_scan_done(self, pairs: list) -> None:
        added = 0
        existing = {self._job_key(j.path) for j in self._jobs}
        for path, rel_parent in pairs:
            key = self._job_key(path)
            if key in existing:
                continue
            job = FileJob(path=path, rel_parent=rel_parent, origin="folder")
            self._jobs.append(job)
            self._upsert_job_row(job)
            existing.add(key)
            added += 1
        self.status_label.setText(f"Folder scan complete — {added} file(s) added.")
        self._update_start_state()

    def _job_output_dir_for(self, job: FileJob) -> Path | None:
        out_text = self.output_edit.text().strip()
        base = Path(out_text) if out_text else (
            Path(self._settings.output_dir) if self._settings and self._settings.output_dir else None
        )
        if base is None:
            return None
        mirror = bool(self.org_combo.currentData())
        if mirror and job.rel_parent is not None:
            return base / job.rel_parent
        return base

    # ------------------------------------------------------------------
    # Job table
    # ------------------------------------------------------------------
    _STATUS_COLORS = {
        JobStatus.PENDING: "#8b919c",
        JobStatus.PROCESSING: "#5f7fc4",
        JobStatus.COMPLETED: "#2e8b57",
        JobStatus.FAILED: "#c0392b",
        JobStatus.CANCELLED: "#b8860b",
        JobStatus.SKIPPED: "#b8860b",
    }

    def _upsert_job_row(self, job: FileJob) -> None:
        key = self._job_key(job.path)
        row = self._job_rows.get(key)
        if row is None:
            row = self.job_table.rowCount()
            self.job_table.insertRow(row)
            self._job_rows[key] = row
        cells = [
            job.name,
            job.path.suffix.lstrip(".").upper() or "—",
            "—",
            job.status.value,
            "—",
            "—",
            job.message or "—",
        ]
        for col, text in enumerate(cells):
            item = QTableWidgetItem(text)
            if col == 3:
                from PySide6.QtGui import QBrush, QColor

                item.setForeground(
                    QBrush(QColor(self._STATUS_COLORS.get(job.status, "#8b919c")))
                )
            self.job_table.setItem(row, col, item)
        if job.result and job.result.success:
            out_item = self.job_table.item(row, 4)
            if out_item and job.result.output_path:
                out_item.setText(job.result.output_path.name)
            size_item = self.job_table.item(row, 2)
            if size_item:
                size_item.setText(human_readable_size(job.result.original_size))
            saved_item = self.job_table.item(row, 5)
            if saved_item:
                saved_item.setText(human_readable_size(job.result.bytes_saved))

    def _refresh_all_job_rows(self) -> None:
        self.job_table.setRowCount(0)
        self._job_rows.clear()
        for job in self._jobs:
            self._upsert_job_row(job)

    # ------------------------------------------------------------------
    # Batch run
    # ------------------------------------------------------------------
    def _start_compression(self) -> None:
        self._sync_jobs()
        pending = [j for j in self._jobs if j.status == JobStatus.PENDING]
        if not pending:
            return

        settings = self._build_settings()
        validation_error = settings.validate()
        if validation_error:
            self.status_label.setText(validation_error)
            self.status_label.setVisible(True)
            return

        # Per-file output dirs are resolved by BatchProcessor via rel_parent;
        # the page-level output_edit is the base. Pass base dir only.
        out_text = self.output_edit.text().strip()
        base_out = Path(out_text) if out_text else None
        if base_out is None and self._settings and self._settings.output_dir:
            base_out = Path(self._settings.output_dir)

        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.retry_button.setEnabled(False)
        self.progress_frame.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(pending))
        self.progress_bar.setValue(0)
        self.status_label.setVisible(True)
        self.summary_label.setVisible(False)
        self.open_folder_button.setVisible(False)
        self._last_results = []
        self._run_jobs = pending

        worker = BatchWorker(
            self._jobs, settings, base_out, self.org_combo.currentData()
        )
        worker.signals.progress.connect(self._on_progress)
        worker.signals.attempt.connect(self._on_attempt)
        worker.signals.file_done.connect(self._on_file_done)
        worker.signals.finished.connect(self._on_batch_finished)
        worker.signals.failed.connect(self._on_worker_failed)
        self._batch_worker = worker
        self._update_start_state()
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().start(worker)
        logger.info("Batch started: %d pending job(s)", len(pending))

    def _on_progress(self, done: int, total: int, name: str) -> None:
        self.progress_bar.setValue(done)
        self.status_label.setText(f"Processing {done + 1} of {total}: {name}")

    def _on_attempt(self, attempt: int, quality, size: int, name: str = "") -> None:
        q_text = f"q={quality}" if quality is not None else "lossless"
        self.status_label.setText(
            f"{name} — attempt {attempt}: {q_text} → "
            f"{human_readable_size(size)}"
        )

    def _on_file_done(self, job: FileJob) -> None:
        self._upsert_job_row(job)

    def _cancel_batch(self) -> None:
        if self._batch_worker is not None:
            self._batch_worker.cancel()
            self.status_label.setText("Cancelling…")

    def _retry_failed(self) -> None:
        count = BatchProcessor().retry_failed(self._jobs)
        if count:
            self._refresh_all_job_rows()
            self._update_start_state()
            self.status_label.setText(f"{count} failed job(s) queued for retry.")

    def _clear_completed(self) -> None:
        removable = {
            self._job_key(j.path)
            for j in self._jobs
            if j.status in (JobStatus.COMPLETED, JobStatus.CANCELLED)
        }
        if not removable:
            return
        self._jobs = [j for j in self._jobs if self._job_key(j.path) not in removable]
        self._refresh_all_job_rows()
        self._update_start_state()

    # ------------------------------------------------------------------
    # Preview
    # ------------------------------------------------------------------
    def _selected_job(self) -> FileJob | None:
        row = self.job_table.currentRow()
        if row < 0:
            return None
        item = self.job_table.item(row, 0)
        if item is None:
            return None
        name = item.text()
        for job in self._jobs:
            if job.name == name:
                return job
        return None

    def _on_job_selection(self) -> None:
        job = self._selected_job()
        ok = (
            job is not None
            and job.status == JobStatus.COMPLETED
            and job.result is not None
            and job.result.success
            and job.result.output_path is not None
            and Path(job.result.output_path).is_file()
        )
        self.preview_button.setEnabled(ok)
        if ok:
            self.preview_button.setToolTip("")
        else:
            self.preview_button.setToolTip(
                "Select a completed job with an existing output file."
            )

    def _open_preview(self) -> None:
        from app.desktop.components.image_preview import PreviewDialog

        job = self._selected_job()
        if job is None:
            return
        dialog = PreviewDialog(job, self)
        dialog.exec()

    def _on_batch_finished(self, summary) -> None:
        self._batch_worker = None
        # Results from this run only (tests/consumers rely on it).
        run_jobs = getattr(self, "_run_jobs", self._jobs)
        self._last_results = [
            j.result for j in run_jobs if j.result is not None
        ]
        results = [r for r in self._last_results if r is not None]
        ok = [r for r in results if r.success]
        failed = [r for r in results if not r.success]

        lines = [
            f"Batch finished: {summary.completed} succeeded, "
            f"{summary.failed} failed, {summary.cancelled} cancelled, "
            f"{summary.skipped} skipped of {summary.total} file(s).",
            f"Original: {human_readable_size(summary.original_size)}  →  "
            f"Output: {human_readable_size(summary.output_size)}  "
            f"(saved {human_readable_size(max(summary.bytes_saved, 0))}, "
            f"{summary.percent_saved:.1f}%).",
            f"Elapsed: {summary.elapsed_seconds:.1f}s",
        ]
        if summary.output_dir:
            lines.append(f"Output folder: {summary.output_dir}")
            self._output_dir_to_open = summary.output_dir
            self.open_folder_button.setVisible(True)

        target_mode = any(r.target_size_bytes for r in results)
        if target_mode:
            for r in results:
                if r.status == CompressionStatus.FAILED:
                    continue
                tgt = human_readable_size(r.target_size_bytes)
                q = f"q={r.final_quality}" if r.final_quality else "n/a"
                flag = "Achieved" if r.target_achieved else "Best Possible"
                lines.append(
                    f"{r.source_path.name}: {human_readable_size(r.original_size)}"
                    f" → {human_readable_size(r.output_size)} "
                    f"(target {tgt}, {q}, {flag}, "
                    f"{r.attempts} attempt(s)) — {r.explanation}"
                )
        else:
            for r in failed[:5]:
                lines.append(f"Failed: {r.source_path.name} — {r.error_message}")
            if len(failed) > 5:
                lines.append(f"…and {len(failed) - 5} more failure(s).")

        no_reduction = [r for r in ok if r.bytes_saved <= 0]
        if no_reduction:
            lines.append(
                f"Note: {len(no_reduction)} output(s) were not smaller "
                "than the original."
            )

        self.summary_label.setText("\n".join(lines))
        self.summary_label.setVisible(True)
        self.status_label.setText("Done.")
        self.progress_bar.setValue(self.progress_bar.maximum())
        self._refresh_all_job_rows()
        self._update_start_state()
        logger.info(
            "Batch finished: %d ok, %d failed, %d cancelled",
            summary.completed, summary.failed, summary.cancelled,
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
