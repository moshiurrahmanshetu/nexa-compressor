"""Batch job models (Qt-free)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from app.models.compression import CompressionResult


class JobStatus(str, Enum):
    PENDING = "Pending"
    PROCESSING = "Processing"
    COMPLETED = "Completed"
    FAILED = "Failed"
    SKIPPED = "Skipped"
    CANCELLED = "Cancelled"


@dataclass
class FileJob:
    """One file in a batch. Holds paths/settings/results only — never
    image pixel data."""

    path: Path
    status: JobStatus = JobStatus.PENDING
    result: CompressionResult | None = None
    message: str = ""
    # Relative parent dirs to recreate under the output root when the
    # "preserve folder structure" organization mode is used.
    rel_parent: Path | None = None
    # Where the job came from: "file" (drop zone/browse) or "folder".
    origin: str = "file"

    @property
    def name(self) -> str:
        return self.path.name


@dataclass
class BatchSummary:
    """Aggregate statistics for a finished (or cancelled) batch."""

    total: int = 0
    completed: int = 0
    failed: int = 0
    skipped: int = 0
    cancelled: int = 0
    original_size: int = 0
    output_size: int = 0
    bytes_saved: int = 0
    elapsed_seconds: float = 0.0
    output_dir: str = ""

    @property
    def percent_saved(self) -> float:
        return self.bytes_saved / self.original_size * 100 if self.original_size else 0.0
