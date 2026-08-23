# Implementation Plan: DishLoadout v0.1.0

## Overview

Deliver one narrow end-to-end path: JSON scenario -> validated domain model ->
exact candidate assignment -> stable plan -> JSON/SVG/HTML -> independent
verification. Build the risky search and geometry first, then add packaging and
public-release automation.

## Architecture Decisions

- Model a rack as a bounded 2D plane with user-declared candidate anchors,
  rather than pretending to infer arbitrary tine geometry.
- Model loaded items as axis-aligned rectangles at 0/90-degree orientations.
  This makes every accepted placement reproducible and verifiable.
- Keep runtime dependencies at zero; use `uv_build` for a pure-Python wheel.
- Use a completed bounded branch-and-bound search for exactness. Budget
  exhaustion is a distinct failure state.
- Commit one generated demo for immediate GitHub viewing and configure Pages
  from `docs/` after publication.

## Dependency Order

```text
Scenario contract and parser
    -> geometry and candidate generation
        -> exact solver and explanations
            -> plan verifier and renderers
                -> CLI and examples
                    -> release gate and CI
                        -> GitHub release and Pages
```

## Task List

### Phase 1: Contract and search core

- [ ] Task 1: Define typed scenario/plan contracts and boundary validation.
- [ ] Task 2: Generate legal placement candidates from anchors and geometry.
- [ ] Task 3: Solve the lexicographic assignment exactly with a node budget.

### Checkpoint: Core

- [ ] Focused unit tests cover full, partial, tie, collision, and limit cases.
- [ ] The solver is deterministic across repeated runs.

### Phase 2: User-visible vertical slice

- [ ] Task 4: Verify plans independently and render JSON/SVG/HTML.
- [ ] Task 5: Expose validate/plan/verify commands and committed examples.
- [ ] Task 6: Document research, architecture, schema, repair, and limitations.

### Checkpoint: Product

- [ ] Full example produces all artifacts and verifies.
- [ ] Partial and invalid examples expose documented non-zero exits.

### Phase 3: Release engineering

- [ ] Task 7: Add the complete local gate, CI matrix, and tagged-release build.
- [ ] Task 8: Review, commit, publish, verify online state, and notify by Gmail.

### Checkpoint: Complete

- [ ] Every criterion in `SPEC.md` is evidenced.
- [ ] Repository, CI, tag, Release assets, Pages, and contributor identity are
  verified remotely.

## Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Search explodes on dense profiles | Exact result is delayed | Hard input caps, MRV ordering, branch bounds, explicit node-limit failure |
| Generic guidance is mistaken for certification | User may trust an unsafe load | Manual-first wording, declared constraints, no cleaning/safety claims |
| JSON authoring is tedious | Adoption is limited | Clear schema, three realistic examples, stable reason codes, visual output |
| GitHub auth remains invalid | Publication is blocked | Keep local release complete; retry ephemeral auth channels without exposing credentials |
| CI differs from Windows development | Release fails late | Run the same `scripts/check.py` gate in CI on Windows and Ubuntu |

## Approval

The initiating request explicitly authorizes autonomous selection and complete
implementation. The assumptions and success criteria were surfaced before this
plan; implementation proceeds under that delegated approval.
