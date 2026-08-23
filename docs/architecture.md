# Architecture

## Data flow

```text
Scenario JSON
    │ strict size/schema/range validation
    ▼
immutable Scenario
    │ quantity expansion + geometry filtering
    ▼
CandidateGroup[]
    │ exact bounded branch-and-bound
    ▼
SolveResult
    ├── Plan v1 JSON
    ├── top-view SVG
    └── standalone HTML
             │
Scenario + Plan ── independent parse, feasibility checks, fresh search ── verify
```

## Modules

| Module | Responsibility |
| --- | --- |
| `model.py` | immutable internal records and public Plan records |
| `validation.py` | Scenario JSON trust boundary |
| `geometry.py` | centred rectangles, bounds, and overlap |
| `candidates.py` | stable quantity expansion and constraint filtering |
| `solver.py` | exact objective search, pruning, reasons, budget status |
| `render.py` | deterministic JSON/SVG/HTML with escaped text |
| `verify.py` | Plan trust boundary and scenario-backed verification |
| `cli.py` | commands, messages, and stable exit codes |

Runtime code uses only the Python standard library.

## Exact search

The solver explores assignment or omission for each expanded item. It rejects a
branch when a rack position is occupied or two loaded rectangles overlap. A
suffix upper bound on remaining priority and count prunes branches that cannot
beat the incumbent.

Items from the same declaration are interchangeable for objective purposes.
The search enforces increasing placement keys for their stable instance IDs and
places earlier IDs before leaving later IDs unassigned. This removes factorial
permutations without removing an objective-distinct solution; it also matches
the final stable tie rule.

The incumbent is feasible at every visited node. It is labeled optimal only if
the entire bounded search completes. Reaching `max_nodes` stops immediately and
returns the incumbent with `optimal: false` and `SEARCH_NOT_COMPLETED` for
still-open decisions.

## Trust boundaries

Scenario and Plan files are the only untrusted data boundaries. They receive
size, encoding, schema, count, type, finite-number, and range validation.
Internal modules trust the resulting immutable records and fail fast on broken
invariants.

The renderers escape every user-controlled string. They emit fixed filenames,
no scripts, no remote assets, and no executable content. The CLI writes only to
the explicitly supplied new output directory and never overwrites it.

## Determinism

- item IDs, candidates, assignments, and unassigned records have stable order;
- objective ties are resolved by stable assignment signature;
- JSON indentation and artifact filenames are fixed;
- SVG/HTML use no timestamps, random IDs, hashes, or environment-dependent
  resources;
- committed demo artifacts must byte-match a fresh local generation.

## Claim boundary

The model proves an optimum within the declared discrete profile. Curved 3D
geometry, tine flex, water paths, drainage, detergent, drying, hygiene, and item
material behavior are intentionally absent. See
[ADR-0001](decisions/0001-discrete-rack-model.md).
