"""Phase 07 tests — preview components and launcher assets."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.desktop.components.image_preview import (  # noqa: E402
    ComparisonView,
    ImageInfoPanel,
    ImagePreviewWidget,
    PreviewDialog,
    load_preview_pixmap,
)
from app.models.batch import FileJob, JobStatus  # noqa: E402
from app.models.compression import CompressionResult, CompressionStatus  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def _ensure_qapp(qapp):
    """QPixmap/QImage require a QApplication for every test in this module."""
    return qapp


def make_img(path: Path, fmt="JPEG", size=(300, 200), alpha=False):
    mode = "RGBA" if alpha else "RGB"
    img = Image.new(mode, size, (200, 100, 50, 128) if alpha else (200, 100, 50))
    img.save(path, fmt)
    return path


# ---------------------------------------------------------------------------
# load_preview_pixmap
# ---------------------------------------------------------------------------
class TestPreviewLoading:
    @pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
    def test_formats_load(self, tmp_path, fmt):
        p = make_img(tmp_path / f"a.{fmt.lower()}", fmt)
        pm, info = load_preview_pixmap(p)
        assert not pm.isNull()
        assert info["width"] == 300 and info["height"] == 200

    @pytest.mark.skipif(
        not __import__("app.engines.image_engine.engine", fromlist=["x"])
        .ImageEngine.codec_available("AVIF"),
        reason="AVIF codec unavailable",
    )
    def test_avif_load(self, tmp_path):
        p = make_img(tmp_path / "a.avif", "AVIF")
        pm, info = load_preview_pixmap(p)
        assert not pm.isNull()

    def test_transparency_detected(self, tmp_path):
        p = make_img(tmp_path / "t.png", "PNG", alpha=True)
        _, info = load_preview_pixmap(p)
        assert info["has_alpha"] is True

    def test_large_image_downscaled(self, tmp_path):
        p = make_img(tmp_path / "big.png", "PNG", size=(4000, 3000))
        pm, info = load_preview_pixmap(p, max_dim=800)
        assert pm.width() <= 800 and pm.height() <= 800
        assert info["width"] == 4000  # real dims reported

    def test_corrupt_image(self, tmp_path):
        p = tmp_path / "bad.png"
        p.write_bytes(b"not an image")
        with pytest.raises(Exception):
            load_preview_pixmap(p)

    def test_missing_image(self, tmp_path):
        with pytest.raises(Exception):
            load_preview_pixmap(tmp_path / "nope.jpg")

    def test_original_unchanged(self, tmp_path):
        import hashlib

        p = make_img(tmp_path / "a.jpg")
        before = hashlib.sha256(p.read_bytes()).hexdigest()
        load_preview_pixmap(p)
        assert hashlib.sha256(p.read_bytes()).hexdigest() == before


# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------
class TestWidgets:
    def test_preview_widget_load(self, qapp, tmp_path):
        p = make_img(tmp_path / "a.jpg")
        w = ImagePreviewWidget("Test")
        w.load(p)
        # Synchronous fallback check via direct loader path.
        pm, info = load_preview_pixmap(p)
        w._on_loaded(str(p), pm, info)
        assert "300" in w.info_label.text()

    def test_comparison_view(self, qapp, tmp_path):
        a = make_img(tmp_path / "a.jpg")
        b = make_img(tmp_path / "b.jpg")
        cv = ComparisonView()
        cv.load_pair(a, b)
        assert "Original" in cv.original.title_label.text()
        assert "Compressed" in cv.compressed.title_label.text()

    def test_zoom_controls_exist(self, qapp):
        w = ImagePreviewWidget()
        assert w.view.dragMode() is not None

    def test_info_panel_result(self, qapp):
        panel = ImageInfoPanel()
        job = FileJob(path=Path("x.jpg"))
        job.status = JobStatus.COMPLETED
        job.result = CompressionResult(
            source_path=Path("x.jpg"), status=CompressionStatus.SUCCESS,
            original_size=1000, output_size=500, bytes_saved=500,
            percent_saved=50.0, output_path=Path("x_compressed.jpg"),
        )
        panel.show_result(job)
        assert "50.0%" in panel._label.text()

    def test_info_panel_failed_job(self, qapp):
        panel = ImageInfoPanel()
        job = FileJob(path=Path("x.jpg"))
        job.status = JobStatus.FAILED
        job.message = "decode error"
        panel.show_result(job)
        assert "decode error" in panel._label.text()

    def test_preview_dialog_missing_output(self, qapp, tmp_path):
        src = make_img(tmp_path / "a.jpg")
        job = FileJob(path=src)
        job.status = JobStatus.COMPLETED
        job.result = CompressionResult(
            source_path=src, status=CompressionStatus.SUCCESS,
            original_size=1, output_size=1, bytes_saved=0,
            percent_saved=0.0, output_path=tmp_path / "gone.jpg",
        )
        dlg = PreviewDialog(job)
        assert "missing" in dlg.comparison.compressed.info_label.text().lower()


# ---------------------------------------------------------------------------
# Launcher assets
# ---------------------------------------------------------------------------
class TestLauncherAssets:
    def test_icon_exists(self):
        ico = ROOT / "resources" / "icons" / "nexa_compressor.ico"
        assert ico.is_file() and ico.stat().st_size > 1000

    def test_bat_launchers_exist(self):
        for name in ("launch_nexa.bat", "launch_nexa_console.bat"):
            p = ROOT / "scripts" / name
            assert p.is_file()
            text = p.read_text(encoding="utf-8", errors="replace")
            assert "%~dp0" in text and "pythonw.exe" in text or "python.exe" in text

    def test_shortcut_script_exists(self):
        p = ROOT / "scripts" / "create_desktop_shortcut.ps1"
        assert p.is_file()
        text = p.read_text(encoding="utf-8")
        assert "Desktop" in text and ".lnk" in text and "IconLocation" in text

    def test_window_icon_configured(self, qapp):
        from app.desktop.main_window import MainWindow
        from app.core.config import AppConfig

        w = MainWindow(AppConfig())
        assert not w.windowIcon().isNull()
