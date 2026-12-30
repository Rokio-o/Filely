import zipfile
from pathlib import Path
from typing import Dict

from organizer.mover import build_unique_path, is_within_directory
from organizer.scanner import format_size


def inspect_zip(zip_path: Path, root_dir: Path) -> Dict:
    """Return metadata and a preview listing of files inside a ZIP archive."""
    target = Path(zip_path)
    root = Path(root_dir).expanduser()

    if not is_within_directory(target, root):
        return {"status": "error", "message": "Archive path is outside target folder."}
    if not target.exists() or not target.is_file():
        return {"status": "error", "message": "Archive file not found."}
    if not zipfile.is_zipfile(target):
        return {"status": "error", "message": "File is not a valid ZIP archive."}

    try:
        with zipfile.ZipFile(target, "r") as archive:
            infos = archive.infolist()
            entries = []
            total_uncompressed = 0
            total_compressed = 0
            file_count = 0

            for info in infos:
                if info.is_dir():
                    continue
                file_count += 1
                total_uncompressed += info.file_size
                total_compressed += info.compress_size
                if len(entries) < 200:
                    entries.append(
                        {
                            "name": info.filename,
                            "size_bytes": info.file_size,
                            "size_formatted": format_size(info.file_size),
                            "compressed_bytes": info.compress_size,
                            "compressed_formatted": format_size(info.compress_size),
                        }
                    )

            ratio = 0.0
            if total_uncompressed > 0:
                ratio = max(0.0, (1 - total_compressed / total_uncompressed) * 100)

            return {
                "status": "ok",
                "name": target.name,
                "path": str(target),
                "file_count": file_count,
                "truncated": file_count > 200,
                "total_uncompressed_bytes": total_uncompressed,
                "total_uncompressed_formatted": format_size(total_uncompressed),
                "total_compressed_bytes": total_compressed,
                "total_compressed_formatted": format_size(total_compressed),
                "compression_savings_pct": round(ratio, 1),
                "entries": entries,
            }
    except (zipfile.BadZipFile, OSError) as exc:
        return {"status": "error", "message": str(exc)}


def extract_zip_safely(zip_path: Path, root_dir: Path) -> Dict:
    """Extract a ZIP archive into a new sibling folder with Zip Slip protection."""
    target = Path(zip_path)
    root = Path(root_dir).expanduser()

    if not is_within_directory(target, root):
        return {"status": "error", "message": "Archive path is outside target folder."}
    if not target.exists() or not zipfile.is_zipfile(target):
        return {"status": "error", "message": "File is not a valid ZIP archive."}

    extract_dir = build_unique_path(target.parent / target.stem)
    try:
        extract_dir.mkdir(parents=True, exist_ok=True)
        extracted_count = 0
        with zipfile.ZipFile(target, "r") as archive:
            for info in archive.infolist():
                member_path = (extract_dir / info.filename).resolve()
                if not is_within_directory(member_path, extract_dir):
                    return {
                        "status": "error",
                        "message": f"Blocked unsafe archive path: {info.filename}",
                    }
            archive.extractall(extract_dir)
            extracted_count = sum(1 for info in archive.infolist() if not info.is_dir())

        return {
            "status": "ok",
            "extracted_to": str(extract_dir),
            "extracted_count": extracted_count,
            "message": f"Extracted {extracted_count} file(s) to {extract_dir.name}/",
        }
    except (zipfile.BadZipFile, OSError) as exc:
        return {"status": "error", "message": str(exc)}
