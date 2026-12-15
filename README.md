# Nexa Compressor

Nexa Compressor is a standalone, offline-first Windows desktop application for
compressing and optimizing files. This repository currently contains **Phase 01:
the project foundation** — a clean, modular, launchable application shell that
later phases will extend with real compression features.

## Objectives

- Compress images (JPG, JPEG, PNG, WebP, AVIF) — planned.
- Compress and optimize PDFs — planned.
- Smart compression and target-file-size compression — planned.
- Batch processing and folder scanning — planned.
- Before/after comparison and processing history — planned.

All processing will run **fully offline**. No cloud service, online API,
account system, or internet connection is required.

> **Status:** Phase 08 complete — real PDF compression (pikepdf/qpdf + embedded JPEG/JPX image recompression, 4 presets) added; PDF page now functional. Phase 07 complete — image preview with before/after comparison, zoom/pan, app icon and Windows desktop launcher added. Phase 06 complete — batch image processing with folder import, job management and cancellation added on top of the Phase 05 target-size engine. Phase 05 complete — real image compression (JPG/JPEG, PNG,
> WebP, AVIF) plus **Smart Target File Size** mode: specify a size in
> KB/MB and the engine binary-searches quality to hit it (or honestly
> reports Best Possible). 

## Technology stack

- **Language:** Python 3.12 (64-bit) — minimum supported: 3.11
- **Desktop framework:** PySide6 (Qt for Python)
- **Testing:** pytest + pytest-cov
- **Future:** SQLite for history/settings, FastAPI backend (core is kept UI-free)

## System requirements

- Windows 10 or Windows 11 (64-bit)
- Python 3.12 64-bit (see Installation)
- ~200 MB disk space for the virtual environment and dependencies

## Installation

### 1. Get Python 3.12

Download the 64-bit installer from <https://www.python.org/downloads/> and
install with **"Add python.exe to PATH"** checked.

Verify:

```powershell
py -3.12 --version
# or
python --version
```

### 2. Create the virtual environment

From the project root (`G:\Python Project\nexa-compressor`):

```powershell
py -3.12 -m venv .venv
```

### 3. Activate it

```powershell
.\.venv\Scripts\Activate.ps1
```

> If PowerShell blocks scripts, run once:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 4. Install dependencies

```powershell
pip install -r requirements-dev.txt   # runtime + dev (pytest, pytest-cov)
# or, for runtime only:
pip install -r requirements.txt
```

## Running the application

```powershell
python main.py
# equivalent:
python -m app.core.application
```

The bootstrap window opens (minimum 1000×650, default 1280×800). Close it with
the window's close button or `Alt+F4`.

## Running tests

```powershell
pytest
# with coverage:
pytest --cov=app --cov-report=term-missing
```

GUI tests run in Qt offscreen mode automatically (`QT_QPA_PLATFORM=offscreen`)
and do not require a visible display.

## Features (Phase 04)

- **Image compression (working):** select valid images → choose output
  format (Original/JPG/PNG/WebP/AVIF), mode (Standard / Custom quality /
  Target File Size in KB or MB) → compress off the UI thread with live
  progress → summary + open-folder.
- Batch processing: multi-file/multi-folder import (recursive option), job table with per-file status, Start/Cancel/Retry Failed/Clear Completed, single-folder or mirror-structure output.
- Smart target-size search: bounded binary search over quality measuring
  real encoded sizes; PNG uses max-effort lossless; unreachable targets
  are reported honestly as "Best Possible", already-small files as
  "Already Met".
- Pillow backend with verified JPEG/PNG/WebP/AVIF codecs; EXIF orientation
  correction, ICC profile preservation, transparency kept for PNG/WebP/
  AVIF, configurable background for JPEG output.
- Safe output: `*_compressed` filenames with collision suffixes, originals
  never modified, temp-file-then-atomic-move writes.
- File scanner: validates dropped/browsed files (missing, empty, unreadable,
  unsupported, signature mismatch, duplicates) and shows per-file status,
  format, size and a live summary on the compressor pages.
- Settings persisted to `data/settings.json`; logs in `logs/nexa.log`.

> Target-file-size mode, batch queue and history storage
> are planned for later phases.

## Project layout

```
main.py                  Entry point (thin wrapper over app.core.application)
app/
  core/                  Reusable core: config, application bootstrap
  desktop/
    components/          Reusable UI widgets (sidebar, header, cards, drop zone)
    pages/               One module per page (dashboard, image, pdf, ...)
    theme.py             Light/dark QSS themes
    main_window.py       Shell: sidebar + header + QStackedWidget
  services/              Application services (settings store; future: queue)
  models/                Data models / DTOs
  infrastructure/        Storage, database (SQLite later)
  utils/                 Logging and other utilities
resources/               Icons, images, styles
data/                    Local application data + settings.json (runtime)
logs/                    Log files (runtime)
docs/                    Documentation
tests/                   pytest suite
```

See `docs/ARCHITECTURE.md` for the layering rules and `docs/DEVELOPMENT_PLAN.md`
for the roadmap.
