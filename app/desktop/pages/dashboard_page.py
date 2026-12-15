"""Dashboard page: welcome, placeholder stats, quick actions, activity."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.desktop.components.cards import ActionCard, StatCard
from app.desktop.components.empty_state import EmptyState
from app.desktop.pages.base_page import BasePage


class DashboardPage(BasePage):
    page_title = "Dashboard"
    page_subtitle = "Overview of your compression workspace."

    def __init__(
        self,
        on_navigate: Callable[[str], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_navigate = on_navigate or (lambda _key: None)
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        layout = self.content_layout

        # --- Welcome -------------------------------------------------
        welcome = QFrame()
        welcome.setObjectName("card")
        welcome_layout = QVBoxLayout(welcome)
        welcome_layout.setContentsMargins(24, 20, 24, 20)
        welcome_layout.setSpacing(6)

        heading = QLabel("Welcome to Nexa Compressor")
        heading.setObjectName("pageTitle")
        welcome_layout.addWidget(heading)

        sub = QLabel("Compress your files with control, speed and privacy.")
        sub.setObjectName("pageSubtitle")
        welcome_layout.addWidget(sub)
        layout.addWidget(welcome)

        # --- Statistics (placeholders only — real data comes later) ---
        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)

        self.stat_total = StatCard("0", "Total Files Processed")
        self.stat_saved = StatCard("0 MB", "Space Saved")
        self.stat_images = StatCard("0", "Images Compressed")
        self.stat_pdfs = StatCard("0", "PDFs Compressed")

        for card in (
            self.stat_total,
            self.stat_saved,
            self.stat_images,
            self.stat_pdfs,
        ):
            stats_row.addWidget(card)
        layout.addLayout(stats_row)

        # --- Quick actions -------------------------------------------
        actions_label = QLabel("Quick Actions")
        actions_label.setObjectName("cardTitle")
        actions_label.setStyleSheet("font-size: 15px;")
        layout.addWidget(actions_label)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(14)

        image_card = ActionCard(
            "Image Compression",
            "Reduce JPG, PNG, WebP and AVIF file sizes with quality control.",
            icon_text="◩",
        )
        image_card.clicked.connect(lambda: self._on_navigate("image"))

        pdf_card = ActionCard(
            "PDF Compression",
            "Shrink PDF documents with smart presets and custom settings.",
            icon_text="▣",
        )
        pdf_card.clicked.connect(lambda: self._on_navigate("pdf"))

        actions_row.addWidget(image_card)
        actions_row.addWidget(pdf_card)
        layout.addLayout(actions_row)

        # --- Recent activity (empty state — no fake records) ---------
        activity_label = QLabel("Recent Activity")
        activity_label.setObjectName("cardTitle")
        activity_label.setStyleSheet("font-size: 15px;")
        layout.addWidget(activity_label)

        self.activity_empty = EmptyState(
            "No compression activity yet.",
            "Completed compression jobs will appear here once processing is available.",
        )
        layout.addWidget(self.activity_empty)
