"""PDF compression settings (Qt-free)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class PDFPreset(str, Enum):
    RECOMMENDED = "recommended"
    HIGH_QUALITY = "high_quality"
    MAXIMUM = "maximum"
    CUSTOM = "custom"


@dataclass
class PDFCompressionSettings:
    preset: PDFPreset = PDFPreset.RECOMMENDED
    # Custom options (only meaningful when preset == CUSTOM).
    object_streams: bool = True
    recompress_flate: bool = True
    remove_metadata: bool = False  # doc info strings only; warns re: signatures
    output_dir: str | None = None
