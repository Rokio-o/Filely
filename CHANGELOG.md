# Changelog

All notable changes to Filely are documented here.

---

## [2.0.0] — 2026-12-30

### Added
- Full web-based GUI (local `ThreadingHTTPServer` on port 8765, opens in browser automatically)
- Storage overview dashboard — folder size, organized vs. unsorted breakdown, category bar chart, recent activity feed
- Scan & Organize view — preview files before moving, per-file selection, category and text filter
- Smart ZIP Inspector — inspect archive contents and compression ratio before extracting; Zip-Slip-protected extraction
- Duplicate Detector — exact SHA-256 matching with size pre-filter, recommended keep flag, recoverable trash or permanent removal
- Restore & History — persistent JSON run log with one-click undo for individual files or entire runs
- Auto-Watch — background polling thread that organizes new downloads on a configurable interval
- Settings panel — target folder picker, conflict policy, cleanup mode, watcher interval, dark/light theme, custom category extension rules
- Standalone Windows `.exe` via PyInstaller (single file, no Python required)
- GitHub Actions workflow — automatically builds and publishes `Filely.exe` on every `v*` release tag
- Compound extension handling (`.tar.gz`, `.tar.bz2`, `.tar.xz`)
- Partial-file filter — skips `.crdownload`, `.part`, `.tmp`, `.opdownload` files

### Changed
- Data directory redirected to `AppData\Local\Filely` when running as a frozen `.exe`
- Port-conflict error now shows a clear human-readable message instead of a raw traceback

---

## [1.0.0] — Initial release

### Added
- Phase 1 console organizer — scan Downloads folder, detect extensions, categorize files, create destination folders, move files
- `config.py` with full category extension map
- `organizer/` package: `scanner`, `categorizer`, `mover`, `settings`, `history`
- `run_filely.bat` Windows launcher
