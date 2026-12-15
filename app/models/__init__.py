"""Data models for Nexa Compressor."""

from app.models.batch import BatchSummary, FileJob, JobStatus
from app.models.compression import CompressionResult, CompressionStatus
from app.models.file_info import FileCategory, ScannedFile, ValidationStatus
from app.models.pdf import PDFCompressionResult, PDFStatus

__all__ = [
    "BatchSummary",
    "CompressionResult",
    "CompressionStatus",
    "FileCategory",
    "FileJob",
    "JobStatus",
    "PDFCompressionResult",
    "PDFStatus",
    "ScannedFile",
    "ValidationStatus",
]
