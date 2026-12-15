"""Background worker that runs the image engine off the GUI thread."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Signal

from app.engines.image_engine import ImageCompressionSettings, ImageEngine


class CompressionWorkerSignals(QObject):
    """Signals emitted from the worker thread (queued to GUI)."""

    progress = Signal(int, int, str)  # done, total, current filename
    attempt = Signal(int, object, int)  # attempt_no, quality|None, size_bytes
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
            from app.engines.image_engine import CompressionMode

            if self._settings.mode == CompressionMode.TARGET_SIZE:
                results = self._run_target_size(engine)
            else:
                results = engine.compress_images(
                    self._files,
                    self._settings,
                    output_dir=self._output_dir,
                    progress_cb=lambda d, t, n: self.signals.progress.emit(
                        d, t, n
                    ),
                )
            self.signals.finished.emit(results)
        except Exception as exc:  # noqa: BLE001
            self.signals.failed.emit(str(exc) or exc.__class__.__name__)

    def _run_target_size(self, engine: ImageEngine) -> list:
        """Sequential target-size compression with attempt reporting."""
        results = []
        total = len(self._files)
        for index, src in enumerate(self._files):
            name = src.name
            self.signals.progress.emit(index, total, name)

            def attempt_cb(attempt, quality, size, _n=name):
                self.signals.attempt.emit(attempt, quality, size)

            results.append(
                engine.compress_to_target_size(
                    src,
                    self._settings,
                    output_dir=self._output_dir,
                    attempt_cb=attempt_cb,
                )
            )
        return results
