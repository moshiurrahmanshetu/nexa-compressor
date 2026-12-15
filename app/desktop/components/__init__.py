"""Reusable desktop UI components for Nexa Compressor.

These widgets are presentation-only. They must not contain compression
logic — they emit signals and let pages/services do the work.
"""

from app.desktop.components.cards import ActionCard, StatCard
from app.desktop.components.drop_zone import FileDropZone
from app.desktop.components.empty_state import EmptyState
from app.desktop.components.header import HeaderBar
from app.desktop.components.sidebar import Sidebar

__all__ = [
    "ActionCard",
    "EmptyState",
    "FileDropZone",
    "HeaderBar",
    "Sidebar",
    "StatCard",
]
