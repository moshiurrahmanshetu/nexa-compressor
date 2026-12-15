"""Top header bar: page title, contextual subtitle, theme toggle."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class HeaderBar(QWidget):
    """Header showing the active page title and a theme toggle button."""

    theme_toggle_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("headerBar")
        self.setFixedHeight(64)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 0, 16, 0)
        layout.setSpacing(10)

        text_col = QWidget()
        text_layout = QVBoxLayout(text_col)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(0)

        self._title = QLabel("")
        self._title.setObjectName("pageTitle")
        text_layout.addWidget(self._title)

        self._subtitle = QLabel("")
        self._subtitle.setObjectName("pageSubtitle")
        text_layout.addWidget(self._subtitle)

        layout.addWidget(text_col, stretch=1)

        self._theme_button = QPushButton("☾")
        self._theme_button.setObjectName("iconButton")
        self._theme_button.setFixedSize(36, 36)
        self._theme_button.setToolTip("Toggle light / dark theme")
        self._theme_button.clicked.connect(self.theme_toggle_requested.emit)
        layout.addWidget(self._theme_button, alignment=Qt.AlignmentFlag.AlignVCenter)

    def set_page(self, title: str, subtitle: str = "") -> None:
        self._title.setText(title)
        self._subtitle.setText(subtitle)

    def set_theme_icon(self, is_dark: bool) -> None:
        self._theme_button.setText("☀" if is_dark else "☾")
