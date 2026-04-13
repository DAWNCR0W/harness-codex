"""Validation helpers for Harness Codex files."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List

from harness_codex.common import RUN_STATES, TASK_STATES, read_json
from harness_codex.runtime.drift_inspector import inspect_project

MAIL_STATUSES = {"queued", "delivered", "consumed"}
ROUND_STATUSES = {"prepared", "completed"}


def _require(payload: Dict[str, object], keys: Iterable[str]) -> List[str]:
    errors: List[str] = []
    for key in keys:
        if key not in payload:
            errors.append("Missing required key: {key}".format(key=key))
    return errors


def _ensure_list(payload: Dict[str, object], key: str) -> List[str]:
    value = payload.get(key)
    if not isinstance(value, list):
        return ["{key} must be a list.".format(key=key)]
    return []


def _ensure_str(payload: Dict[str, object], key: str) -> List[str]:
    value = payload.get(key)
    if not isinstance(value, str):
        return ["{key} must be a string.".format(key=key)]
    return []


def _ensure_dict(payload: Dict[str, object], key: str) -> List[str]:
    value = payload.get(key)
    if not isinstance(value, dict):
        return ["{key} must be an object.".format(key=key)]
    return []


def validate_manifest(payload: Dict[str, object]) -> List[str]:
    """Validate a harness manifest payload."""

    errors = _require(
        payload,
        [
            "schema_version",
            "kind",
            "domain",
            "goal",
            "triggers",
            "default_execution_mode",
            "supported_execution_modes",
            "supported_patterns",
            "roles",
            "skills",
            "orchestrators",
        ],
    )
    if payload.get("kind") != "codex-harness-manifest":
        errors.append("Manifest kind must be codex-harness-manifest.")
    if not isinstance(payload.get("triggers", []), list):
        errors.append("Manifest triggers must be a list.")
    if not payload.get("roles"):
        errors.append("Manifest must contain at least one role.")
    for key in ("supported_execution_modes", "supported_patterns", "roles", "skills", "orchestrators"):
        errors.extend(_ensure_list(payload, key))
    compatibility_layers = payload.get("compatibility_layers", {})
    if not isinstance(compatibility_layers, dict):
        errors.append("Manifest compatibility_layers must be an object.")
    return errors


def validate_run_manifest(payload: Dict[str, object]) -> List[str]:
    """Validate a run manifest payload."""

    errors = _require(
        payload,
        [
            "schema_version",
            "kind",
            "run_id",
            "domain",
            "goal",
            "default_execution_mode",
            "phase",
            "state",
            "roles",
            "brief_path",
            "task_board_path",
            "mailbox_path",
            "shared_context_path",
            "artifact_root",
            "rounds_root",
            "summary_path",
        ],
    )
    if payload.get("kind") != "run-manifest":
        errors.append("Run manifest kind must be run-manifest.")
    if payload.get("state") not in RUN_STATES:
        errors.append("Run manifest state is invalid: {state}".format(state=payload.get("state")))
    errors.extend(_ensure_list(payload, "roles"))
    errors.extend(_ensure_list(payload, "output_paths"))
    errors.extend(_ensure_list(payload, "notes"))
    return errors


def validate_task_board(payload: Dict[str, object]) -> List[str]:
    """Validate a task board payload."""

    errors = _require(payload, ["schema_version", "kind", "run_id", "updated_at", "items"])
    if payload.get("kind") != "task-board":
        errors.append("Task board kind must be task-board.")
    items = payload.get("items", [])
    if not isinstance(items, list):
        return errors + ["Task board items must be a list."]

    for index, item in enumerate(items):
        prefix = "Task board item[{index}]".format(index=index)
        if not isinstance(item, dict):
            errors.append("{prefix} must be an object.".format(prefix=prefix))
            continue
        missing = _require(
            item,
            [
                "id",
                "title",
                "phase",
                "owner_role",
                "status",
                "claimed_by",
                "claimed_at",
                "input_refs",
                "output_refs",
                "retry_count",
                "notes",
            ],
        )
        errors.extend("{prefix}: {error}".format(prefix=prefix, error=error) for error in missing)
        if item.get("status") not in TASK_STATES:
            errors.append(
                "{prefix} has invalid status: {status}".format(
                    prefix=prefix,
                    status=item.get("status"),
                )
            )
        for key in ("depends_on", "input_refs", "output_refs"):
            value = item.get(key, [])
            if not isinstance(value, list):
                errors.append("{prefix} {key} must be a list.".format(prefix=prefix, key=key))
    return errors


def validate_mailbox(payload: Dict[str, object]) -> List[str]:
    """Validate a mailbox payload."""

    errors = _require(payload, ["schema_version", "kind", "run_id", "updated_at", "messages"])
    if payload.get("kind") != "mailbox":
        errors.append("Mailbox kind must be mailbox.")
    messages = payload.get("messages", [])
    if not isinstance(messages, list):
        return errors + ["Mailbox messages must be a list."]

    for index, item in enumerate(messages):
        prefix = "Mailbox message[{index}]".format(index=index)
        if not isinstance(item, dict):
            errors.append("{prefix} must be an object.".format(prefix=prefix))
            continue
        missing = _require(
            item,
            ["id", "from_role", "to_role", "kind", "body", "status", "created_at"],
        )
        errors.extend("{prefix}: {error}".format(prefix=prefix, error=error) for error in missing)
        if item.get("status") not in MAIL_STATUSES:
            errors.append(
                "{prefix} has invalid status: {status}".format(
                    prefix=prefix,
                    status=item.get("status"),
                )
            )
        if "artifact_refs" in item and not isinstance(item.get("artifact_refs"), list):
            errors.append("{prefix} artifact_refs must be a list.".format(prefix=prefix))
        round_number = item.get("round_number")
        if round_number is not None and not isinstance(round_number, int):
            errors.append("{prefix} round_number must be an integer or null.".format(prefix=prefix))
    return errors


def validate_shared_context(payload: Dict[str, object]) -> List[str]:
    """Validate a shared context payload."""

    errors = _require(
        payload,
        [
            "schema_version",
            "kind",
            "run_id",
            "summary",
            "facts",
            "decisions",
            "open_questions",
            "artifact_index",
            "role_summaries",
            "updated_at",
            "last_round",
        ],
    )
    if payload.get("kind") != "shared-context":
        errors.append("Shared context kind must be shared-context.")
    for key in ("facts", "decisions", "open_questions", "artifact_index"):
        errors.extend(_ensure_list(payload, key))
    errors.extend(_ensure_dict(payload, "role_summaries"))

    for index, artifact in enumerate(payload.get("artifact_index", [])):
        prefix = "Shared context artifact[{index}]".format(index=index)
        if not isinstance(artifact, dict):
            errors.append("{prefix} must be an object.".format(prefix=prefix))
            continue
        missing = _require(artifact, ["id", "role", "path", "summary", "created_at", "tags"])
        errors.extend("{prefix}: {error}".format(prefix=prefix, error=error) for error in missing)
        if "tags" in artifact and not isinstance(artifact.get("tags"), list):
            errors.append("{prefix} tags must be a list.".format(prefix=prefix))
        round_number = artifact.get("round_number")
        if round_number is not None and not isinstance(round_number, int):
            errors.append("{prefix} round_number must be an integer or null.".format(prefix=prefix))
    return errors


def validate_round_manifest(payload: Dict[str, object]) -> List[str]:
    """Validate a round manifest payload."""

    errors = _require(
        payload,
        ["run_id", "round_number", "phase", "status", "ready_roles", "packets", "created_at"],
    )
    status = payload.get("status")
    if status not in ROUND_STATUSES:
        errors.append("Round status is invalid: {status}".format(status=status))
    errors.extend(_ensure_list(payload, "ready_roles"))
    packets = payload.get("packets", [])
    if not isinstance(packets, list):
        return errors + ["Round packets must be a list."]

    for index, packet in enumerate(packets):
        prefix = "Round packet[{index}]".format(index=index)
        if not isinstance(packet, dict):
            errors.append("{prefix} must be an object.".format(prefix=prefix))
            continue
        missing = _require(
            packet,
            [
                "run_id",
                "round_number",
                "role",
                "phase",
                "packet_path",
                "report_path",
                "role_file",
                "skill_path",
                "agent_type_hint",
                "tasks",
                "mailbox_message_ids",
                "artifact_refs",
                "write_scopes",
                "created_at",
            ],
        )
        errors.extend("{prefix}: {error}".format(prefix=prefix, error=error) for error in missing)
        for key in ("tasks", "mailbox_message_ids", "artifact_refs", "write_scopes"):
            if key in packet and not isinstance(packet.get(key), list):
                errors.append("{prefix} {key} must be a list.".format(prefix=prefix, key=key))
    return errors


def validate_role_report(payload: Dict[str, object]) -> List[str]:
    """Validate a role report payload."""

    errors = _require(
        payload,
        [
            "run_id",
            "role",
            "round_number",
            "summary",
            "primary_artifact",
            "completed_tasks",
            "blocked_tasks",
            "supporting_artifacts",
            "facts",
            "decisions",
            "open_questions",
            "messages_to_roles",
            "notes",
            "created_at",
        ],
    )
    for key in (
        "completed_tasks",
        "blocked_tasks",
        "supporting_artifacts",
        "facts",
        "decisions",
        "open_questions",
        "messages_to_roles",
    ):
        errors.extend(_ensure_list(payload, key))
    for key in ("run_id", "role", "summary", "primary_artifact", "notes", "created_at"):
        errors.extend(_ensure_str(payload, key))
    if not isinstance(payload.get("round_number"), int):
        errors.append("Role report round_number must be an integer.")
    message_payload = {
        "schema_version": "embedded",
        "kind": "mailbox",
        "run_id": payload.get("run_id"),
        "updated_at": payload.get("created_at"),
        "messages": payload.get("messages_to_roles", []),
    }
    errors.extend("Role report: {error}".format(error=error) for error in validate_mailbox(message_payload))
    return errors


def validate_project(project_root: Path) -> List[str]:
    """Validate the project harness structure and JSON payloads."""

    errors: List[str] = []
    manifest_path = project_root / ".codex-harness" / "manifest.json"
    if not manifest_path.exists():
        return ["Missing .codex-harness/manifest.json."]

    errors.extend(validate_manifest(read_json(manifest_path)))

    runs_root = project_root / ".codex-harness" / "runs"
    if runs_root.exists():
        for run_dir in sorted(path for path in runs_root.iterdir() if path.is_dir()):
            run_manifest_path = run_dir / "run-manifest.json"
            if run_manifest_path.exists():
                errors.extend(validate_run_manifest(read_json(run_manifest_path)))
            else:
                errors.append("Missing run-manifest.json in {path}".format(path=run_dir))

            task_board_path = run_dir / "task-board.json"
            if task_board_path.exists():
                errors.extend(validate_task_board(read_json(task_board_path)))
            else:
                errors.append("Missing task-board.json in {path}".format(path=run_dir))

            mailbox_path = run_dir / "mailbox.json"
            if mailbox_path.exists():
                errors.extend(validate_mailbox(read_json(mailbox_path)))
            else:
                errors.append("Missing mailbox.json in {path}".format(path=run_dir))

            shared_context_path = run_dir / "shared-context.json"
            if shared_context_path.exists():
                errors.extend(validate_shared_context(read_json(shared_context_path)))
            else:
                errors.append("Missing shared-context.json in {path}".format(path=run_dir))

            rounds_root = run_dir / "rounds"
            if rounds_root.exists():
                for round_dir in sorted(path for path in rounds_root.iterdir() if path.is_dir()):
                    round_manifest_path = round_dir / "round.json"
                    if round_manifest_path.exists():
                        errors.extend(validate_round_manifest(read_json(round_manifest_path)))
                    else:
                        errors.append("Missing round.json in {path}".format(path=round_dir))

                    reports_root = round_dir / "reports"
                    if reports_root.exists():
                        for report_path in sorted(reports_root.glob("*.json")):
                            errors.extend(validate_role_report(read_json(report_path)))

    audit = inspect_project(project_root)
    errors.extend(
        "{level}: {message} ({path})".format(
            level=finding.level, message=finding.message, path=finding.path
        )
        for finding in audit.findings
        if finding.level == "error"
    )
    return errors
