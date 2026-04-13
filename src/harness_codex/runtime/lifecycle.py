"""Helpers for creating and updating Harness Codex runs."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set

from harness_codex.common import RUN_STATES, TASK_STATES, read_json, slugify, utc_now, write_json, write_text
from harness_codex.runtime.models import (
    ArtifactRecord,
    MailMessage,
    RolePacket,
    RoleReport,
    RunManifest,
    SharedContext,
    TaskBoard,
    TaskItem,
    TeamRound,
)


def _run_root(project_root: Path, run_id: str) -> Path:
    return project_root / ".codex-harness" / "runs" / run_id


def _manifest_path(project_root: Path) -> Path:
    return project_root / ".codex-harness" / "manifest.json"


def _run_manifest_path(project_root: Path, run_id: str) -> Path:
    return _run_root(project_root, run_id) / "run-manifest.json"


def _task_board_path(project_root: Path, run_id: str) -> Path:
    return _run_root(project_root, run_id) / "task-board.json"


def _mailbox_path(project_root: Path, run_id: str) -> Path:
    return _run_root(project_root, run_id) / "mailbox.json"


def _shared_context_path(project_root: Path, run_id: str) -> Path:
    return _run_root(project_root, run_id) / "shared-context.json"


def _shared_context_markdown_path(project_root: Path, run_id: str) -> Path:
    return _run_root(project_root, run_id) / "shared-context.md"


def _rounds_root(project_root: Path, run_id: str) -> Path:
    return _run_root(project_root, run_id) / "rounds"


def _round_root(project_root: Path, run_id: str, round_number: int) -> Path:
    return _rounds_root(project_root, run_id) / "round-{number:04d}".format(number=round_number)


def _round_manifest_path(project_root: Path, run_id: str, round_number: int) -> Path:
    return _round_root(project_root, run_id, round_number) / "round.json"


def load_manifest(project_root: Path) -> Dict[str, object]:
    """Load the project-level harness manifest."""

    return read_json(_manifest_path(project_root))


def load_run_manifest(project_root: Path, run_id: str) -> RunManifest:
    """Load a run manifest from disk."""

    payload = read_json(_run_manifest_path(project_root, run_id))
    return RunManifest.from_dict(payload)


def load_task_board(project_root: Path, run_id: str) -> TaskBoard:
    """Load the task board for a run."""

    return TaskBoard.from_dict(read_json(_task_board_path(project_root, run_id)))


def save_task_board(project_root: Path, run_id: str, board: TaskBoard) -> TaskBoard:
    """Persist the task board."""

    board.updated_at = utc_now()
    write_json(_task_board_path(project_root, run_id), board.to_dict())
    return board


def load_shared_context(project_root: Path, run_id: str) -> SharedContext:
    """Load the shared team memory for a run."""

    return SharedContext.from_dict(read_json(_shared_context_path(project_root, run_id)))


def save_shared_context(project_root: Path, run_id: str, context: SharedContext) -> SharedContext:
    """Persist the shared context and its human-readable markdown mirror."""

    context.updated_at = utc_now()
    write_json(_shared_context_path(project_root, run_id), context.to_dict())
    write_text(
        _shared_context_markdown_path(project_root, run_id),
        _render_shared_context_markdown(context),
    )
    return context


def load_mailbox(project_root: Path, run_id: str) -> Dict[str, object]:
    """Load the mailbox payload."""

    return read_json(_mailbox_path(project_root, run_id))


def save_mailbox(project_root: Path, run_id: str, mailbox: Dict[str, object]) -> Dict[str, object]:
    """Persist the mailbox payload."""

    mailbox["updated_at"] = utc_now()
    write_json(_mailbox_path(project_root, run_id), mailbox)
    return mailbox


def load_round(project_root: Path, run_id: str, round_number: int) -> TeamRound:
    """Load a saved round manifest."""

    return TeamRound.from_dict(read_json(_round_manifest_path(project_root, run_id, round_number)))


def save_round(project_root: Path, run_id: str, round_manifest: TeamRound) -> TeamRound:
    """Persist a round manifest."""

    write_json(_round_manifest_path(project_root, run_id, round_manifest.round_number), round_manifest.to_dict())
    return round_manifest


def _default_tasks(roles: Iterable[str]) -> List[TaskItem]:
    items: List[TaskItem] = []
    for role in roles:
        items.append(
            TaskItem(
                id="execute-{role}".format(role=slugify(role)),
                title="Run {role}".format(role=role),
                phase="execution",
                owner_role=role,
            )
        )
    items.append(
        TaskItem(
            id="integrate-artifacts",
            title="Integrate role outputs",
            phase="integration",
            owner_role="orchestrator",
            depends_on=[item.id for item in items],
            input_refs=["artifacts/"],
            output_refs=["summary.md"],
        )
    )
    return items


def _render_shared_context_markdown(context: SharedContext) -> str:
    facts = "\n".join("- {item}".format(item=item) for item in context.facts) or "- None"
    decisions = "\n".join("- {item}".format(item=item) for item in context.decisions) or "- None"
    questions = "\n".join("- {item}".format(item=item) for item in context.open_questions) or "- None"
    artifacts = "\n".join(
        "- [{role}] `{path}`: {summary}".format(
            role=artifact.role,
            path=artifact.path,
            summary=artifact.summary,
        )
        for artifact in context.artifact_index
    ) or "- None"
    role_summaries = "\n".join(
        "- {role}: {summary}".format(role=role, summary=summary)
        for role, summary in sorted(context.role_summaries.items())
    ) or "- None"
    return """# Shared Context

