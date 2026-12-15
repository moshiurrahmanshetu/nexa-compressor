# Testing Guide

## Automated tests (pytest)

Location: `tests/`

Run from the project root with the virtual environment activated:

```powershell
pytest
```

### What is covered

| Area | Tests |
|---|---|
| Configuration | `AppConfig` loads name/version, directories resolve, window title correct, metadata sane, Python version check runs |
| Resilience | Missing optional resource folders do not crash startup (`ensure_directories` creates them) |
| Imports | All `app.*` modules import cleanly |
| Bootstrap | `create_application()` returns a configured `QApplication` + config, creates data/log dirs |
| GUI | `MainWindow` instantiates offscreen, enforces 1000×650 minimum, closes cleanly |

### Offscreen Qt mode

Tests set `QT_QPA_PLATFORM=offscreen` before importing PySide6, so they run
headlessly on any Windows machine — no display or window manager needed.

### Coverage

```powershell
pytest --cov=app --cov-report=term-missing
```

## Manual launch test

1. Activate `.venv` and run `python main.py`.
2. Expected: window titled **Nexa Compressor v0.1.0**, ~1280×800 px, dark
   background, centered "Nexa Compressor" label and a "coming soon" subtitle.
3. Resize below 1000×650 — expected: resizing stops at the minimum.
4. Close the window — expected: process exits with code 0 and
   `Application shutdown` appears in `logs/nexa.log`.

## Alternate entry point

```powershell
python -m app.core.application
```

Must behave identically to `python main.py`.

## Known limitations (Phase 01)

- No compression features exist yet — the window is a shell.
- `python -m app.core.application` and `main.py` share one bootstrap; both
  verified manually.
- Tests require the `.venv` environment with `requirements-dev.txt` installed.
- Log rotation keeps 3 backups × ~2 MB; older history is not archived.
