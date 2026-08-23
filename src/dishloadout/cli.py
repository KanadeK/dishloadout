"""Command-line interface and stable process exit codes."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from dishloadout import __version__
from dishloadout.render import write_bundle
from dishloadout.solver import solve
from dishloadout.validation import ValidationError, load_scenario
from dishloadout.verify import PlanValidationError, load_plan, verify_plan


def main(argv: Sequence[str] | None = None) -> int:
    """Run DishLoadout and return its documented process exit code."""

    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            return _validate(Path(args.scenario))
        if args.command == "plan":
            return _plan(Path(args.scenario), Path(args.output_dir))
        return _verify(Path(args.scenario), Path(args.plan))
    except (ValidationError, PlanValidationError) as error:
        print(error, file=sys.stderr)
        return 3
    except OSError as error:
        print(f"IO_ERROR: {error}", file=sys.stderr)
        return 5


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dishloadout",
        description=("Exact offline dishwasher rack planning from declared geometry."),
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate a Scenario v1 JSON file")
    validate.add_argument("scenario")

    plan = commands.add_parser(
        "plan", help="solve a scenario and create a new artifact bundle"
    )
    plan.add_argument("scenario")
    plan.add_argument(
        "--output-dir",
        required=True,
        help="new directory for plan.json, plan.svg, and index.html",
    )

    verify = commands.add_parser(
        "verify", help="verify a Plan v1 JSON file against its scenario"
    )
    verify.add_argument("scenario")
    verify.add_argument("plan")
    return parser


def _validate(scenario_path: Path) -> int:
    scenario = load_scenario(scenario_path)
    position_count = sum(len(rack.positions) for rack in scenario.racks)
    print(
        f"VALID: {scenario.name} · {len(scenario.racks)} racks · "
        f"{position_count} positions · {scenario.expanded_item_count} expanded items"
    )
    return 0


def _plan(scenario_path: Path, output_dir: Path) -> int:
    scenario = load_scenario(scenario_path)
    result = solve(scenario)
    write_bundle(output_dir, scenario, result)
    total_items = scenario.expanded_item_count
    print(
        f"{result.status.upper()}: placed {result.loaded_count}/{total_items} · "
        f"priority {result.loaded_priority} · nodes {result.nodes_visited} · "
        f"artifacts {output_dir}"
    )
    if result.status == "full":
        return 0
    if result.status == "partial":
        return 1
    return 4


def _verify(scenario_path: Path, plan_path: Path) -> int:
    scenario = load_scenario(scenario_path)
    document = load_plan(plan_path)
    issues = verify_plan(scenario, document)
    if not issues:
        print(
            f"VERIFIED: {document.loaded_count} placements · "
            f"status {document.status} · optimal {str(document.optimal).lower()}"
        )
        return 0
    for issue in issues:
        print(
            f"VERIFY_FAILED {issue.code} at {issue.path}: {issue.message}",
            file=sys.stderr,
        )
    return 1
