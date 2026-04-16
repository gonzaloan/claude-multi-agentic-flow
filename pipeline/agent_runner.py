from __future__ import annotations
import json
import os
import subprocess
import threading
import time
from pathlib import Path
from pipeline.event_logger import EventLogger


def build_prompt(role_file: Path, context: dict[str, str]) -> str:
    role = role_file.read_text(encoding="utf-8")
    if not context:
        return role
    ctx_lines = "\n\n".join(
        f"## {label}\n\n{content}" for label, content in context.items()
    )
    return f"{role}\n\n---\n\n# Context\n\n{ctx_lines}"


def run_agent(
    agent: str,
    role_file: Path,
    context: dict[str, str],
    artifact_dir: Path,
    run_dir: Path,
    timeout: int = 300,
    event_logger: EventLogger | None = None,
) -> dict[str, str]:
    prompt = build_prompt(role_file, context)
    artifact_dir.mkdir(parents=True, exist_ok=True)

    if event_logger:
        event_logger.emit("prompt_built", agent=agent, prompt=prompt)

    cmd = [
        "claude", "--output-format", "stream-json", "--verbose",
        "--dangerously-skip-permissions",
        "--allowedTools", "Read,Write,Edit,Bash,Glob,Grep",
        "-p", prompt,
    ]

    env = os.environ.copy()
    env["CLIGGS_RUN_DIR"] = str(run_dir)
    env["CLIGGS_AGENT"] = agent

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
    except OSError as e:
        if event_logger:
            event_logger.emit("agent_failed", agent=agent, error=str(e))
        return {}

    if event_logger:
        event_logger.emit("agent_started", agent=agent)

    output_parts: list[str] = []
    result_text: list[str] = [""]
    usage_data: list[dict] = [{}]

    def _read_stdout() -> None:
        try:
            for raw in iter(process.stdout.readline, b""):
                line = raw.decode(errors="replace").strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                etype = event.get("type")

                if etype == "system":
                    tools = event.get("tools", [])
                    tool_names = [t.get("name") for t in tools if isinstance(t, dict) and t.get("name")]
                    if event_logger:
                        event_logger.emit(
                            "agent_init",
                            agent=agent,
                            available_tools=tool_names,
                            session_id=event.get("session_id", ""),
                            model=event.get("model", ""),
                        )

                elif etype == "assistant":
                    msg = event.get("message", {})
                    stop_reason = msg.get("stop_reason")
                    for block in msg.get("content", []):
                        btype = block.get("type")
                        if btype == "text":
                            chunk = block["text"]
                            output_parts.append(chunk)
                            if event_logger:
                                event_logger.emit("output_chunk", agent=agent, chunk=chunk)
                        elif btype == "tool_use" and event_logger:
                            event_logger.emit(
                                "tool_call",
                                agent=agent,
                                tool=block["name"],
                                tool_input=block.get("input", {}),
                                tool_use_id=block.get("id", ""),
                            )
                    if stop_reason == "end_turn" and event_logger:
                        event_logger.emit("agent_end_turn", agent=agent, stop_reason=stop_reason)

                elif etype == "user":
                    # Tool results are NOT top-level events in stream-json.
                    # They arrive as blocks inside a "user" message.
                    for block in event.get("message", {}).get("content", []):
                        if block.get("type") == "tool_result" and event_logger:
                            content = block.get("content", "")
                            if isinstance(content, list):
                                content = "\n".join(
                                    c.get("text", "") for c in content
                                    if isinstance(c, dict) and c.get("type") == "text"
                                )
                            event_logger.emit(
                                "tool_result",
                                agent=agent,
                                tool_use_id=block.get("tool_use_id", ""),
                                content=str(content)[:2000],
                            )

                elif etype == "result":
                    result_text[0] = event.get("result", "")
                    usage_data[0] = event.get("usage", {})

        except Exception as exc:
            if event_logger:
                event_logger.emit("agent_parse_error", agent=agent, error=str(exc))

    def _read_stderr() -> None:
        try:
            for raw in iter(process.stderr.readline, b""):
                if event_logger:
                    line_str = raw.decode(errors="replace").rstrip("\n")
                    if line_str:
                        event_logger.emit("agent_stderr", agent=agent, line=line_str)
        except Exception as exc:
            if event_logger:
                event_logger.emit("agent_parse_error", agent=agent, error=str(exc))

    start_time = time.monotonic()
    reader = threading.Thread(target=_read_stdout, daemon=True)
    stderr_reader = threading.Thread(target=_read_stderr, daemon=True)
    reader.start()
    stderr_reader.start()
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        reader.join(timeout=2)
        stderr_reader.join(timeout=2)
        if event_logger:
            event_logger.emit("agent_failed", agent=agent, error=f"timed out after {timeout}s")
        return {}

    reader.join()
    stderr_reader.join()
    duration_s = time.monotonic() - start_time

    if event_logger and usage_data[0]:
        event_logger.emit("agent_tokens", agent=agent, **usage_data[0])

    if process.returncode != 0:
        if event_logger:
            event_logger.emit("agent_failed", agent=agent, error="non-zero exit")
        return {}

    output = (result_text[0] or "".join(output_parts)).strip()
    output_path = artifact_dir / "output.md"
    output_path.write_text(output, encoding="utf-8")
    artifacts = {"output": str(output_path)}

    if event_logger:
        event_logger.emit("agent_completed", agent=agent, artifacts=artifacts, duration_s=duration_s)

    return artifacts
