"""Deterministic Plan v1 serialization and script-free visual artifacts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path

from dishloadout.candidates import expand_items
from dishloadout.model import (
    PlanAssignment,
    PlanDocument,
    Scenario,
    SolveResult,
)

PLAN_JSON_NAME = "plan.json"
PLAN_SVG_NAME = "plan.svg"
INDEX_HTML_NAME = "index.html"

_COLORS = (
    "#34d399",
    "#60a5fa",
    "#fbbf24",
    "#f472b6",
    "#a78bfa",
    "#fb7185",
)


@dataclass(frozen=True, slots=True)
class ArtifactPaths:
    """Paths written by one successful output-bundle creation."""

    plan_json: Path
    plan_svg: Path
    index_html: Path


def create_plan_document(scenario: Scenario, result: SolveResult) -> PlanDocument:
    """Convert a solver result into the stable Plan v1 domain record."""

    return PlanDocument(
        1,
        scenario.name,
        result.status,
        result.optimal,
        result.loaded_priority,
        result.loaded_count,
        result.preference_cost,
        scenario.search.max_nodes,
        result.nodes_visited,
        result.branches_pruned,
        tuple(
            PlanAssignment(
                assignment.item_id,
                assignment.rack_id,
                assignment.position_id,
                assignment.orientation_deg,
                assignment.bounds,
            )
            for assignment in result.assignments
        ),
        result.unassigned,
        PLAN_JSON_NAME,
        PLAN_SVG_NAME,
        INDEX_HTML_NAME,
    )


def plan_json(document: PlanDocument) -> str:
    """Serialize a Plan v1 document as deterministic UTF-8 JSON text."""

    return (
        json.dumps(
            _plan_data(document),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


def render_svg(scenario: Scenario, document: PlanDocument) -> str:
    """Render a deterministic top-view SVG for every rack plane."""

    canvas_width = max(rack.width_mm for rack in scenario.racks) + 40
    canvas_height = sum(rack.depth_mm + 70 for rack in scenario.racks) + 55
    item_specs = {item.id: item.spec_id for item in expand_items(scenario)}
    color_by_spec = {
        item.id: _COLORS[index % len(_COLORS)]
        for index, item in enumerate(scenario.items)
    }
    assignments_by_rack: dict[str, list[PlanAssignment]] = {
        rack.id: [] for rack in scenario.racks
    }
    for assignment in document.assignments:
        assignments_by_rack[assignment.rack_id].append(assignment)

    lines = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" role="img" '
            f'viewBox="0 0 {_number(canvas_width)} {_number(canvas_height)}">'
        ),
        f"  <title>{escape(scenario.name, quote=True)} rack plan</title>",
        (
            "  <desc>Deterministic top view; verify against the declared "
            "rack profile and owner manual.</desc>"
        ),
        "  <style>",
        "    .rack { fill: #111827; stroke: #64748b; stroke-width: 2; }",
        "    .keepout { fill: #7f1d1d; stroke: #f87171; stroke-width: 1.5; }",
        "    .anchor { fill: #94a3b8; }",
        "    .load { fill-opacity: .72; stroke: #f8fafc; stroke-width: 1.5; }",
        "    .title { fill: #f8fafc; font: 700 18px system-ui, sans-serif; }",
        "    .label { fill: #f8fafc; font: 12px ui-monospace, monospace; }",
        "    .small { fill: #cbd5e1; font: 10px ui-monospace, monospace; }",
        "  </style>",
        '  <rect width="100%" height="100%" fill="#020617"/>',
        (
            f'  <text class="title" x="20" y="28">'
            f"{escape(scenario.name, quote=True)}</text>"
        ),
    ]

    y_offset = 55.0
    for rack in scenario.racks:
        rack_x = 20.0
        rack_y = y_offset + 25
        lines.append(
            f'  <text class="title" x="20" y="{_number(y_offset + 17)}">'
            f"{escape(rack.id, quote=True)} rack</text>"
        )
        lines.append(
            f'  <rect class="rack" x="{_number(rack_x)}" y="{_number(rack_y)}" '
            f'width="{_number(rack.width_mm)}" '
            f'height="{_number(rack.depth_mm)}" rx="8"/>'
        )
        for keepout in rack.keepouts:
            bounds = keepout.bounds
            lines.append(
                f'  <rect class="keepout" x="{_number(rack_x + bounds.x_mm)}" '
                f'y="{_number(rack_y + bounds.y_mm)}" '
                f'width="{_number(bounds.width_mm)}" '
                f'height="{_number(bounds.depth_mm)}"/>'
            )
            lines.append(
                f'  <text class="small" x="{_number(rack_x + bounds.x_mm + 3)}" '
                f'y="{_number(rack_y + bounds.y_mm + 13)}">'
                f"keepout: {escape(keepout.id, quote=True)}</text>"
            )
        for position in rack.positions:
            lines.append(
                f'  <circle class="anchor" cx="{_number(rack_x + position.x_mm)}" '
                f'cy="{_number(rack_y + position.y_mm)}" r="2.5"/>'
            )
        for assignment in assignments_by_rack[rack.id]:
            bounds = assignment.bounds
            spec_id = item_specs[assignment.item_id]
            lines.append(
                f'  <rect class="load" fill="{color_by_spec[spec_id]}" '
                f'x="{_number(rack_x + bounds.x_mm)}" '
                f'y="{_number(rack_y + bounds.y_mm)}" '
                f'width="{_number(bounds.width_mm)}" '
                f'height="{_number(bounds.depth_mm)}" rx="3"/>'
            )
            if bounds.width_mm < 80 <= bounds.depth_mm:
                label_x = rack_x + bounds.x_mm + bounds.width_mm / 2 + 4
                label_y = rack_y + bounds.y_mm + bounds.depth_mm - 6
                lines.append(
                    f'  <text class="label" x="{_number(label_x)}" '
                    f'y="{_number(label_y)}" '
                    f'transform="rotate(-90 {_number(label_x)} {_number(label_y)})">'
                    f"{escape(assignment.item_id, quote=True)}</text>"
                )
            else:
                lines.append(
                    f'  <text class="label" '
                    f'x="{_number(rack_x + bounds.x_mm + 4)}" '
                    f'y="{_number(rack_y + bounds.y_mm + 15)}">'
                    f"{escape(assignment.item_id, quote=True)}</text>"
                )
        y_offset += rack.depth_mm + 70
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_html(
    scenario: Scenario, document: PlanDocument, svg: str | None = None
) -> str:
    """Render a standalone, script-free HTML report with an embedded SVG."""

    visual = svg if svg is not None else render_svg(scenario, document)
    assignment_rows = (
        "\n".join(
            "<tr>"
            f"<td>{escape(value.item_id, quote=True)}</td>"
            f"<td>{escape(value.rack_id, quote=True)}</td>"
            f"<td>{escape(value.position_id, quote=True)}</td>"
            f"<td>{value.orientation_deg}°</td>"
            "</tr>"
            for value in document.assignments
        )
        or '<tr><td colspan="4">No placements in this result.</td></tr>'
    )
    unassigned_rows = (
        "\n".join(
            "<tr>"
            f"<td>{escape(value.item_id, quote=True)}</td>"
            f"<td>{escape(value.reason, quote=True)}</td>"
            "</tr>"
            for value in document.unassigned
        )
        or '<tr><td colspan="2">Every declared item was placed.</td></tr>'
    )
    title = escape(scenario.name, quote=True)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} · DishLoadout</title>
  <style>
    :root {{
      color-scheme: dark;
      font-family: Inter, ui-sans-serif, system-ui, sans-serif;
    }}
    body {{ margin: 0; background: #020617; color: #e2e8f0; }}
    main {{
      width: min(1100px, calc(100% - 32px));
      margin: 0 auto;
      padding: 32px 0 64px;
    }}
    h1, h2 {{ color: #f8fafc; }}
    .summary {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 18px 0; }}
    .pill {{
      padding: 8px 12px;
      border: 1px solid #334155;
      border-radius: 999px;
      background: #0f172a;
    }}
    .notice {{
      padding: 14px 16px;
      border-left: 4px solid #fbbf24;
      background: #1e293b;
    }}
    .visual {{
      overflow-x: auto;
      margin: 24px 0;
      border: 1px solid #334155;
      border-radius: 12px;
    }}
    .visual svg {{ display: block; min-width: 540px; width: 100%; height: auto; }}
    table {{ width: 100%; border-collapse: collapse; margin: 12px 0 28px; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid #334155; text-align: left; }}
    code {{ font-family: ui-monospace, monospace; }}
  </style>
</head>
<body>
<main>
  <p>DishLoadout · deterministic offline rack planning</p>
  <h1>{title}</h1>
  <div class="summary">
    <span class="pill">status: <strong>{escape(document.status)}</strong></span>
    <span class="pill">optimal: <strong>{str(document.optimal).lower()}</strong></span>
    <span class="pill">loaded: <strong>{document.loaded_count}</strong></span>
    <span class="pill">priority: <strong>{document.loaded_priority}</strong></span>
    <span class="pill">nodes: <strong>{document.nodes_visited}</strong></span>
  </div>
  <p class="notice">
    This plan is exact only for the declared discrete profile. It is not a
    cleaning, breakage, hygiene, or manufacturer-safety certification. The
    appliance and item manuals win.
  </p>
  <div class="visual">{visual}</div>
  <h2>Assignments</h2>
  <table><thead><tr>
    <th>Item</th><th>Rack</th><th>Position</th><th>Orientation</th>
  </tr></thead><tbody>
  {assignment_rows}
  </tbody></table>
  <h2>Unassigned</h2>
  <table><thead><tr><th>Item</th><th>Reason</th></tr></thead><tbody>
  {unassigned_rows}
  </tbody></table>
  <p>
    Machine-readable receipt: <code>{PLAN_JSON_NAME}</code>. Verify it with the
    original scenario before loading.
  </p>
</main>
</body>
</html>
"""


