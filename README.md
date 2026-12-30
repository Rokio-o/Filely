# Filely

> **Smart Downloads folder organizer for developers — no Python required.**

[![Latest Release](https://img.shields.io/github/v/release/Rokio-o/Filely?label=download&logo=github)](https://github.com/Rokio-o/Filely/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows-blue)](https://github.com/Rokio-o/Filely/releases/latest)
[![License](https://img.shields.io/github/license/Rokio-o/Filely)](LICENSE)

---

## ⬇️ Download

| File | Description |
|---|---|
| **[Filely.exe](https://github.com/Rokio-o/Filely/releases/latest)** | Windows 64-bit — double-click and run, no install needed |

1. Go to the [latest release](https://github.com/Rokio-o/Filely/releases/latest).
2. Download **Filely.exe** under **Assets**.
3. Double-click it. Your browser opens Filely automatically.

> **No Python installation required.** Everything is bundled inside the single `.exe` file.

---

## What it does

Filely scans your Downloads folder and moves files into tidy subfolders:

```
Downloads/
├── Images/        (.jpg, .png, .gif, .webp …)
├── Documents/     (.pdf, .docx, .xlsx, .txt …)
├── Audio/         (.mp3, .flac, .wav …)
├── Videos/        (.mp4, .mkv, .mov …)
├── Installers/    (.exe, .msi, .dmg …)
├── Code/          (.py, .js, .html, .json …)
├── Archives/      (.zip, .tar.gz, .rar …)
└── Others/        (everything else)
```

---

## Features

- **Storage Overview** — real-time folder size, organized vs. unsorted breakdown, category bar chart, and recent activity feed
- **Scan & Organize** — preview files before moving, filter by category, select individual files, handle compound extensions (`.tar.gz`, `.tar.bz2`, `.tar.xz`), configurable conflict policies (`rename`, `skip`, `overwrite`)
- **Smart ZIP Inspector** — inspect archive contents and compression savings before extracting, Zip-Slip-protected extraction
- **Duplicate Detector** — SHA-256 exact-match detection with size pre-filter, recommended keep flag, recoverable `.filely_trash` or permanent removal
- **Restore & History** — persistent run log with one-click undo for individual files or entire runs
- **Auto-Watch** — optional background watcher that organizes new downloads automatically, skips partial files (`.crdownload`, `.part`, `.tmp`)
- **Settings** — target folder, conflict policy, cleanup mode, watcher interval, dark/light theme, custom category extension rules
- **CLI mode** — headless `python main.py --cli` for scripting

---

## Running from source

**Requirements:** Python 3.9+ — no external packages.

```powershell
git clone https://github.com/Rokio-o/Filely.git
cd Filely
python main.py
```

Your browser opens at `http://127.0.0.1:8765`.

### Optional flags

```powershell
python main.py --cli                   # Console-only mode
python main.py --port 9000             # Different port
python main.py --folder "C:\TestDir"   # Target a specific folder
python main.py --no-browser            # Skip auto-opening browser
```

### Run tests

```powershell
python -m unittest discover -s tests -v
```

### Rebuild the .exe

```powershell
pip install pyinstaller
pyinstaller filely.spec --noconfirm
# Output: dist/Filely.exe
```

---

## Project structure

```text
Filely/
├── main.py                   # Entry point — web UI or --cli mode
├── config.py                 # Categories, ignored files, app-wide constants
├── filely.spec               # PyInstaller build config
├── run_filely.bat            # Windows convenience launcher (source runs only)
├── organizer/
│   ├── scanner.py            # File scanning, size formatting, partial-file filter
│   ├── categorizer.py        # Extension → category mapping
│   ├── mover.py              # Safe move engine with conflict handling
│   ├── duplicates.py         # SHA-256 duplicate detector and cleanup
│   ├── archive_inspector.py  # ZIP inspection and Zip-Slip-safe extraction
│   ├── history.py            # JSON transaction log and restore
│   ├── settings.py           # Persisted settings and category sanitization
│   ├── stats.py              # Storage statistics and category breakdown
│   └── watcher.py            # Background auto-organize thread
├── web/
│   ├── server.py             # ThreadingHTTPServer and REST API
│   └── static/
│       ├── index.html        # Single-page desktop UI
│       ├── styles.css        # Light and dark theme
│       └── app.js            # Client wired to all REST endpoints
└── tests/
    └── test_filely.py
```

---

## Runtime data

When running as `.exe`, Filely stores settings and history at:

```
C:\Users\<you>\AppData\Local\Filely\
├── settings.json
└── history.json
```

When running from source, they go in `data/` next to the project files (excluded from git).

---

## Roadmap

- [x] Phase 1 — Console File Organizer
- [x] Phase 2 — Web GUI
- [x] Phase 3 — Automatic Folder Monitoring
- [x] Phase 4 — Duplicate Detection
- [x] Phase 5 — Smart ZIP Inspection & Extraction
- [x] Phase 6 — Restore & History
- [x] Phase 7 — Storage Statistics
- [x] Phase 8 — Settings & Rules
- [x] Phase 9 — Standalone Windows `.exe`
- [ ] Phase 10 — AI Features (Optional)

---

## License

MIT — see [LICENSE](LICENSE).
