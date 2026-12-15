"""Automated tests for the Nexa Compressor application foundation.

GUI tests run in Qt offscreen mode (set via pytest.ini / conftest env var)
so they work on machines without a display.
"""

from __future__ import annotations

import importlib
import os
import sys

import pytest

# Ensure offscreen Qt platform before PySide6 is imported anywhere.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ---------------------------------------------------------------------------
# Core configuration tests (no Qt required)
# ---------------------------------------------------------------------------
class TestConfiguration:
    def test_config_loads(self):
        from app.core.config import AppConfig

        cfg = AppConfig()
        assert cfg.name == "Nexa Compressor"
        assert cfg.version

    def test_directories_detected(self):
        from app.core.config import AppConfig

        cfg = AppConfig()
        assert cfg.project_root.name == "nexa-compressor"
        assert cfg.project_root.is_dir()
        assert cfg.data_dir.is_absolute()
        assert cfg.logs_dir.is_absolute()
        assert cfg.resources_dir.is_absolute()
        assert cfg.docs_dir.is_absolute()

    def test_window_title(self):
        from app.core.config import AppConfig

        cfg = AppConfig()
        assert cfg.name in cfg.window_title
        assert cfg.version in cfg.window_title

    def test_metadata(self):
        from app.core.config import APP_NAME, APP_VERSION

        assert APP_NAME == "Nexa Compressor"
        assert APP_VERSION.count(".") == 2  # semver-like x.y.z

    def test_python_version_check_runs(self):
        from app.core.config import AppConfig

        cfg = AppConfig()
        assert isinstance(cfg.check_python_version(), bool)

    def test_missing_optional_dirs_do_not_crash(self, tmp_path, monkeypatch):
        """Startup must tolerate missing resources/icons/images/styles dirs."""
        from app.core.config import AppConfig

        cfg = AppConfig()
        # Point resources at a nonexistent tree; ensure_directories must
        # create what it manages and never raise for absent optional dirs.
        object.__setattr__(cfg, "resources_dir", tmp_path / "no" / "such" / "dir")
        cfg.ensure_directories()
        assert cfg.resources_dir.is_dir()


# ---------------------------------------------------------------------------
# Module import tests
# ---------------------------------------------------------------------------
class TestImports:
    @pytest.mark.parametrize(
        "module_name",
        [
            "app",
            "app.core",
            "app.core.config",
            "app.core.application",
            "app.desktop",
            "app.desktop.main_window",
            "app.services",
            "app.models",
            "app.infrastructure",
            "app.infrastructure.database",
            "app.utils",
            "app.utils.logging",
        ],
    )
    def test_module_imports(self, module_name):
        importlib.import_module(module_name)


# ---------------------------------------------------------------------------
# Qt / bootstrap tests (offscreen)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def qapp():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


class TestBootstrap:
    def test_application_created(self, qapp, tmp_path, monkeypatch):
        monkeypatch.setenv("NEXA_DATA_DIR", str(tmp_path / "data"))
        monkeypatch.setenv("NEXA_LOG_DIR", str(tmp_path / "logs"))

        from app.core.application import create_application

        app, cfg = create_application()
        assert app is qapp or app is not None
        assert cfg.name == "Nexa Compressor"
        assert (tmp_path / "data").is_dir()
        assert (tmp_path / "logs").is_dir()

    def test_main_window_created(self, qapp):
        from app.core.config import AppConfig
        from app.desktop.main_window import MainWindow

        window = MainWindow(AppConfig())
        assert window.windowTitle()
        assert window.minimumWidth() == 1000
        assert window.minimumHeight() == 650
        window.close()
