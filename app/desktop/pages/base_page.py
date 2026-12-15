"""Base class for all application pages.

Provides a consistent header (title + subtitle) and a scrollable content
area so pages stay responsive at any window size.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class BasePage(QWidget):
    """Scrollable page with a standard header."""

    #: (title, subtitle) shown in the page header and top header bar.
    page_title: str = ""
    page_subtitle: str = ""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("centralContainer")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # In-page header (page name repeated for clarity inside content)
        header = QFrame()
        header.setStyleSheet("border: none;")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(28, 20, 28, 12)
        header_layout.setSpacing(2)

        self._title_label = QLabel(self.page_title)
        self._title_label.setObjectName("pageTitle")
        header_layout.addWidget(self._title_label)

        self._subtitle_label = QLabel(self.page_subtitle)
        self._subtitle_label.setObjectName("pageSubtitle")
        self._subtitle_label.setWordWrap(True)
        header_layout.addWidget(self._subtitle_label)

        outer.addWidget(header)

        # Scrollable content
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(28, 8, 28, 28)
        self.content_layout.setSpacing(16)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.scroll_area.setWidget(self.content)
        outer.addWidget(self.scroll_area, stretch=1)

    def set_header(self, title: str, subtitle: str = "") -> None:
        """Override the page header text at runtime."""
        self.page_title = title
        self.page_subtitle = subtitle
        self._title_label.setText(title)
        self._subtitle_label.setText(subtitle)
