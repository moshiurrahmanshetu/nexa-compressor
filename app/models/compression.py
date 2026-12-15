"""Compression-related data models (Qt-free)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class CompressionStatus(str, Enum):
    SUCCESS = "Success"  # target achieved, or normal compression done
    BEST_POSSIBLE = "Best Possible"  # target not reached; best effort made
    ALREADY_MET = "Already Met"  # source already <= target size
    FAILED = "Failed"


@dataclass
class CompressionResult:
    """Outcome of compressing a single file.

    ``bytes_saved``/``percent_saved`` are honest values — they may be
    negative when the output is larger than the source.
    """

    source_path: Path
    output_path: Path | None = None
    source_format: str = ""
    output_format: str = ""
    original_size: int = 0
    output_size: int = 0
    bytes_saved: int = 0
    percent_saved: float = 0.0
    status: CompressionStatus = CompressionStatus.FAILED
    duration_seconds: float = 0.0
    error_message: str = ""
    extra: dict = field(default_factory=dict)

    # --- Target-size fields (Phase 05) ----------------------------------
    target_size_bytes: int = 0
    attempts: int = 0
    final_quality: int | None = None
    target_achieved: bool | None = None
    explanation: str = ""
    width: int = 0
    height: int = 0

    @property
    def success(self) -> bool:
        """True when an output file was produced (any non-failure)."""
        return self.status != CompressionStatus.FAILED
