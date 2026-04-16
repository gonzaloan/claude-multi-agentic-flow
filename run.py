#!/usr/bin/env python3
"""
Usage:
  python run.py stories/example.md
"""
from __future__ import annotations
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from pipeline.event_logger import EventLogger
from pipeline.orchestrator import Orchestrator
from dashboard.server import set_run_dir, start_server


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python run.py <story.md>")
        sys.exit(1)

    story_path = Path(sys.argv[1])
    if not story_path.exists():
        print(f"Story file not found: {story_path}")
        sys.exit(1)

    run_id = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    run_dir = Path("runs") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    project_dir = Path(__file__).parent
    event_logger = EventLogger(run_dir)
    set_run_dir(run_dir)

    server = start_server(port=8765)
    print(f"Dashboard: http://localhost:8765  (run: {run_id})")
    time.sleep(0.3)

    try:
        webbrowser.open("http://localhost:8765")
    except Exception:
        pass

    orchestrator = Orchestrator(run_dir, project_dir / "agents", project_dir, event_logger)

    try:
        orchestrator.run(story_path)
        print(f"\nPipeline complete. Artifacts in: runs/{run_id}/artifacts/")
    except KeyboardInterrupt:
        print("\nInterrupted.")
    except Exception as e:
        print(f"\nPipeline failed: {e}")

    try:
        input("\nPress Enter to stop the server...")
    except (EOFError, KeyboardInterrupt):
        pass

    server.shutdown()


if __name__ == "__main__":
    main()
