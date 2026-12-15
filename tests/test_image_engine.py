"""Phase 04 tests — real image compression engine.

Fixtures are generated with Pillow at test time; no external files.
AVIF assertions skip explicitly when the codec is unavailable.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

from app.engines.image_engine import (  # noqa: E402
    CompressionMode,
    ImageCompressionSettings,
    ImageEngine,
)
from app.models.compression import CompressionStatus  # noqa: E402


@pytest.fixture()
def engine():
    return ImageEngine()


@pytest.fixture()
def settings():
    return ImageCompressionSettings()


def make_image(path: Path, fmt: str = "PNG", size=(64, 48), **kwargs):
    """Create a real image file with Pillow."""
    if fmt == "PNG" and kwargs.get("alpha"):
        img = Image.new("RGBA", size, (200, 30, 30, 128))
    else:
        img = Image.new("RGB", size, (200, 30, 30))
    img.save(path, format=fmt)
    return path


def has_codec(fmt: str) -> bool:
    return ImageEngine.codec_available(fmt)


requires_avif = pytest.mark.skipif(
    not has_codec("AVIF"), reason="AVIF codec not available in this Pillow build"
)


# ---------------------------------------------------------------------------
# Codec availability
# ---------------------------------------------------------------------------
class TestCodecAvailability:
    def test_jpeg_webp_png_available(self, engine):
        supported = engine.supported_output_formats()
        assert {"JPEG", "PNG", "WEBP"} <= set(supported)

    def test_avif_reported_explicitly(self, engine):
        # Must report truthfully, not assume.
        assert isinstance(engine.codec_available("AVIF"), bool)


# ---------------------------------------------------------------------------
# Basic compression & conversion
# ---------------------------------------------------------------------------
class TestCompression:
    def test_jpeg_to_jpeg(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert r.output_path is not None and r.output_path.is_file()
        assert r.output_path.suffix == ".jpg"
        assert r.output_format == "JPEG"
        back = Image.open(r.output_path)
        assert back.size == (64, 48)

    def test_png_lossless(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.png", "PNG")
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert r.output_path.suffix == ".png"
        # PNG roundtrip is lossless: pixels identical.
        a = Image.open(src).convert("RGB")
        b = Image.open(r.output_path).convert("RGB")
        assert a.tobytes() == b.tobytes()

    def test_png_to_jpg_conversion(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.png", "PNG")
        settings.output_format = "jpg"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert r.output_format == "JPEG"
        assert Image.open(r.output_path).format == "JPEG"

    def test_jpg_to_webp(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        settings.output_format = "webp"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert Image.open(r.output_path).format == "WEBP"

    def test_png_to_webp(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.png", "PNG")
        settings.output_format = "webp"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert Image.open(r.output_path).format == "WEBP"

    def test_webp_to_png(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.webp", "WEBP")
        settings.output_format = "png"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert Image.open(r.output_path).format == "PNG"

    @requires_avif
    def test_jpeg_to_avif(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        settings.output_format = "avif"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS, r.error_message
        assert r.output_path.suffix == ".avif"
        assert Image.open(r.output_path).format == "AVIF"

    @requires_avif
    def test_avif_input(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.avif", "AVIF")
        settings.output_format = "jpg"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS, r.error_message
        assert r.output_format == "JPEG"

    def test_custom_quality_changes_size(self, engine, tmp_path):
        # Larger noisy image so quality actually matters.
        src = tmp_path / "noise.png"
        img = Image.effect_noise((256, 256), 80).convert("RGB")
        img.save(src, "JPEG", quality=95)
        out = tmp_path / "out"

        low = ImageCompressionSettings(
            mode=CompressionMode.CUSTOM, quality=10, output_format="jpg"
        )
        high = ImageCompressionSettings(
            mode=CompressionMode.CUSTOM, quality=95, output_format="jpg"
        )
        r_low = engine.compress_file(src, low, out)
        r_high = engine.compress_file(src, high, out / "hi")
        assert r_low.status == r_high.status == CompressionStatus.SUCCESS
        assert r_low.output_size < r_high.output_size

    def test_standard_mode_uses_defaults(self, engine, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        r = engine.compress_file(src, ImageCompressionSettings(), tmp_path / "o")
        assert r.status == CompressionStatus.SUCCESS


# ---------------------------------------------------------------------------
# Image integrity
# ---------------------------------------------------------------------------
class TestImageIntegrity:
    def test_dimensions_preserved(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "big.png", "PNG", size=(200, 120))
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert Image.open(r.output_path).size == (200, 120)

    def test_transparency_preserved_png(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "alpha.png", "PNG", alpha=True)
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        out = Image.open(r.output_path)
        assert out.mode == "RGBA"
        assert out.getpixel((0, 0))[3] < 255  # alpha survived

    def test_transparency_preserved_webp(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "alpha.png", "PNG", alpha=True)
        settings.output_format = "webp"
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        out = Image.open(r.output_path)
        assert "A" in out.getbands() or "transparency" in out.info

    def test_transparent_to_jpeg_uses_background(self, engine, tmp_path):
        # Fully transparent pixels must become the chosen background,
        # not silently black.
        src = tmp_path / "alpha.png"
        Image.new("RGBA", (16, 16), (200, 30, 30, 0)).save(src, "PNG")
        settings = ImageCompressionSettings(
            output_format="jpg", background_color="#00FF00"
        )
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        px = Image.open(r.output_path).convert("RGB").getpixel((0, 0))
        assert px[1] > 200 and px[0] < 60 and px[2] < 60

    def test_exif_orientation_applied(self, engine, settings, tmp_path):
        # 2x1 image stored with EXIF orientation 6 (rotate 90 CW) ->
        # displayed as 1x2; after transpose pixels are 1x2.
        img = Image.new("RGB", (20, 10), (255, 0, 0))
        exif = Image.Exif()
        exif[0x0112] = 6  # Orientation: rotate 90 CW
        src = tmp_path / "rot.jpg"
        img.save(src, "JPEG", exif=exif.tobytes())

        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        out = Image.open(r.output_path)
        # Transposed dimensions: 10x20
        assert out.size == (10, 20)
        # Orientation tag must not survive (would double-rotate).
        out_exif = out.getexif()
        assert 0x0112 not in out_exif

    def test_icc_profile_preserved_jpeg(self, engine, settings, tmp_path):
        src = tmp_path / "icc.jpg"
        img = Image.new("RGB", (16, 16), (10, 120, 200))
        img.save(src, "JPEG", icc_profile=b"fake-icc-profile")
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        assert Image.open(r.output_path).info.get("icc_profile") == (
            b"fake-icc-profile"
        )


# ---------------------------------------------------------------------------
# Result calculations
# ---------------------------------------------------------------------------
class TestResultCalculations:
    def test_savings_fields(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.png", "PNG")
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.original_size == src.stat().st_size
        assert r.output_size == r.output_path.stat().st_size
        assert r.bytes_saved == r.original_size - r.output_size
        expected_pct = r.bytes_saved / r.original_size * 100
        assert abs(r.percent_saved - expected_pct) < 0.001

    def test_output_larger_reported_honestly(self, engine, tmp_path):
        # Tiny solid PNG -> JPEG often expands; force it with a 1x1.
        src = tmp_path / "tiny.png"
        Image.new("RGB", (1, 1), (128, 128, 128)).save(src, "PNG")
        settings = ImageCompressionSettings(output_format="jpg", mode=CompressionMode.CUSTOM, quality=100)
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.SUCCESS
        # Whatever the sign, math must be consistent.
        assert r.bytes_saved == r.original_size - r.output_size
        assert r.percent_saved == pytest.approx(
            r.bytes_saved / r.original_size * 100
        )

    def test_missing_file_fails(self, engine, settings, tmp_path):
        r = engine.compress_file(tmp_path / "nope.jpg", settings)
        assert r.status == CompressionStatus.FAILED
        assert r.error_message
        assert r.output_path is None

    def test_corrupt_image_fails(self, engine, settings, tmp_path):
        src = tmp_path / "bad.jpg"
        src.write_bytes(b"\xff\xd8\xff" + b"\x00" * 100)  # bad JPEG body
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.FAILED
        assert r.output_path is None or not r.output_path.exists()

    def test_unsupported_input_fails(self, engine, settings, tmp_path):
        src = tmp_path / "anim.gif"
        Image.new("P", (10, 10)).save(src, "GIF")
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.status == CompressionStatus.FAILED
        assert "Unsupported" in r.error_message

    def test_duration_recorded(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        r = engine.compress_file(src, settings, tmp_path / "out")
        assert r.duration_seconds >= 0


# ---------------------------------------------------------------------------
# Output safety
# ---------------------------------------------------------------------------
class TestOutputSafety:
    def test_original_never_modified(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        before = src.read_bytes()
        engine.compress_file(src, settings, tmp_path / "out")
        assert src.read_bytes() == before

    def test_no_overwrite_existing_output(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        out = tmp_path / "out"
        out.mkdir()
        existing = out / "a_compressed.jpg"
        existing.write_bytes(b"PRE-EXISTING")
        r = engine.compress_file(src, settings, out)
        assert r.status == CompressionStatus.SUCCESS
        assert r.output_path.name == "a_compressed_1.jpg"
        assert existing.read_bytes() == b"PRE-EXISTING"

    def test_source_output_collision_impossible(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        # Output dir == source dir; name must differ from source.
        r = engine.compress_file(src, settings, tmp_path)
        assert r.status == CompressionStatus.SUCCESS
        assert r.output_path != src
        assert r.output_path.name != src.name

    def test_temp_file_cleaned_on_failure(self, engine, settings, tmp_path, monkeypatch):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        out = tmp_path / "out"

        def boom(*a, **k):
            raise RuntimeError("encoder exploded")

        monkeypatch.setattr(Image.Image, "save", boom)
        r = engine.compress_file(src, settings, out)
        assert r.status == CompressionStatus.FAILED
        leftovers = [p for p in out.iterdir() if p.name.startswith(".nexa_tmp")]
        assert leftovers == []

    def test_output_dir_created(self, engine, settings, tmp_path):
        src = make_image(tmp_path / "a.jpg", "JPEG")
        deep = tmp_path / "x" / "y" / "z"
        r = engine.compress_file(src, settings, deep)
        assert r.status == CompressionStatus.SUCCESS
        assert deep.is_dir()


# ---------------------------------------------------------------------------
# Batch API
# ---------------------------------------------------------------------------
class TestBatch:
    def test_compress_images_sequential(self, engine, settings, tmp_path):
        files = [
            make_image(tmp_path / f"{n}.jpg", "JPEG") for n in "abc"
        ]
        progress = []
        results = engine.compress_images(
            files, settings, tmp_path / "out",
            progress_cb=lambda d, t, n: progress.append((d, t, n)),
        )
        assert len(results) == 3
        assert all(r.success for r in results)
        assert len(progress) == 3

    def test_batch_continues_after_failure(self, engine, settings, tmp_path):
        good = make_image(tmp_path / "good.jpg", "JPEG")
        bad = tmp_path / "bad.jpg"
        bad.write_bytes(b"not an image")
        results = engine.compress_images(
            [bad, good], settings, tmp_path / "out"
        )
        assert results[0].status == CompressionStatus.FAILED
        assert results[1].status == CompressionStatus.SUCCESS
