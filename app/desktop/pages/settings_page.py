"""Settings page — appearance, general and processing sections."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.desktop.pages.base_page import BasePage
from app.services.settings_service import SettingsService


class SettingsPage(BasePage):
    page_title = "Settings"
    page_subtitle = "Customize Nexa Compressor to your workflow."

    def __init__(
        self,
        settings: SettingsService,
        on_theme_changed: Callable[[str], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._on_theme_changed = on_theme_changed or (lambda _t: None)
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        layout = self.content_layout

        # --- Appearance --------------------------------------------------
        appearance = self._section("Appearance")
        theme_row = QHBoxLayout()
        theme_row.setSpacing(10)
        theme_row.addWidget(QLabel("Theme"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])
        self.theme_combo.setCurrentText(
            "Light" if self._settings.theme == "light" else "Dark"
        )
        self.theme_combo.currentTextChanged.connect(self._on_theme_combo)
        theme_row.addWidget(self.theme_combo)
        theme_row.addStretch(1)
        appearance.addLayout(theme_row)

        # --- General ------------------------------------------------------
        general = self._section("General")

        out_row = QHBoxLayout()
        out_row.setSpacing(10)
        out_row.addWidget(QLabel("Default output directory"))
        out_row.addStretch(1)
        general.addLayout(out_row)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText(
            "Same folder as source files (default)"
        )
        self.output_edit.setReadOnly(True)
        self.output_edit.setText(self._settings.output_dir)
        dir_row.addWidget(self.output_edit, stretch=1)
        browse_btn = QPushButton("Browse…")
        browse_btn.setObjectName("ghostButton")
        browse_btn.clicked.connect(self._browse_output)
        dir_row.addWidget(browse_btn)
        general.addLayout(dir_row)

        self.remember_check = QCheckBox("Remember window size and position")
        self.remember_check.setChecked(self._settings.remember_window)
        self.remember_check.toggled.connect(self._on_remember_toggled)
        general.addWidget(self.remember_check)

        # --- Processing (placeholder) -------------------------------------
        processing = self._section("Processing")
        proc_note = QLabel(
            "Processing preferences (threads, overwrite behavior, naming) "
            "will be configurable once the compression engines arrive."
        )
        proc_note.setObjectName("muted")
        proc_note.setWordWrap(True)
        processing.addWidget(proc_note)

        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, 16)
        self.threads_spin.setValue(4)
        self.threads_spin.setEnabled(False)
        self.threads_spin.setToolTip(
            "Available in a future phase."
        )
        processing.addWidget(self.threads_spin)

    # ------------------------------------------------------------------
    def _section(self, title: str) -> QVBoxLayout:
        """Create a titled card section; returns its inner layout."""
        frame = QFrame()
        frame.setObjectName("card")
        outer = QVBoxLayout(frame)
        outer.setContentsMargins(18, 14, 18, 16)
        outer.setSpacing(10)

        heading = QLabel(title)
        heading.setObjectName("cardTitle")
        heading.setStyleSheet("font-size: 15px;")
        outer.addWidget(heading)

        self.content_layout.addWidget(frame)
        return outer

    # ------------------------------------------------------------------
    def _on_theme_combo(self, text: str) -> None:
        theme = "light" if text == "Light" else "dark"
        self._settings.theme = theme
        self._settings.save()
        self._on_theme_changed(theme)

    def _browse_output(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        directory = QFileDialog.getExistingDirectory(
            self, "Select Default Output Folder", self.output_edit.text() or ""
        )
        if directory:
            self.output_edit.setText(directory)
            self._settings.output_dir = directory
            self._settings.save()

    def _on_remember_toggled(self, checked: bool) -> None:
        self._settings.remember_window = checked
        self._settings.save()