- Run: `{run_id}`
- Updated: `{updated_at}`
- Last Round: {last_round}

## Summary
{summary}

## Facts
{facts}

## Decisions
{decisions}

## Open Questions
{questions}

## Role Summaries
{role_summaries}

## Artifact Index
{artifacts}
""".format(
        run_id=context.run_id,
        updated_at=context.updated_at,
        last_round=context.last_round,
        summary=context.summary or "No shared summary yet.",
        facts=facts,
        decisions=decisions,
        questions=questions,
        role_summaries=role_summaries,
        artifacts=artifacts,
    )


def _ready_tasks(board: TaskBoard, *, roles: Optional[Sequence[str]] = None, phase: Optional[str] = None) -> List[TaskItem]:
    completed_ids = {item.id for item in board.items if item.status == "completed"}
    selected_roles = set(roles or [])
    ready: List[TaskItem] = []

    for item in board.items:
        if phase and item.phase != phase:
            continue
        if selected_roles and item.owner_role not in selected_roles:
            continue
        if item.status not in {"pending", "ready"}:
            continue
        if all(dep in completed_ids for dep in item.depends_on):
            ready.append(item)
    return ready


def _next_round_number(context: SharedContext, project_root: Path, run_id: str) -> int:
    rounds_root = _rounds_root(project_root, run_id)
    if not rounds_root.exists():
        return max(context.last_round + 1, 1)
    round_ids = []
    for path in rounds_root.iterdir():
        if not path.is_dir():
            continue
        if path.name.startswith("round-"):
            try:
                round_ids.append(int(path.name.split("-", 1)[1]))
            except ValueError:
                continue
    return max(round_ids, default=0) + 1


def _artifact_refs_for_role(context: SharedContext, tasks: Sequence[TaskItem]) -> List[str]:
    refs: List[str] = []
    for task in tasks:
        refs.extend(task.input_refs)
        refs.extend(task.output_refs)
    refs.extend(artifact.path for artifact in context.artifact_index)
    seen: Set[str] = set()
    ordered: List[str] = []
    for ref in refs:
        if ref in seen:
            continue
        seen.add(ref)
        ordered.append(ref)
    return ordered


def _packet_markdown(
    *,
    manifest: RunManifest,
    context: SharedContext,
    role: str,
    role_file: str,
    skill_path: str,
    report_path: str,
    agent_type_hint: str,
    write_scopes: Sequence[str],
    phase: str,
    round_number: int,
    tasks: Sequence[TaskItem],
    inbox: Sequence[MailMessage],
    artifact_refs: Sequence[str],
) -> str:
    task_lines = "\n".join(
        "- `{id}` {title} ({phase})".format(id=task.id, title=task.title, phase=task.phase)
        for task in tasks
    ) or "- None"
    inbox_lines = "\n".join(
        "- From `{from_role}` [{kind}]: {body}".format(
            from_role=message.from_role,
            kind=message.kind,
            body=message.body,
        )
        for message in inbox
    ) or "- None"
    artifact_lines = "\n".join("- `{ref}`".format(ref=ref) for ref in artifact_refs) or "- None"
    return """# Team Packet

- Run: `{run_id}`
- Round: {round_number}
- Role: `{role}`
- Agent Type Hint: `{agent_type_hint}`
- Phase: `{phase}`
- Goal: {goal}

