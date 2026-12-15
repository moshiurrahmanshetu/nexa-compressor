"""Pillow-based image compression engine.

Pure Python — no Qt imports. Compresses JPG/JPEG, PNG, WebP and AVIF in
both directions (including cross-format conversion) while preserving
dimensions, transparency (where the format supports it), EXIF orientation
and ICC profiles where practical.

Output safety: originals are never touched; output is written to a unique
temporary file, validated, then atomically moved to a non-colliding name.
"""

from __future__ import annotations

import io
import os
import time
import uuid
from pathlib import Path

from PIL import Image, ImageOps

from app.models.compression import CompressionResult, CompressionStatus
from app.engines.image_engine.settings import (
    CANONICAL_FORMATS,
    OUTPUT_EXTENSIONS,
    ImageCompressionSettings,
    canonical_format,
)

# Pillow decompression-bomb protection stays at Pillow defaults; we catch
# the resulting errors and report them as normal failures.


class ImageEngine:
    """Compresses/convert images one file at a time (sequential)."""

    # ------------------------------------------------------------------
    # Codec availability
    # ------------------------------------------------------------------
    @staticmethod
    def supported_input_formats() -> list[str]:
        """Canonical formats Pillow can decode."""
        Image.init()  # populate the plugin registry (Pillow >= 12)
        return [fmt for fmt in CANONICAL_FORMATS if fmt in Image.OPEN]

    @staticmethod
    def supported_output_formats() -> list[str]:
        """Canonical formats Pillow can encode."""
        Image.init()
        return [fmt for fmt in CANONICAL_FORMATS if fmt in Image.SAVE]

    @classmethod
    def codec_available(cls, canonical_format_name: str) -> bool:
        return canonical_format_name in cls.supported_output_formats()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def compress_file(
        self,
        source: str | os.PathLike,
        settings: ImageCompressionSettings,
        output_dir: str | os.PathLike | None = None,
    ) -> CompressionResult:
        """Compress one image. Always returns a result; never raises."""
        started = time.perf_counter()
        src = Path(source)
        result = CompressionResult(
            source_path=src,
            source_format="",
            output_format="",
        )
        tmp_path: Path | None = None

        try:
            # --- Input checks -----------------------------------------
            if not src.is_file():
                return self._fail(result, started, "File not found or not a file.")
            original_size = src.stat().st_size
            result.original_size = original_size

            out_dir = Path(output_dir) if output_dir else (
                settings.output_dir or src.parent
            )
            out_dir.mkdir(parents=True, exist_ok=True)

            # --- Decode ------------------------------------------------
            with Image.open(src) as opened:
                opened.load()
                img = ImageOps.exif_transpose(opened)
                pil_format = opened.format or ""
                icc_profile = opened.info.get("icc_profile")
                had_transparency = self._has_alpha(img)

            source_format = canonical_format(pil_format) or canonical_format(
                src.suffix.lstrip(".")
            )
            if source_format is None:
                return self._fail(
                    result, started,
                    f"Unsupported input format '{pil_format or src.suffix}'.",
                )
            result.source_format = source_format

            # --- Resolve output format ----------------------------------
            out_format = settings.effective_output_format(source_format)
            if out_format is None:
                return self._fail(
                    result, started,
                    f"Cannot determine output format for '{src.name}'.",
                )
            if out_format not in CANONICAL_FORMATS or not self.codec_available(
                out_format
            ):
                return self._fail(
                    result, started,
                    f"{out_format} encoder is not available in this build.",
                )
            result.output_format = out_format

            # --- Prepare pixel data --------------------------------------
            img = self._prepare_for_output(
                img, out_format, settings, had_transparency
            )

            # --- Choose a safe, non-colliding destination -----------------
            dest = self._unique_destination(src, out_dir, out_format)
            result.output_path = dest

            # --- Encode to temp, validate, move ---------------------------
            tmp_path = dest.with_name(
                f".nexa_tmp_{uuid.uuid4().hex}{dest.suffix}"
            )
            save_kwargs = self._save_kwargs(
                img, out_format, settings, icc_profile
            )
            img.save(tmp_path, format=out_format, **save_kwargs)

            if not tmp_path.is_file() or tmp_path.stat().st_size == 0:
                raise RuntimeError("Encoder produced an empty output file.")

            os.replace(tmp_path, dest)
            tmp_path = None  # moved successfully

            output_size = dest.stat().st_size
            result.output_size = output_size
            result.bytes_saved = original_size - output_size
            result.percent_saved = (
                result.bytes_saved / original_size * 100
                if original_size
                else 0.0
            )
            result.status = CompressionStatus.SUCCESS
            return result

        except Image.DecompressionBombError:
            return self._fail(
                result, started,
                "Image exceeds safe pixel limits (decompression bomb protection).",
            )
        except Exception as exc:  # noqa: BLE001 — report, never crash
            return self._fail(result, started, str(exc) or exc.__class__.__name__)
        finally:
            result.duration_seconds = time.perf_counter() - started
            if tmp_path is not None:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def compress_to_target_size(
        self,
        source: str | os.PathLike,
        settings: ImageCompressionSettings,
        output_dir: str | os.PathLike | None = None,
        attempt_cb=None,
    ) -> CompressionResult:
        """Compress one image trying to hit ``settings.target_size_bytes``.

        Lossy formats (JPEG/WebP/AVIF) use a bounded binary search over
        quality, always encoding candidates from the same decoded original.
        PNG is encoded once with maximum lossless optimization — if it
        cannot reach the target the result is honestly reported as
        ``BEST_POSSIBLE`` (never silently converted).

        ``attempt_cb(attempt, quality, size_bytes)`` is invoked per encode.
        """
        started = time.perf_counter()
        src = Path(source)
        result = CompressionResult(source_path=src)

        error = settings.validate()
        if error:
            return self._fail(result, started, error)

        tmp_path: Path | None = None
        try:
            if not src.is_file():
                return self._fail(result, started, "File not found or not a file.")
            original_size = src.stat().st_size
            result.original_size = original_size
            result.target_size_bytes = settings.target_size_bytes

            out_dir = Path(output_dir) if output_dir else (
                settings.output_dir or src.parent
            )
            out_dir.mkdir(parents=True, exist_ok=True)

            # --- Decode once -------------------------------------------
            with Image.open(src) as opened:
                opened.load()
                img = ImageOps.exif_transpose(opened)
                pil_format = opened.format or ""
                icc_profile = opened.info.get("icc_profile")
                had_transparency = self._has_alpha(img)

            source_format = canonical_format(pil_format) or canonical_format(
                src.suffix.lstrip(".")
            )
            if source_format is None:
                return self._fail(
                    result, started,
                    f"Unsupported input format '{pil_format or src.suffix}'.",
                )
            result.source_format = source_format
            result.width, result.height = img.size

            out_format = settings.effective_output_format(source_format)
            if out_format is None or out_format not in CANONICAL_FORMATS:
                return self._fail(result, started, "Cannot resolve output format.")
            if not self.codec_available(out_format):
                return self._fail(
                    result, started,
                    f"{out_format} encoder is not available in this build.",
                )
            result.output_format = out_format

            img = self._prepare_for_output(
                img, out_format, settings, had_transparency
            )
            dest = self._unique_destination(src, out_dir, out_format)
            result.output_path = dest
            target = settings.target_size_bytes

            # --- Already-met shortcut ------------------------------------
            if original_size <= target:
                result.attempts = 0
                if out_format == source_format:
                    # Same format: copy bytes — lossless, zero quality loss.
                    self._atomic_write_bytes(src.read_bytes(), dest)
                else:
                    data = self._encode_bytes(
                        img, out_format, settings, icc_profile,
                        quality=settings.effective_quality(out_format) or 85,
                    )
                    self._atomic_write_bytes(data, dest)
                output_size = dest.stat().st_size
                result.output_size = output_size
                result.bytes_saved = original_size - output_size
                result.percent_saved = (
                    result.bytes_saved / original_size * 100
                    if original_size else 0.0
                )
                result.status = CompressionStatus.ALREADY_MET
                result.target_achieved = output_size <= target
                result.explanation = (
                    "Original file already meets the target size; "
                    "no quality reduction was applied."
                )
                return self._complete_result(result, dest, started)

            # --- PNG: single lossless attempt -----------------------------
            if out_format == "PNG":
                data = self._encode_bytes(
                    img, out_format, settings, icc_profile, quality=None
                )
                result.attempts = 1
                if attempt_cb:
                    attempt_cb(1, None, len(data))
                size = len(data)
                achieved = size <= target
                self._atomic_write_bytes(data, dest)
                result.status = (
                    CompressionStatus.SUCCESS if achieved
                    else CompressionStatus.BEST_POSSIBLE
                )
                result.target_achieved = achieved
                result.explanation = (
                    "Lossless PNG optimization reached the target."
                    if achieved else
                    "Lossless PNG cannot reach the target without "
                    "conversion; best lossless result saved. "
                    "Consider WebP or JPEG output for a smaller file."
                )
                return self._complete_result(result, dest, started)

            # --- Lossy binary search over quality -------------------------
            best: tuple[int, bytes] | None = None   # meets target, max q
            smallest: tuple[int, bytes] | None = None  # smallest seen
            lo, hi = settings.min_quality, settings.max_quality
            attempt = 0

            def encode(q: int) -> tuple[int, bytes]:
                nonlocal attempt
                attempt += 1
                data = self._encode_bytes(
                    img, out_format, settings, icc_profile, quality=q
                )
                if attempt_cb:
                    attempt_cb(attempt, q, len(data))
                return q, data

            # Probe the ceiling first — if even max quality fits, done.
            q, data = encode(hi)
            size = len(data)
            if size <= target:
                best = (q, data)
            else:
                smallest = (q, data)
                while lo <= hi and attempt < settings.max_attempts:
                    mid = (lo + hi) // 2
                    q, data = encode(mid)
                    size = len(data)
                    if size < (smallest[1].__len__() if smallest else 1 << 62):
                        smallest = (q, data)
                    if size <= target:
                        best = (q, data)
                        lo = mid + 1
                    else:
                        hi = mid - 1

            result.attempts = attempt
            if best is not None:
                q, data = best
                result.final_quality = q
                self._atomic_write_bytes(data, dest)
                result.status = CompressionStatus.SUCCESS
                result.target_achieved = True
                result.explanation = (
                    f"Target reached at quality {q} "
                    f"({attempt} attempt(s))."
                )
            else:
                # Best possible = smallest output seen (lowest quality).
                q, data = smallest if smallest else (settings.min_quality, b"")
                if not data:
                    q, data = encode(settings.min_quality)
                    result.attempts = attempt
                result.final_quality = q
                self._atomic_write_bytes(data, dest)
                result.status = CompressionStatus.BEST_POSSIBLE
                result.target_achieved = False
                result.explanation = (
                    f"Target not reachable within quality "
                    f"{settings.min_quality}–{settings.max_quality}; "
                    f"best result saved at quality {q}."
                )
            return self._complete_result(result, dest, started)

        except Image.DecompressionBombError:
            return self._fail(
                result, started,
                "Image exceeds safe pixel limits (decompression bomb protection).",
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(result, started, str(exc) or exc.__class__.__name__)
        finally:
            result.duration_seconds = time.perf_counter() - started
            if tmp_path is not None:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def compress_images(
        self,
        sources: list[str | os.PathLike],
        settings: ImageCompressionSettings,
        output_dir: str | os.PathLike | None = None,
        progress_cb=None,
    ) -> list[CompressionResult]:
        """Compress files sequentially, reporting progress per file."""
        results: list[CompressionResult] = []
        total = len(sources)
        for index, src in enumerate(sources):
            if progress_cb is not None:
                progress_cb(index, total, Path(src).name)
            results.append(self.compress_file(src, settings, output_dir))
        return results

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    @staticmethod
    def _fail(result, started, message: str) -> CompressionResult:
        result.status = CompressionStatus.FAILED
        result.error_message = message
        result.duration_seconds = time.perf_counter() - started
        return result

    @staticmethod
    def _complete_result(
        result: CompressionResult, dest: Path, started: float
    ) -> CompressionResult:
        """Fill size/savings fields from the written output file."""
        output_size = dest.stat().st_size
        result.output_size = output_size
        result.bytes_saved = result.original_size - output_size
        result.percent_saved = (
            result.bytes_saved / result.original_size * 100
            if result.original_size
            else 0.0
        )
        result.duration_seconds = time.perf_counter() - started
        return result

    def _encode_bytes(
        self,
        img: Image.Image,
        out_format: str,
        settings: ImageCompressionSettings,
        icc_profile: bytes | None,
        quality: int | None,
    ) -> bytes:
        """Encode ``img`` to in-memory bytes for size measurement."""
        buf = io.BytesIO()
        kwargs = self._save_kwargs(
            img, out_format, settings, icc_profile, quality_override=quality
        )
        img.save(buf, format=out_format, **kwargs)
        return buf.getvalue()

    @staticmethod
    def _atomic_write_bytes(data: bytes, dest: Path) -> None:
        """Write bytes via temp file + atomic move; cleans up on failure."""
        tmp = dest.with_name(f".nexa_tmp_{uuid.uuid4().hex}{dest.suffix}")
        try:
            tmp.write_bytes(data)
            if tmp.stat().st_size == 0:
                raise RuntimeError("Encoder produced an empty output file.")
            os.replace(tmp, dest)
        except Exception:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    @staticmethod
    def _has_alpha(img: Image.Image) -> bool:
        if img.mode in ("RGBA", "LA", "PA"):
            return True
        return "transparency" in img.info

    @staticmethod
    def _prepare_for_output(
        img: Image.Image,
        out_format: str,
        settings: ImageCompressionSettings,
        had_transparency: bool,
    ) -> Image.Image:
        """Convert modes so the encoder gets suitable pixel data."""
        if out_format == "JPEG":
            if had_transparency or img.mode not in ("L", "RGB", "CMYK"):
                # Flatten alpha onto the configured background — never
                # silently produce black transparent regions.
                rgba = img.convert("RGBA")
                background = Image.new("RGB", img.size, settings.background_color)
                background.paste(rgba, mask=rgba.split()[-1])
                return background
            if img.mode not in ("L", "RGB", "CMYK"):
                return img.convert("RGB")
            return img

        if out_format in ("PNG", "WEBP", "AVIF"):
            # Preserve alpha: palette+transparency -> RGBA; keep existing
            # alpha modes; opaque palette stays as-is for size.
            if had_transparency and img.mode == "P":
                img = img.convert("RGBA")
            elif img.mode == "P" and "transparency" not in img.info:
                return img
            elif img.mode == "CMYK":
                # None of these encoders accept CMYK.
                return img.convert("RGB")
            if img.mode not in ("1", "L", "LA", "I", "I;16", "RGB", "RGBA"):
                return img.convert("RGBA" if had_transparency else "RGB")
            return img

        return img

    @staticmethod
    def _save_kwargs(
        img: Image.Image,
        out_format: str,
        settings: ImageCompressionSettings,
        icc_profile: bytes | None,
        quality_override: int | None = None,
    ) -> dict:
        kwargs: dict = {}
        quality = (
            quality_override
            if quality_override is not None
            else settings.effective_quality(out_format)
        )

        if out_format == "JPEG":
            kwargs["quality"] = quality if quality is not None else 85
            kwargs["optimize"] = True
            exif = _orientation_free_exif(img)
            if exif:
                kwargs["exif"] = exif
            if icc_profile:
                kwargs["icc_profile"] = icc_profile
        elif out_format == "PNG":
            kwargs["optimize"] = True
            kwargs["compress_level"] = settings.png_compress_level()
            if icc_profile:
                kwargs["icc_profile"] = icc_profile
        elif out_format == "WEBP":
            kwargs["quality"] = quality if quality is not None else 85
            if icc_profile:
                kwargs["icc_profile"] = icc_profile
        elif out_format == "AVIF":
            kwargs["quality"] = quality if quality is not None else 65
        return kwargs

    @staticmethod
    def _unique_destination(
        src: Path, out_dir: Path, out_format: str
    ) -> Path:
        """Pick ``<stem>_compressed<ext>`` (or ``_compressed_N``) that does
        not exist yet and can never equal the source path."""
        ext = OUTPUT_EXTENSIONS[out_format]
        src_resolved = src.resolve()
        candidate = out_dir / f"{src.stem}_compressed{ext}"
        counter = 1
        while candidate.exists() or candidate.resolve() == src_resolved:
            candidate = out_dir / f"{src.stem}_compressed_{counter}{ext}"
            counter += 1
        return candidate


def _orientation_free_exif(img: Image.Image) -> bytes | None:
    """Return EXIF bytes with the Orientation tag removed.

    ``ImageOps.exif_transpose`` already baked the rotation into pixels;
    keeping the tag would rotate the image again in viewers.
    """
    try:
        exif = img.getexif()
    except Exception:
        return None
    if not exif:
        return None
    try:
        if 0x0112 in exif:  # Orientation
            del exif[0x0112]
        data = exif.tobytes()
        return data or None
    except Exception:
        return None
