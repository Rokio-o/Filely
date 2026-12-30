# Filely

A smart Downloads folder organizer designed for developers — built with **100% Python Standard Library** (zero external dependencies) and a desktop-style web interface styled directly from your Google Stitch design system.

---

## Features Implemented

- **Storage Overview & Activity** — Real-time folder size, organized vs unsorted counts, reclaimable duplicate summary, segmented category bar, interactive category tiles, and recent activity feed.
- **Scan & Organize** — Preview unsorted files before moving, filter by category or search text, select/deselect individual files, handle compound extensions (`.tar.gz`, `.tar.bz2`, `.tar.xz`), and move safely with conflict policies (`rename`, `skip`, `overwrite`).
- **Smart ZIP Inspector** — Inspect `.zip` archive contents, file counts, and compression savings inside a modal, with Zip-Slip-protected safe extraction into a sibling folder.
- **Duplicates & Cleanup** — Exact SHA-256 duplicate detection (size pre-filter + chunked hashing) with recommended copy retention and recoverable `.filely_trash` or permanent removal.
- **Restore & History** — Persistent JSON transaction log grouped by run number with one-click undo for individual files or entire runs.
- **Automatic Folder Monitoring** — Optional background polling watcher that continuously organizes completed downloads while ignoring partial temp files (`.crdownload`, `.part`, `.tmp`).
- **Settings & Rules** — Configure target folder path, collision policy, cleanup mode, watcher interval, dark/light theme, and custom category extension rules.
- **CLI Mode** — Still supports running headless via `python main.py --cli`.

---

## Project Structure

```text
Filely/
├── main.py                      # Entry point (launches UI server or --cli mode)
├── config.py                    # Default categories, ignored files, app settings
├── run_filely.bat               # Windows double-click launcher
├── organizer/
│   ├── scanner.py               # File scanning, size formatting, partial-file filtering
│   ├── categorizer.py           # Extension matching (including compound extensions)
│   ├── mover.py                 # Safe move engine with conflict handling & path guards
│   ├── duplicates.py            # SHA-256 duplicate detector & safe cleanup
│   ├── archive_inspector.py     # Smart ZIP inspection & safe extraction
│   ├── history.py               # JSON transaction log & single/batch restore
│   ├── settings.py              # Persisted settings & category rule sanitization
│   ├── stats.py                 # Storage statistics & category breakdown
│   └── watcher.py               # Background auto-organize monitor thread
├── web/
│   ├── server.py                # Localhost ThreadingHTTPServer & REST API
│   └── static/
│       ├── index.html           # 5-screen desktop UI shell (Stitch design system)
│       ├── styles.css           # Light & dark theme tokens and layout styles
│       └── app.js               # Interactive client wired to all REST endpoints
└── tests/
    └── test_filely.py           # Unit & API integration tests
```

---

## Requirements

- **Python 3.9+** (tested on Python 3.12)
- **No external packages** — runs entirely on the Python Standard Library (no `pip install` needed)

---

## How to Run

### Option 1 — Windows Launcher (Easiest)

Double-click **`run_filely.bat`** in the project folder. It starts the local server and opens Filely in your browser automatically.

### Option 2 — Terminal / PowerShell

1. Open PowerShell or Command Prompt and navigate to the project folder:

   ```powershell
   cd "C:\Users\cess\Desktop\Projects\PERSONAL PROJECTS\Filely"
   ```

2. Launch Filely:

   ```powershell
   python main.py
   ```

3. Your browser opens automatically at **`http://127.0.0.1:8765`**.
4. To stop the server, press **`Ctrl + C`** in the terminal window.

### Optional Flags

```powershell
python main.py --cli                     # Run classic console organizer (no UI)
python main.py --port 9000               # Use a custom port if 8765 is busy
python main.py --folder "C:\TestDir"     # Try Filely on a separate test folder
python main.py --no-browser              # Start server without opening browser
```

### Runtime Files & Safety

- Settings and history are stored locally in **`data/settings.json`** and **`data/history.json`** (ignored by git).
- Removed duplicates go to **`<target-folder>/.filely_trash/`** by default so they can be restored from **Restore & History**.
- Partial downloads (`.crdownload`, `.part`, `.tmp`, `.opdownload`) and OS metadata files (`desktop.ini`, `Thumbs.db`, `.DS_Store`) are skipped automatically.

### Troubleshooting

- **Port `8765` already in use:** Run `python main.py --port 9000` and open `http://127.0.0.1:9000`.
- **Browser doesn't open automatically:** Open `http://127.0.0.1:8765` manually while the terminal is running.
- **`python` is not recognized:** Try `py main.py` instead, or verify Python is added to your `PATH`.

### Run Tests

```powershell
python -m unittest discover -s tests -v
```

---

## Roadmap

- [x] Phase 1 — Console File Organizer
- [x] Phase 2 — GUI (Local Web Desktop Interface)
- [x] Phase 3 — Automatic Folder Monitoring
- [x] Phase 4 — Duplicate Detection (SHA-256)
- [x] Phase 5 — Smart ZIP Inspection & Safe Extraction
- [x] Phase 6 — Restore & History
- [x] Phase 7 — Storage Statistics & Overview
- [x] Phase 8 — Settings & Rules
- [x] Phase 9 — Windows Launcher (`run_filely.bat`)
- [ ] Phase 10 — AI Features (Optional)
