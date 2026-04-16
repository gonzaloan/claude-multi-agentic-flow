import json
from pathlib import Path
from pipeline.event_logger import EventLogger


def test_emit_writes_jsonl(tmp_path):
    logger = EventLogger(tmp_path / "run")
    logger.emit("test_event", agent="analyst", value=42)

    lines = (tmp_path / "run" / "events.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    event = json.loads(lines[0])
    assert event["type"] == "test_event"
    assert event["agent"] == "analyst"
    assert event["value"] == 42
    assert "ts" in event


def test_emit_multiple_events_appends(tmp_path):
    logger = EventLogger(tmp_path / "run")
    logger.emit("event_a")
    logger.emit("event_b")

    lines = (tmp_path / "run" / "events.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["type"] == "event_a"
    assert json.loads(lines[1])["type"] == "event_b"


def test_emit_creates_parent_dirs(tmp_path):
    logger = EventLogger(tmp_path / "deep" / "nested" / "run")
    logger.emit("boot")
    assert (tmp_path / "deep" / "nested" / "run" / "events.jsonl").exists()
