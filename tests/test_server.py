import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from dashboard.server import start_server, set_run_dir


def _get(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, ""


def test_server_serves_index_html(tmp_path):
    server = start_server(port=18765)
    time.sleep(0.1)
    try:
        status, body = _get("http://localhost:18765/")
        assert status == 200
        assert "<!DOCTYPE html>" in body or "<html" in body
    finally:
        server.shutdown()


def test_api_events_returns_empty_list_when_no_run(tmp_path):
    server = start_server(port=18766)
    time.sleep(0.1)
    try:
        status, body = _get("http://localhost:18766/api/events")
        assert status == 200
        assert json.loads(body) == []
    finally:
        server.shutdown()


def test_api_events_returns_events_from_jsonl(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    events_path = run_dir / "events.jsonl"
    events_path.write_text(
        json.dumps({"type": "agent_started", "agent": "analyst"}) + "\n" +
        json.dumps({"type": "agent_completed", "agent": "analyst"}) + "\n",
        encoding="utf-8",
    )
    set_run_dir(run_dir)
    server = start_server(port=18767)
    time.sleep(0.1)
    try:
        status, body = _get("http://localhost:18767/api/events")
        assert status == 200
        events = json.loads(body)
        assert len(events) == 2
        assert events[0]["type"] == "agent_started"
        assert events[1]["type"] == "agent_completed"
    finally:
        server.shutdown()
        set_run_dir(None)
