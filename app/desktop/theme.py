"""Theme management for the Nexa Compressor desktop UI.

Provides two professional QSS themes (dark default, light) applied to the
whole QApplication. Keeping QSS here centralizes styling so pages stay clean.
"""

from __future__ import annotations

from enum import Enum

DARK = "dark"
LIGHT = "light"


class Theme(str, Enum):
    DARK = DARK
    LIGHT = LIGHT


# Shared accent (muted indigo — professional, not neon).
_ACCENT = "#5f7fc4"
_ACCENT_HOVER = "#6f8fd4"
_ACCENT_PRESSED = "#4e6dab"
_ACCENT_DISABLED = "#3a4254"

_DARK_QSS = f"""
* {{
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
    color: #e8eaee;
    outline: none;
}}
QMainWindow, QWidget#centralContainer {{ background-color: #16181d; }}
QWidget#sidebar {{ background-color: #101216; border-right: 1px solid #23262e; }}
QWidget#headerBar {{ background-color: #1b1e24; border-bottom: 1px solid #2a2e37; }}

QLabel#pageTitle {{ font-size: 20px; font-weight: 600; color: #f2f3f6; }}
QLabel#pageSubtitle {{ font-size: 12px; color: #9aa0a6; }}
QLabel#cardTitle {{ font-size: 13px; font-weight: 600; color: #c9cdd4; }}
QLabel#muted {{ color: #8b919c; }}
QLabel#statValue {{ font-size: 26px; font-weight: 700; color: #f2f3f6; }}
QLabel#statLabel {{ font-size: 12px; color: #9aa0a6; }}

QFrame#card, QFrame#statCard {{
    background-color: #1f2229;
    border: 1px solid #2a2e37;
    border-radius: 10px;
}}
QFrame#actionCard {{
    background-color: #1f2229;
    border: 1px solid #2a2e37;
    border-radius: 10px;
}}
QFrame#actionCard:hover {{
    border-color: #3d4665;
    background-color: #232733;
}}
QFrame#dropZone {{
    background-color: #191c22;
    border: 1.5px dashed #3a3f4b;
    border-radius: 10px;
}}
QFrame#dropZone[dragActive="true"] {{
    border-color: {_ACCENT};
    background-color: #1d2433;
}}

QPushButton {{
    background-color: #262a33;
    border: 1px solid #333845;
    border-radius: 7px;
    padding: 7px 14px;
    color: #e8eaee;
}}
QPushButton:hover {{ background-color: #2e3340; border-color: #3d4452; }}
QPushButton:pressed {{ background-color: #20242d; }}
QPushButton:disabled {{
    background-color: #20232b;
    color: #5d636f;
    border-color: #2a2e37;
}}
QPushButton#primary {{
    background-color: {_ACCENT};
    border: none;
    font-weight: 600;
    color: #ffffff;
}}
QPushButton#primary:hover {{ background-color: {_ACCENT_HOVER}; }}
QPushButton#primary:pressed {{ background-color: {_ACCENT_PRESSED}; }}
QPushButton#primary:disabled {{
    background-color: {_ACCENT_DISABLED};
    color: #8b919c;
}}
QPushButton#navButton {{
    background-color: transparent;
    border: none;
    border-radius: 8px;
    text-align: left;
    padding: 9px 12px;
    color: #aab0bc;
    font-size: 13px;
}}
QPushButton#navButton:hover {{ background-color: #1a1d23; color: #e8eaee; }}
QPushButton#navButton:checked {{
    background-color: #232a3d;
    color: #ffffff;
    border-left: 3px solid {_ACCENT};
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
    padding-left: 9px;
}}
QPushButton#navButton:checked:hover {{ background-color: #232a3d; color: #ffffff; }}
QPushButton#iconButton {{
    background-color: transparent;
    border: none;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 15px;
    color: #aab0bc;
}}
QPushButton#iconButton:hover {{ background-color: #262a33; color: #e8eaee; }}
QPushButton#ghostButton {{
    background-color: transparent;
    border: 1px solid #333845;
    color: #c9cdd4;
}}
QPushButton#ghostButton:hover {{ background-color: #262a33; }}

QLineEdit, QComboBox, QSpinBox {{
    background-color: #191c22;
    border: 1px solid #333845;
    border-radius: 7px;
    padding: 6px 10px;
    color: #e8eaee;
    selection-background-color: {_ACCENT};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border-color: {_ACCENT};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background-color: #1f2229;
    border: 1px solid #333845;
    selection-background-color: #2b3350;
    selection-color: #ffffff;
}}
QLineEdit:disabled, QComboBox:disabled {{
    background-color: #1a1d23;
    color: #5d636f;
}}

QListWidget {{
    background-color: #191c22;
    border: 1px solid #2a2e37;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}
QListWidget::item {{
    padding: 6px 8px;
    border-radius: 5px;
}}
QListWidget::item:selected {{
    background-color: #2b3350;
    color: #ffffff;
}}
QListWidget::item:hover:!selected {{ background-color: #232733; }}

QTableWidget {{
    background-color: #191c22;
    border: 1px solid #2a2e37;
    border-radius: 8px;
    gridline-color: #262a33;
    alternate-background-color: #1d2027;
}}
QTableWidget::item {{ padding: 6px; }}
QTableWidget::item:selected {{ background-color: #2b3350; color: #ffffff; }}
QHeaderView::section {{
    background-color: #1f2229;
    border: none;
    border-bottom: 1px solid #2a2e37;
    padding: 8px;
    font-weight: 600;
    color: #c9cdd4;
}}

QRadioButton, QCheckBox {{
    spacing: 8px;
    color: #d5d9df;
}}
QRadioButton::indicator, QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid #3d4452;
    border-radius: 4px;
    background-color: #191c22;
}}
QRadioButton::indicator {{ border-radius: 8px; }}
QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
    background-color: {_ACCENT};
    border-color: {_ACCENT};
}}
QRadioButton::indicator:disabled, QCheckBox::indicator:disabled {{
    background-color: #1a1d23;
    border-color: #2a2e37;
}}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #333845;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: #3d4452; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: #333845;
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background-color: #262a33;
    color: #e8eaee;
    border: 1px solid #333845;
    padding: 6px 8px;
}}
QGroupBox {{
    border: 1px solid #2a2e37;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: 600;
    color: #c9cdd4;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}}
"""

