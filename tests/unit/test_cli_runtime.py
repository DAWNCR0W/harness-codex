import json
import sys
from pathlib import Path

from harness_codex.cli import main
from harness_codex.generators.bootstrap import bootstrap_project
from harness_codex.runtime import create_run


def test_cli_ready_prepare_round_and_rerun(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    bootstrap_project(
        tmp_path,
        domain="docs",
        goal="Coordinate docs specialists.",
        triggers=["build docs harness"],
    )
    run_manifest = create_run(tmp_path, "Write the docs packets.")

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "harness-codex",
            "ready",
            "--project-root",
            str(tmp_path),
            "--run-id",
            run_manifest.run_id,
        ],
    )
    assert main() == 0
    ready_payload = json.loads(capsys.readouterr().out)
    assert ready_payload["run_id"] == run_manifest.run_id
    assert "shared_context" in ready_payload
    assert set(ready_payload["ready_tasks"]) == {"analyst", "builder", "qa"}

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "harness-codex",
            "prepare-round",
            "--project-root",
            str(tmp_path),
            "--run-id",
            run_manifest.run_id,
        ],
    )
    assert main() == 0
    round_payload = json.loads(capsys.readouterr().out)
    assert round_payload["round_number"] == 1
    assert sorted(round_payload["ready_roles"]) == ["analyst", "builder", "qa"]

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "harness-codex",
            "rerun",
            "--project-root",
            str(tmp_path),
            "--run-id",
            run_manifest.run_id,
            "--role",
            "builder",
            "--reason",
            "Need a clean builder rerun.",
        ],
    )
    assert main() == 0
    rerun_payload = json.loads(capsys.readouterr().out)
    assert rerun_payload["affected_tasks"] == ["execute-builder", "integrate-artifacts"]
