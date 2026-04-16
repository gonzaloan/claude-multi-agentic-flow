# User Story: Task Manager API

As a developer, I want a REST API to manage tasks so that I can create, list, and complete tasks programmatically.

## Acceptance Criteria

- POST /tasks creates a task with a title
- GET /tasks returns all tasks
- PATCH /tasks/{id} marks a task as complete
- Tasks have: id, title, completed (bool), created_at
- All data stored in memory (no database needed)
