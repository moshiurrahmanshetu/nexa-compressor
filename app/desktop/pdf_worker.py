"""Background worker for PDF compression (Qt)."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Signal

from app.engines.pdf_engine import PDFCompressionSettings, PDFEngine


class PDFWorkerSignals(QObject):
    progress = Signal(int, int, str)
    file_done = Signal(object)   # PDFCompressionResult
    finished = Signal(list)
    failed = Signal(str)


class PDFWorker(QRunnable):
    def __init__(self, files, settings: PDFCompressionSettings, output_dir=None):
        super().__init__()
        self._files = [Path(f) for f in files]
        self._settings = settings
        self._output_dir = Path(output_dir) if output_dir else None
        self.signals = PDFWorkerSignals()
        self.setAutoDelete(True)

    def run(self) -> None:
        try:
            engine = PDFEngine()
            results = engine.compress_files(
                self._files,
                self._settings,
                output_dir=self._output_dir,
                progress_cb=lambda d, t, n: self.signals.progress.emit(d, t, n),
            )
            for r in results:
                self.signals.file_done.emit(r)
            self.signals.finished.emit(results)
        except Exception as exc:  # noqa: BLE001
            self.signals.failed.emit(str(exc) or exc.__class__.__name__)
