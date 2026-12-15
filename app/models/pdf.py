"""PDF compression result models (Qt-free)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class PDFStatus(str, Enum):
    COMPRESSED = "Compressed"  # output is smaller
    NO_REDUCTION = "No Size Reduction"  # processed; output >= input
    ALREADY_OPTIMIZED = "Already Optimized"
    OUTPUT_LARGER = "Output Larger"
    FAILED = "Failed"
    PASSWORD_REQUIRED = "Password Required"
    INVALID_PDF = "Invalid PDF"


@dataclass
class PDFCompressionResult:
    source_path: Path
    output_path: Path | None = None
    original_size: int = 0
    output_size: int = 0
    bytes_saved: int = 0
    percent_saved: float = 0.0
    page_count: int = 0
    preset: str = ""
    duration_seconds: float = 0.0
    status: PDFStatus = PDFStatus.FAILED
    error_message: str = ""
    warnings: list[str] = field(default_factory=list)
    validation_ok: bool = False
    # Phase 08.1 — optimization detail
    images_optimized: int = 0
    images_skipped: int = 0
    methods: list[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return self.status in (
            PDFStatus.COMPRESSED,
            PDFStatus.NO_REDUCTION,
            PDFStatus.ALREADY_OPTIMIZED,
            PDFStatus.OUTPUT_LARGER,
        )
