import json
from pathlib import Path
from unittest.mock import patch
from pipeline.event_logger import EventLogger
from pipeline.orchestrator import Orchestrator

AGENT_NAMES = ["analyst", "spec-writer", "qa-writer"]


def _setup_agents_dir(tmp_path: Path) -> Path:
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()
    for name in AGENT_NAMES:
        (agents_dir / f"{name}.md").write_text(f"You are {name}.", encoding="utf-8")
    return agents_dir


def _mock_run_agent(call_log: list):
    def _impl(agent, role_file, context, artifact_dir, run_dir, timeout=300, event_logger=None):
        call_log.append({"agent": agent, "context_keys": list(context.keys())})
        artifact_dir.mkdir(parents=True, exist_ok=True)
        output_path = artifact_dir / "output.md"
        output_path.write_text(f"Output from {agent}", encoding="utf-8")
        return {"output": str(output_path)}
    return _impl


def test_orchestrator_runs_three_agents(tmp_path):
    agents_dir = _setup_agents_dir(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    logger = EventLogger(run_dir)
    story_path = tmp_path / "story.md"
    story_path.write_text("As a user...", encoding="utf-8")

    call_log = []
    with patch("pipeline.orchestrator.run_agent", _mock_run_agent(call_log)):
        orch = Orchestrator(run_dir, agents_dir, tmp_path, logger)
        orch.run(story_path)

    assert len(call_log) == 3
    assert [c["agent"] for c in call_log] == AGENT_NAMES


def test_orchestrator_passes_story_to_all_agents(tmp_path):
    agents_dir = _setup_agents_dir(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    story_path = tmp_path / "story.md"
    story_path.write_text("As a user...", encoding="utf-8")

    call_log = []
    with patch("pipeline.orchestrator.run_agent", _mock_run_agent(call_log)):
        orch = Orchestrator(run_dir, agents_dir, tmp_path, EventLogger(run_dir))
        orch.run(story_path)

    for call in call_log:
        assert "User Story" in call["context_keys"]


def test_orchestrator_accumulates_context(tmp_path):
    agents_dir = _setup_agents_dir(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    story_path = tmp_path / "story.md"
    story_path.write_text("Story text", encoding="utf-8")

    call_log = []
    with patch("pipeline.orchestrator.run_agent", _mock_run_agent(call_log)):
        orch = Orchestrator(run_dir, agents_dir, tmp_path, EventLogger(run_dir))
        orch.run(story_path)

    # analyst: only User Story
    assert call_log[0]["context_keys"] == ["User Story"]
    # spec-writer: User Story + Analysis
    assert "Analysis" in call_log[1]["context_keys"]
    # qa-writer: User Story + Analysis + Spec
    assert "Analysis" in call_log[2]["context_keys"]
    assert "Spec" in call_log[2]["context_keys"]


def test_orchestrator_writes_hooks_settings(tmp_path):
    agents_dir = _setup_agents_dir(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    story_path = tmp_path / "story.md"
    story_path.write_text("Story", encoding="utf-8")

    with patch("pipeline.orchestrator.run_agent", _mock_run_agent([])):
        orch = Orchestrator(run_dir, agents_dir, tmp_path, EventLogger(run_dir))
        orch.run(story_path)

    settings_path = tmp_path / ".claude" / "settings.json"
    assert settings_path.exists()
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    hooks = settings.get("hooks", {})
    assert "PreToolUse" in hooks
    assert "PostToolUse" in hooks


def test_orchestrator_emits_pipeline_events(tmp_path):
    agents_dir = _setup_agents_dir(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    story_path = tmp_path / "story.md"
    story_path.write_text("Story", encoding="utf-8")
    logger = EventLogger(run_dir)

    with patch("pipeline.orchestrator.run_agent", _mock_run_agent([])):
        orch = Orchestrator(run_dir, agents_dir, tmp_path, logger)
        orch.run(story_path)

    events_text = (run_dir / "events.jsonl").read_text(encoding="utf-8")
    types = [json.loads(line)["type"] for line in events_text.splitlines() if line.strip()]
    assert "pipeline_started" in types
    assert "agent_queued" in types
    assert "pipeline_completed" in types
