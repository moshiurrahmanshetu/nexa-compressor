"""Background workers for batch folder scanning and compression (Qt)."""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Signal

from app.models.batch import FileJob
from app.services.batch_processor import BatchProcessor
from app.services.folder_scanner import FolderScanner


class BatchWorkerSignals(QObject):
    progress = Signal(int, int, str)          # done, total, filename
    attempt = Signal(int, object, int, str)   # attempt, quality, size, file
    file_done = Signal(object)                # FileJob
    finished = Signal(object)                 # BatchSummary
    failed = Signal(str)


class BatchWorker(QRunnable):
    """Runs ``BatchProcessor.process`` in a QThreadPool thread."""

    def __init__(
        self,
        jobs: list[FileJob],
        settings,
        output_dir: str | Path | None,
        mirror_structure: bool,
    ) -> None:
        super().__init__()
        self._jobs = jobs
        self._settings = settings
        self._output_dir = output_dir
        self._mirror = mirror_structure
        self._cancel = threading.Event()
        self.signals = BatchWorkerSignals()
        self.setAutoDelete(True)

    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancel_event(self) -> threading.Event:
        return self._cancel

    def run(self) -> None:
        try:
            processor = BatchProcessor()
            summary = processor.process(
                self._jobs,
                self._settings,
                output_dir=self._output_dir,
                mirror_structure=self._mirror,
                cancel_event=self._cancel,
                progress_cb=lambda d, t, n: self.signals.progress.emit(d, t, n),
                file_cb=lambda j: self.signals.file_done.emit(j),
                attempt_cb=lambda a, q, s, n: self.signals.attempt.emit(a, q, s, n),
            )
            self.signals.finished.emit(summary)
        except Exception as exc:  # noqa: BLE001
            self.signals.failed.emit(str(exc) or exc.__class__.__name__)


class FolderScanSignals(QObject):
    finished = Signal(object)  # list[tuple[Path, Path|None]] (file, rel_parent)
    failed = Signal(str)


class FolderScanWorker(QRunnable):
    """Scans folders off the GUI thread; emits (file, rel_parent) pairs."""

    def __init__(self, folders: list[Path], recursive: bool) -> None:
        super().__init__()
        self._folders = folders
        self._recursive = recursive
        self.signals = FolderScanSignals()
        self.setAutoDelete(True)

    def run(self) -> None:
        try:
            scanner = FolderScanner()
            pairs = []
            for folder in self._folders:
                result = scanner.scan([folder], recursive=self._recursive)
                root = folder.resolve()
                for f in result.files:
                    try:
                        rel = f.resolve().relative_to(root).parent
                        rel_parent = None if str(rel) in (".", "") else rel
                    except ValueError:
                        rel_parent = None
                    pairs.append((f, rel_parent))
            self.signals.finished.emit(pairs)
        except Exception as exc:  # noqa: BLE001
            self.signals.failed.emit(str(exc) or exc.__class__.__name__)
