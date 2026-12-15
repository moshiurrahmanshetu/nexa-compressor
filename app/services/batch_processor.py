"""Sequential batch processor for image compression jobs (Qt-free).

Drives ``ImageEngine`` one file at a time, honors a ``threading.Event``
cancel flag between files, and reports through plain callbacks so any UI
(or future web layer) can subscribe.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from pathlib import Path

from app.engines.image_engine import ImageCompressionSettings, ImageEngine
from app.engines.image_engine.settings import CompressionMode
from app.models.batch import BatchSummary, FileJob, JobStatus
from app.models.compression import CompressionResult

# progress_cb(done, total, filename)
ProgressCB = Callable[[int, int, str], None]
# file_cb(job) — called after each file reaches a terminal state
FileCB = Callable[[FileJob], None]
# attempt_cb(attempt, quality, size_bytes, filename)
AttemptCB = Callable[[int, object, int, str], None]


class BatchProcessor:
    """Processes ``FileJob`` lists sequentially with cancellation."""

    def __init__(self, engine: ImageEngine | None = None) -> None:
        self._engine = engine or ImageEngine()

    def process(
        self,
        jobs: list[FileJob],
        settings: ImageCompressionSettings,
        output_dir: str | Path | None = None,
        mirror_structure: bool = False,
        cancel_event: threading.Event | None = None,
        progress_cb: ProgressCB | None = None,
        file_cb: FileCB | None = None,
        attempt_cb: AttemptCB | None = None,
    ) -> BatchSummary:
        """Run pending jobs; returns aggregate summary.

        Only ``PENDING`` jobs are executed — completed/failed/cancelled
        jobs are left untouched so retries don't duplicate work.
        """
        cancel = cancel_event or threading.Event()
        started = time.perf_counter()
        base_out = Path(output_dir) if output_dir else None
        pending = [j for j in jobs if j.status == JobStatus.PENDING]
        done = 0

        for job in pending:
            if cancel.is_set():
                job.status = JobStatus.CANCELLED
                job.message = "Cancelled before processing."
                if file_cb:
                    file_cb(job)
                continue

            job.status = JobStatus.PROCESSING
            if progress_cb:
                progress_cb(done, len(pending), job.name)

            out_dir = self._job_output_dir(job, base_out, mirror_structure)
            result = self._compress(job, settings, out_dir, attempt_cb)
            job.result = result
            if result.success:
                job.status = JobStatus.COMPLETED
                job.message = ""
            else:
                job.status = JobStatus.FAILED
                job.message = result.error_message
            if file_cb:
                file_cb(job)
            done += 1

        return self.summarize(jobs, base_out, time.perf_counter() - started)

    # ------------------------------------------------------------------
    def retry_failed(self, jobs: list[FileJob]) -> int:
        """Reset FAILED jobs to PENDING. Returns count reset."""
        count = 0
        for job in jobs:
            if job.status == JobStatus.FAILED:
                job.status = JobStatus.PENDING
                job.result = None
                job.message = ""
                count += 1
        return count

    @staticmethod
    def summarize(
        jobs: list[FileJob],
        output_dir: Path | None,
        elapsed: float,
    ) -> BatchSummary:
        s = BatchSummary(total=len(jobs), elapsed_seconds=elapsed)
        if output_dir:
            s.output_dir = str(output_dir)
        for job in jobs:
            if job.status == JobStatus.COMPLETED and job.result and job.result.success:
                s.completed += 1
                s.original_size += job.result.original_size
                s.output_size += job.result.output_size
                s.bytes_saved += job.result.bytes_saved
            elif job.status == JobStatus.FAILED:
                s.failed += 1
                if job.result:
                    s.original_size += job.result.original_size
            elif job.status == JobStatus.CANCELLED:
                s.cancelled += 1
            elif job.status == JobStatus.SKIPPED:
                s.skipped += 1
        return s

    # ------------------------------------------------------------------
    def _compress(
        self,
        job: FileJob,
        settings: ImageCompressionSettings,
        out_dir: Path | None,
        attempt_cb: AttemptCB | None,
    ) -> CompressionResult:
        if settings.mode == CompressionMode.TARGET_SIZE:
            cb = None
            if attempt_cb:
                cb = lambda a, q, sz: attempt_cb(a, q, sz, job.name)
            return self._engine.compress_to_target_size(
                job.path, settings, output_dir=out_dir, attempt_cb=cb
            )
        return self._engine.compress_file(job.path, settings, output_dir=out_dir)

    @staticmethod
    def _job_output_dir(
        job: FileJob, base_out: Path | None, mirror: bool
    ) -> Path | None:
        if base_out is None:
            return None
        if not mirror or job.rel_parent is None:
            return base_out
        # Recreate the relative folder structure; rel_parent was computed
        # with Path.relative_to so it can never contain '..'.
        return base_out / job.rel_parent