## Execution Assets
- Role definition: `{role_file}`
- Local skill: `{skill_path}`
- Required role report: `{report_path}`
- Allowed write scopes:
{write_scopes_lines}

## Assigned Tasks
{task_lines}

## Shared Context Summary
{shared_summary}

## Shared Facts
{facts}

## Shared Decisions
{decisions}

## Open Questions
{questions}

## Inbox
{inbox_lines}

## Relevant Artifacts
{artifact_lines}

## Output Contract
1. Write the primary artifact under `.codex-harness/runs/{run_id}/artifacts/`.
2. Write the structured role report JSON exactly at `{report_path}`.
3. If another role needs context, send it through `messages_to_roles` in the role report.
4. Do not modify files outside the allowed write scopes.
""".format(
        run_id=manifest.run_id,
        round_number=round_number,
        role=role,
        agent_type_hint=agent_type_hint,
        phase=phase,
        goal=manifest.goal,
        role_file=role_file,
        skill_path=skill_path,
        report_path=report_path,
        write_scopes_lines="\n".join("- `{scope}`".format(scope=scope) for scope in write_scopes) or "- None",
        task_lines=task_lines,
        shared_summary=context.summary or "No shared summary yet.",
        facts="\n".join("- {item}".format(item=item) for item in context.facts) or "- None",
        decisions="\n".join("- {item}".format(item=item) for item in context.decisions) or "- None",
        questions="\n".join("- {item}".format(item=item) for item in context.open_questions) or "- None",
        inbox_lines=inbox_lines,
        artifact_lines=artifact_lines,
    )


def _task_by_id(board: TaskBoard) -> Dict[str, TaskItem]:
    return {item.id: item for item in board.items}


def _ensure_task_state(task: TaskItem, state: str) -> None:
    if state not in TASK_STATES:
        raise ValueError("Unsupported task state: {state}".format(state=state))
    task.status = state


def create_run(
    project_root: Path,
    brief: str,
    *,
    input_summary: str = "",
    roles: Optional[List[str]] = None,
    tasks: Optional[List[TaskItem]] = None,
    state: str = "prepared",
    phase: str = "prepared",
    resume_of: Optional[str] = None,
) -> RunManifest:
    """Create a new run directory with manifest, task board, mailbox, and shared context."""

    manifest = load_manifest(project_root)
    active_roles = roles or [role["name"] for role in manifest.get("roles", [])]
    run_id = "{stamp}-{slug}".format(
        stamp=utc_now().replace(":", "").replace("-", "").replace("T", "-").replace("Z", ""),
        slug=slugify(manifest["domain"]),
    )
    run_root = _run_root(project_root, run_id)
    artifacts_root = run_root / "artifacts"
    logs_root = run_root / "logs"
    rounds_root = run_root / "rounds"
    artifacts_root.mkdir(parents=True, exist_ok=False)
    logs_root.mkdir(parents=True, exist_ok=True)
    rounds_root.mkdir(parents=True, exist_ok=True)

    brief_path = write_text(run_root / "brief.md", brief)
    task_board = TaskBoard(run_id=run_id, items=tasks or _default_tasks(active_roles))
    mailbox = {
        "schema_version": manifest["schema_version"],
        "kind": "mailbox",
        "run_id": run_id,
        "updated_at": utc_now(),
        "messages": [],
    }
    shared_context = SharedContext(run_id=run_id, summary=brief, role_summaries={"orchestrator": brief})

    task_board_path = write_json(_task_board_path(project_root, run_id), task_board.to_dict())
    mailbox_path = write_json(_mailbox_path(project_root, run_id), mailbox)
    shared_context_path = write_json(_shared_context_path(project_root, run_id), shared_context.to_dict())
    write_text(_shared_context_markdown_path(project_root, run_id), _render_shared_context_markdown(shared_context))
    summary_path = write_text(
        run_root / "summary.md",
        "# Run Summary\n\n- State: {state}\n- Phase: {phase}\n".format(state=state, phase=phase),
    )

    run_manifest = RunManifest(
        run_id=run_id,
        domain=manifest["domain"],
        goal=manifest["goal"],
        default_execution_mode=manifest["default_execution_mode"],
        phase=phase,
        state=state,
        roles=active_roles,
        brief_path=str(brief_path.relative_to(run_root)),
        task_board_path=str(task_board_path.relative_to(run_root)),
        mailbox_path=str(mailbox_path.relative_to(run_root)),
        shared_context_path=str(shared_context_path.relative_to(run_root)),
        artifact_root=str(artifacts_root.relative_to(run_root)),
        rounds_root=str(rounds_root.relative_to(run_root)),
        summary_path=str(summary_path.relative_to(run_root)),
        input_summary=input_summary,
        resume_of=resume_of,
    )
    write_json(_run_manifest_path(project_root, run_id), run_manifest.to_dict())
    return run_manifest


def transition_run(
    project_root: Path,
    run_id: str,
    *,
    state: str,
    phase: Optional[str] = None,
    note: Optional[str] = None,
) -> RunManifest:
    """Transition a run to a new state and optionally a new phase."""

    if state not in RUN_STATES:
        raise ValueError("Unsupported run state: {state}".format(state=state))

    run_root = _run_root(project_root, run_id)
    run_manifest = load_run_manifest(project_root, run_id)
    run_manifest.state = state
    if phase:
        run_manifest.phase = phase
    if note:
        run_manifest.notes.append(note)
    run_manifest.updated_at = utc_now()
    write_json(_run_manifest_path(project_root, run_id), run_manifest.to_dict())
    summary_path = run_root / run_manifest.summary_path
    summary_lines = summary_path.read_text(encoding="utf-8").splitlines()
    summary_lines.append("- {stamp}: {state} ({phase})".format(stamp=utc_now(), state=state, phase=run_manifest.phase))
    if note:
        summary_lines.append("  - {note}".format(note=note))
    write_text(summary_path, "\n".join(summary_lines))
    return run_manifest


def task_board_ready_view(
    project_root: Path,
    run_id: str,
    *,
    roles: Optional[Sequence[str]] = None,
    phase: Optional[str] = None,
) -> Dict[str, List[Dict[str, object]]]:
    """Return ready tasks grouped by role."""

    board = load_task_board(project_root, run_id)
    grouped: Dict[str, List[Dict[str, object]]] = {}
    for task in _ready_tasks(board, roles=roles, phase=phase):
        grouped.setdefault(task.owner_role, []).append(task.to_dict())
    return grouped


def relay_mailbox(project_root: Path, run_id: str) -> Dict[str, List[Dict[str, object]]]:
    """Group queued messages by target role and mark them as delivered."""

    mailbox = load_mailbox(project_root, run_id)
    relay_packets: Dict[str, List[Dict[str, object]]] = {}

    for message in mailbox.get("messages", []):
        if message["status"] != "queued":
            continue
        relay_packets.setdefault(message["to_role"], []).append(message)
        message["status"] = "delivered"

    save_mailbox(project_root, run_id, mailbox)
    return relay_packets


def add_mail_message(
    project_root: Path,
    run_id: str,
    *,
    from_role: str,
    to_role: str,
    kind: str,
    body: str,
    artifact_refs: Optional[List[str]] = None,
    round_number: Optional[int] = None,
) -> MailMessage:
    """Append a queued mailbox message to the run's mailbox."""

    mailbox = load_mailbox(project_root, run_id)
    message = MailMessage(
        id="{role}-{index}".format(role=slugify(from_role), index=len(mailbox["messages"]) + 1),
        from_role=from_role,
        to_role=to_role,
        kind=kind,
        body=body,
        artifact_refs=artifact_refs or [],
        round_number=round_number,
    )
    mailbox["messages"].append(message.to_dict())
    save_mailbox(project_root, run_id, mailbox)
    return message


