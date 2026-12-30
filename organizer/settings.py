import copy
import json
from pathlib import Path
from typing import Dict, List

from config import DATA_DIR, DEFAULT_SETTINGS, SETTINGS_FILE


def _normalize_extensions(extensions: List[str]) -> List[str]:
    cleaned: List[str] = []
    seen = set()
    for raw in extensions:
        item = str(raw).strip().lower()
        if not item:
            continue
        if not item.startswith("."):
            item = f".{item}"
        if item not in seen:
            seen.add(item)
            cleaned.append(item)
    return cleaned


def _sanitize_categories(raw_categories) -> Dict[str, List[str]]:
    if not isinstance(raw_categories, dict) or not raw_categories:
        return copy.deepcopy(DEFAULT_SETTINGS["categories"])

    result: Dict[str, List[str]] = {}
    for name, exts in raw_categories.items():
        clean_name = str(name).strip()
        if not clean_name or clean_name.lower() == "others":
            continue
        if isinstance(exts, str):
            ext_list = [part for part in exts.replace(",", " ").split() if part.strip()]
        elif isinstance(exts, list):
            ext_list = exts
        else:
            continue
        result[clean_name] = _normalize_extensions(ext_list)

    return result or copy.deepcopy(DEFAULT_SETTINGS["categories"])


def load_settings() -> Dict:
    """Load persisted settings merged with defaults."""
    settings = copy.deepcopy(DEFAULT_SETTINGS)
    if not SETTINGS_FILE.exists():
        return settings

    try:
        stored = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        if isinstance(stored, dict):
            settings.update(stored)
    except (OSError, json.JSONDecodeError):
        return settings

    settings["categories"] = _sanitize_categories(settings.get("categories"))
    if settings.get("conflict_policy") not in ("rename", "skip", "overwrite"):
        settings["conflict_policy"] = "rename"
    if settings.get("duplicate_delete_mode") not in ("trash", "permanent"):
        settings["duplicate_delete_mode"] = "trash"
    if settings.get("theme") not in ("light", "dark"):
        settings["theme"] = "light"
    try:
        settings["auto_watch_interval"] = max(3, min(300, int(settings.get("auto_watch_interval", 10))))
    except (TypeError, ValueError):
        settings["auto_watch_interval"] = 10
    settings["auto_watch_enabled"] = bool(settings.get("auto_watch_enabled", False))
    settings["include_subfolders_for_duplicates"] = bool(
        settings.get("include_subfolders_for_duplicates", True)
    )
    return settings


def save_settings(updates: Dict) -> Dict:
    """Validate, merge, and persist settings updates to disk."""
    current = load_settings()

    if "target_folder" in updates and str(updates["target_folder"]).strip():
        current["target_folder"] = str(Path(str(updates["target_folder"]).strip()).expanduser())
    if updates.get("conflict_policy") in ("rename", "skip", "overwrite"):
        current["conflict_policy"] = updates["conflict_policy"]
    if updates.get("duplicate_delete_mode") in ("trash", "permanent"):
        current["duplicate_delete_mode"] = updates["duplicate_delete_mode"]
    if "include_subfolders_for_duplicates" in updates:
        current["include_subfolders_for_duplicates"] = bool(
            updates["include_subfolders_for_duplicates"]
        )
    if "auto_watch_enabled" in updates:
        current["auto_watch_enabled"] = bool(updates["auto_watch_enabled"])
    if "auto_watch_interval" in updates:
        try:
            current["auto_watch_interval"] = max(3, min(300, int(updates["auto_watch_interval"])))
        except (TypeError, ValueError):
            pass
    if updates.get("theme") in ("light", "dark"):
        current["theme"] = updates["theme"]
    if "categories" in updates:
        current["categories"] = _sanitize_categories(updates["categories"])

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current


def reset_settings() -> Dict:
    """Reset persisted settings back to defaults."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    defaults = copy.deepcopy(DEFAULT_SETTINGS)
    SETTINGS_FILE.write_text(json.dumps(defaults, indent=2), encoding="utf-8")
    return defaults
