"""Drag-and-drop file selection widget with scan-result display.

Presents a drop zone, a results table (name / format / size / status /
message), summary counts and browse/remove/rescan/clear controls.

The widget delegates all validation to ``FileScanner`` (Qt-free) and only
displays the returned ``ScannedFile`` records — it never processes files.
"""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.file_info import FileCategory, ScannedFile, ValidationStatus
from app.services.file_scanner import FileScanner
from app.utils.formatting import human_readable_size

_STATUS_COLORS = {
    ValidationStatus.VALID: QColor("#2e8b57"),
    ValidationStatus.UNSUPPORTED: QColor("#b8860b"),
    ValidationStatus.MISSING: QColor("#c0392b"),
    ValidationStatus.UNREADABLE: QColor("#c0392b"),
    ValidationStatus.INVALID_FORMAT: QColor("#c0392b"),
    ValidationStatus.DUPLICATE: QColor("#b8860b"),
    ValidationStatus.EMPTY: QColor("#b8860b"),
}


class _DropTarget(QFrame):
    """Visual drop target that forwards local file drops."""

    files_dropped = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(120)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)

        icon = QLabel("⇩")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size: 26px; color: #8b919c;")
        layout.addWidget(icon)

        self._hint = QLabel("Drag & drop files here")
        self._hint.setObjectName("muted")
        self._hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._hint)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setProperty("dragActive", True)
            self.style().unpolish(self)
            self.style().polish(self)
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        # Keep every local path — the scanner reports missing files and
        # directories instead of silently dropping them.
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls()]
        paths = [p for p in paths if str(p) not in ("", ".")]
        if paths:
            self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()


class FileDropZone(QWidget):
    """Drop zone + scanned-file table + summary + controls.

    Signals:
        files_added(list[Path]): emitted after new paths are scanned.
        results_changed(list[ScannedFile]): emitted whenever results update.
    """

    files_added = Signal(list)
    results_changed = Signal(list)
    folders_dropped = Signal(list)  # list[Path] of directories (if enabled)

    _COLUMNS = ("File", "Format", "Size", "Status", "Details")

    def __init__(
        self,
        browse_caption: str = "Browse Files",
        file_filter: str = "All Files (*)",
        scanner: FileScanner | None = None,
        expected_category: FileCategory | None = None,
        allow_folders: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._file_filter = file_filter
        self._allow_folders = allow_folders
        self._scanner = scanner or FileScanner()
        self._categories = (
            {expected_category} if expected_category is not None else None
        )
        self._paths: list[Path] = []
        self._results: list[ScannedFile] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._drop_target = _DropTarget()
        self._drop_target.files_dropped.connect(self.add_files)
        layout.addWidget(self._drop_target)

        # Results table
        self._table = QTableWidget(0, len(self._COLUMNS))
        self._table.setHorizontalHeaderLabels(self._COLUMNS)
        self._table.setMinimumHeight(140)
        self._table.setMaximumHeight(220)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        for col in range(1, len(self._COLUMNS)):
            self._table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        layout.addWidget(self._table)

        # Buttons row
        row = QHBoxLayout()
        row.setSpacing(8)

        self._browse_btn = QPushButton(browse_caption)
        self._browse_btn.setObjectName("ghostButton")
        self._browse_btn.clicked.connect(self._browse)
        row.addWidget(self._browse_btn)

        self._remove_btn = QPushButton("Remove Selected")
        self._remove_btn.setObjectName("ghostButton")
        self._remove_btn.clicked.connect(self._remove_selected)
        row.addWidget(self._remove_btn)

        self._rescan_btn = QPushButton("Rescan")
        self._rescan_btn.setObjectName("ghostButton")
        self._rescan_btn.setToolTip("Re-validate files (e.g. after they changed)")
        self._rescan_btn.clicked.connect(self.rescan)
        row.addWidget(self._rescan_btn)

        self._clear_btn = QPushButton("Clear All")
        self._clear_btn.setObjectName("ghostButton")
        self._clear_btn.clicked.connect(self.clear)
        row.addWidget(self._clear_btn)

        row.addStretch(1)

        self._count_label = QLabel("No files selected")
        self._count_label.setObjectName("muted")
        row.addWidget(self._count_label)
        layout.addLayout(row)

        self._refresh()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def files(self) -> list[Path]:
        """All selected paths (including invalid/duplicate entries)."""
        return [r.path for r in self._results]

    @property
    def results(self) -> list[ScannedFile]:
        return list(self._results)

    @property
    def valid_files(self) -> list[Path]:
        return [r.path for r in self._results if r.is_valid]

    def add_files(self, paths: list[Path]) -> None:
        """Add paths and rescan the whole selection."""
        files, folders = [], []
        for path in paths:
            p = Path(path)
            (folders if p.is_dir() else files).append(p)
        if folders and self._allow_folders:
            self.folders_dropped.emit(folders)
        added = False
        for path in files:
            self._paths.append(path)
            added = True
        if added:
            self.rescan()
            self.files_added.emit(self.files)

    def rescan(self) -> None:
        """Re-validate every selected path (picks up changed files)."""
        self._results = self._scanner.scan_files(
            self._paths, categories=self._categories
        )
        self._refresh()
        self.results_changed.emit(self.results)

    def clear(self) -> None:
        self._paths.clear()
        self._results.clear()
        self._refresh()
        self.results_changed.emit(self.results)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _browse(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        selected, _ = QFileDialog.getOpenFileNames(
            self, "Select Files", "", self._file_filter
        )
        if selected:
            self.add_files([Path(p) for p in selected])

    def _remove_selected(self) -> None:
        rows = sorted(
            {i.row() for i in self._table.selectedIndexes()}, reverse=True
        )
        for row in rows:
            if 0 <= row < len(self._results):
                removed = self._results[row].path
                # Remove the corresponding source path (first match).
                for i, p in enumerate(self._paths):
                    if os.path.normcase(str(p)) == os.path.normcase(
                        str(removed)
                    ):
                        self._paths.pop(i)
                        break
        if rows:
            self.rescan()

    def _refresh(self) -> None:
        self._table.setRowCount(0)
        valid_count = 0
        invalid_count = 0
        total_size = 0

        for result in self._results:
            row = self._table.rowCount()
            self._table.insertRow(row)

            fmt = result.detected_format or (
                f".{result.extension}" if result.extension else "—"
            )
            if result.category.value != "Unknown":
                fmt = f"{fmt} · {result.category.value}"

            cells = (
                result.file_name,
                fmt,
                result.size_human if result.size_bytes else "—",
                result.status.value,
                result.message or "—",
            )
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col == 0:
                    item.setToolTip(str(result.path))
                if col == 3:
                    color = _STATUS_COLORS.get(result.status)
                    if color is not None:
                        item.setForeground(QBrush(color))
                self._table.setItem(row, col, item)

            if result.is_valid:
                valid_count += 1
                total_size += result.size_bytes
            else:
                invalid_count += 1

        total = len(self._results)
        if total == 0:
            self._count_label.setText("No files selected")
        else:
            self._count_label.setText(
                f"{total} file(s) · {valid_count} valid · "
                f"{invalid_count} invalid · {human_readable_size(total_size)} "
                "(valid files)"
            )