_LIGHT_QSS = _DARK_QSS  # placeholder replaced below

_LIGHT_QSS = f"""
* {{
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
    color: #1f2430;
    outline: none;
}}
QMainWindow, QWidget#centralContainer {{ background-color: #f4f5f7; }}
QWidget#sidebar {{ background-color: #ffffff; border-right: 1px solid #e3e6eb; }}
QWidget#headerBar {{ background-color: #ffffff; border-bottom: 1px solid #e3e6eb; }}

QLabel#pageTitle {{ font-size: 20px; font-weight: 600; color: #1a1f2b; }}
QLabel#pageSubtitle {{ font-size: 12px; color: #68707d; }}
QLabel#cardTitle {{ font-size: 13px; font-weight: 600; color: #39414f; }}
QLabel#muted {{ color: #68707d; }}
QLabel#statValue {{ font-size: 26px; font-weight: 700; color: #1a1f2b; }}
QLabel#statLabel {{ font-size: 12px; color: #68707d; }}

QFrame#card, QFrame#statCard, QFrame#actionCard {{
    background-color: #ffffff;
    border: 1px solid #e3e6eb;
    border-radius: 10px;
}}
QFrame#actionCard:hover {{
    border-color: #b9c4d8;
    background-color: #f7f9fc;
}}
QFrame#dropZone {{
    background-color: #fafbfc;
    border: 1.5px dashed #c3cad6;
    border-radius: 10px;
}}
QFrame#dropZone[dragActive="true"] {{
    border-color: {_ACCENT};
    background-color: #eef2fa;
}}

QPushButton {{
    background-color: #eceff4;
    border: 1px solid #d5dae3;
    border-radius: 7px;
    padding: 7px 14px;
    color: #1f2430;
}}
QPushButton:hover {{ background-color: #e0e5ee; border-color: #c3cad6; }}
QPushButton:pressed {{ background-color: #d5dae3; }}
QPushButton:disabled {{
    background-color: #eef0f4;
    color: #9aa1ad;
    border-color: #e3e6eb;
}}
QPushButton#primary {{
    background-color: {_ACCENT};
    border: none;
    font-weight: 600;
    color: #ffffff;
}}
QPushButton#primary:hover {{ background-color: #4a6cb0; }}
QPushButton#primary:pressed {{ background-color: #3f5d99; }}
QPushButton#primary:disabled {{
    background-color: #a9b4cc;
    color: #f0f2f7;
}}
QPushButton#navButton {{
    background-color: transparent;
    border: none;
    border-radius: 8px;
    text-align: left;
    padding: 9px 12px;
    color: #5d6675;
    font-size: 13px;
}}
QPushButton#navButton:hover {{ background-color: #eef1f6; color: #1a1f2b; }}
QPushButton#navButton:checked {{
    background-color: #e8eefb;
    color: #2c4a86;
    border-left: 3px solid {_ACCENT};
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
    padding-left: 9px;
    font-weight: 600;
}}
QPushButton#navButton:checked:hover {{ background-color: #e8eefb; color: #2c4a86; }}
QPushButton#iconButton {{
    background-color: transparent;
    border: none;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 15px;
    color: #5d6675;
}}
QPushButton#iconButton:hover {{ background-color: #eceff4; color: #1f2430; }}
QPushButton#ghostButton {{
    background-color: transparent;
    border: 1px solid #d5dae3;
    color: #39414f;
}}
QPushButton#ghostButton:hover {{ background-color: #eceff4; }}

QLineEdit, QComboBox, QSpinBox {{
    background-color: #ffffff;
    border: 1px solid #d5dae3;
    border-radius: 7px;
    padding: 6px 10px;
    color: #1f2430;
    selection-background-color: {_ACCENT};
    selection-color: #ffffff;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border-color: {_ACCENT};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background-color: #ffffff;
    border: 1px solid #d5dae3;
    selection-background-color: #e8eefb;
    selection-color: #2c4a86;
}}
QLineEdit:disabled, QComboBox:disabled {{
    background-color: #f2f4f8;
    color: #9aa1ad;
}}

QListWidget {{
    background-color: #ffffff;
    border: 1px solid #e3e6eb;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}
QListWidget::item {{ padding: 6px 8px; border-radius: 5px; }}
QListWidget::item:selected {{
    background-color: #e8eefb;
    color: #1f2430;
}}
QListWidget::item:hover:!selected {{ background-color: #f2f5fa; }}

QTableWidget {{
    background-color: #ffffff;
    border: 1px solid #e3e6eb;
    border-radius: 8px;
    gridline-color: #eef0f4;
    alternate-background-color: #f8f9fb;
}}
QTableWidget::item {{ padding: 6px; }}
QTableWidget::item:selected {{ background-color: #e8eefb; color: #1f2430; }}
QHeaderView::section {{
    background-color: #f4f5f7;
    border: none;
    border-bottom: 1px solid #e3e6eb;
    padding: 8px;
    font-weight: 600;
    color: #39414f;
}}

QRadioButton, QCheckBox {{ spacing: 8px; color: #39414f; }}
QRadioButton::indicator, QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid #c3cad6;
    border-radius: 4px;
    background-color: #ffffff;
}}
QRadioButton::indicator {{ border-radius: 8px; }}
QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
    background-color: {_ACCENT};
    border-color: {_ACCENT};
}}
QRadioButton::indicator:disabled, QCheckBox::indicator:disabled {{
    background-color: #f2f4f8;
    border-color: #e3e6eb;
}}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{
    background: #c3cad6;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: #a9b2c2; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{
    background: #c3cad6;
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background-color: #39414f;
    color: #ffffff;
    border: none;
    padding: 6px 8px;
}}
QGroupBox {{
    border: 1px solid #e3e6eb;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: 600;
    color: #39414f;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}}
"""

_THEMES = {Theme.DARK: _DARK_QSS, Theme.LIGHT: _LIGHT_QSS}


def apply_theme(app, theme: Theme | str) -> None:
    """Apply a named theme to the QApplication stylesheet."""
    if isinstance(theme, str):
        theme = Theme(theme)
    app.setStyleSheet(_THEMES[theme])
