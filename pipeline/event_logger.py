from __future__ import annotations
import json
import threading
from datetime import datetime, timezone
from pathlib import Path


class EventLogger:
    def __init__(self, run_dir: Path) -> None:
        self._path = run_dir / "events.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def emit(self, event_type: str, **kwargs) -> None:
        payload = {"ts": datetime.now(timezone.utc).isoformat(), "type": event_type, **kwargs}
        with self._lock:
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(payload, default=str) + "\n")

    @property
    def path(self) -> Path:
        return self._path
