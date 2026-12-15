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
| GUI shell | `MainWindow` enforces 1000×650 minimum, closes cleanly |
| Navigation | All 6 pages registered; switching updates stack, sidebar active state and header; unknown keys ignored; sidebar collapse works |
| Dashboard | Placeholder stats all zero; empty activity state; quick actions navigate |
| Compressor pages | Controls exist; Start buttons disabled (no fake jobs); drop zone dedupes files; output browse persists via settings |
| History/Settings/About | Empty states, controls, disabled processing placeholder, version/platform info |
| Theme | Light/dark switching persists to settings; invalid theme rejected |
| SettingsService | Defaults, JSON roundtrip, corrupt-file recovery, geometry persistence |
| FileScanner | All 6 formats validate; unsupported ext, ext/content mismatch, empty, missing, directory, unreadable; uppercase/mixed-case/Bangla/space/unicode paths; category filtering; duplicates (exact, case-variant, `..` segments, same-name-different-dir) |
| Scan UI | Image/PDF pages reject wrong category; summary counts; remove/clear/rescan update state; Start stays disabled after scanning |

Note: the `window` fixture in `tests/test_ui.py` is module-scoped — each
stylesheet polish offscreen is slow, so one shared window keeps the suite
fast (~4 s for 53 tests).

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
   theme, sidebar with 6 navigation items, Dashboard page visible.
3. Click each sidebar item — expected: correct page loads, active item is
   highlighted, header title updates.
4. Click « at the sidebar bottom — expected: collapses to icons; » expands.
5. Click the ☾ button in the header or change theme in Settings —
   expected: instant switch between dark and light; persists after restart.
6. On Image/PDF pages: drag files onto the drop zone or Browse — each file
   appears in the results table with format, size and a colored status.
   Try a `.txt`, an empty file, a renamed fake `.jpg`, the same file twice,
   and a PDF on the Image page — all should be flagged correctly. *Rescan*
   re-validates after external changes; *Remove Selected* / *Clear All*
   update the summary. *Start Compression* remains disabled.
7. Resize below 1000×650 — expected: resizing stops at the minimum.
8. Close the window — expected: process exits with code 0,
   `Application shutdown` in `logs/nexa.log`, and window position saved to
   `data\settings.json`.

## Alternate entry point

```powershell
python -m app.core.application
```

Must behave identically to `python main.py`.

## Known limitations (Phase 03)

- No compression features exist yet — compressor pages validate inputs only
  and their Start buttons are disabled by design.
- Signature checks verify file *type*, not full integrity — a corrupt-but-
  correctly-headed file may still pass (engines will validate later).
- AVIF detection checks the `ftyp` major/compatible brands in the first
  64 bytes; exotic brand layouts may be missed.
- Duplicate detection is path-based (no content hashing) — two identical
  files in different locations are NOT flagged as duplicates.
- Image dimensions and PDF page counts are intentionally not extracted yet.
- Dashboard statistics are placeholders; no real history data exists.
- History search/filters are present but non-functional until the SQLite
  history phase.
- Processing preferences in Settings are placeholders (disabled).
- `python -m app.core.application` and `main.py` share one bootstrap; both
  verified manually.
- Tests require the `.venv` environment with `requirements-dev.txt` installed.
- Log rotation keeps 3 backups × ~2 MB; older history is not archived.
