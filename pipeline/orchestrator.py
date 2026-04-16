from __future__ import annotations
import json
import time
from pathlib import Path
from pipeline.agent_runner import run_agent
from pipeline.event_logger import EventLogger

AGENTS = ["analyst", "spec-writer", "qa-writer"]

# Maps agent name → context key used by subsequent agents
CONTEXT_KEYS = {
    "analyst": "Analysis",
    "spec-writer": "Spec",
    "qa-writer": "Acceptance Criteria",
}


class Orchestrator:
    def __init__(
        self,
        run_dir: Path,
        agents_dir: Path,
        project_dir: Path,
        event_logger: EventLogger,
    ) -> None:
        self.run_dir = run_dir
        self.agents_dir = agents_dir
        self.project_dir = project_dir
        self.artifacts_dir = run_dir / "artifacts"
        self._logger = event_logger

    def _setup_hooks(self) -> None:
        settings_dir = self.project_dir / ".claude"
        settings_dir.mkdir(exist_ok=True)
        settings_path = settings_dir / "settings.json"

        existing: dict = {}
        if settings_path.exists():
            try:
                existing = json.loads(settings_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                existing = {}

        hook_entries = {
            "PreToolUse": "python -m pipeline.hook_receiver pre_tool_use",
            "PostToolUse": "python -m pipeline.hook_receiver post_tool_use",
        }
        merged_hooks: dict = existing.get("hooks", {})
        for event, command in hook_entries.items():
            existing_entries = merged_hooks.get(event, [])
            present_commands = {
                e["hooks"][0]["command"]
                for e in existing_entries
                if e.get("hooks")
            }
            if command not in present_commands:
                existing_entries = existing_entries + [
                    {"matcher": "", "hooks": [{"type": "command", "command": command}]}
                ]
            merged_hooks[event] = existing_entries

        settings_path.write_text(
            json.dumps({**existing, "hooks": merged_hooks}, indent=2),
            encoding="utf-8",
        )

    def _read_artifact(self, artifacts: dict[str, str]) -> str:
        path_str = artifacts.get("output", "")
        if path_str:
            p = Path(path_str)
            if p.exists():
                return p.read_text(encoding="utf-8", errors="ignore")
        return ""

    def run(self, story_path: Path) -> None:
        story = story_path.read_text(encoding="utf-8")
        self._setup_hooks()
        self._logger.emit("pipeline_started", story=story)
        start_time = time.monotonic()

        context: dict[str, str] = {"User Story": story}

        for agent in AGENTS:
            role_file = self.agents_dir / f"{agent}.md"
            artifact_dir = self.artifacts_dir / agent

            self._logger.emit("agent_queued", agent=agent)

            artifacts = run_agent(
                agent=agent,
                role_file=role_file,
                context=context,
                artifact_dir=artifact_dir,
                run_dir=self.run_dir,
                event_logger=self._logger,
            )

            output = self._read_artifact(artifacts)
            context_key = CONTEXT_KEYS[agent]
            context[context_key] = output

        self._logger.emit(
            "pipeline_completed",
            duration_s=time.monotonic() - start_time,
            success=True,
        )
