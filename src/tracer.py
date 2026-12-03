import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from src.config import DEFAULT_TRACE_PATH


def log_trace(event: dict[str, Any], trace_path: str | Path = DEFAULT_TRACE_PATH) -> Path:
    path = Path(trace_path)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **event,
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return path