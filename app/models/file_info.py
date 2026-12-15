"""Data models for file scanning results.

These dataclasses are plain Python — no Qt, no I/O — so they can be shared
by the desktop UI and a future web backend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class FileCategory(str, Enum):
    IMAGE = "Image"
    PDF = "PDF"
    UNKNOWN = "Unknown"


class ValidationStatus(str, Enum):
    VALID = "Valid"
    UNSUPPORTED = "Unsupported"
    MISSING = "Missing"
    UNREADABLE = "Unreadable"
    INVALID_FORMAT = "Invalid Format"
    DUPLICATE = "Duplicate"
    EMPTY = "Empty"


@dataclass
class ScannedFile:
    """Result of scanning a single selected file.

    Only fields that can be populated reliably at scan time are included.
    Image dimensions / PDF page counts are intentionally absent — they
    belong to later engine phases.
    """

    path: Path
    file_name: str = ""
    extension: str = ""
    detected_format: str | None = None
    category: FileCategory = FileCategory.UNKNOWN
    size_bytes: int = 0
    size_human: str = "0 B"
    status: ValidationStatus = ValidationStatus.MISSING
    message: str = ""

    def __post_init__(self) -> None:
        if not self.file_name:
            self.file_name = self.path.name
        if not self.extension and self.path.suffix:
            self.extension = self.path.suffix.lower().lstrip(".")

    @property
    def is_valid(self) -> bool:
        return self.status == ValidationStatus.VALID
