# Architecture

Nexa Compressor uses a layered, modular architecture with a strict rule:

> **The core must never depend on PySide6, Qt widgets, or any UI framework.**
> Compression engines and services must stay reusable by a future FastAPI
> web backend without rewriting.

## Layers

### `app/core/` — Reusable core (framework-free)

- `config.py` — `AppConfig`: application name/version, project root and
  directory detection (`data/`, `logs/`, `resources/`, `docs/`), Python
  version validation, environment overrides (`NEXA_DATA_DIR`, `NEXA_LOG_DIR`,
  `NEXA_LOG_LEVEL`).
- `application.py` — shared bootstrap: creates and configures `QApplication`,
  initializes logging, launches `MainWindow`. This is the *only* place where
  core touches Qt, and only for app lifecycle — never for business logic.

### `app/desktop/` — Presentation layer (PySide6)

- `main_window.py` — application shell: `Sidebar` + `HeaderBar` +
  `QStackedWidget` hosting one widget per navigation page.
- `components/` — reusable, presentation-only widgets:
  - `sidebar.py` — navigation rail with active state and collapse toggle.
  - `header.py` — page title/subtitle + theme toggle button.
  - `cards.py` — `StatCard` and clickable `ActionCard`.
  - `drop_zone.py` — `FileDropZone`: drag-and-drop target, scan-results
    table (name/format/size/status/details), summary counts, Rescan,
    remove/clear. Delegates validation to `FileScanner`; emits signals only.
  - `image_preview.py` — preview pipeline: `load_preview_pixmap` (Pillow thumbnail), `PreviewLoader` worker, `ZoomableGraphicsView`, `ImagePreviewWidget`, `ComparisonView`, `ImageInfoPanel`, `PreviewDialog`.
- `compression_worker.py` — `CompressionWorker` (QRunnable): runs
    `ImageEngine` inside `QThreadPool`, emits progress/result signals.
  - `empty_state.py` — centered placeholder for empty lists.
- `theme.py` — `Theme` enum + dark/light QSS applied via
  `QApplication.setStyleSheet`.
- `pages/` — one module per page, all subclassing `BasePage`
  (standard header + scrollable content area):
  `dashboard_page.py`, `image_page.py`, `pdf_page.py`, `history_page.py`,
  `settings_page.py`, `about_page.py`.

UI classes must call into `app/services/` and `app/models/`; they must not
contain compression algorithms.

### `app/engines/` — Processing engines (Qt-free)

- `pdf_engine/` — pikepdf/qpdf structural PDF optimization: presets→save kwargs; `image_optimizer.py` recompresses embedded JPEG/JPX images in place via Pillow, encrypted-PDF detection, temp+atomic output with reopen validation.
- `image_engine/` — Pillow-based image compression:
  - `settings.py` — `CompressionMode`, `ImageCompressionSettings`
    (quality, output format, JPEG background color).
  - `engine.py` — `ImageEngine.compress_file()` / `compress_images()` /
    `compress_to_target_size()`. Handles decode, EXIF orientation, ICC
    profiles, alpha flattening for JPEG, per-format encode params, and
    safe output (unique names, temp-file-then-atomic-move). Target-size
    mode runs a bounded binary search over quality measuring real encoded
    sizes (PNG: single max-effort lossless encode). Returns
    `CompressionResult`.
- Backend decision: **Pillow 13** — pure-Python wheels, no system DLLs,
  verified native JPEG/PNG/WebP/**AVIF** codecs on Windows/Python 3.12.
  libvips was evaluated but rejected: heavier native dependency, harder
  packaging, and Pillow already covers every required codec.

### `scripts/` + `resources/`

- `scripts/launch_nexa.bat` — pythonw launcher (no console).
- `scripts/launch_nexa_console.bat` — diagnostic console launcher.
- `scripts/create_desktop_shortcut.ps1` — Desktop + Start Menu shortcuts.
- `scripts/generate_icon.py` — regenerates the app ICO.
- `resources/icons/nexa_compressor.ico` — multi-size app icon.

### `app/services/` — Application services

- `settings_service.py` — `SettingsService`: JSON-backed persistence in
  `data/settings.json` for genuinely implemented settings only (theme,
  default output directory, window geometry memory). Qt-free.
- `folder_scanner.py` — `FolderScanner`: iterative folder discovery (recursive toggle, no symlink following, per-dir error capture, dedupe).
- `batch_processor.py` — `BatchProcessor`: sequential engine driver with cancel event, retry-failed, `BatchSummary` stats.
- `file_scanner.py` — `FileScanner`: validates selected files and extracts
  metadata. Checks existence, directory-ness, emptiness, readability and
  extension, then verifies magic-byte signatures (JPEG `FF D8 FF`, PNG
  `89 50 4E 47`, WebP `RIFF…WEBP`, AVIF `ftyp`+`avif`/`avis` brand, PDF
  `%PDF-` within first 1 KB). Reads at most 1 KB per file. Detects
  duplicates via `normcase`+`resolve` path normalization. Optional
  `categories` filter restricts accepted file types per page. Never
  modifies input files.

Future home of orchestration logic (compression pipeline, batch queue,
history recording). Will depend on `core`, `models`, `infrastructure` —
never on `desktop`.

### `app/models/` — Data models / DTOs

Plain Python dataclasses/enums, no Qt types, no I/O side effects:

- `compression.py` — `CompressionResult`/`CompressionStatus`
  (Success, Best Possible, Already Met, Failed) with honest savings math
  and target-size fields (target bytes, attempts, final quality,
  target_achieved, explanation, dimensions).
- `file_info.py` — `FileCategory` (Image/PDF/Unknown), `ValidationStatus`
  (Valid, Unsupported, Missing, Unreadable, Invalid Format, Duplicate,
  Empty) and `ScannedFile` (path, name, extension, detected format,
  category, size bytes/human, status, message).

### `app/infrastructure/` — Storage & external systems

- `database/` — reserved for SQLite integration (history, settings).
  Not implemented yet.

### `app/utils/` — Utilities

- `logging.py` — rotating file + console logging into `logs/nexa.log`.

### `resources/` — Static assets

Icons, images, QSS styles. Looked up via `AppConfig.resources_dir` so paths
survive packaging.

### `data/` and `logs/` — Runtime directories

Created automatically at startup. Kept out of source control via `.gitignore`.
Can be redirected outside the project with `NEXA_DATA_DIR` / `NEXA_LOG_DIR`.

### `tests/` — Automated tests

pytest suite; Qt tests run with `QT_QPA_PLATFORM=offscreen`.

## Dependency direction

```
desktop ──► services ──► core ──► utils
    │           │
    └──► models ┴──► infrastructure
```

`core` imports nothing from `desktop`, `services`, or `infrastructure`.
`desktop` is the outermost layer and depends on everything below it.

## Entry points

Both `python main.py` and `python -m app.core.application` call the same
`app.core.application.main()` bootstrap.
