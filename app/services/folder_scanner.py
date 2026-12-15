"""Safe recursive folder discovery for batch imports (Qt-free).

Uses ``os.scandir`` iteratively, never follows directory symlinks, catches
per-directory permission/IO errors, and never loads file contents.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


@dataclass
class FolderScanResult:
    """Outcome of scanning one or more folders."""

    files: list[Path] = field(default_factory=list)
    skipped_files: list[tuple[Path, str]] = field(default_factory=list)
    skipped_dirs: list[tuple[Path, str]] = field(default_factory=list)

    @property
    def file_count(self) -> int:
        return len(self.files)


class FolderScanner:
    """Discovers supported image files under folders."""

    def __init__(self, extensions: set[str] | None = None) -> None:
        self._extensions = extensions or IMAGE_EXTENSIONS

    def scan(
        self,
        folders: list[str | os.PathLike],
        recursive: bool = True,
    ) -> FolderScanResult:
        """Scan folders for supported files.

        Non-recursive mode checks only direct children. Symlinked
        directories are never followed. Inaccessible directories are
        recorded in ``skipped_dirs`` with a reason, never fatal.
        """
        result = FolderScanResult()
        seen: set[str] = set()
        for folder in folders:
            self._scan_one(Path(folder), recursive, result, seen)
        return result

    # ------------------------------------------------------------------
    def _scan_one(
        self,
        folder: Path,
        recursive: bool,
        result: FolderScanResult,
        seen: set[str],
    ) -> None:
        try:
            entries = list(os.scandir(folder))
        except OSError as exc:
            result.skipped_dirs.append((folder, exc.strerror or str(exc)))
            return

        subdirs: list[Path] = []
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    if recursive:
                        subdirs.append(Path(entry.path))
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
                path = Path(entry.path)
                if path.suffix.lower() not in self._extensions:
                    result.skipped_files.append(
                        (path, f"unsupported type '{path.suffix or '(none)'}'")
                    )
                    continue
                key = os.path.normcase(str(path.resolve()))
                if key in seen:
                    continue
                seen.add(key)
                result.files.append(path)
            except OSError as exc:
                result.skipped_files.append(
                    (Path(entry.path), exc.strerror or str(exc))
                )

        for sub in subdirs:
            self._scan_one(sub, recursive, result, seen)
