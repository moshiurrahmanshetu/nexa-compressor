"""Phase 02 UI tests — navigation, pages, theme, settings.

Runs under Qt offscreen mode (QT_QPA_PLATFORM set in test_application.py /
conftest ordering; also set here defensively before PySide6 imports).
"""

from __future__ import annotations

import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QLabel  # noqa: E402

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


@pytest.fixture(scope="module")
def qapp():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(scope="module")
def settings(tmp_path_factory):
    from app.services.settings_service import SettingsService

    return SettingsService(tmp_path_factory.mktemp("data"))


@pytest.fixture(scope="module")
def window(qapp, settings):
    """Shared main window — creating one per test is too slow because each
    stylesheet polish offscreen takes seconds."""
    from app.core.config import AppConfig
    from app.desktop.main_window import MainWindow

    win = MainWindow(AppConfig(), settings=settings)
    yield win
    win.close()


PAGE_KEYS = [
    "dashboard",
    "image",
    "pdf",
    "history",
    "settings",
    "about",
]


# ---------------------------------------------------------------------------
# Main window & navigation
# ---------------------------------------------------------------------------
class TestMainWindow:
    def test_minimum_size_preserved(self, window):
        assert window.minimumWidth() == 1000
        assert window.minimumHeight() == 650

    def test_all_pages_registered(self, window):
        for key in PAGE_KEYS:
            assert key in window._pages
            assert window.stack.indexOf(window._pages[key]) >= 0

    @pytest.mark.parametrize("key", PAGE_KEYS)
    def test_navigation_switches_page(self, window, key):
        window.navigate(key)
        assert window.current_page_key == key
        assert window.stack.currentWidget() is window._pages[key]

    def test_active_nav_state(self, window):
        window.navigate("pdf")
        assert window.sidebar.current_key() == "pdf"
        window.navigate("settings")
        assert window.sidebar.current_key() == "settings"

    def test_header_updates_on_navigation(self, window):
        window.navigate("image")
        assert window.header._title.text() == "Image Compressor"
        window.navigate("about")
        assert "About" in window.header._title.text()

    def test_unknown_navigation_key_ignored(self, window):
        before = window.current_page_key
        window.navigate("nonexistent")
        assert window.current_page_key == before

    def test_sidebar_collapse_toggle(self, window):
        initial = window.sidebar.width()
        window.sidebar.toggle_collapsed()
        assert window.sidebar.width() < initial
        window.sidebar.toggle_collapsed()
        assert window.sidebar.width() == initial


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
class TestDashboard:
    def test_placeholder_statistics(self, window):
        dash = window._pages["dashboard"]
        assert dash.stat_total._value_label.text() == "0"
        assert dash.stat_saved._value_label.text() == "0 MB"
        assert dash.stat_images._value_label.text() == "0"
        assert dash.stat_pdfs._value_label.text() == "0"

    def test_empty_activity_state(self, window):
        dash = window._pages["dashboard"]
        labels = dash.activity_empty.findChildren(QLabel)
        assert any("No compression activity yet" in l.text() for l in labels)

    def test_quick_action_navigates(self, window):
        dash = window._pages["dashboard"]
        # Simulate clicking the image action card's signal path
        dash._on_navigate("image")
        assert window.current_page_key == "image"


