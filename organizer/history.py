import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from config import DATA_DIR, HISTORY_FILE
from organizer.mover import move_file
from organizer.scanner import format_size

_LOCK = threading.Lock()


def _load_raw() -> Dict:
    if not HISTORY_FILE.exists():
        return {"next_run_number": 1, "runs": []}
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("runs"), list):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"next_run_number": 1, "runs": []}


def _save_raw(data: Dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def record_run(action_type: str, entries: List[Dict], folder: str) -> Optional[Dict]:
    """Persist a run batch containing file move/cleanup/extract entries."""
    if not entries:
        return None

    with _LOCK:
        data = _load_raw()
        run_number = int(data.get("next_run_number", 1))
        data["next_run_number"] = run_number + 1

        now_iso = datetime.now(tz=timezone.utc).isoformat()
        prepared = []
        for entry in entries:
            size_bytes = int(entry.get("size_bytes", 0))
            prepared.append(
                {
                    "id": entry.get("id") or uuid.uuid4().hex[:12],
                    "file_name": entry.get("file_name") or Path(entry.get("source", "")).name,
                    "source": entry.get("source", ""),
                    "destination": entry.get("destination", ""),
                    "category": entry.get("category", ""),
                    "status": entry.get("status", "moved"),
                    "size_bytes": size_bytes,
                    "size_formatted": format_size(size_bytes),
                    "timestamp": entry.get("timestamp") or now_iso,
                    "message": entry.get("message", ""),
                    "restored": False,
                }
            )

        run = {
            "run_number": run_number,
            "action_type": action_type,
            "folder": folder,
            "created_at": now_iso,
            "entries": prepared,
        }
        data["runs"].insert(0, run)
        # Keep the latest 100 runs so history stays fast
        data["runs"] = data["runs"][:100]
        _save_raw(data)
        return run


def get_history(limit: int = 50) -> Dict:
    """Return history runs and a flattened recent activity list."""
    with _LOCK:
        data = _load_raw()
        runs = data.get("runs", [])[:limit]
        recent = []
        for run in runs:
            for entry in run.get("entries", []):
                recent.append(
                    {
                        **entry,
                        "run_number": run.get("run_number"),
                        "action_type": run.get("action_type"),
                    }
                )
        return {
            "runs": runs,
            "recent_activity": recent[:12],
            "total_runs": len(data.get("runs", [])),
        }


def restore_entry(run_number: int, entry_id: str) -> Dict:
    """Restore a single moved or trashed file back to its original path."""
    with _LOCK:
        data = _load_raw()
        target_entry = None
        for run in data.get("runs", []):
            if run.get("run_number") == run_number:
                for entry in run.get("entries", []):
                    if entry.get("id") == entry_id:
                        target_entry = entry
                        break
                break

        if not target_entry:
            return {"status": "error", "message": "History entry not found."}
        if target_entry.get("restored"):
            return {"status": "skipped", "message": "Entry was already restored."}
        if target_entry.get("status") not in ("moved", "trashed"):
            return {"status": "skipped", "message": "This entry cannot be restored."}

        current_location = Path(target_entry["destination"])
        original_location = Path(target_entry["source"])
        result = move_file(
            current_location,
            original_location.parent,
            conflict_policy="rename",
            target_filename=original_location.name,
        )

        if result["status"] == "moved":
            target_entry["restored"] = True
            target_entry["status"] = "restored"
            target_entry["restored_at"] = datetime.now(tz=timezone.utc).isoformat()
            target_entry["message"] = f"Restored to {result['destination']}"
            _save_raw(data)
            return {"status": "restored", "entry": target_entry, "message": target_entry["message"]}

        return result


def restore_run(run_number: int) -> Dict:
    """Restore every restorable file inside a specific run batch."""
    with _LOCK:
        data = _load_raw()
        target_run = None
        for run in data.get("runs", []):
            if run.get("run_number") == run_number:
                target_run = run
                break

        if not target_run:
            return {"status": "error", "message": f"Run #{run_number} not found.", "restored": 0, "errors": []}

        restored_count = 0
        skipped_count = 0
        errors = []
        now_iso = datetime.now(tz=timezone.utc).isoformat()

        for entry in target_run.get("entries", []):
            if entry.get("restored") or entry.get("status") not in ("moved", "trashed"):
                skipped_count += 1
                continue

            current_location = Path(entry["destination"])
            original_location = Path(entry["source"])
            result = move_file(
                current_location,
                original_location.parent,
                conflict_policy="rename",
                target_filename=original_location.name,
            )
            if result["status"] == "moved":
                entry["restored"] = True
                entry["status"] = "restored"
                entry["restored_at"] = now_iso
                entry["message"] = f"Restored to {result['destination']}"
                restored_count += 1
            else:
                errors.append({"file_name": entry["file_name"], "message": result["message"]})

        _save_raw(data)
        return {
            "status": "ok",
            "run_number": run_number,
            "restored": restored_count,
            "skipped": skipped_count,
            "errors": errors,
        }


def clear_history() -> Dict:
    """Clear stored history entries."""
    with _LOCK:
        _save_raw({"next_run_number": 1, "runs": []})
    return {"status": "ok"}
