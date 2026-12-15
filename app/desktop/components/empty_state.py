"""Empty-state placeholder widget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class EmptyState(QFrame):
    """Centered message shown when a list/history has no data yet."""

    def __init__(
        self,
        message: str,
        hint: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setMinimumHeight(160)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)

        main = QLabel(message)
        main.setObjectName("cardTitle")
        main.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main.setStyleSheet("font-size: 15px;")
        layout.addWidget(main)

        if hint:
            sub = QLabel(hint)
            sub.setObjectName("muted")
            sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sub.setWordWrap(True)
            layout.addWidget(sub)

        layout.addStretch(1)
