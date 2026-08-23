from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from typing import Any, cast

import pytest

from dishloadout.cli import main

_ROOT = Path(__file__).parents[1]


def test_validate_reports_a_real_scenario(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["validate", str(_ROOT / "examples" / "family-dinner.json")])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "VALID" in captured.out
    assert "15 expanded items" in captured.out


def test_plan_and_verify_a_full_bundle(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scenario_path = _ROOT / "examples" / "family-dinner.json"
    output_dir = tmp_path / "family"

    plan_exit = main(["plan", str(scenario_path), "--output-dir", str(output_dir)])
    verify_exit = main(["verify", str(scenario_path), str(output_dir / "plan.json")])

    captured = capsys.readouterr()
    assert plan_exit == 0
    assert verify_exit == 0
    assert "FULL" in captured.out
    assert "VERIFIED" in captured.out
    assert (output_dir / "plan.svg").is_file()
    assert (output_dir / "index.html").is_file()


def test_partial_and_search_limit_have_distinct_exit_codes(tmp_path: Path) -> None:
    partial_exit = main(
        [
            "plan",
            str(_ROOT / "examples" / "overloaded-party.json"),
            "--output-dir",
            str(tmp_path / "partial"),
        ]
    )
    limit_exit = main(
        [
            "plan",
            str(_ROOT / "examples" / "search-limit.json"),
            "--output-dir",
            str(tmp_path / "limit"),
        ]
    )

    limit_data = cast(
        dict[str, Any],
        json.loads((tmp_path / "limit" / "plan.json").read_text(encoding="utf-8")),
    )
    assert partial_exit == 1
    assert limit_exit == 4
    assert limit_data["status"] == "search-limit"
    assert limit_data["optimal"] is False


def test_invalid_input_and_existing_output_fail_without_overwrite(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    invalid_exit = main(
        ["validate", str(_ROOT / "examples" / "invalid-duplicate-position.json")]
    )
    output_dir = tmp_path / "existing"
    output_dir.mkdir()
    marker = output_dir / "keep.txt"
    marker.write_text("keep", encoding="utf-8")
    collision_exit = main(
        [
            "plan",
            str(_ROOT / "examples" / "family-dinner.json"),
            "--output-dir",
            str(output_dir),
        ]
    )

    captured = capsys.readouterr()
    assert invalid_exit == 3
    assert collision_exit == 5
    assert "DUPLICATE_POSITION_ID" in captured.err
    assert "IO_ERROR" in captured.err
    assert marker.read_text(encoding="utf-8") == "keep"


def test_verify_rejects_semantic_tampering(tmp_path: Path) -> None:
    scenario_path = _ROOT / "examples" / "family-dinner.json"
    output_dir = tmp_path / "tampered"
    assert main(["plan", str(scenario_path), "--output-dir", str(output_dir)]) == 0
    plan_path = output_dir / "plan.json"
    data = cast(dict[str, Any], json.loads(plan_path.read_text(encoding="utf-8")))
    data["objective"]["loaded_priority"] += 1
    plan_path.write_text(json.dumps(data), encoding="utf-8")

    assert main(["verify", str(scenario_path), str(plan_path)]) == 1


def test_missing_file_is_an_io_failure(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["validate", "definitely-not-present.json"])

    assert exit_code == 5
    assert "IO_ERROR" in capsys.readouterr().err


def test_module_entrypoint_exposes_version(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["dishloadout", "--version"])

    with pytest.raises(SystemExit) as raised:
        runpy.run_module("dishloadout.__main__", run_name="__main__")

    assert raised.value.code == 0
    assert capsys.readouterr().out.strip() == "0.1.0"
