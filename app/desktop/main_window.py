"""Main application window — navigation shell for Nexa Compressor.

Layout: left sidebar navigation + top header + QStackedWidget page area.
All pages are UI shells; compression engines arrive in later phases.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.config import (
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    AppConfig,
)
from app.desktop.components.header import HeaderBar
from app.desktop.components.sidebar import Sidebar
from app.desktop.pages.about_page import AboutPage
from app.desktop.pages.dashboard_page import DashboardPage
from app.desktop.pages.history_page import HistoryPage
from app.desktop.pages.image_page import ImagePage
from app.desktop.pages.pdf_page import PdfPage
from app.desktop.pages.settings_page import SettingsPage
from app.desktop.theme import Theme, apply_theme
from app.services.settings_service import SettingsService
from app.utils.logging import get_logger

logger = get_logger("desktop")


class MainWindow(QMainWindow):
    """Application main window: sidebar + header + stacked pages."""

    def __init__(
        self,
        config: AppConfig | None = None,
        settings: SettingsService | None = None,
    ) -> None:
        super().__init__()
        self._config = config or AppConfig()
        self._settings = settings or SettingsService(self._config.data_dir)

        self._pages: dict[str, QWidget] = {}
        self._page_meta: dict[str, tuple[str, str]] = {}

        self._setup_window()
        self._build_ui()
        self._restore_state()
        logger.info("Main window initialized")

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _setup_window(self) -> None:
        self.setWindowTitle(self._config.window_title)
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        icon_path = (
            self._config.project_root
            / "resources" / "icons" / "nexa_compressor.ico"
        )
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("centralContainer")
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        self.sidebar = Sidebar()
        self.sidebar.page_selected.connect(self.navigate)
        root.addWidget(self.sidebar)

        # Right column: header + pages
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.header = HeaderBar()
        self.header.theme_toggle_requested.connect(self._toggle_theme)
        right_layout.addWidget(self.header)

        self.stack = QStackedWidget()
        right_layout.addWidget(self.stack, stretch=1)

        root.addWidget(right, stretch=1)

        # Create pages
        self._add_page("dashboard", DashboardPage(on_navigate=self.navigate))
        self._add_page("image", ImagePage(settings=self._settings))
        self._add_page("pdf", PdfPage(settings=self._settings))
        self._add_page("history", HistoryPage())
        self._add_page("settings", SettingsPage(
            settings=self._settings,
            on_theme_changed=self.set_theme,
        ))
        self._add_page("about", AboutPage())

        # Apply persisted theme before first paint
        self.set_theme(self._settings.theme, persist=False)

        # Show dashboard
        self.navigate("dashboard")

    def _add_page(self, key: str, page: QWidget) -> None:
        title = getattr(page, "page_title", key.capitalize())
        subtitle = getattr(page, "page_subtitle", "")
        self._pages[key] = page
        self._page_meta[key] = (title, subtitle)
        self.stack.addWidget(page)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def navigate(self, key: str) -> None:
        """Switch to the page registered under ``key``."""
        if key not in self._pages:
            logger.warning("Unknown navigation key: %s", key)
            return
        self.sidebar.select(key)
        self.stack.setCurrentWidget(self._pages[key])
        title, subtitle = self._page_meta[key]
        self.header.set_page(title, subtitle)
        logger.debug("Navigated to page: %s", key)

    @property
    def current_page_key(self) -> str:
        widget = self.stack.currentWidget()
        for key, page in self._pages.items():
            if page is widget:
                return key
        return ""

    # ------------------------------------------------------------------
    # Theme
    # ------------------------------------------------------------------
    def set_theme(self, theme: str | Theme, persist: bool = True) -> None:
        theme_enum = Theme(theme)
        apply_theme(self._qapp(), theme_enum)
        self.header.set_theme_icon(theme_enum == Theme.DARK)
        if persist:
            self._settings.theme = theme_enum.value
            self._settings.save()

    def _toggle_theme(self) -> None:
        new_theme = (
            Theme.LIGHT if self._settings.theme == "dark" else Theme.DARK
        )
        self.set_theme(new_theme)

    @staticmethod
    def _qapp():
        from PySide6.QtWidgets import QApplication

        return QApplication.instance()

    # ------------------------------------------------------------------
    # State persistence
    # ------------------------------------------------------------------
    def _restore_state(self) -> None:
        if self._settings.remember_window and self._settings.window_geometry:
            from PySide6.QtCore import QByteArray

            self.restoreGeometry(QByteArray.fromBase64(
                self._settings.window_geometry.encode("ascii")
            ))

    def _save_state(self) -> None:
        if not self._settings.remember_window:
            return
        from PySide6.QtCore import QByteArray

        geometry = QByteArray.toBase64(self.saveGeometry()).data().decode("ascii")
        self._settings.window_geometry = geometry
        self._settings.save()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt API)
        logger.info("Main window closing")
        self._save_state()
        event.accept()
