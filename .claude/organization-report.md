# organize-claude Report
Generated: 2026-02-26 | Mode: standard | Focus: all | Write mode: --apply

## Summary
  Stack:          Python 3.12+, PySide6 (desktop GUI / scientific app)
  Package mgr:    uv (uv.lock confirmed)
  Formatter:      ruff (line-length=140, excludes *_ui.py, mpv*)
  Linter:         ruff (same config)
  Test command:   pytest -s -vv  (tests/Makefile)
  CI:             GitHub Actions — release-only (md5-on-release.yml); no test CI

  Mode:           standard
  Focus:          all
  Write mode:     --apply
  Excluded:       node_modules, .venv, dist, build, out, coverage, .git,
                  .next, .turbo, .cache, __pycache__

  Claude config found:
    ✓  ~/.claude/CLAUDE.md (personal — agent routing via # tags)
    ✓  CLAUDE.md (project root — written by init-organized)
    ✗  .claude/CLAUDE.md (project local)
    ✗  .claude/skills/  (created by this run)
    ✗  .claude/agents/  (created by this run)
    ✗  .claude/settings.json  (created by this run)
    ✗  .claude/hooks/  (created by this run)

---

## 1. CLAUDE.md

Status: Freshly written by init-organized. Content is accurate and minimal.

Suggestions:
- [confidence: high]  Add explicit rule: never edit *_ui.py or mpv*.py (covered by hook)
- [confidence: medium] Remove "What NOT to put here" section — meta-noise for Claude

---

## 2. Skills Written

### release  [confidence: high]
- Source: justfile (build + publish recipes)
- Slash command: /release
- Files: skills/release/skill.md, skills/release/release-checklist.md

### architecture-notes  [confidence: medium]
- Source: 80+ module codebase with no docs/architecture
- Slash command: /architecture-notes
- Files: skills/architecture-notes/skill.md, skills/architecture-notes/architecture.md

### pr-review  [confidence: medium]
- Source: universal; no PR template found
- Slash command: /pr-review
- Files: skills/pr-review/skill.md, skills/pr-review/pr-checklist.md

### debug-triage  [confidence: medium]
- Source: universal; complex GUI + data analysis = high debugging value
- Slash command: /debug-triage
- Files: skills/debug-triage/skill.md, skills/debug-triage/debug-checklist.md

---

## 3. Sub-agents Written

### test-runner  [confidence: medium]
- Role: Run pytest, return clean pass/fail summary
- Tools: Bash (pytest), Read, Grep
- Files: agents/test-runner/agent.md

---

## 4. Hooks Written

### block-generated-ui.sh  [confidence: high]
- Trigger: PreToolUse on Edit|Write
- Purpose: Block edits to *_ui.py and mpv*.py (auto-generated files)
- Cost: fast (<5ms)

### ruff-format.sh  [confidence: medium]
- Trigger: PostToolUse on Edit|Write
- Purpose: Auto-format + lint check on edited .py files (skips generated files)
- Cost: fast (<300ms)

---

## 5. MCP Servers

No MCP servers recommended at standard confidence.
- GitHub MCP [confidence: low] — useful for issue/release management

---

## Blind Spots

- No CONTRIBUTING.md found — coding conventions not documented
- CI only runs on release (no test CI workflow for PRs)
- boris/portion/ — vendored library not scanned
- analysis_plugins/ and plugins/ subdirectories not deeply scanned
- No .editorconfig — no universal indent/EOL enforcement
