"""CLI entry point for Harness Codex."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

from harness_codex.generators.bootstrap import bootstrap_project
from harness_codex.migrations import migrate_claude_harness
from harness_codex.runtime import (
    add_mail_message,
    create_run,
    ingest_role_report,
    load_shared_context,
    prepare_round,
    relay_mailbox,
    rerun_tasks,
    task_board_ready_view,
    transition_run,
)
from harness_codex.runtime.drift_inspector import inspect_project
from harness_codex.runtime.models import RoleSpec
from harness_codex.validators import validate_project


def _parse_role_specs(role_args: List[str]) -> List[RoleSpec]:
    roles: List[RoleSpec] = []
    for raw in role_args:
        parts = raw.split("|")
        if len(parts) < 3:
            raise ValueError(
                "Role spec must be name|summary|skill|built_in_agent. Got: {raw}".format(raw=raw)
            )
        built_in_agent = parts[3] if len(parts) > 3 else "default"
        roles.append(
            RoleSpec(
                name=parts[0],
                summary=parts[1],
                skill=parts[2],
                built_in_agent=built_in_agent,
                responsibilities=[],
            )
        )
    return roles


def _add_common_project_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project-root", default=".", help="Target project root.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Harness Codex utility CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    bootstrap = subparsers.add_parser("bootstrap", help="Create .codex-harness scaffold.")
    _add_common_project_arg(bootstrap)
    bootstrap.add_argument("--domain", required=True)
    bootstrap.add_argument("--goal", required=True)
    bootstrap.add_argument("--trigger", action="append", dest="triggers", default=[])
    bootstrap.add_argument("--role", action="append", dest="roles", default=[])
    bootstrap.add_argument("--mode", default="virtual-team")
    bootstrap.add_argument("--pattern", action="append", dest="patterns", default=[])
    bootstrap.add_argument("--force", action="store_true")

    new_run = subparsers.add_parser("new-run", help="Create a run directory.")
    _add_common_project_arg(new_run)
    new_run.add_argument("--brief", required=True)
    new_run.add_argument("--input-summary", default="")
    new_run.add_argument("--state", default="prepared")
    new_run.add_argument("--phase", default="prepared")

    advance = subparsers.add_parser("advance-run", help="Update run state or phase.")
    _add_common_project_arg(advance)
    advance.add_argument("--run-id", required=True)
    advance.add_argument("--state", required=True)
    advance.add_argument("--phase")
    advance.add_argument("--note")

    mail = subparsers.add_parser("mail", help="Queue a mailbox message.")
    _add_common_project_arg(mail)
    mail.add_argument("--run-id", required=True)
    mail.add_argument("--from-role", required=True)
    mail.add_argument("--to-role", required=True)
    mail.add_argument("--kind", required=True)
    mail.add_argument("--body", required=True)
    mail.add_argument("--artifact-ref", action="append", dest="artifact_refs", default=[])

    relay = subparsers.add_parser("relay", help="Deliver queued mailbox messages.")
    _add_common_project_arg(relay)
    relay.add_argument("--run-id", required=True)

    ready = subparsers.add_parser("ready", help="Show ready tasks grouped by role.")
    _add_common_project_arg(ready)
    ready.add_argument("--run-id", required=True)
    ready.add_argument("--phase")
    ready.add_argument("--role", action="append", dest="roles", default=[])

    prepare = subparsers.add_parser("prepare-round", help="Prepare the next team round.")
    _add_common_project_arg(prepare)
    prepare.add_argument("--run-id", required=True)
    prepare.add_argument("--phase")
    prepare.add_argument("--role", action="append", dest="roles", default=[])

    ingest = subparsers.add_parser("ingest-report", help="Ingest a structured role report.")
    _add_common_project_arg(ingest)
    ingest.add_argument("--run-id", required=True)
    ingest.add_argument("--report-path", required=True)

    rerun = subparsers.add_parser("rerun", help="Reset selected tasks for a targeted rerun.")
    _add_common_project_arg(rerun)
    rerun.add_argument("--run-id", required=True)
    rerun.add_argument("--role", action="append", dest="roles", default=[])
    rerun.add_argument("--phase")
    rerun.add_argument("--task-id", action="append", dest="task_ids", default=[])
    rerun.add_argument("--reason", default="")
    rerun.add_argument(
        "--exclude-dependents",
        action="store_true",
        help="Do not automatically reset downstream dependent tasks.",
    )

    audit = subparsers.add_parser("audit", help="Inspect the project for drift.")
    _add_common_project_arg(audit)

    validate = subparsers.add_parser("validate", help="Validate manifests and required files.")
    _add_common_project_arg(validate)

    migrate = subparsers.add_parser("migrate-claude", help="Import a Claude harness.")
    _add_common_project_arg(migrate)
    migrate.add_argument("--domain", required=True)
    migrate.add_argument("--goal", required=True)
    migrate.add_argument("--trigger", action="append", dest="triggers", default=[])
    migrate.add_argument("--force", action="store_true")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    project_root = Path(args.project_root).resolve()

    if args.command == "bootstrap":
        roles = _parse_role_specs(args.roles) if args.roles else None
        manifest = bootstrap_project(
            project_root,
            domain=args.domain,
            goal=args.goal,
            triggers=args.triggers,
            roles=roles,
            default_execution_mode=args.mode,
            patterns=args.patterns or None,
            force=args.force,
        )
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
        return 0

    if args.command == "new-run":
        run_manifest = create_run(
            project_root,
            args.brief,
            input_summary=args.input_summary,
            state=args.state,
            phase=args.phase,
        )
        print(json.dumps(run_manifest.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "advance-run":
        run_manifest = transition_run(
            project_root,
            args.run_id,
            state=args.state,
            phase=args.phase,
            note=args.note,
        )
        print(json.dumps(run_manifest.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "mail":
        message = add_mail_message(
            project_root,
            args.run_id,
            from_role=args.from_role,
            to_role=args.to_role,
            kind=args.kind,
            body=args.body,
            artifact_refs=args.artifact_refs,
        )
        print(json.dumps(message.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "relay":
        packets = relay_mailbox(project_root, args.run_id)
        print(json.dumps(packets, indent=2, ensure_ascii=False))
        return 0

    if args.command == "ready":
        payload = {
            "run_id": args.run_id,
            "shared_context": load_shared_context(project_root, args.run_id).to_dict(),
            "ready_tasks": task_board_ready_view(
                project_root,
                args.run_id,
                roles=args.roles or None,
                phase=args.phase,
            ),
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if args.command == "prepare-round":
        round_manifest = prepare_round(
            project_root,
            args.run_id,
            phase=args.phase,
            roles=args.roles or None,
        )
        print(json.dumps(round_manifest.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "ingest-report":
        report = ingest_role_report(
            project_root,
            args.run_id,
            Path(args.report_path).resolve(),
        )
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "rerun":
        affected = rerun_tasks(
            project_root,
            args.run_id,
            roles=args.roles or None,
            phase=args.phase,
            task_ids=args.task_ids or None,
            reason=args.reason,
            include_dependents=not args.exclude_dependents,
        )
        print(json.dumps({"run_id": args.run_id, "affected_tasks": affected}, indent=2, ensure_ascii=False))
        return 0

    if args.command == "audit":
        report = inspect_project(project_root)
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        return 0 if report.ok else 1

    if args.command == "validate":
        errors = validate_project(project_root)
        print(json.dumps({"ok": not errors, "errors": errors}, indent=2, ensure_ascii=False))
        return 0 if not errors else 1

    if args.command == "migrate-claude":
        manifest = migrate_claude_harness(
            project_root,
            domain=args.domain,
            goal=args.goal,
            triggers=args.triggers,
            force=args.force,
        )
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
        return 0

    parser.error("Unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
