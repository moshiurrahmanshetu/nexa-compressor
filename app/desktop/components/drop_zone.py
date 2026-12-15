"""Drag-and-drop file selection widget.

Presents a drop zone plus a list of chosen files with browse/remove/clear
actions. Emits signals only — it does not process files itself, so it is
safe to reuse for image, PDF and future batch selection.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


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
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls()]
        paths = [p for p in paths if p.is_file()]
        if paths:
            self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()


class FileDropZone(QWidget):
    """Drop zone + file list + browse/remove controls.

    Signals:
        files_added(list[Path]): emitted when files are added.
    """

    files_added = Signal(list)

    def __init__(
        self,
        browse_caption: str = "Browse Files",
        file_filter: str = "All Files (*)",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._file_filter = file_filter
        self._files: list[Path] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._drop_target = _DropTarget()
        self._drop_target.files_dropped.connect(self.add_files)
        layout.addWidget(self._drop_target)

        # File list
        self._list = QListWidget()
        self._list.setMinimumHeight(110)
        self._list.setMaximumHeight(160)
        layout.addWidget(self._list)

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

        self._clear_btn = QPushButton("Clear All")
        self._clear_btn.setObjectName("ghostButton")
        self._clear_btn.clicked.connect(self.clear)
        row.addWidget(self._clear_btn)

        row.addStretch(1)

        self._count_label = QLabel("0 files selected")
        self._count_label.setObjectName("muted")
        row.addWidget(self._count_label)
        layout.addLayout(row)

        self._refresh_list()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def files(self) -> list[Path]:
        return list(self._files)

    def add_files(self, paths: list[Path]) -> None:
        """Add files (deduplicated) and refresh the list."""
        added = False
        for path in paths:
            resolved = path.resolve()
            if resolved not in self._files:
                self._files.append(resolved)
                added = True
        if added:
            self._refresh_list()
            self.files_added.emit(self.files)

    def clear(self) -> None:
        self._files.clear()
        self._refresh_list()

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
            {i.row() for i in self._list.selectedIndexes()}, reverse=True
        )
        for row in rows:
            if 0 <= row < len(self._files):
                self._files.pop(row)
        self._refresh_list()

    def _refresh_list(self) -> None:
        self._list.clear()
        for path in self._files:
            QListWidgetItem(str(path), self._list)
        self._count_label.setText(f"{len(self._files)} file(s) selected")
