#!/usr/bin/env bash
# PostToolUse: Run ruff format + check on edited Python files.
# Skips auto-generated files (*_ui.py, mpv*.py) per ruff config in pyproject.toml.
set -euo pipefail

FILE_PATH=$(echo "$CLAUDE_TOOL_INPUT" | python3 -c "
import sys, json
try:
    inp = json.load(sys.stdin)
    print(inp.get('file_path', ''))
except Exception:
    print('')
")

if [[ -z "$FILE_PATH" ]]; then
    exit 0
fi

case "$FILE_PATH" in
    *.py) ;;        # proceed
    *) exit 0 ;;   # not a Python file
esac

case "$FILE_PATH" in
    *_ui.py|*mpv*.py) exit 0 ;;  # skip generated files
esac

cd "$(dirname "$0")/../.."  # project root
uv run ruff format "$FILE_PATH"
uv run ruff check "$FILE_PATH" || true  # report but don't block
