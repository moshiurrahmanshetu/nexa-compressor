# Development Plan

## Phase 01 — Foundation (this phase) ✅

- Project structure, virtual environment, dependency management.
- Centralized configuration (`AppConfig`), logging, directory management.
- Minimal PySide6 bootstrap window with correct sizing and lifecycle.
- pytest suite + Qt offscreen testing.
- Documentation set.

## Phase 02 — Core domain models & services skeleton

- Data models: compression job, file item, result, settings.
- Service interfaces for image/PDF engines (no engine code yet).
- SQLite schema for history/settings (infrastructure layer).

## Phase 03 — Image compression engine

- JPG/JPEG, PNG, WebP, AVIF support.
- Quality/size controls, engine behind the service interface.
- Unit tests with fixture images.

## Phase 04 — PDF compression engine

- PDF optimization pipeline behind the same service interface.
- Unit tests with fixture PDFs.

## Phase 05 — Smart & target-size compression

- Smart mode (auto quality selection) and target file size (KB/MB).

## Phase 06 — UI implementation

- Real pages in `app/desktop/pages/`: compress, batch, folder scan,
  before/after comparison, history, settings.
- Progress reporting wired to the service layer.

## Phase 07 — Batch processing & folder scanning

- Queue management, cancellation, per-file error handling.

## Phase 08 — Hardening, packaging & release

- Performance pass, edge-case tests, PyInstaller packaging for Windows,
  user guide finalization.

> Video compression is reserved for a future release and is out of scope
> for all phases above.
