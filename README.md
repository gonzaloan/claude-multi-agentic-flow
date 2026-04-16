# Claude Multi-Agent Learning

A minimal pipeline showing how Claude Code agents work in sequence, with a real-time dashboard to observe every step.

## What it does

Three agents run in order against a user story:

1. **analyst** — breaks down the story into requirements and risks
2. **spec-writer** — produces a Software Design Document (SDD)
3. **qa-writer** — writes Gherkin acceptance tests

Each agent receives the full output of all previous agents as context. The dashboard streams their progress live, including tool calls and token usage.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Claude Code CLI](https://docs.anthropic.com/claude-code) (`claude` available in PATH)

## Setup

```bash
git clone <repo>
cd claude-multi-agent
uv sync
```

## Run

```bash
# Simple text-only story (no tool calls)
uv run run.py stories/example.md

# Code refactoring story — agents read a real JS file (shows Read tool calls)
uv run run.py stories/refactor.md

# Codebase analysis — agents run pytest and explore source files (shows Bash, Glob, Read)
uv run run.py stories/analyze-pipeline.md
```

Open [http://localhost:8765](http://localhost:8765) — the browser opens automatically.

## Dashboard

| Tab | Description |
|-----|-------------|
| Trace | Chronological timeline of all events with tooltips explaining each one |
| Stream | Raw stream-json events as emitted by the claude CLI subprocess |
| Input | Full prompt split into System Prompt and Context sections |
| Output | Streamed text response |
| Tools | Tool calls with inputs and results |
| Tokens | Token usage with cache breakdown |

## Tests

```bash
uv run pytest
```

24 tests covering event logging, hook receiver, agent runner, orchestrator, and HTTP/SSE server.

## Project structure

```
agents/          # System prompts (analyst, spec-writer, qa-writer)
pipeline/        # Core logic (orchestrator, agent runner, hooks, event logger)
dashboard/       # HTTP + SSE server and frontend
stories/         # Input user stories
tests/           # Unit tests
run.py           # Entry point
```