def prepare_round(
    project_root: Path,
    run_id: str,
    *,
    phase: Optional[str] = None,
    roles: Optional[Sequence[str]] = None,
) -> TeamRound:
    """Create the next round of team packets from the ready task set."""

    relay_mailbox(project_root, run_id)
    manifest = load_manifest(project_root)
    run_manifest = load_run_manifest(project_root, run_id)
    board = load_task_board(project_root, run_id)
    context = load_shared_context(project_root, run_id)
    ready = _ready_tasks(board, roles=roles, phase=phase)
    if not ready:
        raise ValueError("No ready tasks for the requested round.")

    round_number = _next_round_number(context, project_root, run_id)
    selected_phase = phase or ready[0].phase
    mailbox = load_mailbox(project_root, run_id)
    grouped: Dict[str, List[TaskItem]] = {}
    for task in ready:
        grouped.setdefault(task.owner_role, []).append(task)

    packets: List[RolePacket] = []
    round_root = _round_root(project_root, run_id, round_number)
    packets_root = round_root / "packets"
    reports_root = round_root / "reports"
    packets_root.mkdir(parents=True, exist_ok=True)
    reports_root.mkdir(parents=True, exist_ok=True)

    for role, role_tasks in grouped.items():
        role_spec = next(
            (item for item in manifest.get("roles", []) if item.get("name") == role),
            None,
        )
        role_file = role_spec["file"] if role_spec else "roles/{role}.md".format(role=role)
        skill_name = role_spec["skill"] if role_spec else role
        skill_path = "skills/{skill}/SKILL.md".format(skill=skill_name)
        agent_type_hint = role_spec.get("built_in_agent", "default") if role_spec else "default"
        role_messages = [
            MailMessage.from_dict(item)
            for item in mailbox.get("messages", [])
            if item["to_role"] == role and item["status"] == "delivered"
        ]
        for task in role_tasks:
            _ensure_task_state(task, "in_progress")
            task.claimed_by = role
            task.claimed_at = utc_now()
        artifact_refs = _artifact_refs_for_role(context, role_tasks)
        packet_path = packets_root / "{role}.md".format(role=role)
        report_path = reports_root / "{role}.json".format(role=role)
        write_scopes = [
            "artifacts/",
            str(report_path.relative_to(_run_root(project_root, run_id))),
        ]
        write_text(
            packet_path,
            _packet_markdown(
                manifest=run_manifest,
                context=context,
                role=role,
                role_file=role_file,
                skill_path=skill_path,
                report_path=str(report_path.relative_to(_run_root(project_root, run_id))),
                agent_type_hint=agent_type_hint,
                write_scopes=write_scopes,
                phase=selected_phase,
                round_number=round_number,
                tasks=role_tasks,
                inbox=role_messages,
                artifact_refs=artifact_refs,
            ),
        )
        packets.append(
            RolePacket(
                run_id=run_id,
                round_number=round_number,
                role=role,
                phase=selected_phase,
                packet_path=str(packet_path.relative_to(round_root)),
                report_path=str(report_path.relative_to(round_root)),
                role_file=role_file,
                skill_path=skill_path,
                agent_type_hint=agent_type_hint,
                tasks=[task.id for task in role_tasks],
                mailbox_message_ids=[message.id for message in role_messages],
                artifact_refs=artifact_refs,
                write_scopes=write_scopes,
            )
        )

    save_task_board(project_root, run_id, board)
    context.last_round = round_number
    save_shared_context(project_root, run_id, context)
    transition_run(
        project_root,
        run_id,
        state="running",
        phase=selected_phase,
        note="Prepared round {number} for roles: {roles}".format(
            number=round_number,
            roles=", ".join(sorted(grouped.keys())),
        ),
    )
    round_manifest = TeamRound(
        run_id=run_id,
        round_number=round_number,
        phase=selected_phase,
        ready_roles=sorted(grouped.keys()),
        packets=packets,
    )
    return save_round(project_root, run_id, round_manifest)


