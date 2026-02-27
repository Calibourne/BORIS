# BORIS

Behavioral Observation Research Interactive Software — a PySide6 desktop app for ethological video annotation.

## Stack

- Python ≥3.12, PySide6
- Package manager: `uv`
- Linter/formatter: `ruff` (line-length=140)
- Tests: `pytest`
- Task runner: `just`

## Commands

```bash
uv run python start_boris.py   # run the app
cd tests && pytest -s -vv      # run tests
cd tests && pytest -s -vv --cov  # run tests with coverage
just build                     # bump version, commit, push, build wheel
just publish                   # publish to PyPI via uv
ruff check boris/              # lint
ruff format boris/             # format
```

## Non-negotiable rules

- **ruff line-length = 140** (pyproject.toml `[tool.ruff]`)
- **Never lint/format `*_ui.py` or `mpv*`** — these are auto-generated (ruff excludes them)
- Use `uv` for all dependency and environment management, not pip/venv directly

## What NOT to put here

- Task-specific checklists → create a skill
- Automation (pre-commit, formatting on save) → hooks
- Architecture notes / module descriptions → architecture-notes skill
