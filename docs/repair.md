# Failure repair guide

Start with the focused command shown for the failure. After it passes, always
rerun `uv run python scripts/check.py`.

## Dependency or lock failure

Symptoms: `uv sync --locked` or `uv lock --check` reports that `uv.lock` is out
of date, or a package cannot be downloaded.

```console
uv --version
uv lock
uv sync --locked
```

DishLoadout v0.1 expects uv 0.11.x (`>=0.11.20,<0.12`). If download fails,
confirm network/proxy access and retry the same command. Do not delete
`uv.lock`; a deliberate dependency change must update and review it.

## Scenario rejected (exit 3)

Read the stable code and JSON path printed to stderr, for example:

```text
DUPLICATE_POSITION_ID at $.racks[0].positions[1].id: ...
```

Compare that path with [docs/input-format.md](input-format.md), correct only the
declared field, then run:

```console
uv run dishloadout validate path/to/scenario.json
```

## Exact partial plan (exit 1)

This is a valid result, not malformed input. Inspect `plan.json` → `unassigned`.
Change a real profile constraint (quantity, candidate anchors, tags, height,
footprint, or priority) only if the physical rack supports that change. Then
generate into a new output directory.

## Search limit (exit 4)

The incumbent is feasible but not proven optimal. Increase
`search.max_nodes` within the 5,000,000 validation limit, or reduce redundant
candidate anchors. Never edit `optimal` in `plan.json`.

## Output directory exists or cannot be written (exit 5)

DishLoadout never overwrites an output bundle. Choose a new path:

```console
uv run dishloadout plan scenario.json --output-dir build/run-02
```

If the path is new, check parent-directory permissions and free space. Existing
files are not deleted by the CLI.

## Verification failed (exit 1)

Keep the original scenario and generated `plan.json` together. Regenerate into
a new directory and compare; common codes identify changed bounds, duplicate
positions, collisions, item coverage, objective/status edits, or a changed
scenario. Do not “repair” a receipt by editing its objective or optimal flag.

```console
uv run dishloadout verify scenario.json output/plan.json
```

## Format, lint, type, or test failure

```console
uv run ruff format .
uv run ruff check .
uv run mypy src tests scripts
uv run pytest
```

Fix the first reported production or test line. Do not add blanket ignores,
lower the 90% coverage threshold, or catch and suppress the failure.

## Demo mismatch

Generate the family example into a new directory and inspect the diff:

```console
uv run dishloadout plan examples/family-dinner.json --output-dir build/demo-review
```

If behavior intentionally changed, review the Plan contract and then regenerate
`docs/demo` with the documented release process. An unexplained mismatch is a
determinism or committed-artifact bug.

## Wheel smoke failure

Run the build and inspect the first clean-install error:

```console
uv build --no-sources
```

Confirm that exactly one `.whl` and one `.tar.gz` exist in `dist`, then rerun
the full gate. Packaging fixes belong in `pyproject.toml` or the package source;
do not make the release workflow bypass the clean install.
