"""Phase 08 tests — PDF compression engine (pikepdf backend)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

pikepdf = pytest.importorskip("pikepdf")
reportlab = pytest.importorskip("reportlab")

from reportlab.lib.pagesizes import letter  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

from app.engines.pdf_engine import (  # noqa: E402
    PDFCompressionSettings,
    PDFEngine,
    PDFPreset,
)
from app.models.pdf import PDFStatus  # noqa: E402


def make_pdf(path: Path, pages: int = 1, text: str = "Nexa test") -> Path:
    c = canvas.Canvas(str(path), pagesize=letter)
    for i in range(pages):
        c.drawString(72, 720, f"{text} page {i + 1}")
        c.showPage()
    c.save()
    return path


@pytest.fixture()
def engine():
    return PDFEngine()


@pytest.fixture()
def pdf_file(tmp_path):
    return make_pdf(tmp_path / "doc.pdf", pages=2)


# ---------------------------------------------------------------------------
# Validation / edge cases
# ---------------------------------------------------------------------------
class TestValidation:
    def test_missing_file(self, engine, tmp_path):
        r = engine.compress_file(tmp_path / "nope.pdf", output_dir=tmp_path / "o")
        assert r.status == PDFStatus.FAILED
        assert r.output_path is None

    def test_invalid_pdf(self, engine, tmp_path):
        p = tmp_path / "fake.pdf"
        p.write_bytes(b"%PDF-1.4 garbage not a real pdf" + b"\x00" * 100)
        r = engine.compress_file(p, output_dir=tmp_path / "o")
        assert r.status in (PDFStatus.FAILED, PDFStatus.INVALID_PDF)
        assert not r.success

    def test_empty_pdf(self, engine, tmp_path):
        p = tmp_path / "empty.pdf"
        p.write_bytes(b"")
        r = engine.compress_file(p, output_dir=tmp_path / "o")
        assert not r.success

    def test_non_pdf_content(self, engine, tmp_path):
        p = tmp_path / "doc.pdf"
        p.write_bytes(b"plain text content")
        r = engine.compress_file(p, output_dir=tmp_path / "o")
        assert not r.success

    def test_encrypted_pdf(self, engine, tmp_path, pdf_file):
        enc = tmp_path / "enc.pdf"
        pdf = pikepdf.open(pdf_file)
        pdf.save(enc, encryption=pikepdf.Encryption(owner="o", user="u"))
        pdf.close()
        r = engine.compress_file(enc, output_dir=tmp_path / "o")
        assert r.status == PDFStatus.PASSWORD_REQUIRED
        assert "password" in r.error_message.lower()


# ---------------------------------------------------------------------------
# Presets & compression
# ---------------------------------------------------------------------------
class TestPresets:
    @pytest.mark.parametrize("preset", list(PDFPreset))
    def test_all_presets_produce_valid_output(
        self, engine, pdf_file, tmp_path, preset
    ):
        r = engine.compress_file(
            pdf_file,
            PDFCompressionSettings(preset=preset),
            tmp_path / "o",
        )
        assert r.success, r.error_message
        assert r.output_path.is_file()
        assert r.page_count == 2
        assert r.validation_ok
        # Output reopens and matches page count.
        with pikepdf.open(r.output_path) as check:
            assert len(check.pages) == 2

    def test_size_calculations(self, engine, pdf_file, tmp_path):
        r = engine.compress_file(pdf_file, output_dir=tmp_path / "o")
        assert r.bytes_saved == r.original_size - r.output_size
        assert r.original_size == pdf_file.stat().st_size
        assert r.output_size == r.output_path.stat().st_size

    def test_no_reduction_reported_honestly(self, engine, tmp_path):
        # Already-minimal PDF: HIGH_QUALITY may not shrink it.
        p = make_pdf(tmp_path / "tiny.pdf", pages=1)
        r = engine.compress_file(
            p,
            PDFCompressionSettings(preset=PDFPreset.HIGH_QUALITY),
            tmp_path / "o",
        )
        assert r.success
        if r.bytes_saved <= 0:
            assert r.status == PDFStatus.NO_REDUCTION

    def test_originals_unchanged(self, engine, pdf_file, tmp_path):
        before = hashlib.sha256(pdf_file.read_bytes()).hexdigest()
        engine.compress_file(pdf_file, output_dir=tmp_path / "o")
        assert hashlib.sha256(pdf_file.read_bytes()).hexdigest() == before


# ---------------------------------------------------------------------------
# Output safety
# ---------------------------------------------------------------------------
class TestOutputSafety:
    def test_no_overwrite(self, engine, pdf_file, tmp_path):
        out = tmp_path / "o"
        r1 = engine.compress_file(pdf_file, output_dir=out)
        first_bytes = r1.output_path.read_bytes()
        r2 = engine.compress_file(pdf_file, output_dir=out)
        assert r2.output_path != r1.output_path
        assert r1.output_path.read_bytes() == first_bytes

    def test_collision_suffix(self, engine, pdf_file, tmp_path):
        out = tmp_path / "o"
        out.mkdir()
        blocker = out / "doc_compressed.pdf"
        blocker.write_bytes(b"occupied")
        r = engine.compress_file(pdf_file, output_dir=out)
        assert r.output_path.name == "doc_compressed_1.pdf"
        assert blocker.read_bytes() == b"occupied"

    def test_temp_cleanup_on_failure(self, engine, tmp_path):
        p = tmp_path / "bad.pdf"
        p.write_bytes(b"%PDF-1.4 broken" + b"\x00" * 50)
        out = tmp_path / "o"
        out.mkdir()
        engine.compress_file(p, output_dir=out)
        leftovers = [x for x in out.iterdir() if x.name.startswith(".nexa_tmp")]
        assert leftovers == []


# ---------------------------------------------------------------------------
# Integrity
# ---------------------------------------------------------------------------
class TestIntegrity:
    def test_page_count_preserved_multipage(self, engine, tmp_path):
        p = make_pdf(tmp_path / "multi.pdf", pages=5)
        r = engine.compress_file(p, output_dir=tmp_path / "o")
        assert r.success
        with pikepdf.open(r.output_path) as check:
            assert len(check.pages) == 5

    def test_page_dimensions_preserved(self, engine, pdf_file, tmp_path):
        r = engine.compress_file(pdf_file, output_dir=tmp_path / "o")
        assert r.success
        with pikepdf.open(pdf_file) as a, pikepdf.open(r.output_path) as b:
            assert float(a.pages[0].MediaBox[2]) == float(b.pages[0].MediaBox[2])

    def test_metadata_removal_custom(self, engine, pdf_file, tmp_path):
        s = PDFCompressionSettings(
            preset=PDFPreset.CUSTOM, remove_metadata=True
        )
        r = engine.compress_file(pdf_file, s, tmp_path / "o")
        assert r.success
        assert any("signature" in w.lower() for w in r.warnings)

    def test_batch_compress_files(self, engine, tmp_path):
        files = [make_pdf(tmp_path / f"d{i}.pdf", pages=1) for i in range(3)]
        results = engine.compress_files(files, output_dir=tmp_path / "o")
        assert len(results) == 3
        assert all(r.success for r in results)
