from pathlib import Path
from typing import Dict, List, Optional

from config import CATEGORY_ORDER
from organizer.categorizer import get_category
from organizer.scanner import format_size, iter_all_files


def compute_storage_stats(
    folder_path: Path,
    categories: Optional[Dict[str, List[str]]] = None,
) -> Dict:
    """Compute real storage totals and category breakdowns for folder_path."""
    folder = Path(folder_path).expanduser()
    exists = folder.exists() and folder.is_dir()

    ordered_names = list(categories.keys()) if categories else [c for c in CATEGORY_ORDER if c != "Others"]
    if "Others" not in ordered_names:
        ordered_names.append("Others")

    totals: Dict[str, Dict] = {
        name: {"name": name, "count": 0, "size_bytes": 0} for name in ordered_names
    }

    total_files = 0
    total_size = 0
    organized_files = 0
    unsorted_files = 0
    unsorted_size = 0

    if exists:
        for file_path in iter_all_files(folder, include_subfolders=True):
            try:
                size = file_path.stat().st_size
            except OSError:
                continue

            rel_parts = file_path.relative_to(folder).parts
            cat = get_category(file_path, categories)
            if cat not in totals:
                totals[cat] = {"name": cat, "count": 0, "size_bytes": 0}

            totals[cat]["count"] += 1
            totals[cat]["size_bytes"] += size
            total_files += 1
            total_size += size

            if len(rel_parts) > 1:
                organized_files += 1
            else:
                unsorted_files += 1
                unsorted_size += size

    breakdown = []
    for item in totals.values():
        pct = (item["size_bytes"] / total_size * 100) if total_size > 0 else 0.0
        breakdown.append(
            {
                "name": item["name"],
                "count": item["count"],
                "size_bytes": item["size_bytes"],
                "size_formatted": format_size(item["size_bytes"]),
                "percent": round(pct, 1),
            }
        )

    # Sort descending for the segmented bar summary while preserving stable tile list
    top_categories = sorted(breakdown, key=lambda c: c["size_bytes"], reverse=True)
    top_two = [c for c in top_categories[:2] if c["size_bytes"] > 0]
    top_two_pct = round(sum(c["percent"] for c in top_two), 0)

    return {
        "folder": str(folder),
        "exists": exists,
        "total_files": total_files,
        "total_size_bytes": total_size,
        "total_size_formatted": format_size(total_size),
        "organized_files": organized_files,
        "unsorted_files": unsorted_files,
        "unsorted_size_bytes": unsorted_size,
        "unsorted_size_formatted": format_size(unsorted_size),
        "categories": breakdown,
        "bar_segments": top_categories,
        "top_summary": (
            f"{' & '.join(c['name'] for c in top_two)} account for {int(top_two_pct)}% of disk usage"
            if top_two
            else "No files indexed yet"
        ),
    }
