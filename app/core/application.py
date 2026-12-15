"""Application bootstrap for Nexa Compressor.

Provides a shared ``main()`` entry point used by both ``main.py`` and
``python -m app.core.application``. Core logic lives outside this module so
it stays reusable by a future web backend.
"""

from __future__ import annotations

import sys
import traceback

from app.core.config import APP_VERSION, AppConfig
from app.utils.logging import get_logger, setup_logging

logger = get_logger("app")


def create_application(config: AppConfig | None = None) -> tuple[object, AppConfig]:
    """Create and configure the QApplication.

    Returns:
        A tuple of (QApplication instance, AppConfig).

    Raises:
        RuntimeError: If the Python version is below the supported minimum.
    """
    # Deferred import keeps this module importable without PySide6 for tests
    # that only exercise core configuration.
    from PySide6.QtWidgets import QApplication

    cfg = config or AppConfig()

    if not cfg.check_python_version():
        raise RuntimeError(
            f"Python {sys.version_info.major}.{sys.version_info.minor} is not "
            "supported. Nexa Compressor requires Python 3.11 or newer."
        )

    cfg.ensure_directories()
    setup_logging(cfg.logs_dir)

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(cfg.name)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(cfg.name)

    logger.info("Application starting: %s v%s", cfg.name, cfg.version)
    return app, cfg


def run() -> int:
    """Launch the desktop application. Returns a process exit code."""
    try:
        app, cfg = create_application()
    except Exception:
        # Logging may not be configured yet; fall back to stderr.
        traceback.print_exc()
        return 1

    try:
        from app.desktop.main_window import MainWindow

        window = MainWindow(cfg)
        window.show()
        logger.info("Main window shown")
        exit_code = app.exec()
        logger.info("Application shutdown (exit code %s)", exit_code)
        return int(exit_code)
    except Exception:
        logger.exception("Fatal error while running application")
        return 1


def main() -> int:
    """Entry point used by main.py and ``python -m app.core.application``."""
    return run()


if __name__ == "__main__":
    sys.exit(main())
