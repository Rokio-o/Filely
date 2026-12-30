import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from config import TRASH_FOLDER_NAME
from organizer.mover import build_unique_path, is_within_directory, move_file
from organizer.scanner import format_size, iter_all_files

HASH_CHUNK_SIZE = 1024 * 1024  # 1 MB chunks keep memory usage low on large files


def compute_sha256(file_path: Path) -> str:
    """Compute the SHA-256 hex digest of a file using chunked reads."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(HASH_CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def find_duplicates(folder_path: Path, include_subfolders: bool = True) -> Dict:
    """Detect exact duplicate files by grouping first by size, then by SHA-256."""
    folder = Path(folder_path).expanduser()
    if not folder.exists() or not folder.is_dir():
        return {
            "folder": str(folder),
            "groups": [],
            "group_count": 0,
            "duplicate_file_count": 0,
            "reclaimable_bytes": 0,
            "reclaimable_formatted": "0 B",
            "scanned_at": datetime.now(tz=timezone.utc).isoformat(),
        }

    # First pass: group by byte size (instant, avoids hashing unique files)
    by_size: Dict[int, List[Path]] = {}
    for file_path in iter_all_files(folder, include_subfolders=include_subfolders):
        try:
            size = file_path.stat().st_size
        except OSError:
            continue
        if size == 0:
            continue
        by_size.setdefault(size, []).append(file_path)

    # Second pass: hash only size-colliding candidates
    groups = []
    total_reclaimable = 0
    total_dupes = 0

    for size, candidates in by_size.items():
        if len(candidates) < 2:
            continue

        by_hash: Dict[str, List[Path]] = {}
        for candidate in candidates:
            try:
                file_hash = compute_sha256(candidate)
            except OSError:
                continue
            by_hash.setdefault(file_hash, []).append(candidate)

        for file_hash, matches in by_hash.items():
            if len(matches) < 2:
                continue

            # Sort copies so the recommended file to keep is first:
            # prefer organized subfolder copies over root copies, then newest mtime
            def sort_key(p: Path):
                rel_parts = p.relative_to(folder).parts
                is_in_subfolder = 0 if len(rel_parts) > 1 else 1
                try:
                    mtime = p.stat().st_mtime
                except OSError:
                    mtime = 0
                return (is_in_subfolder, -mtime, p.name.lower())

            ordered = sorted(matches, key=sort_key)
            copies = []
            for index, path in enumerate(ordered):
                try:
                    stat = path.stat()
                    mod_iso = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                except OSError:
                    mod_iso = ""
                copies.append(
                    {
                        "name": path.name,
                        "path": str(path),
                        "relative_path": str(path.relative_to(folder)).replace("\\", "/"),
                        "size_bytes": size,
                        "size_formatted": format_size(size),
                        "modified_at": mod_iso,
                        "recommended_keep": index == 0,
                    }
                )

            reclaimable = size * (len(ordered) - 1)
            total_reclaimable += reclaimable
            total_dupes += len(ordered) - 1

            groups.append(
                {
                    "hash": file_hash,
                    "hash_short": f"sha256:{file_hash[:8]}…{file_hash[-4:]}",
                    "display_name": ordered[0].name,
                    "size_bytes": size,
                    "size_formatted": format_size(size),
                    "reclaimable_bytes": reclaimable,
                    "reclaimable_formatted": format_size(reclaimable),
                    "copies": copies,
                }
            )

    groups.sort(key=lambda g: g["reclaimable_bytes"], reverse=True)

    return {
        "folder": str(folder),
        "groups": groups,
        "group_count": len(groups),
        "duplicate_file_count": total_dupes,
        "reclaimable_bytes": total_reclaimable,
        "reclaimable_formatted": format_size(total_reclaimable),
        "scanned_at": datetime.now(tz=timezone.utc).isoformat(),
    }


def remove_duplicates(folder_path: Path, paths: List[str], mode: str = "trash") -> Dict:
    """Remove selected duplicate copies safely (move to .filely_trash or delete)."""
    root = Path(folder_path).expanduser()
    trash_dir = root / TRASH_FOLDER_NAME
    entries = []
    removed_bytes = 0
    errors = []

    for raw_path in paths:
        target = Path(raw_path)
        if not is_within_directory(target, root):
            errors.append({"file_name": target.name, "message": "Path is outside target folder."})
            continue
        if not target.exists() or not target.is_file():
            errors.append({"file_name": target.name, "message": "File not found."})
            continue

        try:
            size_bytes = target.stat().st_size
        except OSError as exc:
            errors.append({"file_name": target.name, "message": str(exc)})
            continue

        if mode == "permanent":
            try:
                target.unlink()
                removed_bytes += size_bytes
                entries.append(
                    {
                        "file_name": target.name,
                        "source": str(target),
                        "destination": "(permanently deleted)",
                        "category": "Duplicates",
                        "status": "deleted",
                        "size_bytes": size_bytes,
                        "message": "Permanently deleted duplicate copy.",
                    }
                )
            except OSError as exc:
                errors.append({"file_name": target.name, "message": str(exc)})
        else:
            dest_name = build_unique_path(trash_dir / target.name).name
            result = move_file(target, trash_dir, conflict_policy="rename", target_filename=dest_name)
            if result["status"] == "moved":
                removed_bytes += size_bytes
                entries.append(
                    {
                        "file_name": target.name,
                        "source": str(target),
                        "destination": result["destination"],
                        "category": "Duplicates",
                        "status": "trashed",
                        "size_bytes": size_bytes,
                        "message": "Moved to .filely_trash (recoverable).",
                    }
                )
            else:
                errors.append({"file_name": target.name, "message": result["message"]})

    return {
        "entries": entries,
        "removed_count": len(entries),
        "removed_bytes": removed_bytes,
        "removed_formatted": format_size(removed_bytes),
        "errors": errors,
    }
