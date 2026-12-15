"""Data models for Nexa Compressor."""

from app.models.compression import CompressionResult, CompressionStatus
from app.models.file_info import FileCategory, ScannedFile, ValidationStatus

__all__ = [
    "CompressionResult",
    "CompressionStatus",
    "FileCategory",
    "ScannedFile",
    "ValidationStatus",
]
