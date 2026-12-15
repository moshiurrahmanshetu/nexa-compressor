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

> **Status:** Foundation only. No compression engines are implemented yet.
> Image/PDF engine integration happens in dedicated future phases.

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

## Project layout

```
main.py                  Entry point (thin wrapper over app.core.application)
app/
  core/                  Reusable core: config, application bootstrap
  desktop/               PySide6 presentation layer (main window, pages)
  services/              Application services (future: compression, queue)
  models/                Data models / DTOs
  infrastructure/        Storage, database (SQLite later)
  utils/                 Logging and other utilities
resources/               Icons, images, styles
data/                    Local application data (runtime)
logs/                    Log files (runtime)
docs/                    Documentation
tests/                   pytest suite
```

See `docs/ARCHITECTURE.md` for the layering rules and `docs/DEVELOPMENT_PLAN.md`
for the roadmap.
