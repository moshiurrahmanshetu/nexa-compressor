"""Phase 05 tests — Smart Target File Size compression.

Deterministic synthetic fixtures; algorithm correctness is tested
separately from specific compression-ratio expectations.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

pytest.importorskip("PIL")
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


def photo_like(path: Path, size=(400, 300), fmt="JPEG", quality=92):
    """Smooth gradient+shapes image — compresses predictably."""
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(size[1]):
        for x in range(size[0]):
            px[x, y] = (x % 256, y % 256, (x + y) % 256)
    img.save(path, fmt, quality=quality) if fmt == "JPEG" else img.save(path, fmt)
    return path


def noise_image(path: Path, size=(300, 300), fmt="JPEG"):
    img = Image.effect_noise(size, 80).convert("RGB")
    img.save(path, fmt, quality=95) if fmt == "JPEG" else img.save(path, fmt)
    return path


def target_settings(kb=100, unit="KB", **kw):
    return ImageCompressionSettings(
        mode=CompressionMode.TARGET_SIZE,
        target_size_value=kb,
        target_size_unit=unit,
        output_format=kw.pop("output_format", "jpg"),
        **kw,
    )


# ---------------------------------------------------------------------------
# Settings validation
# ---------------------------------------------------------------------------
class TestSettingsValidation:
    @pytest.mark.parametrize("value", [0, -5, -0.1])
    def test_nonpositive_target_rejected(self, value):
        s = ImageCompressionSettings(
            mode=CompressionMode.TARGET_SIZE,
            target_size_value=value,
        )
        assert s.validate() is not None

    def test_valid_target_accepted(self):
        s = ImageCompressionSettings(
            mode=CompressionMode.TARGET_SIZE, target_size_value=120
        )
        assert s.validate() is None
        assert s.target_size_bytes == 120 * 1024

    def test_mb_unit(self):
        s = ImageCompressionSettings(
            mode=CompressionMode.TARGET_SIZE,
            target_size_value=2,
            target_size_unit="MB",
        )
        assert s.target_size_bytes == 2 * 1024 * 1024

    def test_bad_unit_rejected(self):
        s = ImageCompressionSettings(
            mode=CompressionMode.TARGET_SIZE,
            target_size_unit="GB",
        )
        assert s.validate() is not None

    def test_min_gt_max_rejected(self):
        s = ImageCompressionSettings(
            mode=CompressionMode.TARGET_SIZE, min_quality=80, max_quality=20
        )
        assert s.validate() is not None

    def test_engine_rejects_invalid_target(self, engine, tmp_path):
        src = photo_like(tmp_path / "a.jpg")
        s = ImageCompressionSettings(
            mode=CompressionMode.TARGET_SIZE, target_size_value=0
        )
        r = engine.compress_to_target_size(src, s, tmp_path / "o")
        assert r.status == CompressionStatus.FAILED
        assert r.output_path is None


# ---------------------------------------------------------------------------
# JPEG target search
# ---------------------------------------------------------------------------
class TestJpegTarget:
    def test_achievable_target(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg", size=(400, 300))
        original = src.stat().st_size
        # Generous target: ~60% of original — achievable at moderate q.
        target_kb = int(original * 0.6 / 1024) + 1
        r = engine.compress_to_target_size(src, target_settings(target_kb), tmp_path / "o")
        assert r.status in (CompressionStatus.SUCCESS, CompressionStatus.BEST_POSSIBLE)
        if r.status == CompressionStatus.SUCCESS:
            assert r.target_achieved is True
            assert r.output_size <= r.target_size_bytes
            assert r.output_path.stat().st_size == r.output_size
            assert r.final_quality is not None
            assert 1 <= r.attempts <= 10
        assert r.width == 400 and r.height == 300

    def test_impossible_target_best_possible(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg", size=(500, 500))
        r = engine.compress_to_target_size(
            src, target_settings(5, min_quality=10, max_quality=30), tmp_path / "o"
        )
        assert r.status == CompressionStatus.BEST_POSSIBLE
        assert r.target_achieved is False
        assert r.output_size > r.target_size_bytes
        assert "not reachable" in r.explanation.lower() or "best" in r.explanation.lower()

    def test_already_met(self, engine, tmp_path):
        src = photo_like(tmp_path / "small.jpg", size=(64, 64))
        size = src.stat().st_size
        r = engine.compress_to_target_size(
            src, target_settings(kb=max(1, size // 1024 + 1)), tmp_path / "o"
        )
        assert r.status == CompressionStatus.ALREADY_MET
        assert r.attempts == 0
        assert r.target_achieved is True
        # Same-format output is a copy: identical bytes.
        assert r.output_path.read_bytes() == src.read_bytes()

    def test_highest_quality_selected(self, engine, tmp_path):
        """When even max quality fits, the ceiling probe wins in 1 attempt."""
        src = photo_like(tmp_path / "p.jpg", size=(200, 200))
        original = src.stat().st_size
        # Target between the q=90 output (~87% of orig) and the original.
        s = target_settings(
            kb=(original * 0.95) / 1024, max_quality=90, min_quality=10
        )
        r = engine.compress_to_target_size(src, s, tmp_path / "o")
        assert r.status == CompressionStatus.SUCCESS
        assert r.final_quality == 90
        assert r.attempts == 1

    def test_attempt_budget_respected(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg", size=(400, 400))
        r = engine.compress_to_target_size(
            src,
            target_settings(30, max_attempts=4, min_quality=5, max_quality=95),
            tmp_path / "o",
        )
        assert r.attempts <= 4

    def test_originals_unchanged(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg")
        before = hashlib.sha256(src.read_bytes()).hexdigest()
        engine.compress_to_target_size(src, target_settings(80), tmp_path / "o")
        assert hashlib.sha256(src.read_bytes()).hexdigest() == before

    def test_dimensions_preserved(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg", size=(333, 222))
        r = engine.compress_to_target_size(src, target_settings(60), tmp_path / "o")
        assert r.status != CompressionStatus.FAILED
        out = Image.open(r.output_path)
        assert out.size == (333, 222)


# ---------------------------------------------------------------------------
# WebP / AVIF
# ---------------------------------------------------------------------------
class TestWebPAvifTarget:
    def test_webp_target(self, engine, tmp_path):
        src = tmp_path / "p.webp"
        Image.effect_noise((500, 500), 70).convert("RGB").save(
            src, "WEBP", quality=95
        )
        r = engine.compress_to_target_size(
            src, target_settings(60, output_format="webp"), tmp_path / "o"
        )
        assert r.status != CompressionStatus.FAILED
        assert r.output_path.suffix == ".webp"
        assert r.attempts >= 1

    @pytest.mark.skipif(
        not ImageEngine.codec_available("AVIF"),
        reason="AVIF codec unavailable",
    )
    def test_avif_target(self, engine, tmp_path):
        src = tmp_path / "p.jpg"
        noise_image(src, size=(400, 400))
        r = engine.compress_to_target_size(
            src, target_settings(50, output_format="avif"), tmp_path / "o"
        )
        assert r.status != CompressionStatus.FAILED
        assert r.output_path.suffix == ".avif"
        assert r.attempts >= 1


# ---------------------------------------------------------------------------
# PNG lossless path
# ---------------------------------------------------------------------------
class TestPngTarget:
    def test_png_achievable(self, engine, tmp_path):
        # Smooth gradient: lossless optimization saves ~70%, so a target at
        # ~50% of the original is achievable without any quality loss.
        img = Image.new("RGB", (800, 600))
        px = img.load()
        for y in range(600):
            for x in range(800):
                px[x, y] = (x % 256, y % 256, (x + y) % 256)
        src = tmp_path / "g.png"
        img.save(src, "PNG")
        original = src.stat().st_size
        r = engine.compress_to_target_size(
            src,
            target_settings(
                kb=(original * 0.5) / 1024, output_format="png"
            ),
            tmp_path / "o",
        )
        assert r.status == CompressionStatus.SUCCESS
        assert r.target_achieved is True
        assert r.output_path.suffix == ".png"
        assert r.output_size <= r.target_size_bytes

    def test_png_impossible_no_conversion(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.png", size=(400, 400), fmt="PNG")
        r = engine.compress_to_target_size(
            src, target_settings(20, output_format="png"), tmp_path / "o"
        )
        assert r.status == CompressionStatus.BEST_POSSIBLE
        assert r.target_achieved is False
        # Never silently converted to JPEG.
        assert r.output_path.suffix == ".png"
        assert "lossless" in r.explanation.lower() or "webp" in r.explanation.lower() or "jpeg" in r.explanation.lower()

    def test_png_transparency_preserved(self, engine, tmp_path):
        src = tmp_path / "a.png"
        Image.new("RGBA", (50, 50), (255, 0, 0, 100)).save(src, "PNG")
        r = engine.compress_to_target_size(
            src, target_settings(500, output_format="png"), tmp_path / "o"
        )
        assert r.status != CompressionStatus.FAILED
        out = Image.open(r.output_path)
        assert "A" in out.getbands()


# ---------------------------------------------------------------------------
# Edge cases & safety
# ---------------------------------------------------------------------------
class TestEdgeCases:
    def test_missing_file(self, engine, tmp_path):
        r = engine.compress_to_target_size(
            tmp_path / "nope.jpg", target_settings(100), tmp_path / "o"
        )
        assert r.status == CompressionStatus.FAILED

    def test_corrupt_file(self, engine, tmp_path):
        src = tmp_path / "bad.jpg"
        src.write_bytes(b"\xff\xd8\xff" + b"\x00" * 50)
        r = engine.compress_to_target_size(src, target_settings(100), tmp_path / "o")
        assert r.status == CompressionStatus.FAILED

    def test_no_false_success(self, engine, tmp_path):
        """BEST_POSSIBLE must never claim target achieved."""
        src = noise_image(tmp_path / "n.jpg", size=(500, 500))
        r = engine.compress_to_target_size(
            src, target_settings(1, min_quality=90, max_quality=95), tmp_path / "o"
        )
        if r.status == CompressionStatus.BEST_POSSIBLE:
            assert r.target_achieved is False
            assert r.output_size > r.target_size_bytes

    def test_output_never_overwritten(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg", size=(200, 200))
        out = tmp_path / "o"
        out.mkdir()
        first = engine.compress_to_target_size(src, target_settings(90), out)
        assert first.status != CompressionStatus.FAILED
        # Pre-create a file at the would-be name, then run again.
        blocker = out / f"{src.stem}_compressed.jpg"
        # first output may already occupy it; just verify rerun doesn't clobber
        snapshot = {p.name: p.read_bytes() for p in out.iterdir()}
        second = engine.compress_to_target_size(src, target_settings(90), out)
        assert second.status != CompressionStatus.FAILED
        for name, data in snapshot.items():
            assert (out / name).read_bytes() == data

    def test_attempt_callback_fires(self, engine, tmp_path):
        src = noise_image(tmp_path / "n.jpg", size=(300, 300))
        calls = []
        engine.compress_to_target_size(
            src,
            target_settings(50),
            tmp_path / "o",
            attempt_cb=lambda a, q, s: calls.append((a, q, s)),
        )
        assert len(calls) >= 1
        assert all(isinstance(s, int) and s > 0 for _, _, s in calls)
