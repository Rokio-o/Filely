import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Optional


class FolderWatcher:
    """Background polling watcher that auto-organizes new files when enabled."""

    def __init__(self, organize_callback: Callable[[], Dict], interval: int = 10):
        self._organize_callback = organize_callback
        self._interval = max(3, int(interval))
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._last_check: Optional[str] = None
        self._last_moved: int = 0
        self._last_error: Optional[str] = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def set_interval(self, interval: int) -> None:
        with self._lock:
            self._interval = max(3, min(300, int(interval)))

    def start(self, interval: Optional[int] = None) -> None:
        with self._lock:
            if interval is not None:
                self._interval = max(3, min(300, int(interval)))
            if self.is_running:
                return
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_loop, daemon=True, name="FilelyWatcher")
            self._thread.start()

    def stop(self) -> None:
        with self._lock:
            self._stop_event.set()
            thread = self._thread
        if thread and thread.is_alive():
            thread.join(timeout=2)
        with self._lock:
            self._thread = None

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                result = self._organize_callback()
                with self._lock:
                    self._last_check = datetime.now(tz=timezone.utc).isoformat()
                    self._last_moved = int(result.get("moved", 0))
                    self._last_error = None
            except Exception as exc:
                with self._lock:
                    self._last_check = datetime.now(tz=timezone.utc).isoformat()
                    self._last_error = str(exc)

            with self._lock:
                wait_seconds = self._interval
            self._stop_event.wait(wait_seconds)

    def status(self) -> Dict:
        with self._lock:
            return {
                "running": self.is_running,
                "interval": self._interval,
                "last_check": self._last_check,
                "last_moved": self._last_moved,
                "last_error": self._last_error,
            }
