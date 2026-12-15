"""Small formatting helpers shared across layers."""

from __future__ import annotations

_UNITS = ("B", "KB", "MB", "GB", "TB")


def human_readable_size(size_bytes: int | float) -> str:
    """Return a compact human-readable size, e.g. ``1.4 MB``."""
    size = float(size_bytes)
    if size < 0:
        size = 0.0
    unit_index = 0
    while size >= 1024 and unit_index < len(_UNITS) - 1:
        size /= 1024
        unit_index += 1
    if unit_index == 0:
        return f"{int(size)} {_UNITS[unit_index]}"
    return f"{size:.1f} {_UNITS[unit_index]}"
