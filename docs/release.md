# Maintainer release procedure

DishLoadout v0.1 publishes through GitHub only. PyPI is intentionally out of
scope.

## Prerequisites

- clean `main` branch at the intended release commit;
- `gh auth status` succeeds for `github.com`;
- GitHub Actions and Pages are enabled for the public repository;
- version agrees in `pyproject.toml`, `dishloadout.__version__`, and changelog;
- no credentials, unexpected contributors, or generated drift.

## Local gate

```console
uv run python scripts/check.py
git status --short
git log --oneline --decorate -8
```

The gate leaves the wheel and source archive in `dist/`.

## Publish

```console
git push origin main
git tag -a v0.1.0 -m "DishLoadout v0.1.0"
git push origin v0.1.0
```

The tag workflow reruns the full gate and creates a non-draft GitHub Release
with the wheel and source archive. It does not create or move a tag.

## Remote verification

```console
gh run list --repo KanadeK/dishloadout --limit 10
gh release view v0.1.0 --repo KanadeK/dishloadout
gh api repos/KanadeK/dishloadout/contributors
```

Verify all of the following before announcing:

- CI is green on Windows/Ubuntu and Python 3.11/3.14;
- Pages shows the committed family-dinner demo;
- `v0.1.0` is annotated and points at the intended release commit;
- Release is published, not draft/prerelease, with one wheel and one sdist;
- repository description, homepage, topics, license, and default branch are
  correct;
- contributor identity contains only the intended author for v0.1.0.

If the tag workflow fails, fix the root cause on `main`, rerun the local gate,
and create a new version tag when code changed. Do not move a published release
tag silently.
