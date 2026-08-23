# Contributing

Thanks for helping DishLoadout remain small, exact, and honest.

## Before coding

Open an issue for schema changes, runtime dependencies, heuristic search,
manufacturer profiles, or anything that changes the v0.1 claim boundary. Small
bug fixes and documentation corrections can go directly to a focused pull
request.

## Development

```console
git clone https://github.com/KanadeK/dishloadout.git
cd dishloadout
uv sync --locked
uv run python scripts/check.py
```

Use test-driven changes for behavior. Keep Scenario/Plan parsing strict at the
boundary; internal typed code should fail fast rather than add speculative
fallbacks. Do not add telemetry, network access, executable scenario content,
or claims about wash performance.

## Pull requests

- explain the user-visible behavior and failure path;
- add a focused test that fails without the change;
- update the schema/docs when observable output changes;
- keep generated demo changes intentional and reviewable;
- include the exact acceptance commands run;
- confirm `uv run python scripts/check.py` passes.

By contributing, you agree that your contribution is licensed under the MIT
License.
