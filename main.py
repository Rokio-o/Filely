import argparse
from pathlib import Path

from organizer.categorizer import get_category
from organizer.history import record_run
from organizer.mover import move_file
from organizer.scanner import get_files
from organizer.settings import load_settings
from web.server import start_server


def run_cli(folder_override: Path | None = None) -> None:
    """Run the classic console organizer (Phase 1 compatibility mode)."""
    settings = load_settings()
    downloads_folder = Path(folder_override) if folder_override else Path(settings["target_folder"])
    files = get_files(downloads_folder)

    if not files:
        print(f"No unsorted files found in {downloads_folder}")
        return

    entries = []
    moved = 0
    for file_path in files:
        category = get_category(file_path, settings["categories"])
        destination = downloads_folder / category
        result = move_file(file_path, destination, conflict_policy=settings["conflict_policy"])
        if result["status"] == "moved":
            moved += 1
        entries.append(
            {
                "file_name": file_path.name,
                "source": result["source"],
                "destination": result["destination"],
                "category": category,
                "status": result["status"],
                "size_bytes": result["size_bytes"],
                "message": result["message"],
            }
        )
        print(f"[{result['status'].upper()}] {file_path.name} -> {category}/")

    record_run("cli-organize", entries, str(downloads_folder))
    print(f"\nDone! Moved {moved} of {len(files)} file(s).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Filely — Smart Downloads Folder Organizer")
    parser.add_argument("--cli", action="store_true", help="Run the console organizer instead of the UI")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface for the local web UI")
    parser.add_argument("--port", type=int, default=8765, help="Port for the local web UI")
    parser.add_argument("--folder", type=str, default=None, help="Override target folder path")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser automatically")
    args = parser.parse_args()

    folder = Path(args.folder).expanduser() if args.folder else None

    if args.cli:
        run_cli(folder)
    else:
        start_server(
            host=args.host,
            port=args.port,
            open_browser=not args.no_browser,
            folder_override=folder,
        )


if __name__ == "__main__":
    main()
