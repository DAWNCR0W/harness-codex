"""Common helpers shared across the Harness Codex package."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

SCHEMA_VERSION = "1.0"
DEFAULT_EXECUTION_MODES = ["virtual-team", "delegated-subagents", "hybrid"]
DEFAULT_PATTERNS = [
    "pipeline",
    "fan-out-fan-in",
    "expert-pool",
    "producer-reviewer",
    "supervisor",
    "hierarchical-delegation",
]
RUN_STATES = {
    "created",
    "prepared",
    "running",
    "awaiting_review",
    "awaiting_user_input",
    "blocked",
    "completed",
    "partially_completed",
    "failed",
    "archived",
}
TASK_STATES = {
    "pending",
    "ready",
    "in_progress",
    "awaiting_review",
    "completed",
    "blocked",
    "failed",
    "skipped",
}


def utc_now() -> str:
    """Return an RFC3339-like UTC timestamp without microseconds."""

    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def slugify(text: str) -> str:
    """Turn arbitrary text into a filesystem-friendly slug."""

    value = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return value or "item"


def ensure_directory(path: Path) -> Path:
    """Create *path* and its parents if needed and return the path."""

    path.mkdir(parents=True, exist_ok=True)
    return path


def write_text(path: Path, content: str) -> Path:
    """Write UTF-8 text while creating parent directories."""

    ensure_directory(path.parent)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    return path


def write_json(path: Path, payload: Dict[str, Any]) -> Path:
    """Write a JSON document with stable formatting."""

    ensure_directory(path.parent)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=False, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def read_json(path: Path) -> Dict[str, Any]:
    """Read a JSON file into a dictionary."""

    return json.loads(path.read_text(encoding="utf-8"))