# ---------------------------------------------------------------------------
# Compressor pages (UI only — no fake processing)
# ---------------------------------------------------------------------------
class TestCompressorPages:
    def test_image_page_controls_exist(self, window):
        page = window._pages["image"]
        assert page.drop_zone is not None
        assert page.format_combo.count() == 5
        assert page.start_button is not None

    def test_pdf_page_controls_exist(self, window):
        page = window._pages["pdf"]
        assert page.drop_zone is not None
        assert len(page.preset_group) == 4
        assert page.start_button is not None

    def test_start_buttons_disabled(self, window):
        """Compression must NOT pretend to run — buttons stay disabled."""
        assert window._pages["image"].start_button.isEnabled() is False
        assert window._pages["pdf"].start_button.isEnabled() is False

    def test_file_drop_zone_accepts_files(self, window, tmp_path):
        from app.desktop.components.drop_zone import FileDropZone

        zone = FileDropZone()
        f = tmp_path / "sample.jpg"
        f.write_bytes(b"fake")
        zone.add_files([f])
        assert zone.files == [f.resolve()]
        assert zone._count_label.text().startswith("1")

    def test_file_drop_zone_reports_duplicates(self, window, tmp_path):
        """Duplicate selections are shown with DUPLICATE status, not hidden."""
        from app.desktop.components.drop_zone import FileDropZone
        from app.models.file_info import ValidationStatus

        zone = FileDropZone()
        f = tmp_path / "a.png"
        f.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
        zone.add_files([f, f])
        assert len(zone.files) == 2
        statuses = [r.status for r in zone.results]
        assert statuses[0] == ValidationStatus.VALID
        assert statuses[1] == ValidationStatus.DUPLICATE

    def test_output_browse_persists_to_settings(self, window, settings, tmp_path, monkeypatch):
        """Output folder selection writes through SettingsService."""
        page = window._pages["image"]
        monkeypatch.setattr(
            "PySide6.QtWidgets.QFileDialog.getExistingDirectory",
            lambda *a, **k: str(tmp_path),
        )
        page._browse_output()
        assert page.output_edit.text() == str(tmp_path)
        assert settings.output_dir == str(tmp_path)
        assert settings.path.is_file()


# ---------------------------------------------------------------------------
# History, Settings, About
# ---------------------------------------------------------------------------
class TestOtherPages:
    def test_history_empty_state(self, window):
        page = window._pages["history"]
        assert page.search_edit is not None
        assert page.type_filter.count() == 3
        labels = page.empty_state.findChildren(QLabel)
        assert any("No compression history available yet" in l.text() for l in labels)

    def test_settings_page_init(self, window, settings):
        page = window._pages["settings"]
        assert page.theme_combo.count() == 2
        assert page.output_edit is not None
        assert page.remember_check.isChecked() == settings.remember_window

    def test_settings_processing_disabled(self, window):
        page = window._pages["settings"]
        assert page.threads_spin.isEnabled() is False

    def test_about_page_metadata(self, window):
        page = window._pages["about"]
        labels = page.findChildren(QLabel)
        texts = [l.text() for l in labels]
        assert any("Nexa Compressor" in t for t in texts)
        assert any("0.1.0" in t for t in texts)
        assert any("offline" in t.lower() for t in texts)
        assert any("Windows" in t for t in texts)


# ---------------------------------------------------------------------------
# Phase 03 — scan-result UI integration
# ---------------------------------------------------------------------------
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40 + b"IEND"
PDF_BYTES = b"%PDF-1.7\n%%EOF\n"


