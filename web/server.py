import json
import mimetypes
import platform
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from config import APP_NAME, APP_VERSION
from organizer.archive_inspector import extract_zip_safely, inspect_zip
from organizer.categorizer import get_category
from organizer.duplicates import find_duplicates, remove_duplicates
from organizer.history import clear_history, get_history, record_run, restore_entry, restore_run
from organizer.mover import is_within_directory, move_file
from organizer.scanner import get_files, scan_folder
from organizer.settings import load_settings, reset_settings, save_settings
from organizer.stats import compute_storage_stats
from organizer.watcher import FolderWatcher

STATIC_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "web" / "static"


class FilelyApp:
    """Shared application controller coordinating modules and background watcher."""

    def __init__(self, folder_override: Optional[Path] = None):
        self.folder_override = Path(folder_override).expanduser().resolve() if folder_override else None
        self._lock = threading.Lock()
        self._cached_duplicates: Optional[Dict] = None
        self.watcher = FolderWatcher(self.auto_organize_once)
        settings = self.get_effective_settings()
        self.watcher.set_interval(settings["auto_watch_interval"])
        if settings["auto_watch_enabled"]:
            self.watcher.start(settings["auto_watch_interval"])

    def get_effective_settings(self) -> Dict:
        settings = load_settings()
        if self.folder_override is not None:
            settings["target_folder"] = str(self.folder_override)
        return settings

    def get_target_folder(self) -> Path:
        return Path(self.get_effective_settings()["target_folder"]).expanduser()

    def invalidate_duplicates(self) -> None:
        with self._lock:
            self._cached_duplicates = None

    def get_state(self) -> Dict:
        settings = self.get_effective_settings()
        folder = Path(settings["target_folder"])
        return {
            "app_name": APP_NAME,
            "version": APP_VERSION,
            "python_version": platform.python_version(),
            "settings": settings,
            "target_exists": folder.exists() and folder.is_dir(),
            "folder_display": _display_folder(folder),
            "watcher": self.watcher.status(),
            "category_count": len(settings["categories"]) + 1,
        }

    def get_overview(self, refresh_duplicates: bool = False) -> Dict:
        settings = self.get_effective_settings()
        folder = Path(settings["target_folder"])
        stats = compute_storage_stats(folder, settings["categories"])
        history = get_history(limit=20)

        with self._lock:
            dupes = self._cached_duplicates
        if dupes is None or refresh_duplicates:
            dupes = find_duplicates(
                folder,
                include_subfolders=settings["include_subfolders_for_duplicates"],
            )
            with self._lock:
                self._cached_duplicates = dupes

        return {
            "stats": stats,
            "recent_activity": history["recent_activity"],
            "total_runs": history["total_runs"],
            "duplicates_summary": {
                "group_count": dupes["group_count"],
                "duplicate_file_count": dupes["duplicate_file_count"],
                "reclaimable_bytes": dupes["reclaimable_bytes"],
                "reclaimable_formatted": dupes["reclaimable_formatted"],
                "scanned_at": dupes["scanned_at"],
            },
            "watcher": self.watcher.status(),
            "folder_display": _display_folder(folder),
        }

    def scan(self) -> Dict:
        settings = self.get_effective_settings()
        result = scan_folder(Path(settings["target_folder"]), settings["categories"])
        result["folder_display"] = _display_folder(Path(settings["target_folder"]))
        return result

    def organize(self, paths: Optional[List[str]] = None, action_type: str = "organize") -> Dict:
        settings = self.get_effective_settings()
        folder = Path(settings["target_folder"])
        categories = settings["categories"]
        policy = settings["conflict_policy"]

        if paths is None:
            targets = get_files(folder)
        else:
            targets = []
            for raw in paths:
                candidate = Path(raw)
                if is_within_directory(candidate, folder) and candidate.is_file():
                    targets.append(candidate)

        entries = []
        moved = 0
        skipped = 0
        errors = 0

        for file_path in targets:
            category = get_category(file_path, categories)
            destination_folder = folder / category
            result = move_file(file_path, destination_folder, conflict_policy=policy)
            status = result["status"]
            if status == "moved":
                moved += 1
            elif status == "skipped":
                skipped += 1
            else:
                errors += 1

            entries.append(
                {
                    "file_name": file_path.name,
                    "source": result["source"],
                    "destination": result["destination"],
                    "category": category,
                    "status": status,
                    "size_bytes": result["size_bytes"],
                    "message": result["message"],
                }
            )

        run = record_run(action_type, entries, str(folder)) if entries else None
        if moved > 0:
            self.invalidate_duplicates()

        return {
            "status": "ok",
            "moved": moved,
            "skipped": skipped,
            "errors": errors,
            "run_number": run["run_number"] if run else None,
            "entries": entries,
        }

    def auto_organize_once(self) -> Dict:
        folder = self.get_target_folder()
        if not folder.exists() or not folder.is_dir():
            return {"moved": 0, "skipped": 0, "errors": 0}
        pending = get_files(folder)
        if not pending:
            return {"moved": 0, "skipped": 0, "errors": 0}
        return self.organize(paths=[str(p) for p in pending], action_type="auto-watch")

    def scan_duplicates(self, include_subfolders: Optional[bool] = None) -> Dict:
        settings = self.get_effective_settings()
        use_subfolders = (
            settings["include_subfolders_for_duplicates"]
            if include_subfolders is None
            else bool(include_subfolders)
        )
        result = find_duplicates(Path(settings["target_folder"]), include_subfolders=use_subfolders)
        with self._lock:
            self._cached_duplicates = result
        return result

    def delete_duplicates(self, paths: List[str], mode: Optional[str] = None) -> Dict:
        settings = self.get_effective_settings()
        folder = Path(settings["target_folder"])
        effective_mode = mode if mode in ("trash", "permanent") else settings["duplicate_delete_mode"]
        result = remove_duplicates(folder, paths, mode=effective_mode)
        if result["entries"]:
            record_run("duplicate-cleanup", result["entries"], str(folder))
            self.invalidate_duplicates()
        return result

    def update_settings(self, updates: Dict) -> Dict:
        prev_folder = self.get_target_folder()
        if "target_folder" in updates and self.folder_override is not None:
            self.folder_override = None
        updated = save_settings(updates)
        if Path(updated["target_folder"]) != prev_folder:
            self.invalidate_duplicates()

        self.watcher.set_interval(updated["auto_watch_interval"])
        if updated["auto_watch_enabled"]:
            self.watcher.start(updated["auto_watch_interval"])
        else:
            self.watcher.stop()
        return updated


