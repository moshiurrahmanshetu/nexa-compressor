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

**Desktop shortcut (recommended):** run once —
`powershell -ExecutionPolicy Bypass -File scripts\create_desktop_shortcut.ps1`
— then double-click **Nexa Compressor** on the Desktop or in the Start
Menu. No terminal window appears. For diagnostics use
`scripts\launch_nexa_console.bat` which keeps the console open.
The app still requires the project `.venv`; it is not a standalone EXE.

With the environment activated:

```powershell
python main.py
```

The main window opens with the title **Nexa Compressor v0.1.0**. The window
cannot be resized below 1000×650 px.

## 4. Using the application

- **Sidebar (left):** click a section to switch pages — Dashboard, Image
  Compressor, PDF Compressor, Compression History, Settings, About. The
  « button at the bottom collapses the sidebar to icons; » expands it.
- **Header (top):** shows the current page title. The ☾/☀ button toggles
  between dark and light themes instantly.
- **Dashboard:** overview with placeholder statistics and quick-action
  cards that jump to the compressor pages.
- **Image Compressor (working):** add images via drag & drop or *Browse* —
  only files marked **Valid** are processed. Choose an *Output Format*
  (Original/JPG/PNG/WebP/AVIF — unavailable codecs are greyed out), a
  *Compression Mode* (Standard defaults, or Custom with a 1–100 quality
  slider for lossy formats; PNG always stays lossless), an output folder,
  and optionally a *JPEG background* color used when flattening transparent
  images to JPG. **Target File Size** mode lets you enter a size in KB or MB
  plus min/max quality — the engine searches for the highest quality that
  fits (PNG stays lossless and may report "Best Possible" honestly).
  Press **Start Batch** — a progress bar shows the current file and
  each encoding attempt; when done, a summary reports successes/failures,
  space saved, target vs actual size and quality used, and
  **Open Output Folder** launches Explorer. Select a completed job in the Batch Jobs table and press **Preview Result** for a side-by-side before/after view with zoom/pan and a metadata/savings panel. Files are written as
  `name_compressed.ext` (with `_1`, `_2`… if needed) — originals are never
  modified or overwritten. Use **Add Folder** (multi-select) plus the
  *Include subfolders* checkbox to import whole directories; the **Batch
  Jobs** table tracks each file. **Cancel** stops pending work (the
  current file finishes), **Retry Failed** re-queues failures, and
  **Preserve folder structure** mirrors source subfolders in the output.
- **PDF Compressor (working):** select valid PDFs, pick a preset
  (Recommended / High Compression / Maximum Quality / Custom with
  object-stream, stream-recompression and metadata-removal options) and
  press **Start Compression**. Output is optimized via qpdf plus
  embedded JPEG/JPEG2000 image recompression (Recommended/High
  Compression/Maximum all apply it; Custom exposes an "Optimize embedded
  images" toggle and JPEG quality). Text, fonts, vector graphics, image
  placement, masks and page layout are preserved. Image types that
  cannot be safely recompressed are skipped and reported. The summary
  shows exactly which methods ran and honestly reports when no size
  reduction (or a larger output) occurred. Encrypted PDFs report "Password
  Required". See the summary for per-file savings and open the output
  folder when done.
- **Settings:** change theme, set a default output directory, and choose
  whether the window remembers its size and position. Changes save
  automatically to `data\settings.json`.

To close the application, click the window's **X** button or press `Alt+F4`.
It shuts down cleanly and logs the shutdown to the log file.

## 5. Run the tests

```powershell
pytest
```

Expected result: all tests pass. GUI tests run offscreen and do not pop up
windows.

For a coverage report:

```powershell
pytest --cov=app --cov-report=term-missing
```

## 6. Where logs and settings are stored

- Application logs: `G:\Python Project\nexa-compressor\logs\nexa.log`
- User settings (theme, output dir, window position):
  `G:\Python Project\nexa-compressor\data\settings.json`

The same log messages also appear in the console while the app runs. The
file rotates automatically (max ~2 MB per file, 3 backups).

## 7. Optional configuration

Copy `.env.example` to `.env` to override defaults such as the data/log
directories or log level. All variables are optional.

## Troubleshooting

- **`python` not found / wrong version:** install Python 3.12 64-bit from
  python.org and re-create `.venv`.
- **Activation fails with a policy error:** run the
  `Set-ExecutionPolicy` command shown above.
- **`PySide6` import error:** make sure the virtual environment is activated
  and `pip install -r requirements.txt` completed.
