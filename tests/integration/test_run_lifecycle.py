from pathlib import Path

from harness_codex.common import read_json, write_json
from harness_codex.generators.bootstrap import bootstrap_project
from harness_codex.runtime import (
    add_mail_message,
    create_run,
    ingest_role_report,
    load_run_manifest,
    prepare_round,
    rerun_tasks,
    task_board_ready_view,
)
from harness_codex.validators import validate_project


def test_shared_context_rounds_and_targeted_rerun(tmp_path: Path) -> None:
    bootstrap_project(
        tmp_path,
        domain="documentation",
        goal="Produce docs safely.",
        triggers=["build docs harness"],
    )
    run_manifest = create_run(tmp_path, "Generate docs for the API.")
    run_root = tmp_path / ".codex-harness" / "runs" / run_manifest.run_id

    assert (run_root / "shared-context.json").exists()
    assert (run_root / "shared-context.md").exists()
    assert (run_root / "rounds").exists()

    add_mail_message(
        tmp_path,
        run_manifest.run_id,
        from_role="analyst",
        to_role="qa",
        kind="review-request",
        body="Please verify the scope.",
    )
    round_manifest = prepare_round(tmp_path, run_manifest.run_id)

    assert round_manifest.round_number == 1
    assert sorted(round_manifest.ready_roles) == ["analyst", "builder", "qa"]
    assert (run_root / "rounds" / "round-0001" / "packets" / "qa.md").exists()
    assert "Please verify the scope." in (run_root / "rounds" / "round-0001" / "packets" / "qa.md").read_text(
        encoding="utf-8"
    )

    artifacts_root = run_root / "artifacts"
    write_json(
        artifacts_root / "analyst-brief.json",
        {"summary": "Constraints and scope"},
    )
    write_json(
        artifacts_root / "builder-output.json",
        {"summary": "Draft docs"},
    )
    write_json(
        artifacts_root / "qa-findings.json",
        {"summary": "Boundary review"},
    )

    analyst_report = {
        "run_id": run_manifest.run_id,
        "role": "analyst",
        "round_number": 1,
        "summary": "Captured scope and constraints.",
        "primary_artifact": "artifacts/analyst-brief.json",
        "completed_tasks": ["execute-analyst"],
        "blocked_tasks": [],
        "supporting_artifacts": [],
        "facts": ["The API docs must stay backward compatible."],
        "decisions": ["Use the existing docs structure as the baseline."],
        "open_questions": ["Should examples include deprecated fields?"],
        "messages_to_roles": [
            {
                "id": "analyst-to-builder",
                "from_role": "analyst",
                "to_role": "builder",
                "kind": "build-brief",
                "body": "Build from the shared constraints and preserve the old section order.",
                "artifact_refs": ["artifacts/analyst-brief.json"],
                "round_number": 1,
                "status": "queued",
                "created_at": "2026-04-13T00:00:00Z",
            }
        ],
        "notes": "",
        "created_at": "2026-04-13T00:00:00Z",
    }
    builder_report = {
        "run_id": run_manifest.run_id,
        "role": "builder",
        "round_number": 1,
        "summary": "Produced the first docs draft.",
        "primary_artifact": "artifacts/builder-output.json",
        "completed_tasks": ["execute-builder"],
        "blocked_tasks": [],
        "supporting_artifacts": [],
        "facts": ["A docs draft now exists for review."],
        "decisions": ["Keep examples minimal in the first pass."],
        "open_questions": [],
        "messages_to_roles": [],
        "notes": "",
        "created_at": "2026-04-13T00:01:00Z",
    }
    qa_report = {
        "run_id": run_manifest.run_id,
        "role": "qa",
        "round_number": 1,
        "summary": "Validated the draft boundaries and flagged one follow-up question.",
        "primary_artifact": "artifacts/qa-findings.json",
        "completed_tasks": ["execute-qa"],
        "blocked_tasks": [],
        "supporting_artifacts": [],
        "facts": ["The response contract examples still match the old schema."],
        "decisions": [],
        "open_questions": ["Should the deprecated example remain in the FAQ section?"],
        "messages_to_roles": [],
        "notes": "",
        "created_at": "2026-04-13T00:02:00Z",
    }

    analyst_report_path = run_root / "incoming-analyst-report.json"
    builder_report_path = run_root / "incoming-builder-report.json"
    qa_report_path = run_root / "incoming-qa-report.json"
    write_json(analyst_report_path, analyst_report)
    write_json(builder_report_path, builder_report)
    write_json(qa_report_path, qa_report)

    ingest_role_report(tmp_path, run_manifest.run_id, analyst_report_path)
    mailbox_after_analyst = read_json(run_root / "mailbox.json")
    assert any(
        message["to_role"] == "builder" and message["status"] == "queued"
        for message in mailbox_after_analyst["messages"]
    )

    ingest_role_report(tmp_path, run_manifest.run_id, builder_report_path)
    ingest_role_report(tmp_path, run_manifest.run_id, qa_report_path)

    shared_context = read_json(run_root / "shared-context.json")
    assert shared_context["last_round"] == 1
    assert "builder" in shared_context["role_summaries"]
    assert "The API docs must stay backward compatible." in shared_context["facts"]

    round_payload = read_json(run_root / "rounds" / "round-0001" / "round.json")
    assert round_payload["status"] == "completed"
    assert (run_root / "rounds" / "round-0001" / "reports" / "qa.json").exists()

    loaded = load_run_manifest(tmp_path, run_manifest.run_id)
    assert loaded.state == "awaiting_review"
    assert "artifacts/qa-findings.json" in loaded.output_paths

    ready = task_board_ready_view(tmp_path, run_manifest.run_id)
    assert list(ready) == ["orchestrator"]
    assert ready["orchestrator"][0]["id"] == "integrate-artifacts"

    affected = rerun_tasks(
        tmp_path,
        run_manifest.run_id,
        roles=["qa"],
        reason="Need one more QA pass.",
    )
    assert affected == ["execute-qa", "integrate-artifacts"]

    rerun_ready = task_board_ready_view(tmp_path, run_manifest.run_id)
    assert list(rerun_ready) == ["qa"]
    assert validate_project(tmp_path) == []
