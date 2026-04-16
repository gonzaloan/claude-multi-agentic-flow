"""
Claude Code hook receiver — cross-platform (no fcntl).

Invoked by Claude Code hooks:
  PreToolUse  → python -m pipeline.hook_receiver pre_tool_use
  PostToolUse → python -m pipeline.hook_receiver post_tool_use

Reads JSON payload from stdin, appends structured event to $CLIGGS_RUN_DIR/events.jsonl.
"""
from __future__ import annotations
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def main(event_type: str) -> None:
    run_dir_str = os.environ.get("CLIGGS_RUN_DIR", "")
    if not run_dir_str:
        return

    try:
        hook_data = json.loads(sys.stdin.read())
    except (json.JSONDecodeError, EOFError):
        return

    run_dir = Path(run_dir_str)
    events_path = run_dir / "events.jsonl"

    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "type": event_type,
        "agent": os.environ.get("CLIGGS_AGENT", ""),
        **hook_data,
    }

    try:
        events_path.parent.mkdir(parents=True, exist_ok=True)
        with events_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, default=str) + "\n")
    except OSError:
        pass


if __name__ == "__main__":
    event_type = sys.argv[1] if len(sys.argv) > 1 else "hook"
    main(event_type)
