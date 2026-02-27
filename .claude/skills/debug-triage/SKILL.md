# debug-triage

Structured debugging workflow for BORIS issues: crashes, GUI hangs, data errors, MPV playback problems.

## Trigger phrases
"debug", "not working", "crash", "traceback", "error", "broken", "hang", "freeze", "wrong result"

## Slash command
`/debug-triage`

## Steps

1. Classify the bug type (see `debug-checklist.md`)
2. Collect: full traceback, BORIS version, OS, reproduction steps
3. Identify the failing module from the stack trace
4. Apply the relevant checklist section

## Supporting files
- `debug-checklist.md` — triage checklist by bug category
