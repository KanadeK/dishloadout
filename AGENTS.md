# DishLoadout Agent Guide

## Stack

- Python 3.11+ with immutable domain records and standard-library runtime.
- `uv` manages Python, development dependencies, locking, and builds.
- `uv_build` produces the pure-Python wheel and source distribution.

## Commands

- Focused test: `uv run pytest tests/test_solver.py -q`
- Full tests: `uv run pytest`
- Format check: `uv run ruff format --check .`
- Lint: `uv run ruff check .`
- Types: `uv run mypy src tests scripts`
- Build: `uv build --no-sources`
- Complete gate: `uv run python scripts/check.py`

If the default Windows uv cache is unavailable, set `UV_CACHE_DIR` to a
writable directory outside the repository output tree. Never commit `.venv` or
cache contents.

## Conventions

- Read `SPEC.md` and the relevant task in `tasks/todo.md` before editing.
- Write a failing behavior test before production logic.
- Validate external JSON and filesystem arguments once at the boundary; trust
  immutable internal records.
- Fail fast. Do not catch broad exceptions, invent fallbacks, or silently
  downgrade exact search to a heuristic result.
- Keep solver, validation, rendering, and CLI orchestration separate.
- Escape all user strings in SVG/HTML; never evaluate scenario content.
- Output order, reason codes, exit codes, and schema fields are public API.
- Runtime dependencies require user approval.
- Do not modify sibling projects or the outer `D:/我的/GitHub` worktree.

## Definition of Done

A task is done only when its focused tests pass, the affected full checks pass,
its documented behavior matches `SPEC.md`, and the change is committed as one
logical unit with no secrets or unrelated edits.
