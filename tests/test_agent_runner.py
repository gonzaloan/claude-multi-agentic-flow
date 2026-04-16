import io
import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from pipeline.agent_runner import build_prompt, run_agent
from pipeline.event_logger import EventLogger


# --- build_prompt ---

def test_build_prompt_no_context(tmp_path):
    role_file = tmp_path / "role.md"
    role_file.write_text("You are an analyst.", encoding="utf-8")
    assert build_prompt(role_file, {}) == "You are an analyst."


def test_build_prompt_injects_context(tmp_path):
    role_file = tmp_path / "role.md"
    role_file.write_text("You are an analyst.", encoding="utf-8")
    result = build_prompt(role_file, {"User Story": "As a user..."})
    assert "You are an analyst." in result
    assert "## User Story" in result
    assert "As a user..." in result


def test_build_prompt_multiple_context_sections(tmp_path):
    role_file = tmp_path / "role.md"
    role_file.write_text("Role.", encoding="utf-8")
    result = build_prompt(role_file, {"Alpha": "A content", "Beta": "B content"})
    assert "## Alpha" in result
    assert "## Beta" in result
    assert result.index("## Alpha") < result.index("## Beta")


# --- run_agent ---

def _make_mock_process(stream_lines: list[bytes], returncode: int = 0):
    stdout_data = b"".join(line + b"\n" for line in stream_lines)
    mock = MagicMock()
    mock.stdout = io.BytesIO(stdout_data)
    mock.stderr = io.BytesIO(b"")
    mock.returncode = returncode
    mock.wait = MagicMock(return_value=returncode)
    mock.kill = MagicMock()
    return mock


def test_run_agent_writes_output_artifact(tmp_path):
    lines = [
        json.dumps({"type": "result", "result": "Analysis complete", "usage": {}}).encode(),
    ]
    mock_process = _make_mock_process(lines)

    with patch("subprocess.Popen", return_value=mock_process):
        role_file = tmp_path / "role.md"
        role_file.write_text("You are analyst.", encoding="utf-8")
        run_dir = tmp_path / "run"
        run_dir.mkdir()

        artifacts = run_agent("analyst", role_file, {}, tmp_path / "artifacts" / "analyst", run_dir)

    assert "output" in artifacts
    output_path = Path(artifacts["output"])
    assert output_path.exists()
    assert output_path.read_text(encoding="utf-8") == "Analysis complete"


def test_run_agent_emits_events(tmp_path):
    lines = [
        json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Hello"}]}}).encode(),
        json.dumps({"type": "result", "result": "Done", "usage": {"input_tokens": 10, "output_tokens": 5}}).encode(),
    ]
    mock_process = _make_mock_process(lines)

    with patch("subprocess.Popen", return_value=mock_process):
        role_file = tmp_path / "role.md"
        role_file.write_text("Role.", encoding="utf-8")
        run_dir = tmp_path / "run"
        run_dir.mkdir()
        logger = EventLogger(run_dir)

        run_agent("analyst", role_file, {}, tmp_path / "artifacts" / "analyst", run_dir, event_logger=logger)

    events_text = (run_dir / "events.jsonl").read_text(encoding="utf-8")
    types = [json.loads(line)["type"] for line in events_text.splitlines() if line.strip()]
    assert "prompt_built" in types
    assert "agent_started" in types
    assert "output_chunk" in types
    assert "agent_tokens" in types
    assert "agent_completed" in types


def test_run_agent_returns_empty_on_nonzero_exit(tmp_path):
    mock_process = _make_mock_process([], returncode=1)
    mock_process.stderr = io.BytesIO(b"error message")

    with patch("subprocess.Popen", return_value=mock_process):
        role_file = tmp_path / "role.md"
        role_file.write_text("Role.", encoding="utf-8")
        run_dir = tmp_path / "run"
        run_dir.mkdir()

        artifacts = run_agent("analyst", role_file, {}, tmp_path / "artifacts", run_dir)

    assert artifacts == {}
