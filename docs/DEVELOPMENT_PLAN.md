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

## Phase 04 — Core domain models & services skeleton

- Data models: compression job, file item, result, settings.
- Service interfaces for image/PDF engines (no engine code yet).
- SQLite schema for history/settings (infrastructure layer).

## Phase 05 — Image compression engine

- JPG/JPEG, PNG, WebP, AVIF support.
- Quality/size controls, engine behind the service interface.
- Unit tests with fixture images.

## Phase 06 — PDF compression engine

- PDF optimization pipeline behind the same service interface.
- Unit tests with fixture PDFs.

## Phase 07 — Smart & target-size compression

- Smart mode (auto quality selection) and target file size (KB/MB).

## Phase 08 — Batch processing & folder scanning

- Real processing UI wiring, queue management, cancellation,
  per-file error handling.

## Phase 09 — Hardening, packaging & release

- Performance pass, edge-case tests, PyInstaller packaging for Windows,
  user guide finalization.

> Video compression is reserved for a future release and is out of scope
> for all phases above.