def ingest_role_report(project_root: Path, run_id: str, report_path: Path) -> RoleReport:
    """Ingest a structured role report, update shared context, and queue peer messages."""

    payload = read_json(report_path)
    report = RoleReport.from_dict(payload)
    if report.run_id != run_id:
        raise ValueError("Role report run_id does not match the target run.")

    board = load_task_board(project_root, run_id)
    by_id = _task_by_id(board)
    context = load_shared_context(project_root, run_id)
    round_manifest = load_round(project_root, run_id, report.round_number)
    run_manifest = load_run_manifest(project_root, run_id)

    for task_id in report.completed_tasks:
        task = by_id[task_id]
        _ensure_task_state(task, "completed")
        task.output_refs = list(dict.fromkeys(task.output_refs + [report.primary_artifact] + report.supporting_artifacts))
    for task_id in report.blocked_tasks:
        task = by_id[task_id]
        _ensure_task_state(task, "blocked")
        task.retry_count += 1

    artifacts = [report.primary_artifact] + report.supporting_artifacts
    artifact_base_index = len(context.artifact_index)
    for index, artifact_path in enumerate(artifacts, start=1):
        context.artifact_index.append(
            ArtifactRecord(
                id="{role}-artifact-{index}".format(
                    role=slugify(report.role),
                    index=artifact_base_index + index,
                ),
                role=report.role,
                path=artifact_path,
                summary=report.summary if artifact_path == report.primary_artifact else "Supporting artifact from {role}".format(role=report.role),
                round_number=report.round_number,
            )
        )
    run_manifest.output_paths = list(dict.fromkeys(run_manifest.output_paths + artifacts))
    run_manifest.updated_at = utc_now()
    write_json(_run_manifest_path(project_root, run_id), run_manifest.to_dict())

    context.role_summaries[report.role] = report.summary
    if report.summary:
        prefix = "[{role}] {summary}".format(role=report.role, summary=report.summary)
        context.summary = "\n".join(part for part in [context.summary.strip(), prefix] if part).strip()
    for bucket_name in ("facts", "decisions", "open_questions"):
        bucket = getattr(context, bucket_name)
        for item in getattr(report, bucket_name):
            if item not in bucket:
                bucket.append(item)
    save_shared_context(project_root, run_id, context)
    save_task_board(project_root, run_id, board)

    for message in report.messages_to_roles:
        targets = (
            [role for role in run_manifest.roles if role != report.role]
            if message.to_role == "all"
            else [message.to_role]
        )
        for target in targets:
            add_mail_message(
                project_root,
                run_id,
                from_role=report.role,
                to_role=target,
                kind=message.kind,
                body=message.body,
                artifact_refs=message.artifact_refs,
                round_number=report.round_number,
            )

    reports_root = _round_root(project_root, run_id, report.round_number) / "reports"
    reports_root.mkdir(parents=True, exist_ok=True)
    write_json(reports_root / "{role}.json".format(role=report.role), report.to_dict())

    close_round(project_root, run_id, report.round_number)
    return report


