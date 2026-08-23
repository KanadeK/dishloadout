# Spec: DishLoadout v0.1.0

## Assumptions

1. The primary user is a household willing to describe a dishwasher rack once
   as JSON and reuse that profile for recurring loads.
2. v0.1.0 is a local CLI and Python library, not a camera, robotics, account, or
   cloud product.
3. The public release is MIT licensed, English-first with a Chinese quick
   start, and distributed through GitHub as a wheel and source archive. PyPI is
   out of scope for v0.1.0.
4. A rack profile is user-declared evidence. A model-specific owner manual
   overrides every bundled example.
5. Exactness means optimal within the validated discrete profile and completed
   search. It does not mean that the resulting load is certified to clean,
   drain, or protect an item.

The user delegated project selection and implementation with "自由发挥", so
these assumptions are the approved working boundary unless redirected.

## Objective

Build a deterministic, offline dishwasher-load solver. Given rack geometry,
candidate anchor points, keep-out regions, placement tags, and a dish inventory,
DishLoadout must select a maximum-value collision-free set of placements and
explain every item it cannot place.

The project serves people who currently rely on model-specific diagrams, trial
and error, or arguments about how to use unusual racks. Its differentiated
surface is a reproducible top-view plan and a verifiable machine-readable
receipt, not generic washing advice.

## Product Boundary

### In scope

- Versioned JSON scenario input.
- Rectangular loaded footprints on separate rack planes.
- Candidate anchor points with allowed kinds, tags, orientations, and height
  limits.
- Rack bounds and rectangular keep-out regions.
- Exact branch-and-bound assignment with a finite user-visible node budget.
- Lexicographic objective: maximize loaded priority, then loaded count, then
  minimize placement preference cost, then choose a stable assignment order.
- Full and partial plans with per-item rejection reasons.
- JSON, SVG, and standalone script-free HTML output.
- Independent plan verification against the original scenario.
- Bundled full, partial, invalid, and search-limit examples.

### Out of scope

- Image recognition, 3D reconstruction, robotic grasping, or live appliance
  control.
- A manufacturer rack database or claims of model certification.
- Water-flow, detergent, drying, breakage, or hygiene simulation.
- Accounts, telemetry, uploads, hosted APIs, AI-generated rack profiles, and
  PyPI publication.

## Trust and Safety Boundary

Scenario and plan files are untrusted input. The CLI validates file size,
schema version, counts, identifiers, finite numeric ranges, and output paths at
the boundary. After parsing, internal modules trust typed domain objects and
fail fast on broken invariants.

HTML and SVG renderers must escape every user-controlled string. The project
never evaluates input, invokes commands from input, fetches URLs, or writes
outside the explicit output directory.

Bundled guidance is limited to constraints supported by public manufacturer
documentation: do not block spray-arm movement, avoid overlap/nesting, face
soiled surfaces toward declared spray directions, and keep model-specific
upper/lower-rack rules configurable. Sources are recorded in `docs/research.md`.

## Tech Stack

- CPython 3.11 or newer.
- `uv` project and cross-platform lockfile.
- `uv_build` pure-Python build backend.
- Standard library only at runtime (`argparse`, `dataclasses`, `html`, `json`,
  `pathlib`).
- Development-only: pytest, coverage support, Ruff, and mypy.

## Public Interface

### Commands

```console
uv sync --locked
uv run dishloadout validate examples/family-dinner.json
uv run dishloadout plan examples/family-dinner.json --output-dir build/family-dinner
uv run dishloadout verify examples/family-dinner.json build/family-dinner/plan.json
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests scripts
uv build --no-sources
uv run python scripts/check.py
```

### Stable exit codes

| Code | Meaning |
| ---: | --- |
| 0 | Scenario valid, full plan produced, or plan verified |
| 1 | Partial plan produced or verification failed |
| 2 | Command-line usage error reserved by `argparse` |
| 3 | Scenario or plan input is invalid |
| 4 | Search budget exhausted; optimality is not claimed |
| 5 | Input/output operation failed |

### Scenario v1

