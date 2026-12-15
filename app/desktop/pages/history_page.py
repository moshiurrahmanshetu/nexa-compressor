"""Compression History page — empty state only (Phase 02).

Search and filter controls are present for the future implementation;
no history records exist yet and none are fabricated.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QWidget,
)

from app.desktop.components.empty_state import EmptyState
from app.desktop.pages.base_page import BasePage


class HistoryPage(BasePage):
    page_title = "Compression History"
    page_subtitle = "Review past compression jobs and results."

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        layout = self.content_layout

        # --- Toolbar: search + filter ----------------------------------
        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search history…")
        self.search_edit.setClearButtonEnabled(True)
        toolbar.addWidget(self.search_edit, stretch=1)

        self.type_filter = QComboBox()
        self.type_filter.addItems(["All Types", "Images", "PDFs"])
        toolbar.addWidget(self.type_filter)

        self.status_filter = QComboBox()
        self.status_filter.addItems(["All Statuses", "Completed", "Failed"])
        toolbar.addWidget(self.status_filter)

        layout.addLayout(toolbar)

        note = QLabel(
            "History storage (SQLite) will be added in a later phase; "
            "search and filters will become functional then."
        )
        note.setObjectName("muted")
        layout.addWidget(note)

        # --- Empty state -------------------------------------------------
        self.empty_state = EmptyState(
            "No compression history available yet.",
            "Completed compression jobs will be recorded here once the "
            "processing engine is available.",
        )
        layout.addWidget(self.empty_state)
