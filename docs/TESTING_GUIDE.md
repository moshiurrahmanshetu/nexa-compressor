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
| Scan UI | Image/PDF pages reject wrong category; summary counts; remove/clear/rescan update state |
| Image engine | All codecs (incl. AVIF — verified available); Standard/Custom quality; all conversion pairs; dimensions/alpha/EXIF/ICC preserved; honest savings math; output safety (no overwrite, temp cleanup, collision-proof, originals untouched); batch continues after failures |
| Compression UI | Start enable/disable logic; invalid files excluded; progress + summary; worker runs off GUI thread |
| PDF image opt | Embedded JPEG recompression on image-heavy PDF; shared-image dedupe; disabled path; custom quality; output reopens with pages+XObjects intact; originals unchanged |
| PDF engine | All presets on reportlab PDFs; validation (missing/invalid/empty/encrypted); page count + MediaBox preserved; honest no-reduction; no-overwrite/collision/temp-cleanup; batch API |
| Preview/launcher | Preview loading (all formats, alpha, large, corrupt, missing), comparison/info widgets, dialog missing-output, icon/launcher/shortcut assets, window icon set |
| Batch/folders | FolderScanner recursive/non-recursive, missing dirs, dedupe; BatchProcessor success/mixed/cancel/retry/no-dup/mirror/flat/originals/target-mode/empty |
| Target size | Settings validation (zero/negative/bad unit/bad quality); achievable, impossible and already-met JPEG cases; quality ceiling probe; attempt budget; WebP/AVIF/PNG paths; PNG never silently converts; transparency kept; no false success; no overwrites; attempt callback |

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
   update the summary.
7. On the Image page with valid images selected, press **Start
   Compression** — expected: progress bar advances per file (UI stays
   responsive), then a summary shows succeeded/failed counts and space
   saved; `*_compressed` files appear in the output folder; originals are
   unchanged; re-running creates `_1`-suffixed names instead of
   overwriting. The PDF page's Start button remains disabled.
7. Resize below 1000×650 — expected: resizing stops at the minimum.
8. Close the window — expected: process exits with code 0,
   `Application shutdown` in `logs/nexa.log`, and window position saved to
   `data\settings.json`.

## Alternate entry point

```powershell
python -m app.core.application
```

Must behave identically to `python main.py`.

## Known limitations (Phase 04)

- PDF image recompression is not implemented — structural optimization only.
- Target File Size mode is visible but disabled (Phase 07).
- Processing is sequential per run — no batch queue/cancellation yet.
- No compression history is recorded yet (SQLite phase).
- Signature checks verify file *type*, not full integrity — engines may
  still reject corrupt payloads (reported as per-file failures).
- AVIF uses Pillow's native codec; very old AVIF variants may not decode.
- "Original Format" output keeps the detected source format; formats
  Pillow cannot decode (e.g. HEIC, BMP-in-AVIF) are rejected up front.
- Dashboard statistics are placeholders; no real history data exists.
- History search/filters are present but non-functional until the SQLite
  history phase.
- Processing preferences in Settings are placeholders (disabled).
- `python -m app.core.application` and `main.py` share one bootstrap; both
  verified manually.
- Tests require the `.venv` environment with `requirements-dev.txt` installed.
- Log rotation keeps 3 backups × ~2 MB; older history is not archived.
