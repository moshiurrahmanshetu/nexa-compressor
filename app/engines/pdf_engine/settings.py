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
    # Embedded image optimization (Phase 08.1)
    optimize_images: bool = True
    image_quality: int = 80  # JPEG quality 1-100 for DCT/JPX images
    output_dir: str | None = None

    def effective_image_quality(self) -> int | None:
        """Quality to use, or None when image optimization is off."""
        if not self.optimize_images:
            return None
        if self.preset == PDFPreset.HIGH_QUALITY:
            return 95  # conservative — barely-lossy
        if self.preset == PDFPreset.MAXIMUM:
            return min(self.image_quality, 70)
        return self.image_quality
