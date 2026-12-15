# User Guide

This guide covers the current Phase 01 build: opening the project, launching
Nexa Compressor, and running the test suite. All commands are for
**Windows PowerShell**.

## 1. Open the project

```powershell
cd "G:\Python Project\nexa-compressor"
```

## 2. Activate the virtual environment

The project uses a local virtual environment in `.venv`.

```powershell
.\.venv\Scripts\Activate.ps1
```

Your prompt should now show `(.venv)`.

> First time only, if PowerShell blocks activation scripts:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

To deactivate later, just run:

```powershell
deactivate
```

## 3. Launch Nexa Compressor

With the environment activated:

```powershell
python main.py
```

The main window opens with the title **Nexa Compressor v0.1.0**. The window
cannot be resized below 1000×650 px.

To close the application, click the window's **X** button or press `Alt+F4`.
It shuts down cleanly and logs the shutdown to the log file.

## 4. Run the tests

```powershell
pytest
```

Expected result: all tests pass. GUI tests run offscreen and do not pop up
windows.

For a coverage report:

```powershell
pytest --cov=app --cov-report=term-missing
```

## 5. Where logs are stored

Application logs are written to:

```
G:\Python Project\nexa-compressor\logs\nexa.log
```

The same messages also appear in the console while the app runs. The file
rotates automatically (max ~2 MB per file, 3 backups).

## 6. Optional configuration

Copy `.env.example` to `.env` to override defaults such as the data/log
directories or log level. All variables are optional.

## Troubleshooting

- **`python` not found / wrong version:** install Python 3.12 64-bit from
  python.org and re-create `.venv`.
- **Activation fails with a policy error:** run the
  `Set-ExecutionPolicy` command shown above.
- **`PySide6` import error:** make sure the virtual environment is activated
  and `pip install -r requirements.txt` completed.
