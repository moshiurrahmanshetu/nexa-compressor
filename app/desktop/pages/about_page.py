"""About page — application information and development status."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.core.config import APP_NAME, APP_VERSION
from app.desktop.pages.base_page import BasePage


class AboutPage(BasePage):
    page_title = "About"
    page_subtitle = "Nexa Compressor — application information."

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        card = QFrame()
        card.setObjectName("card")
        card.setMaximumWidth(560)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(10)

        logo = QLabel("◆")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("font-size: 34px; color: #5f7fc4;")
        layout.addWidget(logo)

        name = QLabel(APP_NAME)
        name.setObjectName("pageTitle")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(name)

        version = QLabel(f"Version {APP_VERSION}")
        version.setObjectName("pageSubtitle")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

        tagline = QLabel(
            "A privacy-focused offline file compression application."
        )
        tagline.setObjectName("muted")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setWordWrap(True)
        layout.addWidget(tagline)

        layout.addSpacing(12)

        info = QLabel(
            "Platform: Windows 10 / 11 (64-bit)\n"
            "Development status: Phase 02 — desktop interface\n"
            "Image, PDF and batch compression engines are planned "
            "for upcoming phases."
        )
        info.setObjectName("muted")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        self.content_layout.addWidget(card)
        self.content_layout.addStretch(1)
