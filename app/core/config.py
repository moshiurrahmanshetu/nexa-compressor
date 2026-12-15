"""Centralized application configuration for Nexa Compressor.

This module is part of the reusable core: it must not depend on PySide6 or
any desktop/browser framework so it can be shared with a future web backend.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

APP_NAME = "Nexa Compressor"
APP_VERSION = "0.1.0"
SUPPORTED_PYTHON = (3, 11)  # minimum supported (major, minor)
MIN_WINDOW_WIDTH = 1000
MIN_WINDOW_HEIGHT = 650
DEFAULT_WINDOW_WIDTH = 1280
DEFAULT_WINDOW_HEIGHT = 800


def _find_project_root() -> Path:
    """Return the project root (directory containing ``app/`` and ``main.py``).

    Works both when running from source and when imported as a package,
    without relying on the current working directory.
    """
    here = Path(__file__).resolve()
    # app/core/config.py -> parents[2] is the project root.
    candidate = here.parents[2]
    if (candidate / "app").is_dir() and (candidate / "main.py").is_file():
        return candidate
    # Fallback: walk upward looking for the app package marker.
    for parent in here.parents:
        if (parent / "app" / "core").is_dir():
            return parent
    return candidate


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration resolved at startup."""

    name: str = APP_NAME
    version: str = APP_VERSION
    project_root: Path = field(default_factory=_find_project_root)

    # Directories are created lazily by ensure_directories().
    data_dir: Path = field(init=False)
    logs_dir: Path = field(init=False)
    resources_dir: Path = field(init=False)
    docs_dir: Path = field(init=False)

    def __post_init__(self) -> None:
        # Local data/logs live outside source control when overrides are set;
        # otherwise they default to <project_root>/data and <project_root>/logs.
        env_data = os.environ.get("NEXA_DATA_DIR")
        env_logs = os.environ.get("NEXA_LOG_DIR")

        data_dir = Path(env_data) if env_data else self.project_root / "data"
        logs_dir = Path(env_logs) if env_logs else self.project_root / "logs"

        # frozen dataclass -> use object.__setattr__
        object.__setattr__(self, "data_dir", data_dir)
        object.__setattr__(self, "logs_dir", logs_dir)
        object.__setattr__(self, "resources_dir", self.project_root / "resources")
        object.__setattr__(self, "docs_dir", self.project_root / "docs")

    def ensure_directories(self) -> None:
        """Create required runtime directories if they do not exist."""
        for directory in (
            self.data_dir,
            self.logs_dir,
            self.resources_dir,
            self.docs_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def check_python_version(self) -> bool:
        """Return True if the running interpreter meets the minimum version."""
        return sys.version_info[:2] >= SUPPORTED_PYTHON

    @property
    def window_title(self) -> str:
        return f"{self.name} v{self.version}"


def get_config() -> AppConfig:
    """Return the shared application configuration instance."""
    return AppConfig()
