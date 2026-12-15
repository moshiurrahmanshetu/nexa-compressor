"""Left navigation sidebar with collapsible icon-only mode."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# (key, label, icon glyph)
NAV_ITEMS: list[tuple[str, str, str]] = [
    ("dashboard", "Dashboard", "▤"),
    ("image", "Image Compressor", "◩"),
    ("pdf", "PDF Compressor", "▣"),
    ("history", "Compression History", "◷"),
    ("settings", "Settings", "⚙"),
    ("about", "About", "ℹ"),
]

EXPANDED_WIDTH = 220
COLLAPSED_WIDTH = 64


class _NavButton(QPushButton):
    """Single sidebar navigation button."""

    def __init__(self, key: str, label: str, icon: str) -> None:
        super().__init__()
        self.key = key
        self._label_text = label
        self._icon_text = icon
        self._collapsed = False
        self.setObjectName("navButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._render()

    def _render(self) -> None:
        if self._collapsed:
            self.setText(self._icon_text)
            self.setToolTip(self._label_text)
        else:
            self.setText(f"  {self._icon_text}   {self._label_text}")
            self.setToolTip("")

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self._render()


class Sidebar(QWidget):
    """Navigation sidebar with brand header and collapse toggle."""

    page_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(EXPANDED_WIDTH)

        self._buttons: dict[str, _NavButton] = {}
        self._collapsed = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 14, 10, 12)
        layout.setSpacing(4)

        # Brand / logo area
        brand = QHBoxLayout()
        brand.setSpacing(8)
        self._brand_icon = QLabel("◆")
        self._brand_icon.setStyleSheet("font-size: 16px; color: #5f7fc4;")
        brand.addWidget(self._brand_icon)
        self._brand_label = QLabel("NEXA")
        self._brand_label.setStyleSheet(
            "font-size: 15px; font-weight: 700; letter-spacing: 2px; color: #e8eaee;"
        )
        brand.addWidget(self._brand_label)
        brand.addStretch(1)
        layout.addLayout(brand)

        subtitle = QLabel("Compressor")
        subtitle.setObjectName("muted")
        subtitle.setStyleSheet("font-size: 11px; padding-left: 24px;")
        self._brand_subtitle = subtitle
        layout.addWidget(subtitle)
        layout.addSpacing(10)

        # Navigation buttons
        for key, label, icon in NAV_ITEMS:
            btn = _NavButton(key, label, icon)
            btn.clicked.connect(lambda _checked=False, k=key: self._on_click(k))
            self._buttons[key] = btn
            layout.addWidget(btn)

        layout.addStretch(1)

        # Collapse toggle
        self._collapse_btn = QPushButton("«")
        self._collapse_btn.setObjectName("iconButton")
        self._collapse_btn.setFixedHeight(30)
        self._collapse_btn.setToolTip("Collapse / expand sidebar")
        self._collapse_btn.clicked.connect(self.toggle_collapsed)
        layout.addWidget(self._collapse_btn)

        # Select dashboard by default
        self.select("dashboard")

    # ------------------------------------------------------------------
    def _on_click(self, key: str) -> None:
        self.select(key)
        self.page_selected.emit(key)

    def select(self, key: str) -> None:
        for k, btn in self._buttons.items():
            btn.setChecked(k == key)

    def current_key(self) -> str:
        for k, btn in self._buttons.items():
            if btn.isChecked():
                return k
        return "dashboard"

    # ------------------------------------------------------------------
    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.setFixedWidth(COLLAPSED_WIDTH if collapsed else EXPANDED_WIDTH)
        self._brand_label.setVisible(not collapsed)
        self._brand_icon.setVisible(not collapsed)
        self._brand_subtitle.setVisible(not collapsed)
        self._collapse_btn.setText("»" if collapsed else "«")
        for btn in self._buttons.values():
            btn.set_collapsed(collapsed)
