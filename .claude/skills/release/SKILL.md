# release

Guide the full BORIS release workflow: version bump → build wheel → publish to PyPI.

## Trigger phrases
"release", "publish", "bump version", "build wheel", "new version", "cut a release"

## Slash command
`/release`

## Steps

Follow `release-checklist.md` in this directory.

Key points:
- Version source of truth is `boris/version.py` (`__version__`)
- `just build` syncs `pyproject.toml`, commits, pushes, and builds the wheel
- GitHub Release creation triggers the `md5-on-release` CI workflow
- `just publish` uploads to PyPI via `uv publish`

## Commands
```bash
# 1. Verify version in boris/version.py
grep __version__ boris/version.py

# 2. Build (syncs pyproject.toml version, commits, pushes, builds wheel)
just build

# 3. Create GitHub Release (triggers MD5 CI)
gh release create v<VERSION> dist/*.whl dist/*.tar.gz --title "BORIS v<VERSION>" --notes-file changelog.md

# 4. Publish to PyPI
just publish
```

## Supporting files
- `release-checklist.md` — step-by-step checklist with verification gates
