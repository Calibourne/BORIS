# BORIS PR Review Checklist

## Code correctness
- [ ] Logic change is correct and handles edge cases
- [ ] No new exceptions go uncaught where they should be handled
- [ ] Data types are consistent with BORIS conventions (time as float seconds, etc.)

## Style & formatting
- [ ] No `*_ui.py` or `mpv*.py` files modified (auto-generated — reject if touched)
- [ ] ruff passes with line-length=140: `uv run ruff check <files>`
- [ ] No lines exceed 140 characters in hand-written files

## Tests
- [ ] Existing tests still pass: `cd tests && pytest -s -vv`
- [ ] New behaviour has test coverage (or justified absence)

## Qt / GUI changes
- [ ] If `.ui` file changed, corresponding `*_ui.py` was regenerated (not hand-edited)
- [ ] Qt signals connected in `connections.py` if applicable
- [ ] No direct widget manipulation bypassing the model

## Dependencies
- [ ] No new deps added without updating `pyproject.toml` and `uv.lock`
- [ ] `uv run pip check` passes

## Documentation
- [ ] `changelog.md` updated if user-visible behaviour changed
- [ ] Docstrings added/updated for public functions (optional but encouraged)

## Security
- [ ] No user-supplied input passed to `eval`, `exec`, or shell commands unsanitized
- [ ] File paths validated before use (especially for project file loading)