def close_round(project_root: Path, run_id: str, round_number: int) -> TeamRound:
    """Close a round when all packets have corresponding role reports."""

    round_manifest = load_round(project_root, run_id, round_number)
    reports_root = _round_root(project_root, run_id, round_number) / "reports"
    report_roles = {path.stem for path in reports_root.glob("*.json")}
    if set(round_manifest.ready_roles).issubset(report_roles):
        round_manifest.status = "completed"
        round_manifest.completed_at = utc_now()

        mailbox = load_mailbox(project_root, run_id)
        consumed_ids = {
            message_id
            for packet in round_manifest.packets
            for message_id in packet.mailbox_message_ids
        }
        for message in mailbox.get("messages", []):
            if message["id"] in consumed_ids and message["status"] == "delivered":
                message["status"] = "consumed"
        save_mailbox(project_root, run_id, mailbox)

        board = load_task_board(project_root, run_id)
        if any(task.status in {"pending", "ready", "in_progress"} for task in board.items):
            transition_run(
                project_root,
                run_id,
                state="awaiting_review",
                phase=round_manifest.phase,
                note="Completed round {number}.".format(number=round_number),
            )
        else:
            transition_run(
                project_root,
                run_id,
                state="completed",
                phase=round_manifest.phase,
                note="Completed all tasks by round {number}.".format(number=round_number),
            )
        save_round(project_root, run_id, round_manifest)
    return round_manifest


def _collect_downstream_ids(board: TaskBoard, selected: Set[str]) -> Set[str]:
    changed = True
    while changed:
        changed = False
        for task in board.items:
            if task.id in selected:
                continue
            if any(dep in selected for dep in task.depends_on):
                selected.add(task.id)
                changed = True
    return selected


def rerun_tasks(
    project_root: Path,
    run_id: str,
    *,
    roles: Optional[Sequence[str]] = None,
    phase: Optional[str] = None,
    task_ids: Optional[Sequence[str]] = None,
    reason: str = "",
    include_dependents: bool = True,
) -> List[str]:
    """Reset tasks for a targeted rerun and return the affected task ids."""

    board = load_task_board(project_root, run_id)
    selected: Set[str] = set(task_ids or [])
    for task in board.items:
        if roles and task.owner_role in roles:
            selected.add(task.id)
        if phase and task.phase == phase:
            selected.add(task.id)
    if not selected:
        raise ValueError("No tasks matched the rerun request.")
    if include_dependents:
        selected = _collect_downstream_ids(board, selected)

    for task in board.items:
        if task.id not in selected:
            continue
        _ensure_task_state(task, "pending")
        task.claimed_by = None
        task.claimed_at = None
        task.notes = "\n".join(part for part in [task.notes.strip(), "Rerun requested: {reason}".format(reason=reason or "no reason provided")] if part).strip()
    save_task_board(project_root, run_id, board)
    transition_run(
        project_root,
        run_id,
        state="prepared",
        note="Reset tasks for rerun: {tasks}".format(tasks=", ".join(sorted(selected))),
    )
    return sorted(selected)
