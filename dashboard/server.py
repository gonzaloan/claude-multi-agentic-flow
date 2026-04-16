from __future__ import annotations
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

_run_dir: Path | None = None
_run_dir_lock = threading.Lock()


def set_run_dir(run_dir: Path | None) -> None:
    global _run_dir
    with _run_dir_lock:
        _run_dir = run_dir


def _get_run_dir() -> Path | None:
    with _run_dir_lock:
        return _run_dir


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress request log noise

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self._serve_file(Path(__file__).parent / "index.html", "text/html; charset=utf-8")
        elif self.path == "/api/events":
            self._serve_events()
        elif self.path == "/api/stream":
            self._serve_sse()
        else:
            self.send_response(404)
            self.end_headers()

    def _serve_file(self, path: Path, content_type: str) -> None:
        if not path.exists():
            self.send_response(404)
            self.end_headers()
            return
        content = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _load_events(self) -> list[dict]:
        run_dir = _get_run_dir()
        if not run_dir:
            return []
        events_path = run_dir / "events.jsonl"
        if not events_path.exists():
            return []
        events = []
        for line in events_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return events

    def _serve_events(self) -> None:
        data = json.dumps(self._load_events()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _serve_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        run_dir = _get_run_dir()
        events_path = run_dir / "events.jsonl" if run_dir else None

        # Start at current end-of-file so SSE sends only NEW events.
        # Past events are loaded by the client via GET /api/events.
        position = 0
        if events_path and events_path.exists():
            position = events_path.stat().st_size

        try:
            while True:
                if events_path and events_path.exists():
                    with open(events_path, "r", encoding="utf-8") as f:
                        f.seek(position)
                        while True:
                            line = f.readline()
                            if not line:
                                break
                            line = line.strip()
                            if line:
                                self.wfile.write(f"data: {line}\n\n".encode("utf-8"))
                                self.wfile.flush()
                        position = f.tell()
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


def start_server(port: int = 8765) -> HTTPServer:
    server = HTTPServer(("localhost", port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
