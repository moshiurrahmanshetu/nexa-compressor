"""Card widgets used across pages (statistics, quick actions)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class StatCard(QFrame):
    """A small metric card showing a large value and a caption."""

    def __init__(self, value: str, label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setMinimumHeight(96)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        self._value_label = QLabel(value)
        self._value_label.setObjectName("statValue")
        layout.addWidget(self._value_label)

        caption = QLabel(label)
        caption.setObjectName("statLabel")
        layout.addWidget(caption)

        layout.addStretch(1)

    def set_value(self, value: str) -> None:
        self._value_label.setText(value)


class ActionCard(QFrame):
    """A clickable quick-action card (used on the Dashboard)."""

    clicked = Signal()

    def __init__(
        self,
        title: str,
        description: str,
        icon_text: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("actionCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(110)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)

        header = QVBoxLayout()
        header.setSpacing(2)

        if icon_text:
            icon = QLabel(icon_text)
            icon.setStyleSheet("font-size: 20px;")
            header.addWidget(icon)

        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")
        title_label.setStyleSheet("font-size: 15px; font-weight: 600;")
        header.addWidget(title_label)
        layout.addLayout(header)

        desc = QLabel(description)
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        layout.addStretch(1)

        hint = QLabel("Open  →")
        hint.setObjectName("muted")
        hint.setStyleSheet("font-size: 12px;")
        layout.addWidget(hint)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)
