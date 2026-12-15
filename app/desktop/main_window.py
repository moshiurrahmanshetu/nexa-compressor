"""Minimal bootstrap main window for Nexa Compressor.

This is a placeholder shell only — the real UI (compression pages, queue,
settings) will be built in later phases. It intentionally contains no fake
functionality.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget

from app.core.config import (
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    AppConfig,
)
from app.utils.logging import get_logger

logger = get_logger("desktop")


class MainWindow(QMainWindow):
    """Application main window (bootstrap version)."""

    def __init__(self, config: AppConfig | None = None) -> None:
        super().__init__()
        self._config = config or AppConfig()
        self._setup_window()
        self._setup_central_widget()
        logger.info("Main window initialized")

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------
    def _setup_window(self) -> None:
        self.setWindowTitle(self._config.window_title)
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        self.setStyleSheet(
            "QMainWindow { background-color: #1e1f24; }"
            "QLabel { color: #e6e6e6; }"
        )

    def _setup_central_widget(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel(self._config.name)
        title.setStyleSheet("font-size: 28px; font-weight: bold;")
        layout.addWidget(title)

        subtitle = QLabel("Compression tools are coming soon.")
        subtitle.setStyleSheet("font-size: 14px; color: #9aa0a6;")
        layout.addWidget(subtitle)

        self.setCentralWidget(central)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt API)
        logger.info("Main window closing")
        event.accept()
