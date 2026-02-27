# BORIS Release Checklist

## Pre-release
- [ ] All tests pass: `cd tests && pytest -s -vv`
- [ ] `boris/version.py` updated with new version string
- [ ] `changelog.md` updated with release notes
- [ ] Working tree is clean (`git status`)

## Build
- [ ] Run `just build`
  - Syncs version from `boris/version.py` into `pyproject.toml`
  - Commits with message `new wheel v.<VERSION>`
  - Pushes to origin
  - Builds wheel and sdist into `dist/`
- [ ] Verify `dist/` contains `.whl` and `.tar.gz`

## GitHub Release
- [ ] Create release on GitHub (via UI or `gh release create`)
  - Tag: `v<VERSION>`
  - Attach `dist/*.whl` and `dist/*.tar.gz`
  - Add release notes from `changelog.md`
- [ ] Verify `md5-on-release` GitHub Actions workflow starts (takes ~10 min)
- [ ] Verify `md5sums.txt` is attached to the release after CI completes

## PyPI Publish
- [ ] Run `just publish` (uses `uv publish`)
- [ ] Verify package on PyPI: https://pypi.org/project/boris-behav-obs/
- [ ] Check download badge updates within ~24h

## Post-release
- [ ] Announce on relevant channels (if applicable)
- [ ] Bump version in `boris/version.py` to next dev version (e.g. `X.Y.Zdev`)
