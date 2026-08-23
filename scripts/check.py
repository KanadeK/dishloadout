"""Run the complete local and CI release gate."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK_BUILD = ROOT / "build" / "release-check"
DIST = ROOT / "dist"
DEMO = ROOT / "docs" / "demo"


def main() -> None:
    """Fail fast unless source, demos, packages, and installed CLI all pass."""

    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is required: https://docs.astral.sh/uv/")

    for generated in (CHECK_BUILD, DIST):
        if generated.exists():
            shutil.rmtree(generated)

    run([uv, "lock", "--check"])
    run([uv, "run", "--locked", "ruff", "format", "--check", "."])
    run([uv, "run", "--locked", "ruff", "check", "."])
    run([uv, "run", "--locked", "mypy", "src", "tests", "scripts"])
    run([uv, "run", "--locked", "pytest", "-q"])

    generated_demo = CHECK_BUILD / "demo"
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "validate",
            "examples/family-dinner.json",
        ]
    )
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "plan",
            "examples/family-dinner.json",
            "--output-dir",
            str(generated_demo),
        ]
    )
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "verify",
            "examples/family-dinner.json",
            str(generated_demo / "plan.json"),
        ]
    )
    compare_demo(generated_demo)

    partial = CHECK_BUILD / "partial"
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "plan",
            "examples/overloaded-party.json",
            "--output-dir",
            str(partial),
        ],
        expected=frozenset({1}),
    )
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "verify",
            "examples/overloaded-party.json",
            str(partial / "plan.json"),
        ]
    )

    limited = CHECK_BUILD / "limited"
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "plan",
            "examples/search-limit.json",
            "--output-dir",
            str(limited),
        ],
        expected=frozenset({4}),
    )
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "verify",
            "examples/search-limit.json",
            str(limited / "plan.json"),
        ]
    )
    run(
        [
            uv,
            "run",
            "--locked",
            "dishloadout",
            "validate",
            "examples/invalid-duplicate-position.json",
        ],
        expected=frozenset({3}),
    )

    run([uv, "build", "--no-sources"])
    wheels = tuple(DIST.glob("*.whl"))
    source_archives = tuple(DIST.glob("*.tar.gz"))
    if len(wheels) != 1 or len(source_archives) != 1:
        raise SystemExit("build must produce exactly one wheel and one source archive")

    wheel_venv = CHECK_BUILD / "wheel-venv"
    run([uv, "venv", "--python", sys.executable, str(wheel_venv)])
    wheel_python = (
        wheel_venv / "Scripts" / "python.exe"
        if os.name == "nt"
        else wheel_venv / "bin" / "python"
    )
    installed_cli = (
        wheel_venv / "Scripts" / "dishloadout.exe"
        if os.name == "nt"
        else wheel_venv / "bin" / "dishloadout"
    )
    run([uv, "pip", "install", "--python", str(wheel_python), str(wheels[0])])
    run([str(installed_cli), "--version"])
    installed_output = CHECK_BUILD / "installed-plan"
    run(
        [
            str(installed_cli),
            "plan",
            "examples/family-dinner.json",
            "--output-dir",
            str(installed_output),
        ]
    )
    run(
        [
            str(installed_cli),
            "verify",
            "examples/family-dinner.json",
            str(installed_output / "plan.json"),
        ]
    )
    print("\nRELEASE_CHECK=PASS")


def run(command: list[str], *, expected: frozenset[int] = frozenset({0})) -> None:
    """Run one gate command and require an explicitly allowed exit code."""

    print(f"\n> {subprocess.list2cmdline(command)}", flush=True)
    result = subprocess.run(command, cwd=ROOT, check=False)
    if result.returncode not in expected:
        allowed = ", ".join(str(value) for value in sorted(expected))
        raise SystemExit(
            f"command exited {result.returncode}; expected one of: {allowed}"
        )


def compare_demo(generated_demo: Path) -> None:
    """Require the committed Pages demo to byte-match fresh artifacts."""

    for filename in ("plan.json", "plan.svg", "index.html"):
        committed = DEMO / filename
        generated = generated_demo / filename
        if committed.read_bytes() != generated.read_bytes():
            raise SystemExit(f"committed demo drift: {committed.relative_to(ROOT)}")
    print("DEMO_REPRODUCIBLE=PASS")


if __name__ == "__main__":
    main()
