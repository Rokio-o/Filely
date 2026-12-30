from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from config import IGNORED_FILENAMES, PARTIAL_EXTENSIONS, TRASH_FOLDER_NAME
from organizer.categorizer import get_category, get_extension


def format_size(num_bytes: int) -> str:
    """Format a byte count into a concise human-readable string."""
    size = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}" if size < 100 else f"{size:.0f} {unit}"
        size /= 1024
    return f"{int(num_bytes)} B"


def is_ignored_file(file_path: Path) -> bool:
    """Return True for OS metadata files and active partial downloads."""
    name_lower = file_path.name.lower()
    if name_lower in IGNORED_FILENAMES:
        return True
    if file_path.suffix.lower() in PARTIAL_EXTENSIONS:
        return True
    return False


def get_files(folder_path: Path) -> List[Path]:
    """Return unsorted top-level files inside the given folder."""
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        return []

    files: List[Path] = []
    for entry in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_file() and not is_ignored_file(entry):
            files.append(entry)
    return files


def scan_folder(
    folder_path: Path,
    categories: Optional[Dict[str, List[str]]] = None,
) -> Dict:
    """Scan top-level files in folder_path and return structured preview data."""
    folder = Path(folder_path).expanduser()
    exists = folder.exists() and folder.is_dir()
    items = []
    total_size = 0
    category_counts: Dict[str, int] = {}

    if exists:
        for file_path in get_files(folder):
            try:
                stat = file_path.stat()
            except OSError:
                continue

            ext = get_extension(file_path)
            category = get_category(file_path, categories)
            dest_folder = folder / category
            total_size += stat.st_size
            category_counts[category] = category_counts.get(category, 0) + 1

            items.append(
                {
                    "name": file_path.name,
                    "path": str(file_path),
                    "relative_path": file_path.name,
                    "extension": ext or "(none)",
                    "category": category,
                    "destination_folder": str(dest_folder),
                    "destination_display": f"{category}/{file_path.name}",
                    "size_bytes": stat.st_size,
                    "size_formatted": format_size(stat.st_size),
                    "modified_at": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                    "is_zip": ext == ".zip",
                }
            )

    return {
        "folder": str(folder),
        "exists": exists,
        "count": len(items),
        "total_size_bytes": total_size,
        "total_size_formatted": format_size(total_size),
        "category_counts": category_counts,
        "files": items,
        "scanned_at": datetime.now(tz=timezone.utc).isoformat(),
    }


def iter_all_files(folder_path: Path, include_subfolders: bool = True) -> List[Path]:
    """Return files in folder_path, skipping Filely's trash folder."""
    folder = Path(folder_path).expanduser()
    if not folder.exists() or not folder.is_dir():
        return []

    if not include_subfolders:
        return get_files(folder)

    results: List[Path] = []
    for entry in folder.rglob("*"):
        if TRASH_FOLDER_NAME in entry.relative_to(folder).parts:
            continue
        if entry.is_file() and not is_ignored_file(entry):
            results.append(entry)
    return results
