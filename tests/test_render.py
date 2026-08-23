from __future__ import annotations

import json
from pathlib import Path

import pytest

from dishloadout.render import (
    create_plan_document,
    plan_json,
    render_html,
    render_svg,
    write_bundle,
)
from dishloadout.solver import solve
from dishloadout.validation import parse_scenario
from tests.support import minimal_scenario


def test_plan_json_is_deterministic_and_machine_readable() -> None:
    scenario = parse_scenario(minimal_scenario())
    document = create_plan_document(scenario, solve(scenario))

    first = plan_json(document)

    assert first == plan_json(document)
    data = json.loads(first)
    assert data["status"] == "full"
    assert data["objective"] == {
        "loaded_priority": 10,
        "loaded_count": 1,
        "preference_cost": 0,
    }
    assert data["artifacts"] == {
        "json": "plan.json",
        "svg": "plan.svg",
        "html": "index.html",
    }


def test_svg_and_html_escape_user_text_and_contain_no_script() -> None:
    raw = minimal_scenario()
    raw["name"] = '<Dish & "Load">'
    scenario = parse_scenario(raw)
    document = create_plan_document(scenario, solve(scenario))

    svg = render_svg(scenario, document)
    html = render_html(scenario, document, svg)

    assert "&lt;Dish &amp; &quot;Load&quot;&gt;" in svg
    assert "&lt;Dish &amp; &quot;Load&quot;&gt;" in html
    assert "<Dish" not in svg
    assert 'transform="rotate(-90' in svg
    assert "<script" not in html.lower()
    assert "javascript:" not in html.lower()


def test_write_bundle_creates_three_real_artifacts_and_refuses_overwrite(
    tmp_path: Path,
) -> None:
    scenario = parse_scenario(minimal_scenario())
    result = solve(scenario)
    output_dir = tmp_path / "plan"

    paths = write_bundle(output_dir, scenario, result)

    assert paths.plan_json.read_text(encoding="utf-8").startswith("{\n")
    assert paths.plan_svg.read_text(encoding="utf-8").startswith("<svg")
    assert paths.index_html.read_text(encoding="utf-8").startswith("<!doctype html>")
    with pytest.raises(FileExistsError):
        write_bundle(output_dir, scenario, result)
