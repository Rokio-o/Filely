import shutil
from pathlib import Path
from typing import Dict, Optional


def is_within_directory(target_path: Path, root_dir: Path) -> bool:
    """Return True if target_path resolves strictly inside root_dir."""
    try:
        target_resolved = target_path.resolve()
        root_resolved = root_dir.resolve()
        target_resolved.relative_to(root_resolved)
        return True
    except (ValueError, OSError):
        return False


def build_unique_path(destination_path: Path) -> Path:
    """Append a numeric suffix like ' (1)' when destination_path already exists."""
    if not destination_path.exists():
        return destination_path

    name = destination_path.name
    parent = destination_path.parent
    stem = destination_path.stem
    suffix = destination_path.suffix

    # Preserve common compound archive extensions such as .tar.gz
    lower_name = name.lower()
    for compound in (".tar.gz", ".tar.bz2", ".tar.xz"):
        if lower_name.endswith(compound):
            stem = name[: -len(compound)]
            suffix = name[-len(compound) :]
            break

    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def move_file(
    file_path: Path,
    destination_folder: Path,
    conflict_policy: str = "rename",
    target_filename: Optional[str] = None,
) -> Dict:
    """Move a file into destination_folder using the selected conflict policy."""
    source = Path(file_path)
    dest_dir = Path(destination_folder)
    filename = target_filename or source.name

    if not source.exists() or not source.is_file():
        return {
            "status": "error",
            "source": str(source),
            "destination": str(dest_dir / filename),
            "size_bytes": 0,
            "message": "Source file does not exist.",
        }

    try:
        size_bytes = source.stat().st_size
        dest_dir.mkdir(parents=True, exist_ok=True)
        destination = dest_dir / filename

        # Moving onto the exact same path is a harmless skip
        if source.resolve() == destination.resolve():
            return {
                "status": "skipped",
                "source": str(source),
                "destination": str(destination),
                "size_bytes": size_bytes,
                "message": "File is already in the destination folder.",
            }

        if destination.exists():
            if conflict_policy == "skip":
                return {
                    "status": "skipped",
                    "source": str(source),
                    "destination": str(destination),
                    "size_bytes": size_bytes,
                    "message": "Skipped because a file with the same name exists.",
                }
            if conflict_policy == "overwrite":
                if source.stat().st_mtime >= destination.stat().st_mtime:
                    destination.unlink()
                else:
                    return {
                        "status": "skipped",
                        "source": str(source),
                        "destination": str(destination),
                        "size_bytes": size_bytes,
                        "message": "Skipped because existing file is newer.",
                    }
            else:
                destination = build_unique_path(destination)

        shutil.move(str(source), str(destination))
        return {
            "status": "moved",
            "source": str(source),
            "destination": str(destination),
            "size_bytes": size_bytes,
            "message": "Moved successfully.",
        }
    except OSError as exc:
        return {
            "status": "error",
            "source": str(source),
            "destination": str(dest_dir / filename),
            "size_bytes": 0,
            "message": str(exc),
        }
