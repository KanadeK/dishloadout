# DishLoadout v0.1.0 Tasks

## Task 1: Contract and validation

**Acceptance:** Scenario v1 parses into immutable domain records; malformed,
oversized, duplicated, non-finite, or out-of-range input fails with a stable
code before solver execution.

**Verify:** `uv run pytest tests/test_validation.py -q`

**Files:** `src/dishloadout/model.py`, `src/dishloadout/validation.py`,
`tests/test_validation.py`, `examples/family-dinner.json`

## Task 2: Placement candidates

**Acceptance:** Candidate generation enforces rack bounds, keep-outs, height,
kind, tags, orientations, and loaded rectangle geometry.

**Verify:** `uv run pytest tests/test_geometry.py tests/test_candidates.py -q`

**Files:** `src/dishloadout/geometry.py`, `src/dishloadout/candidates.py`,
`tests/test_geometry.py`, `tests/test_candidates.py`

## Task 3: Exact plan search

**Acceptance:** The solver implements the specified lexicographic objective,
stable ties, collision exclusion, proof of optimal completion, and an explicit
search-limit result.

**Verify:** `uv run pytest tests/test_solver.py -q`

**Files:** `src/dishloadout/solver.py`, `tests/test_solver.py`,
`examples/overloaded-party.json`, `examples/search-limit.json`

## Task 4: Verification and artifacts

**Acceptance:** A valid plan verifies; tampered or infeasible assignments fail.
JSON, SVG, and standalone HTML are deterministic and escape scenario strings.

**Verify:** `uv run pytest tests/test_verify.py tests/test_render.py -q`

**Files:** `src/dishloadout/verify.py`, `src/dishloadout/render.py`,
`tests/test_verify.py`, `tests/test_render.py`

## Task 5: CLI vertical slice

**Acceptance:** `validate`, `plan`, and `verify` expose the documented exit
codes and operate on real examples through the installed console entry point.

**Verify:** `uv run pytest tests/test_cli.py -q`

**Files:** `src/dishloadout/cli.py`, `src/dishloadout/__init__.py`,
`src/dishloadout/__main__.py`, `tests/test_cli.py`, `pyproject.toml`

## Task 6: Documentation and demo

**Acceptance:** English and Chinese quick starts, dated competitor research,
schema, architecture, limitations, repair instructions, contribution/security
guides, and a committed generated demo are complete.

**Verify:** Run the documented quick start from a clean output directory and
compare generated demo files with the committed copy.

**Files:** Documentation and generated demo files only.

## Task 7: Local and remote quality gates

**Acceptance:** One command runs format, lint, mypy, tests/coverage, examples,
build, clean-wheel install, and installed CLI smoke checks. CI runs that gate on
Windows/Ubuntu and Python 3.11/3.14. A tag workflow builds release assets.

**Verify:** `uv run python scripts/check.py`

**Files:** `scripts/check.py`, `.github/workflows/ci.yml`,
`.github/workflows/release.yml`, `uv.lock`, `.gitignore`

## Task 8: Publish and notify

**Acceptance:** Atomic commits are reviewed; public repository metadata is set;
CI is green; annotated `v0.1.0`, non-draft Release, wheel/sdist, Pages, and sole
contributor identity are verified; Gmail self-delivery contains links and exact
acceptance commands.

**Verify:** Public GitHub/API reads and authenticated Gmail sent-message read.
