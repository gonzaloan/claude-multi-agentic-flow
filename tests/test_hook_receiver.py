import io
import json
from pathlib import Path
from pipeline.hook_receiver import main


def test_pre_tool_use_writes_event(tmp_path, monkeypatch):
    payload = json.dumps({
        "tool_name": "Read",
        "tool_input": {"file_path": "/tmp/foo.py"},
    })
    monkeypatch.setattr("sys.stdin", io.StringIO(payload))
    monkeypatch.setenv("CLIGGS_RUN_DIR", str(tmp_path))
    monkeypatch.setenv("CLIGGS_AGENT", "analyst")

    main("pre_tool_use")

    events_path = tmp_path / "events.jsonl"
    assert events_path.exists()
    event = json.loads(events_path.read_text(encoding="utf-8").strip())
    assert event["type"] == "pre_tool_use"
    assert event["agent"] == "analyst"
    assert event["tool_name"] == "Read"
    assert event["tool_input"] == {"file_path": "/tmp/foo.py"}
    assert "ts" in event


def test_post_tool_use_includes_response(tmp_path, monkeypatch):
    payload = json.dumps({
        "tool_name": "Bash",
        "tool_input": {"command": "ls"},
        "tool_response": {"output": "file.py"},
    })
    monkeypatch.setattr("sys.stdin", io.StringIO(payload))
    monkeypatch.setenv("CLIGGS_RUN_DIR", str(tmp_path))
    monkeypatch.setenv("CLIGGS_AGENT", "spec-writer")

    main("post_tool_use")

    event = json.loads((tmp_path / "events.jsonl").read_text(encoding="utf-8").strip())
    assert event["type"] == "post_tool_use"
    assert event["tool_response"] == {"output": "file.py"}


def test_missing_run_dir_exits_silently(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("{}"))
    monkeypatch.delenv("CLIGGS_RUN_DIR", raising=False)
    # Should not raise
    main("pre_tool_use")


def test_invalid_json_exits_silently(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("not valid json"))
    monkeypatch.setenv("CLIGGS_RUN_DIR", str(tmp_path))
    # Should not raise
    main("pre_tool_use")
    assert not (tmp_path / "events.jsonl").exists()
