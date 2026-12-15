"""Qt-free PDF compression engine backed by pikepdf/qpdf.

Structural optimization only: stream recompression, object streams and
resource cleanup. Embedded images are NOT recompressed or rasterized in this phase —
structural/stream optimization only.
"""

from __future__ import annotations

import os
import time
import uuid
from pathlib import Path

import pikepdf

from app.engines.pdf_engine.settings import PDFCompressionSettings, PDFPreset
from app.models.pdf import PDFCompressionResult, PDFStatus


def _save_kwargs(settings: PDFCompressionSettings) -> dict:
    """Map preset/settings to pikepdf save options."""
    p = settings.preset
    if p == PDFPreset.HIGH_QUALITY:
        return dict(
            object_stream_mode=pikepdf.ObjectStreamMode.preserve,
            stream_decode_level=pikepdf.StreamDecodeLevel.none,
            recompress_flate=False,
        )
    if p == PDFPreset.MAXIMUM:
        return dict(
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
            recompress_flate=True,
        )
    if p == PDFPreset.CUSTOM:
        return dict(
            object_stream_mode=(
                pikepdf.ObjectStreamMode.generate
                if settings.object_streams
                else pikepdf.ObjectStreamMode.preserve
            ),
            stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
            recompress_flate=settings.recompress_flate,
        )
    # RECOMMENDED — balanced default
    return dict(
        object_stream_mode=pikepdf.ObjectStreamMode.generate,
        stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
        recompress_flate=True,
    )


class PDFEngine:
    """Compresses PDFs via qpdf structural optimization."""

    def compress_file(
        self,
        source: str | os.PathLike,
        settings: PDFCompressionSettings | None = None,
        output_dir: str | os.PathLike | None = None,
    ) -> PDFCompressionResult:
        started = time.perf_counter()
        settings = settings or PDFCompressionSettings()
        src = Path(source)
        result = PDFCompressionResult(source_path=src, preset=settings.preset.value)

        try:
            if not src.is_file():
                return self._fail(result, started, "File not found.")
            result.original_size = src.stat().st_size

            # --- Open & validate --------------------------------------
            try:
                pdf = pikepdf.open(src)
            except pikepdf.PasswordError:
                result.status = PDFStatus.PASSWORD_REQUIRED
                result.error_message = (
                    "PDF is encrypted and requires a password."
                )
                return result
            except pikepdf.PdfError as exc:
                result.status = PDFStatus.INVALID_PDF
                result.error_message = f"Invalid or malformed PDF: {exc}"
                return result

            with pdf:
                if pdf.is_encrypted:
                    result.status = PDFStatus.PASSWORD_REQUIRED
                    result.error_message = "PDF requires a password."
                    return result
                result.page_count = len(pdf.pages)
                if result.page_count == 0:
                    result.status = PDFStatus.INVALID_PDF
                    result.error_message = "PDF has no pages."
                    return result

                # --- Output path --------------------------------------
                out_dir = Path(output_dir) if output_dir else (
                    Path(settings.output_dir) if settings.output_dir
                    else src.parent
                )
                out_dir.mkdir(parents=True, exist_ok=True)
                dest = self._unique_destination(src, out_dir)
                result.output_path = dest

                # --- Optional metadata removal -------------------------
                warnings = []
                if settings.preset == PDFPreset.CUSTOM and settings.remove_metadata:
                    if "/Info" in pdf.Root:
                        pdf.docinfo.clear()
                    warnings.append(
                        "Document metadata removed — digital signatures, "
                        "if any, may now be invalid."
                    )
                result.warnings = warnings

                # --- Embedded image optimization (Phase 08.1) ----------
                img_quality = settings.effective_image_quality()
                if img_quality is not None:
                    from app.engines.pdf_engine.image_optimizer import (
                        optimize_pdf_images,
                    )

                    stats = optimize_pdf_images(pdf, quality=img_quality)
                    result.images_optimized = stats.optimized
                    result.images_skipped = stats.skipped
                    if stats.optimized:
                        result.methods.append(
                            f"image recompression q{img_quality} "
                            f"({stats.optimized} image(s))"
                        )
                    for note in stats.notes[:3]:
                        result.warnings.append(note)

                # --- Save via temp + atomic move -----------------------
                tmp = dest.with_name(f".nexa_tmp_{uuid.uuid4().hex}.pdf")
                try:
                    pdf.save(tmp, **_save_kwargs(settings))
                    if tmp.stat().st_size == 0:
                        raise RuntimeError("Encoder produced an empty PDF.")
                    # Validate output reopens with same page count.
                    with pikepdf.open(tmp) as check:
                        if len(check.pages) != result.page_count:
                            raise RuntimeError(
                                "Output page count mismatch — aborted."
                            )
                    os.replace(tmp, dest)
                except Exception:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError:
                        pass
                    raise

            # --- Result math ------------------------------------------
            output_size = dest.stat().st_size
            result.output_size = output_size
            result.bytes_saved = result.original_size - output_size
            result.percent_saved = (
                result.bytes_saved / result.original_size * 100
                if result.original_size else 0.0
            )
            result.validation_ok = True
            result.methods.insert(0, "qdf structural optimization")
            if result.bytes_saved < 0:
                result.status = PDFStatus.OUTPUT_LARGER
                result.warnings.append(
                    "Output is larger than the original — consider keeping "
                    "the source file instead."
                )
            elif result.bytes_saved == 0:
                result.status = PDFStatus.NO_REDUCTION
                result.warnings.append(
                    "Output is not smaller than the original."
                )
            else:
                result.status = PDFStatus.COMPRESSED
            return result

        except Exception as exc:  # noqa: BLE001
            result.status = PDFStatus.FAILED
            result.error_message = str(exc) or exc.__class__.__name__
            return result
        finally:
            result.duration_seconds = time.perf_counter() - started

    def compress_files(
        self,
        sources: list[str | os.PathLike],
        settings: PDFCompressionSettings | None = None,
        output_dir: str | os.PathLike | None = None,
        progress_cb=None,
    ) -> list[PDFCompressionResult]:
        results = []
        total = len(sources)
        for i, src in enumerate(sources):
            if progress_cb:
                progress_cb(i, total, Path(src).name)
            results.append(
                self.compress_file(src, settings, output_dir=output_dir)
            )
        return results

    # ------------------------------------------------------------------
    @staticmethod
    def _unique_destination(src: Path, out_dir: Path) -> Path:
        base = f"{src.stem}_compressed"
        candidate = out_dir / f"{base}.pdf"
        n = 1
        while candidate.exists() or candidate == src:
            candidate = out_dir / f"{base}_{n}.pdf"
            n += 1
        return candidate

    @staticmethod
    def _fail(result, started, message):
        result.status = PDFStatus.FAILED
        result.error_message = message
        result.duration_seconds = time.perf_counter() - started
        return result