class TestScanIntegration:
    def test_image_page_rejects_pdf(self, window, tmp_path):
        from app.models.file_info import ValidationStatus

        page = window._pages["image"]
        f = tmp_path / "doc.pdf"
        f.write_bytes(PDF_BYTES)
        page.drop_zone.add_files([f])
        try:
            r = page.drop_zone.results[0]
            assert r.status == ValidationStatus.UNSUPPORTED
            assert "PDF" in r.message
        finally:
            page.drop_zone.clear()

    def test_pdf_page_rejects_image(self, window, tmp_path):
        from app.models.file_info import ValidationStatus

        page = window._pages["pdf"]
        f = tmp_path / "pic.png"
        f.write_bytes(PNG_BYTES)
        page.drop_zone.add_files([f])
        try:
            assert page.drop_zone.results[0].status == (
                ValidationStatus.UNSUPPORTED
            )
        finally:
            page.drop_zone.clear()

    def test_summary_counts(self, window, tmp_path):
        from app.desktop.components.drop_zone import FileDropZone

        zone = FileDropZone()
        good = tmp_path / "good.png"
        good.write_bytes(PNG_BYTES)
        bad = tmp_path / "bad.txt"
        bad.write_bytes(b"nope")
        zone.add_files([good, bad])
        text = zone._count_label.text()
        assert "2 file(s)" in text
        assert "1 valid" in text
        assert "1 invalid" in text

    def test_remove_selected_updates_summary(self, window, tmp_path):
        from app.desktop.components.drop_zone import FileDropZone

        zone = FileDropZone()
        f1 = tmp_path / "1.png"
        f1.write_bytes(PNG_BYTES)
        f2 = tmp_path / "2.png"
        f2.write_bytes(PNG_BYTES + b"x")
        zone.add_files([f1, f2])
        assert "2 file(s)" in zone._count_label.text()

        zone._table.selectRow(0)
        zone._remove_selected()
        assert len(zone.files) == 1
        assert "1 file(s)" in zone._count_label.text()

    def test_clear_resets_selection(self, window, tmp_path):
        from app.desktop.components.drop_zone import FileDropZone

        zone = FileDropZone()
        f = tmp_path / "a.png"
        f.write_bytes(PNG_BYTES)
        zone.add_files([f])
        zone.clear()
        assert zone.files == []
        assert zone.results == []
        assert zone._count_label.text() == "No files selected"

    def test_rescan_picks_up_file_changes(self, window, tmp_path):
        from app.desktop.components.drop_zone import FileDropZone
        from app.models.file_info import ValidationStatus

        zone = FileDropZone()
        f = tmp_path / "change.png"
        f.write_bytes(PNG_BYTES)
        zone.add_files([f])
        assert zone.results[0].status == ValidationStatus.VALID

        f.write_bytes(b"corrupted")
        zone.rescan()
        assert zone.results[0].status == ValidationStatus.INVALID_FORMAT

    def test_image_start_enabled_only_for_valid(self, window, tmp_path):
        """Phase 04: image Start enables with >=1 valid file; PDF stays off."""
        page = window._pages["image"]
        f = tmp_path / "ok.png"
        f.write_bytes(PNG_BYTES)
        page.drop_zone.add_files([f])
        try:
            assert page.start_button.isEnabled() is True
            assert page.drop_zone.valid_files == [f.resolve()]
        finally:
            page.drop_zone.clear()
        assert page.start_button.isEnabled() is False
        # PDF compression is still not implemented.
        assert window._pages["pdf"].start_button.isEnabled() is False


# ---------------------------------------------------------------------------
# Phase 04 — image compression UI wiring
# ---------------------------------------------------------------------------
class TestImageCompressionUI:
    @pytest.fixture()
    def image_page(self, window):
        return window._pages["image"]

    @staticmethod
    def _wait_for(page, attr="_last_results", timeout_ms=15000):
        """Process events until compression finishes or timeout."""
        from PySide6.QtCore import QEventLoop, QTimer

        loop = QEventLoop()
        deadline = QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        # Poll for completion flag.
        timer = QTimer()
        timer.timeout.connect(
            lambda: loop.quit()
            if getattr(page, attr, None)
            else None
        )
        timer.start(50)
        deadline.start(timeout_ms)
        loop.exec()
        timer.stop()

    def test_start_disabled_without_valid_files(self, image_page):
        image_page.drop_zone.clear()
        assert image_page.start_button.isEnabled() is False

    def test_start_enabled_with_valid_file(self, image_page, tmp_path):
        from PIL import Image

        f = tmp_path / "ui_test.png"
        Image.new("RGB", (32, 32), (10, 200, 30)).save(f, "PNG")
        image_page.drop_zone.add_files([f])
        try:
            assert image_page.start_button.isEnabled() is True
        finally:
            image_page.drop_zone.clear()
        assert image_page.start_button.isEnabled() is False

    def test_invalid_files_excluded_from_run(self, image_page, tmp_path):
        from PIL import Image

        good = tmp_path / "good.png"
        Image.new("RGB", (32, 32)).save(good, "PNG")
        bad = tmp_path / "bad.png"
        bad.write_bytes(b"garbage")
        image_page.drop_zone.add_files([good, bad])
        try:
            assert image_page.start_button.isEnabled() is True
            image_page._start_compression()
            self._wait_for(image_page)
            results = image_page._last_results
            # Only the valid file reached the engine.
            assert len(results) == 1
            assert results[0].success
        finally:
            image_page.drop_zone.clear()

    def test_compression_produces_output_and_summary(self, image_page, tmp_path):
        from PIL import Image

        out_dir = tmp_path / "compressed"
        image_page.output_edit.setText(str(out_dir))
        f = tmp_path / "real.png"
        Image.new("RGB", (64, 64), (200, 10, 10)).save(f, "PNG")

        image_page.drop_zone.add_files([f])
        try:
            image_page._start_compression()
            self._wait_for(image_page)
            results = image_page._last_results
            assert len(results) == 1 and results[0].success
            assert results[0].output_path.is_file()
            assert results[0].output_path.parent == out_dir
            # Summary + open-folder button shown.
            assert image_page.summary_label.isVisible() or (
                image_page.summary_label.text() != ""
            )
            assert "succeeded" in image_page.summary_label.text()
        finally:
            image_page.drop_zone.clear()
            image_page.output_edit.clear()

    def test_target_size_mode_enabled_with_controls(self, image_page):
        """Phase 05: Target File Size is functional with its own controls."""
        assert image_page.mode_target.isEnabled() is True
        image_page.mode_target.setChecked(True)
        try:
            # Offscreen: check the hidden flag, not isVisible().
            assert not image_page.target_widget.isHidden()
        finally:
            image_page.mode_standard.setChecked(True)
        assert image_page.target_widget.isHidden()

    def test_custom_mode_toggles_quality(self, image_page):
        image_page.mode_custom.setChecked(True)
        try:
            assert image_page.quality_spin.isEnabled() is True
        finally:
            image_page.mode_standard.setChecked(True)
        assert image_page.quality_spin.isEnabled() is False


