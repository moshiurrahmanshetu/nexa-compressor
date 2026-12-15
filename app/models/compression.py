"""Compression-related data models (Qt-free)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class CompressionStatus(str, Enum):
    SUCCESS = "Success"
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

    @property
    def success(self) -> bool:
        return self.status == CompressionStatus.SUCCESS