A scenario has `schema_version`, `name`, `search`, `racks`, and `items`.
Each rack has millimetre bounds, a maximum loaded height, anchor positions, and
optional rectangular keep-outs. Each item declares quantity, kind, loaded
footprint, loaded height, priority, dishwasher-safety acknowledgement, and
required/forbidden position tags.

Identifiers are unique ASCII slugs. Quantities expand to stable instance IDs.
The exact field contract and examples live in `docs/input-format.md`.

### Plan v1

A plan has `schema_version`, `scenario_name`, `status`, `optimal`, objective
values, search statistics, stable assignments, unassigned items with reason
codes, and artifact filenames. Output ordering is deterministic and is part of
the public contract.

## Project Structure

```text
src/dishloadout/       Domain types, validation, geometry, solver, renderers, CLI
tests/                 Unit and integration tests
examples/              Runnable scenarios and committed demo output
docs/                  Research, architecture, input format, repair, release docs
docs/decisions/        Architecture decision records
scripts/check.py       Complete local release gate
tasks/                 Implementation plan and progress checklist
.github/workflows/     CI and tagged-release automation
```

## Code Style

Use immutable domain records, explicit result types, and descriptive names.
Validation belongs at the parse boundary; the solver receives trusted values.

```python
@dataclass(frozen=True, slots=True)
class Placement:
    item_id: str
    rack_id: str
    position_id: str
    orientation_deg: int
    bounds: Rectangle


def rectangles_overlap(left: Rectangle, right: Rectangle) -> bool:
    return (
        left.x_min < right.x_max
        and right.x_min < left.x_max
        and left.y_min < right.y_max
        and right.y_min < left.y_max
    )
```

- Four-space indentation and Ruff formatting.
- `snake_case` functions/variables, `PascalCase` types, UPPER_SNAKE reason
  codes.
- No broad exception handlers, silent defaults, or speculative abstractions.
- Public functions have type annotations and docstrings that state observable
  behavior rather than restating implementation.

## Testing Strategy

- Unit tests: schema boundary, candidate generation, rectangle geometry,
  objective ordering, pruning, deterministic tie-breaking, and reason codes.
- Integration tests: CLI exit codes and real artifact generation in temporary
  directories.
- Package tests: build wheel/sdist, install the wheel into a clean environment,
  run the installed entry point, and solve the full example.
- Failure tests: malformed JSON, duplicate IDs, path collision, partial plan,
  tampered plan, and forced search-budget exhaustion.
- Coverage target: at least 90% line coverage for `src/dishloadout`.
- CI: Windows and Ubuntu, oldest and newest supported CPython versions.

## Boundaries

- Always: test before each behavior commit, keep outputs deterministic, escape
  generated markup, preserve explicit failure codes, and document observable
  schema changes.
- Ask first: add runtime dependencies, publish to PyPI, add remote services,
  add manufacturer-branded profiles, or change the v1 schema incompatibly.
- Never: claim cleaning/safety certification, execute scenario content, commit
  secrets, silently return a heuristic result as exact, or edit the outer
  `D:/我的/GitHub` worktree.

## Success Criteria

1. The full example exits 0, places every item, and generates valid JSON, SVG,
   and script-free HTML.
2. The overloaded example exits 1, remains optimal, and gives stable reason
   codes for every unassigned item.
3. Invalid input exits 3 without creating an output bundle.
4. A deliberately tiny node budget exits 4 and does not claim optimality.
5. `verify` rejects duplicate assignment, collision, bounds, height, tag, and
   scenario/item mismatches.
6. `uv run python scripts/check.py` passes formatting, lint, typing, tests,
   coverage, demos, build, clean-wheel install, and installed CLI smoke checks.
7. Public GitHub CI passes; an annotated `v0.1.0` tag and non-draft Release
   expose wheel and sdist assets; Pages exposes the committed full demo.
8. Online repository metadata, assets, and contributor identity are verified
   before Gmail self-delivery.

## Open Questions

None for v0.1.0. Camera input, model libraries, and interactive editing are
explicit future questions, not implied work.
