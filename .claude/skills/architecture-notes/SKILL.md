# architecture-notes

Capture, retrieve, and explain BORIS architectural decisions, module roles, and system design patterns.

## Trigger phrases
"architecture", "how does X work", "explain the structure", "module map", "where is X handled", "how is Y implemented"

## Slash command
`/architecture-notes`

## Purpose

BORIS has ~80 modules. This skill maintains a living map of:
- Module responsibilities
- Key design patterns (signal/slot, IPC with MPV, Qt UI generation)
- Data flow for observations, events, projects
- Which files are auto-generated vs. hand-written

## Usage

When invoked, read `architecture.md` in this directory for current notes.
Update `architecture.md` after learning new structural information.

## Supporting files
- `architecture.md` — module map and design decisions (fill in as you learn the codebase)
