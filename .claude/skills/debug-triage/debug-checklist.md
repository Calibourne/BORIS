# BORIS Debug Triage Checklist

## First: Classify the bug

| Symptom | Category |
|---|---|
| Python traceback on startup | Import / dependency |
| Qt crash / segfault | Qt/PySide6 issue |
| GUI freezes | Threading / event loop block |
| Video won't play | MPV / IPC issue |
| Wrong data in export | Data model / DB issue |
| Analysis gives wrong result | Algorithm issue |
| File won't open/save | Project file format issue |

---

## Import / Dependency errors
- [ ] Check Python version: `python --version` (must be ≥3.12)
- [ ] Check `uv sync` ran: `uv run python -c "import boris"`
- [ ] Check PySide6: `uv run python -c "from PySide6.QtWidgets import QApplication"`
- [ ] Check numpy/pandas/scipy versions match `pyproject.toml`

## Qt / PySide6 crashes
- [ ] Get full traceback — Qt crashes often suppress Python errors
- [ ] Check if crash is in `*_ui.py` — if so, the `.ui` was regenerated incorrectly
- [ ] Check signal/slot connections in `boris/connections.py`
- [ ] Try with `QT_LOGGING_RULES="*.debug=true"` for Qt debug output

## GUI hangs (frozen UI)
- [ ] Identify if long operation is running on the main thread
- [ ] Look for `QApplication.processEvents()` calls that might be missing
- [ ] Check MPV IPC calls — blocking socket reads can freeze UI

## MPV / Video playback
- [ ] Verify MPV is installed and accessible: `mpv --version`
- [ ] Check IPC socket path in `boris/ipc_mpv.py`
- [ ] Try with a known-good video file
- [ ] Check MPV version compatibility

## Data / Export issues
- [ ] Reproduce with a minimal BORIS project file
- [ ] Check `boris/db_functions.py` SQL queries for the affected feature
- [ ] Verify time values are stored as floats (seconds), not strings
- [ ] Compare raw DB data vs. exported output to isolate the bug layer

## Algorithm / Analysis issues
- [ ] Write a failing test in `tests/` first
- [ ] Check `boris/time_budget_functions.py`, `boris/irr.py`, or the relevant module
- [ ] Verify input data assumptions (state events vs. point events, intervals, etc.)

## Project file issues
- [ ] Check `boris/config_file.py` for the relevant key/format
- [ ] Validate JSON structure of the `.boris` project file
- [ ] Check version migration code if file was created with an older BORIS version
