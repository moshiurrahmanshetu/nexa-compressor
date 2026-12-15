"""JSON-backed application settings persisted under the data directory.

Only genuinely implemented settings are stored (theme, output directory,
window geometry). This module performs file I/O only — it must not depend
on Qt so it stays reusable by a future backend.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "theme": "dark",
    "output_dir": "",
    "remember_window": True,
    "window_geometry": "",
}


class SettingsService:
    """Simple typed-ish settings store backed by ``settings.json``."""

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = Path(data_dir)
        self._path = self._data_dir / "settings.json"
        self._values: dict[str, Any] = dict(DEFAULTS)
        self._load()

    # ------------------------------------------------------------------
    @property
    def path(self) -> Path:
        return self._path

    def _load(self) -> None:
        try:
            if self._path.is_file():
                data = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._values.update(data)
        except (OSError, json.JSONDecodeError):
            # Corrupt/missing settings must never block startup.
            self._values = dict(DEFAULTS)

    def save(self) -> None:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self._values, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(tmp, self._path)

    # ------------------------------------------------------------------
    def get(self, key: str, default: Any = None) -> Any:
        return self._values.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any) -> None:
        self._values[key] = value

    # ------------------------------------------------------------------
    # Typed convenience accessors
    # ------------------------------------------------------------------
    @property
    def theme(self) -> str:
        return str(self.get("theme", "dark"))

    @theme.setter
    def theme(self, value: str) -> None:
        self.set("theme", value)

    @property
    def output_dir(self) -> str:
        return str(self.get("output_dir", ""))

    @output_dir.setter
    def output_dir(self, value: str) -> None:
        self.set("output_dir", value)

    @property
    def remember_window(self) -> bool:
        return bool(self.get("remember_window", True))

    @remember_window.setter
    def remember_window(self, value: bool) -> None:
        self.set("remember_window", value)

    @property
    def window_geometry(self) -> str:
        return str(self.get("window_geometry", ""))

    @window_geometry.setter
    def window_geometry(self, value: str) -> None:
        self.set("window_geometry", value)