def _display_folder(folder: Path) -> str:
    home = Path.home()
    try:
        rel = folder.resolve().relative_to(home.resolve())
        return "~" if str(rel) == "." else f"~/{str(rel).replace(chr(92), '/')}"
    except (ValueError, OSError):
        return str(folder)


def _pick_folder_dialog(initial_dir: str) -> Optional[str]:
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askdirectory(initialdir=initial_dir, title="Select target folder for Filely")
        root.destroy()
        return selected or None
    except Exception:
        return None


def make_handler(app: FilelyApp):
    class FilelyRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            # Keep console output clean
            return

        def _send_json(self, payload: Dict, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> Dict:
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                return {}

        def _serve_static(self, rel_path: str) -> None:
            safe_rel = rel_path.lstrip("/") or "index.html"
            file_path = (STATIC_DIR / safe_rel).resolve()
            if not is_within_directory(file_path, STATIC_DIR) or not file_path.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
                return

            mime_type, _ = mimetypes.guess_type(str(file_path))
            content = file_path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            route = parsed.path
            query = parse_qs(parsed.query)

            try:
                if route == "/api/state":
                    self._send_json(app.get_state())
                elif route == "/api/overview":
                    refresh = query.get("refresh", ["false"])[0].lower() == "true"
                    self._send_json(app.get_overview(refresh_duplicates=refresh))
                elif route == "/api/scan":
                    self._send_json(app.scan())
                elif route == "/api/duplicates":
                    sub_param = query.get("include_subfolders", [None])[0]
                    include_sub = None if sub_param is None else sub_param.lower() == "true"
                    self._send_json(app.scan_duplicates(include_subfolders=include_sub))
                elif route == "/api/history":
                    self._send_json(get_history(limit=100))
                elif route == "/api/settings":
                    self._send_json(app.get_effective_settings())
                elif route.startswith("/api/"):
                    self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)
                else:
                    self._serve_static(route)
            except Exception as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            route = parsed.path
            body = self._read_json()

            try:
                if route == "/api/organize":
                    paths = body.get("paths")
                    if paths is not None and not isinstance(paths, list):
                        self._send_json({"error": "paths must be a list"}, HTTPStatus.BAD_REQUEST)
                        return
                    self._send_json(app.organize(paths=paths))
                elif route == "/api/duplicates/remove":
                    paths = body.get("paths", [])
                    if not isinstance(paths, list) or not paths:
                        self._send_json({"error": "Select at least one duplicate copy."}, HTTPStatus.BAD_REQUEST)
                        return
                    mode = body.get("mode")
                    self._send_json(app.delete_duplicates(paths, mode=mode))
                elif route == "/api/zip/inspect":
                    raw_path = body.get("path", "")
                    result = inspect_zip(Path(raw_path), app.get_target_folder())
                    status = HTTPStatus.OK if result.get("status") == "ok" else HTTPStatus.BAD_REQUEST
                    self._send_json(result, status)
                elif route == "/api/zip/extract":
                    raw_path = body.get("path", "")
                    result = extract_zip_safely(Path(raw_path), app.get_target_folder())
                    status = HTTPStatus.OK if result.get("status") == "ok" else HTTPStatus.BAD_REQUEST
                    if result.get("status") == "ok":
                        app.invalidate_duplicates()
                    self._send_json(result, status)
                elif route == "/api/history/restore-entry":
                    run_number = int(body.get("run_number", 0))
                    entry_id = str(body.get("entry_id", ""))
                    result = restore_entry(run_number, entry_id)
                    if result.get("status") == "restored":
                        app.invalidate_duplicates()
                    self._send_json(result)
                elif route == "/api/history/restore-run":
                    run_number = int(body.get("run_number", 0))
                    result = restore_run(run_number)
                    if result.get("restored", 0) > 0:
                        app.invalidate_duplicates()
                    self._send_json(result)
                elif route == "/api/history/clear":
                    self._send_json(clear_history())
                elif route == "/api/settings":
                    updated = app.update_settings(body)
                    self._send_json({"status": "ok", "settings": updated, "watcher": app.watcher.status()})
                elif route == "/api/settings/reset":
                    app.folder_override = None
                    defaults = reset_settings()
                    app.watcher.stop()
                    app.invalidate_duplicates()
                    self._send_json({"status": "ok", "settings": defaults, "watcher": app.watcher.status()})
                elif route == "/api/watcher/toggle":
                    enabled = bool(body.get("enabled", not app.watcher.is_running))
                    updated = app.update_settings({"auto_watch_enabled": enabled})
                    self._send_json({"status": "ok", "settings": updated, "watcher": app.watcher.status()})
                elif route == "/api/browse-folder":
                    selected = _pick_folder_dialog(str(app.get_target_folder()))
                    if selected:
                        self._send_json({"status": "ok", "path": selected})
                    else:
                        self._send_json({"status": "cancelled"})
                else:
                    self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)
            except Exception as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    return FilelyRequestHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    folder_override: Optional[Path] = None,
):
    app = FilelyApp(folder_override=folder_override)
    handler = make_handler(app)
    try:
        server = ThreadingHTTPServer((host, port), handler)
    except OSError:
        print(
            f"\n[Filely] ERROR: Port {port} is already in use.\n"
            f"  Another Filely window may already be open in your browser.\n"
            f"  If not, try: python main.py --port 8766\n"
        )
        raise SystemExit(1)
    server.filely_app = app  # type: ignore[attr-defined]
    return server


def start_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
    folder_override: Optional[Path] = None,
) -> None:
    server = create_server(host=host, port=port, folder_override=folder_override)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}"
    print(f"Filely {APP_VERSION} running at {url}")
    print(f"Target folder: {server.filely_app.get_target_folder()}")
    print("Press Ctrl+C to stop.")

    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Filely...")
    finally:
        server.filely_app.watcher.stop()
        server.server_close()