# ---------------------------------------------------------------------------
# Theme switching
# ---------------------------------------------------------------------------
class TestTheme:
    def test_set_theme_persists(self, window, settings):
        window.set_theme("light")
        assert settings.theme == "light"
        assert settings.path.is_file()
        window.set_theme("dark")
        assert settings.theme == "dark"

    def test_toggle_theme(self, window, qapp):
        initial = window._settings.theme
        expected = "light" if initial == "dark" else "dark"
        window._toggle_theme()
        assert window._settings.theme == expected
        assert qapp.styleSheet()  # stylesheet applied
        window._toggle_theme()
        assert window._settings.theme == initial

    def test_settings_theme_combo_updates_window(self, window, qapp):
        page = window._pages["settings"]
        page.theme_combo.setCurrentText("Light")
        assert window._settings.theme == "light"
        assert qapp.styleSheet()

    def test_invalid_theme_rejected(self, window):
        with pytest.raises(ValueError):
            window.set_theme("neon")


# ---------------------------------------------------------------------------
# Settings service
# ---------------------------------------------------------------------------
class TestSettingsService:
    def test_defaults(self, tmp_path):
        from app.services.settings_service import SettingsService

        svc = SettingsService(tmp_path)
        assert svc.theme == "dark"
        assert svc.output_dir == ""
        assert svc.remember_window is True

    def test_persistence_roundtrip(self, tmp_path):
        from app.services.settings_service import SettingsService

        svc = SettingsService(tmp_path)
        svc.theme = "light"
        svc.output_dir = "D:/out"
        svc.save()

        svc2 = SettingsService(tmp_path)
        assert svc2.theme == "light"
        assert svc2.output_dir == "D:/out"

    def test_corrupt_settings_recovered(self, tmp_path):
        from app.services.settings_service import SettingsService

        (tmp_path / "settings.json").write_text("{not json", encoding="utf-8")
        svc = SettingsService(tmp_path)
        assert svc.theme == "dark"  # defaults restored

    def test_window_geometry_roundtrip(self, tmp_path):
        from app.services.settings_service import SettingsService

        svc = SettingsService(tmp_path)
        svc.window_geometry = "QUJD"
        svc.save()
        assert SettingsService(tmp_path).window_geometry == "QUJD"
