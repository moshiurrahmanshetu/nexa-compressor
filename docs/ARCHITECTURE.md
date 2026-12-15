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

- `main_window.py` — the application window shell.
- `pages/` — future UI pages (image, PDF, batch, history, settings).

UI classes must call into `app/services/` and `app/models/`; they must not
contain compression algorithms.

### `app/services/` — Application services

Future home of orchestration logic (compression pipeline, batch queue,
history recording). Will depend on `core`, `models`, `infrastructure` —
never on `desktop`.

### `app/models/` — Data models / DTOs

Plain Python dataclasses describing jobs, files, results, settings. No Qt
types, no I/O side effects.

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
