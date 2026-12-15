# Changelog

## [Unreleased] — Phase 08.1: PDF Image Optimization & Result Accuracy

### Added

- `app/engines/pdf_engine/image_optimizer.py` — walks page XObject
  images, decodes DCTDecode (JPEG) and JPXDecode (JPEG2000) streams via
  Pillow (peeling ASCII85/Flate wrappers qpdf can't decode), re-encodes
  at target quality, writes back into the same object preserving
  Width/Height/ColorSpace/masks. Shared images deduped; non-shrinking
  or undecodable images skipped and counted, never corrupted.
- `PDFStatus.OUTPUT_LARGER`; result fields `images_optimized`,
  `images_skipped`, `methods`; presets map to image quality
  (Recommended q80, High Quality q95, Maximum ≤q70, Custom configurable).
- PDF page: Custom preset gains "Optimize embedded images" + JPEG
  quality spinner; summary reports per-file methods, skipped images and
  honest no-reduction/larger-output messages.
- 6 new tests incl. image-heavy PDF proving real size reduction
  (structural-only vs image-optimized outputs compared).

### Verified

4-page scanned-style PDF (1.27 MB): Recommended 1,266,531→585,344 B
(53.8%), Maximum →505,923 B (60.1%), High Quality →864,560 B (31.7%);
page count and image XObjects preserved.

## [Unreleased] — Phase 08: Real PDF Compression Engine

### Added

- `app/engines/pdf_engine/` — Qt-free pikepdf/qpdf engine:
  `PDFEngine.compress_file()`/`compress_files()` with temp-file +
  atomic-move output, output re-validation (reopen + page-count check),
  collision-safe `*_compressed.pdf` names.
- `PDFCompressionSettings`/`PDFPreset` (Recommended, High Quality,
  Maximum, Custom with object-streams/flate/metadata options).
- `PDFCompressionResult`/`PDFStatus` models: honest savings math,
  statuses incl. Password Required / Invalid PDF / No Size Reduction.
- `PDFWorker` QRunnable — background processing with progress signals.
- PDF page fully wired: preset radios + custom options, Start enables
  with valid PDFs, progress, per-file failures, summary, open-folder.
- Encrypted PDFs detected → "Password Required" (never bypassed).
- 19 new tests (`tests/test_pdf_engine.py`); reportlab added to dev deps.

### Backend decision

**pikepdf 10 + qpdf** — reliable structural optimization (stream
recompression, object streams, resource cleanup) with Windows wheels.
Embedded images are NOT recompressed or rasterized (limitation,
documented). Digital signatures may be invalidated by any rewrite.

## [Unreleased] — Phase 07: Preview, Comparison & Desktop Launcher

### Added

- `app/desktop/components/image_preview.py`: `load_preview_pixmap`
  (Pillow thumbnail ≤1600px, alpha-aware), `PreviewLoader` QRunnable
  (off-GUI-thread decode), `ZoomableGraphicsView` (wheel zoom, drag-pan,
  fit/100%), `ImagePreviewWidget`, `ComparisonView` (side-by-side
  original/compressed), `ImageInfoPanel` (sizes, dims, savings, target
  info), `PreviewDialog`.
- Image page: "Preview Result" button enabled for completed jobs with
  existing output; opens before/after dialog.
- Application icon `resources/icons/nexa_compressor.ico` (multi-size
  16–256) + `scripts/generate_icon.py`; window icon set in MainWindow.
- `scripts/launch_nexa.bat` (pythonw, no console), `launch_nexa_console.bat`
  (diagnostic), `create_desktop_shortcut.ps1` (Desktop + Start Menu).
- 19 new tests (`tests/test_preview.py`).

### Notes

- Interactive before/after slider not implemented — side-by-side view
  provided instead (documented limitation).
- App still requires the project `.venv`; this is a launcher, not an EXE.

## [Unreleased] — Phase 06: Batch Processing, Folder Import & Job Management

### Added

- `FileJob`/`JobStatus`/`BatchSummary` models (`app/models/batch.py`).
- `FolderScanner` (`app/services/folder_scanner.py`): iterative `scandir`
  discovery, recursive toggle, no symlink following, per-directory error
  capture, duplicate-path dedupe, unsupported-file skip reporting.
- `BatchProcessor` (`app/services/batch_processor.py`): sequential
  processing via the real `ImageEngine` (Standard/Custom/Target modes),
  per-file failure isolation, `threading.Event` cancellation between
  files, `retry_failed`, accurate `BatchSummary` stats.
- `BatchWorker` + `FolderScanWorker` (QRunnable): batch compression and
  folder scanning off the GUI thread with progress/attempt/file signals.
- Image page batch UI: Add Folder (multi-select), recursive checkbox,
  output-layout combo (single folder / preserve structure), job table
  (file/format/size/status/output/saved/error), Start/Cancel/Retry
  Failed/Clear Completed controls, batch summary with totals and elapsed.
- `FileDropZone` folder-drop support (`allow_folders`, `folders_dropped`).
- 14 new tests (`tests/test_batch.py`).

### Notes

- Pause/Resume intentionally omitted — the engine cannot pause mid-file
  safely; documented limitation.
- Cancellation is cooperative: the in-flight file finishes, pending jobs
  are marked Cancelled.

## [Unreleased] — Phase 05: Smart Target File Size Compression

### Added

- `ImageEngine.compress_to_target_size()` — bounded binary search over
  quality for JPEG/WebP/AVIF; candidates always encoded from the same
  decoded original (no cumulative degradation); actual encoded size via
  in-memory buffers decides success; configurable `max_attempts` (default 10).
- PNG path: single maximum-effort lossless encode; honestly reports
  `BEST_POSSIBLE` when the target can't be met — never silently converts.
- New statuses: `ALREADY_MET` (source ≤ target → lossless copy/single
  encode, zero quality loss) and `BEST_POSSIBLE` (target unreachable →
  smallest output saved, honest explanation).
- Settings: `target_size_value`/`target_size_unit` (KB/MB, 1 KB = 1024 B),
  `min_quality`, `max_quality`, `max_attempts`, `validate()`.
- Result fields: `target_size_bytes`, `attempts`, `final_quality`,
  `target_achieved`, `explanation`, `width`/`height`.
- UI: Target File Size radio enabled; target controls (value, KB/MB,
  min/max quality) shown only in that mode; Start validates settings;
  live attempt reporting (attempt #, quality, candidate size); summary
  shows target/actual/quality/attempts/achieved per file.
- 25 new tests (`tests/test_target_size.py`) covering validation,
  achievable/impossible/already-met cases, attempt budgets, PNG honesty,
  transparency, safety and callbacks.

## [Unreleased] — Phase 04: Real Image Compression Engine

### Added

- `app/engines/image_engine/` — Qt-free Pillow-based engine:
  - `settings.py`: `CompressionMode` (Standard/Custom; Target Size reserved),
    `ImageCompressionSettings` (quality, output format, JPEG background).
  - `engine.py`: `ImageEngine.compress_file()` / `compress_images()`.
- `CompressionResult`/`CompressionStatus` models with honest savings math
  (bytes saved, percent saved — negative values reported truthfully).
- Real codecs verified in Pillow 13.0.0: JPEG, PNG, WebP **and AVIF**
  (native, no plugin needed).
- Features: cross-format conversion, EXIF orientation correction,
  ICC profile preservation, alpha preservation (PNG/WebP/AVIF),
  configurable background flattening for JPEG, per-format quality
  defaults (JPEG/WebP q85, AVIF q65, PNG lossless optimize).
- Output safety: unique `_compressed` names with `_N` collision suffixes,
  temp-file-then-atomic-move, empty-output validation, temp cleanup on
  failure, originals never touched.
- `CompressionWorker` (QRunnable + signals) — compression runs off the GUI
  thread with live progress.
- Image page wired end-to-end: Start enables with ≥1 valid file, progress
  bar, per-file status, completion summary, "Open Output Folder" button,
  unavailable codecs disabled in the format combo, quality spinner for
  Custom mode, JPEG background picker, Target File Size stays disabled.
- 37 new tests (`tests/test_image_engine.py` + UI wiring tests) covering
  codecs, conversions, integrity, safety and UI behavior.

### Changed

- Image Compressor Start button now enables when valid files are selected
  (was permanently disabled). PDF page unchanged — still disabled.
- `requirements.txt` adds `Pillow>=11,<14`.

## [Unreleased] — Phase 03: File Scanner, Metadata & Validation

### Added

- `FileScanner` (`app/services/file_scanner.py`): Qt-free scanning service.
  - Existence, directory, empty-file, readability and extension checks.
  - Magic-byte signature validation for JPEG, PNG, WebP, AVIF and PDF
    (reads only the first 1 KB — never whole files).
  - Optional per-page category filtering (Image vs PDF).
  - Duplicate detection via Windows-normalized paths (normcase + resolve);
    first occurrence keeps its status, repeats get `DUPLICATE`.
- Data models (`app/models/file_info.py`): `FileCategory`,
  `ValidationStatus` (Valid / Unsupported / Missing / Unreadable /
  Invalid Format / Duplicate / Empty) and `ScannedFile` metadata records.
- `human_readable_size()` helper (`app/utils/formatting.py`).
- `FileDropZone` upgraded: results table (file, format, size, status,
  details), live summary (total / valid / invalid / valid-bytes), Rescan
  button, row removal that re-validates the selection. Works for both
  Image and PDF pages via `expected_category`.
- Image/PDF pages now pass selected files through the scanner; wrong-category
  files (e.g. a PDF dropped on the Image page) are reported as Unsupported.
- 49 new tests (`tests/test_scanner.py` + scan-integration tests in
  `tests/test_ui.py`) covering all formats, invalid inputs, path edge
  cases, duplicates and UI summary behavior.

### Changed

- `FileDropZone` no longer silently deduplicates — repeated selections are
  displayed with `DUPLICATE` status (spec requirement). The Phase 02
  dedupe test was updated to assert the new visible-duplicate behavior.
- Dropped directories/missing paths now reach the scanner and are reported
  instead of being filtered out silently.

### Notes

- Start Compression buttons remain disabled — no compression was added.
- Scanning is read-only: original files are never modified.

## [Unreleased] — Phase 02: Professional Desktop UI

### Added

- Application shell (`app/desktop/main_window.py`): left sidebar
  navigation with active-state highlighting and collapse-to-icons toggle,
  top header with page title/subtitle and theme toggle, `QStackedWidget`
  page container.
- Reusable components (`app/desktop/components/`): `Sidebar`, `HeaderBar`,
  `StatCard`, `ActionCard`, `FileDropZone` (drag-and-drop + file list +
  browse/remove/clear), `EmptyState`.
- Theme system (`app/desktop/theme.py`): professional dark (default) and
  light QSS themes applied application-wide.
- Pages (`app/desktop/pages/`): Dashboard (welcome, placeholder stats,
  quick actions, empty activity), Image Compressor (format picker, output
  folder, compression-mode radios, disabled Start), PDF Compressor
  (preset radios, output folder, disabled Start), Compression History
  (search + filters + empty state), Settings (theme combo, default output
  dir, remember-window checkbox, disabled processing placeholder), About.
- `SettingsService` (`app/services/settings_service.py`): JSON persistence
  in `data/settings.json` for theme, output directory and window geometry.
- 33 new UI tests (`tests/test_ui.py`) covering navigation, all pages,
  placeholder stats, disabled start buttons, file drop zone, settings
  persistence and theme switching.

### Notes

- No compression functionality exists yet — Start buttons on Image and PDF
  pages are intentionally disabled. No compression dependencies added.
- Dashboard statistics are placeholders (all zero), not real history.

## [0.1.0] — Phase 01: Project Foundation

### Added

- Modular project structure (`app/core`, `app/desktop`, `app/services`,
  `app/models`, `app/infrastructure`, `app/utils`).
- `AppConfig` centralized configuration with project/data/log/resource
  directory detection and environment overrides.
- Shared application bootstrap (`app.core.application`) usable from both
  `python main.py` and `python -m app.core.application`.
- Minimal PySide6 `MainWindow`: title "Nexa Compressor v0.1.0", minimum size
  1000×650, default 1280×800, dark professional background.
- Rotating file logging (`logs/nexa.log`) with console output and
  `NEXA_LOG_LEVEL` override.
- pytest test suite covering configuration, directory detection, module
  imports, application bootstrap, and main-window creation (Qt offscreen).
- Documentation: README, ARCHITECTURE, DEVELOPMENT_PLAN, USER_GUIDE,
  TESTING_GUIDE, CHANGELOG.
- `.gitignore`, `.env.example`, `requirements.txt`, `requirements-dev.txt`.

### Notes

- No compression functionality exists yet — this is the bootstrap phase only.
- Python 3.12 is the target runtime; 3.11+ is accepted with a warning-free
  minimum-version check.
