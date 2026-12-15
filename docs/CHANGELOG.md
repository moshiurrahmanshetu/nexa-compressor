# Changelog

## [0.1.0] — Phase 01: Project Foundation

### Added

- Modular project structure (`app/core`, `app/desktop`, `app/services`,
  `app/models`, `app/infrastructure`, `app/utils`).
- `AppConfig` centralized configuration with project/data/log/resource
  directory detection and environment overrides.
- Shared application bootstrap (`app.core.application`) usable from both
  `python main.py` and `python -m app.core.application`.
- Minimal PySide6 `MainWindow`: title "Nexa Compressor v0.1.0", minimum size
  1000×650, default 1280×800, dark professional background.
- Rotating file logging (`logs/nexa.log`) with console output and
  `NEXA_LOG_LEVEL` override.
- pytest test suite covering configuration, directory detection, module
  imports, application bootstrap, and main-window creation (Qt offscreen).
- Documentation: README, ARCHITECTURE, DEVELOPMENT_PLAN, USER_GUIDE,
  TESTING_GUIDE, CHANGELOG.
- `.gitignore`, `.env.example`, `requirements.txt`, `requirements-dev.txt`.

### Notes

- No compression functionality exists yet — this is the bootstrap phase only.
- Python 3.12 is the target runtime; 3.11+ is accepted with a warning-free
  minimum-version check.
