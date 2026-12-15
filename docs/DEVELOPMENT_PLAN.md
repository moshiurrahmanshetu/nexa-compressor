# Development Plan

## Phase 01 — Foundation ✅

- Project structure, virtual environment, dependency management.
- Centralized configuration (`AppConfig`), logging, directory management.
- Minimal PySide6 bootstrap window with correct sizing and lifecycle.
- pytest suite + Qt offscreen testing.
- Documentation set.

## Phase 02 — Desktop UI ✅

- Application shell: sidebar navigation (collapsible), header bar with
  page title/subtitle and theme toggle, `QStackedWidget` page container.
- Dashboard: welcome section, placeholder statistics, quick-action cards,
  empty recent-activity state.
- Image/PDF compressor pages: drag-and-drop file selection, browse,
  output-folder picker, format/preset/mode controls. Start buttons
  intentionally disabled — engines arrive later.
- History page: search/filter UI with honest empty state.
- Settings page: live light/dark themes, default output directory,
  window size/position memory — persisted via `SettingsService`.
- About page with version and platform info.

## Phase 03 — File Scanner, Metadata & Validation ✅

- `FileScanner` service (Qt-free): existence/readability/extension checks,
  magic-byte signature validation for JPG/JPEG/PNG/WebP/AVIF/PDF,
  empty-file detection, category filtering, duplicate detection.
- `ScannedFile`/`FileCategory`/`ValidationStatus` models.
- `FileDropZone` now shows a scan-results table + live summary
  (total/valid/invalid/size) with Rescan; wired into Image and PDF pages.
- Start Compression buttons remain disabled — engines still pending.

## Phase 04 — Image compression engine ✅

- Pillow backend (JPEG/PNG/WebP/AVIF codecs verified natively).
- `app/engines/image_engine/` — Qt-free engine + settings model.
- Standard/Custom modes, quality control, output-format conversion,
  EXIF orientation, ICC profiles, transparency handling, JPEG background.
- Safe output: unique names, temp-then-move, no overwrites.
- UI: worker-thread processing, progress, summary, open-folder.
- Target File Size remains disabled (Phase 07).

## Phase 05 — Smart target-size compression ✅

- `compress_to_target_size()`: bounded binary-search quality optimization
  for JPEG/WebP/AVIF measuring real encoded sizes; PNG max-effort lossless
  with honest BEST_POSSIBLE reporting; ALREADY_MET shortcut.
- Target settings (KB/MB, min/max quality, attempt budget) + validation.
- UI target controls, attempt-level progress, target-aware summary.

## Phase 06 — Batch processing, folder import & job management ✅

- `FileJob`/`JobStatus`/`BatchSummary` models; `FolderScanner`;
  `BatchProcessor` (sequential, cancellable, retry-failed); batch +
  folder-scan QRunnable workers.
- Image page: folder import (multi-select, recursive), job table,
  Start/Cancel/Retry/Clear controls, single-folder vs mirror output.
- 14 batch tests.

## Phase 07 — Preview, comparison & desktop launcher ✅

- Thumbnail preview pipeline (Pillow→QPixmap, background loader),
  zoom/pan graphics view, side-by-side comparison, info panel, preview
  dialog wired to completed batch jobs.
- Multi-size ICO icon, window icon, .bat launchers, shortcut script.
- Interactive slider deferred — side-by-side only.

## Phase 08 — PDF compression engine ✅

- pikepdf/qpdf backend; presets Recommended/High Quality/Maximum/Custom.
- Structural optimization only — no image recompression/rasterization.
- Encryption detection, output re-validation, honest result statuses.
- PDF page wired end-to-end with worker + summary.

## Phase 09 — Core domain models & services skeleton

- Data models: compression job, file item, result, settings.
- Service interfaces for image/PDF engines (no engine code yet).
- SQLite schema for history/settings (infrastructure layer).

## Phase 10 — PDF compression engine

- PDF optimization pipeline behind the same service interface.
- Unit tests with fixture PDFs.

## Phase 10 — Smart compression refinements

- Smart mode (auto quality selection) and target file size (KB/MB).
- UI already exposes the disabled Target File Size radio — enable it here.

## Phase 11 — Batch processing & folder scanning

- Real processing UI wiring, queue management, cancellation,
  per-file error handling.

## Phase 12 — Hardening, packaging & release

- Performance pass, edge-case tests, PyInstaller packaging for Windows,
  user guide finalization.

> Video compression is reserved for a future release and is out of scope
> for all phases above.
