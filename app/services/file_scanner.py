"""File scanning, validation and metadata extraction service.

Qt-free and deterministic: accepts filesystem paths and returns
``ScannedFile`` results. Used by the desktop pages now and reusable by a
future backend. Never modifies, moves, renames or deletes input files and
never reads whole files into memory — only the first bytes needed for
signature checks are read.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from app.models.file_info import FileCategory, ScannedFile, ValidationStatus
from app.utils.formatting import human_readable_size

# Bytes read for signature checks. PDF headers may legally appear within the
# first 1024 bytes, so we inspect that window.
_SIGNATURE_WINDOW = 1024

# WebP/AVIF brand strings live inside the first bytes of the file.
_AVIF_BRANDS = (b"avif", b"avis")


def _is_jpeg(data: bytes) -> bool:
    return data[:3] == b"\xff\xd8\xff"


def _is_png(data: bytes) -> bool:
    return data[:8] == b"\x89PNG\r\n\x1a\n"


def _is_webp(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def _is_avif(data: bytes) -> bool:
    # ISO Base Media File Format: bytes 4-8 are 'ftyp', brand follows.
    if len(data) < 12 or data[4:8] != b"ftyp":
        return False
    major = data[8:12]
    if major in _AVIF_BRANDS:
        return True
    # Compatible brands may appear later in the ftyp box (bounded scan).
    return any(brand in data[8:64] for brand in _AVIF_BRANDS)


def _is_pdf(data: bytes) -> bool:
    return b"%PDF-" in data[:_SIGNATURE_WINDOW]


@dataclass(frozen=True)
class _FormatSpec:
    category: FileCategory
    display_name: str
    extensions: frozenset[str]
    checker: Callable[[bytes], bool]


_FORMATS: tuple[_FormatSpec, ...] = (
    _FormatSpec(FileCategory.IMAGE, "JPEG", frozenset({".jpg", ".jpeg"}), _is_jpeg),
    _FormatSpec(FileCategory.IMAGE, "PNG", frozenset({".png"}), _is_png),
    _FormatSpec(FileCategory.IMAGE, "WebP", frozenset({".webp"}), _is_webp),
    _FormatSpec(FileCategory.IMAGE, "AVIF", frozenset({".avif"}), _is_avif),
    _FormatSpec(FileCategory.PDF, "PDF", frozenset({".pdf"}), _is_pdf),
)

_EXTENSION_MAP: dict[str, _FormatSpec] = {
    ext: spec for spec in _FORMATS for ext in spec.extensions
}


def _normalize_key(path: Path) -> str:
    """Windows-friendly normalized key for duplicate detection.

    Case-insensitive (normcase), absolute, symlink-resolved where possible.
    Falls back to abspath normalization for paths that cannot be resolved.
    """
    try:
        resolved = path.expanduser().resolve()
    except OSError:
        resolved = Path(os.path.abspath(os.path.normpath(str(path))))
    return os.path.normcase(str(resolved))


class FileScanner:
    """Validates selected files and extracts basic metadata.

    Args:
        signature_window: bytes read for signature checks (default 1024).
    """

    def __init__(self, signature_window: int = _SIGNATURE_WINDOW) -> None:
        self._window = signature_window

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def scan_files(
        self,
        paths: Iterable[str | os.PathLike],
        categories: set[FileCategory] | None = None,
    ) -> list[ScannedFile]:
        """Scan a batch of paths and return structured results.

        ``categories`` optionally restricts which file categories are
        accepted (e.g. only images on the Image Compressor page). Files of
        other supported categories are reported as ``UNSUPPORTED``.

        Repeated selections of the same normalized path are reported with
        ``DUPLICATE`` status; the first occurrence keeps its real status.
        """
        results: list[ScannedFile] = []
        seen: dict[str, ScannedFile] = {}

        for raw in paths:
            result = self.scan_file(raw, categories=categories)
            key = _normalize_key(result.path)
            if key in seen:
                result.status = ValidationStatus.DUPLICATE
                result.message = (
                    f"Duplicate of '{seen[key].file_name}' "
                    "in the current selection."
                )
            else:
                seen[key] = result
            results.append(result)
        return results

    def scan_file(
        self,
        path: str | os.PathLike,
        categories: set[FileCategory] | None = None,
    ) -> ScannedFile:
        """Scan a single path. Never raises for bad input."""
        try:
            p = Path(path).expanduser()
        except (OSError, ValueError):
            p = Path(str(path))

        result = ScannedFile(path=p)

        # --- Existence -------------------------------------------------
        try:
            exists = p.exists()
        except OSError:
            exists = False
        if not exists:
            result.status = ValidationStatus.MISSING
            result.message = "File not found. It may have been moved or deleted."
            return result

        if p.is_dir():
            result.status = ValidationStatus.UNSUPPORTED
            result.message = "Path is a directory, not a file."
            return result

        # --- Size / empty ----------------------------------------------
        try:
            size = p.stat().st_size
        except OSError as exc:
            result.status = ValidationStatus.UNREADABLE
            result.message = f"Cannot read file metadata: {exc.strerror or exc}."
            return result

        result.size_bytes = size
        result.size_human = human_readable_size(size)

        if size == 0:
            result.status = ValidationStatus.EMPTY
            result.message = "File is empty (0 bytes)."
            return result

        # --- Extension --------------------------------------------------
        ext = p.suffix.lower()
        spec = _EXTENSION_MAP.get(ext)
        if spec is None:
            result.status = ValidationStatus.UNSUPPORTED
            result.message = (
                f"Unsupported file type '{ext or '(none)'}'. "
                "Supported: JPG, JPEG, PNG, WebP, AVIF, PDF."
            )
            return result

        result.detected_format = spec.display_name
        result.category = spec.category
        result.extension = ext.lstrip(".")

        # --- Category filter --------------------------------------------
        if categories is not None and spec.category not in categories:
            allowed = ", ".join(sorted(c.value for c in categories))
            result.status = ValidationStatus.UNSUPPORTED
            result.message = (
                f"{spec.display_name} file — only {allowed} files "
                "are accepted here."
            )
            return result

        # --- Readability + signature ------------------------------------
        try:
            with p.open("rb") as fh:
                head = fh.read(self._window)
        except PermissionError:
            result.status = ValidationStatus.UNREADABLE
            result.message = "Permission denied — the file cannot be read."
            return result
        except OSError as exc:
            result.status = ValidationStatus.UNREADABLE
            result.message = f"Cannot read file: {exc.strerror or exc}."
            return result

        if not spec.checker(head):
            result.status = ValidationStatus.INVALID_FORMAT
            result.message = (
                f"Content does not match a {spec.display_name} file "
                f"(checked '{ext}' extension)."
            )
            return result

        result.status = ValidationStatus.VALID
        result.message = ""
        return result
