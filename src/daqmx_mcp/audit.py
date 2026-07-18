from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AuditLogger:
    def __init__(self, path: Path, verbosity: str):
        self.path = path
        self.verbosity = verbosity

    def write(self, operation: str, outcome: str, **metadata: Any) -> None:
        event = {"timestamp": datetime.now(timezone.utc).isoformat(), "operation": operation, "outcome": outcome}
        if self.verbosity != "minimal":
            event.update(metadata)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, sort_keys=True, default=str) + "\n")
        except OSError as exc:
            logging.getLogger(__name__).warning("audit log write failed: %s", exc)
