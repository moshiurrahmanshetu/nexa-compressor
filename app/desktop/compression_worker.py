"""Background worker that runs the image engine off the GUI thread."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Signal

from app.engines.image_engine import ImageCompressionSettings, ImageEngine


class CompressionWorkerSignals(QObject):
    """Signals emitted from the worker thread (queued to GUI)."""

    progress = Signal(int, int, str)  # done, total, current filename
    file_done = Signal(object)  # CompressionResult
    finished = Signal(list)  # list[CompressionResult]
    failed = Signal(str)  # fatal worker-level error


class CompressionWorker(QRunnable):
    """Runs ``ImageEngine.compress_images`` inside QThreadPool."""

    def __init__(
        self,
        files: list[str | os.PathLike],
        settings: ImageCompressionSettings,
        output_dir: str | os.PathLike | None = None,
    ) -> None:
        super().__init__()
        self._files = [Path(f) for f in files]
        self._settings = settings
        self._output_dir = Path(output_dir) if output_dir else None
        self.signals = CompressionWorkerSignals()
        self.setAutoDelete(True)

    def run(self) -> None:  # pragma: no cover - exercised via tests/GUI
        try:
            engine = ImageEngine()
            results = engine.compress_images(
                self._files,
                self._settings,
                output_dir=self._output_dir,
                progress_cb=lambda done, total, name: self.signals.progress.emit(
                    done, total, name
                ),
            )
            self.signals.finished.emit(results)
        except Exception as exc:  # noqa: BLE001
            self.signals.failed.emit(str(exc) or exc.__class__.__name__)