def write_bundle(
    output_dir: Path, scenario: Scenario, result: SolveResult
) -> ArtifactPaths:
    """Create a new output directory containing JSON, SVG, and HTML artifacts."""

    document = create_plan_document(scenario, result)
    json_text = plan_json(document)
    svg_text = render_svg(scenario, document)
    html_text = render_html(scenario, document, svg_text)
    output_dir.mkdir(parents=True, exist_ok=False)
    paths = ArtifactPaths(
        output_dir / PLAN_JSON_NAME,
        output_dir / PLAN_SVG_NAME,
        output_dir / INDEX_HTML_NAME,
    )
    paths.plan_json.write_text(json_text, encoding="utf-8", newline="\n")
    paths.plan_svg.write_text(svg_text, encoding="utf-8", newline="\n")
    paths.index_html.write_text(html_text, encoding="utf-8", newline="\n")
    return paths


def _plan_data(document: PlanDocument) -> dict[str, object]:
    return {
        "schema_version": document.schema_version,
        "scenario_name": document.scenario_name,
        "status": document.status,
        "optimal": document.optimal,
        "objective": {
            "loaded_priority": document.loaded_priority,
            "loaded_count": document.loaded_count,
            "preference_cost": document.preference_cost,
        },
        "search": {
            "max_nodes": document.max_nodes,
            "nodes_visited": document.nodes_visited,
            "branches_pruned": document.branches_pruned,
        },
        "assignments": [
            {
                "item_id": value.item_id,
                "rack_id": value.rack_id,
                "position_id": value.position_id,
                "orientation_deg": value.orientation_deg,
                "bounds_mm": {
                    "x_mm": value.bounds.x_mm,
                    "y_mm": value.bounds.y_mm,
                    "width_mm": value.bounds.width_mm,
                    "depth_mm": value.bounds.depth_mm,
                },
            }
            for value in document.assignments
        ],
        "unassigned": [
            {
                "item_id": value.item_id,
                "item_spec_id": value.item_spec_id,
                "reason": value.reason,
            }
            for value in document.unassigned
        ],
        "artifacts": {
            "json": document.artifact_json,
            "svg": document.artifact_svg,
            "html": document.artifact_html,
        },
    }


def _number(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")
