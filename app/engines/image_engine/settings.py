"""Settings model for the image compression engine (Qt-free)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class CompressionMode(str, Enum):
    STANDARD = "standard"
    CUSTOM = "custom"
    # Reserved for Phase 05 — the UI keeps this option disabled.
    TARGET_SIZE = "target_size"


# Values accepted by the output-format control.
OUTPUT_FORMAT_ORIGINAL = "original"
OUTPUT_FORMATS = (OUTPUT_FORMAT_ORIGINAL, "jpg", "png", "webp", "avif")

# Sensible per-format defaults used in Standard mode.
STANDARD_QUALITY = {"JPEG": 85, "WebP": 85, "AVIF": 65}

# Internal canonical format names used across the engine.
CANONICAL_FORMATS = ("JPEG", "PNG", "WEBP", "AVIF")

_FORMAT_ALIASES = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "avif": "AVIF",
}

OUTPUT_EXTENSIONS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "AVIF": ".avif",
}


def canonical_format(name: str) -> str | None:
    """Map a user/PIL format name to a canonical engine format."""
    return _FORMAT_ALIASES.get(name.lower())


@dataclass
class ImageCompressionSettings:
    """User-facing compression configuration."""

    mode: CompressionMode = CompressionMode.STANDARD
    quality: int = 85  # 1-100, lossy formats only
    output_format: str = OUTPUT_FORMAT_ORIGINAL  # see OUTPUT_FORMATS
    background_color: str = "#FFFFFF"  # used when saving JPEG with alpha
    output_dir: Path | None = None

    def effective_output_format(self, source_format: str) -> str | None:
        """Resolve the canonical output format for a given source."""
        if self.output_format == OUTPUT_FORMAT_ORIGINAL:
            return canonical_format(source_format)
        return canonical_format(self.output_format)

    def effective_quality(self, output_format: str) -> int | None:
        """Return the quality to use, or None when not applicable (PNG)."""
        if output_format == "PNG":
            return None
        if self.mode == CompressionMode.CUSTOM:
            return max(1, min(100, int(self.quality)))
        return STANDARD_QUALITY.get(output_format, 85)

    def png_compress_level(self) -> int:
        """PNG is always lossless; Custom mode asks for maximum effort."""
        return 9 if self.mode == CompressionMode.CUSTOM else 6
