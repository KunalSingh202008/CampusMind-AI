"""Local activity logging for dashboard telemetry."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ActivityLogger:
    """Persists recent user and system events locally in JSON."""

    def __init__(self, log_path: Path, max_entries: int = 50) -> None:
        self.log_path = Path(log_path)
        self.max_entries = max_entries
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def read_events(self, limit: int = 10) -> list[dict[str, Any]]:
        if not self.log_path.exists():
            return []
        try:
            data = json.loads(self.log_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data[:limit]
        except Exception:
            return []
        return []

    def log(self, event_type: str, detail: str) -> None:
        events = self.read_events(limit=self.max_entries)
        events.insert(
            0,
            {
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                "event": event_type,
                "detail": detail,
            },
        )
        self.log_path.write_text(
            json.dumps(events[: self.max_entries], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
