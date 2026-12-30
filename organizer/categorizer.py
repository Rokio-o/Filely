from pathlib import Path
from typing import Dict, List, Optional

from config import COMPOUND_EXTENSIONS, FILE_CATEGORIES


def get_extension(file_path: Path) -> str:
    """Return the normalized lowercase file extension, preserving compound ones."""
    lower_name = file_path.name.lower()
    for compound in COMPOUND_EXTENSIONS:
        if lower_name.endswith(compound):
            return compound
    return file_path.suffix.lower()


def get_category(file_path: Path, categories: Optional[Dict[str, List[str]]] = None) -> str:
    """Return the category name matching a file's extension, or 'Others'."""
    rules = categories if categories is not None else FILE_CATEGORIES
    ext = get_extension(file_path)
    if not ext:
        return "Others"

    for category, extensions in rules.items():
        normalized = [e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions]
        if ext in normalized:
            return category
    return "Others"
