# BORIS Web — Design Files

Design assets for BORIS Web UI screens, created with [OpenPencil](./openpencil/).

## Tool

**OpenPencil** — AI-native open-source canvas design tool.

```bash
cd openpencil
bun --bun run dev     # starts at http://localhost:3000
bun run electron:dev  # desktop app
```

## Screens to design (in order)

1. **Observation workspace** — main screen (most complex: video + behavior pad + event table + timeline)
2. **Dashboard** — project list + team overview
3. **Project editor** — ethogram + subjects tabs
4. **Analysis/export panel**

## Workflow

1. Open OpenPencil, use prompt-to-UI to generate a screen
2. Iterate on the canvas
3. Save as `.op` file into this `design/` folder (version-controlled)
4. Export HTML+CSS as structural reference — adapt to SvelteKit + plain CSS

## Design system

| Token | Value |
|---|---|
| `--bg` | `#000000` |
| `--surface-1` | `#0F0F23` |
| `--surface-2` | `#1E1B4B` |
| `--text` | `#F8FAFC` |
| `--accent` | `#E11D48` |
| Font headings/mono | Fira Code |
| Font body | Fira Sans |
