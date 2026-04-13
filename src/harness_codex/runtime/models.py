"""Dataclasses for manifests, task boards, mailboxes, and shared team state."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from harness_codex.common import SCHEMA_VERSION, TASK_STATES, utc_now


@dataclass
class RoleSpec:
    """Role metadata stored in the harness manifest."""

    name: str
    summary: str
    skill: str
    built_in_agent: str = "default"
    responsibilities: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "summary": self.summary,
            "skill": self.skill,
            "built_in_agent": self.built_in_agent,
            "responsibilities": self.responsibilities,
            "file": "roles/{name}.md".format(name=self.name),
        }


@dataclass
class TaskItem:
    """A task tracked on the file-backed task board."""

    id: str
    title: str
    phase: str
    owner_role: str
    depends_on: List[str] = field(default_factory=list)
    status: str = "pending"
    claimed_by: Optional[str] = None
    claimed_at: Optional[str] = None
    input_refs: List[str] = field(default_factory=list)
    output_refs: List[str] = field(default_factory=list)
    retry_count: int = 0
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "phase": self.phase,
            "owner_role": self.owner_role,
            "depends_on": self.depends_on,
            "status": self.status,
            "claimed_by": self.claimed_by,
            "claimed_at": self.claimed_at,
            "input_refs": self.input_refs,
            "output_refs": self.output_refs,
            "retry_count": self.retry_count,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "TaskItem":
        task = cls(
            id=payload["id"],
            title=payload["title"],
            phase=payload["phase"],
            owner_role=payload["owner_role"],
            depends_on=list(payload.get("depends_on", [])),
            status=payload.get("status", "pending"),
            claimed_by=payload.get("claimed_by"),
            claimed_at=payload.get("claimed_at"),
            input_refs=list(payload.get("input_refs", [])),
            output_refs=list(payload.get("output_refs", [])),
            retry_count=int(payload.get("retry_count", 0)),
            notes=payload.get("notes", ""),
        )
        if task.status not in TASK_STATES:
            raise ValueError("Unsupported task state: {state}".format(state=task.status))
        return task


@dataclass
class TaskBoard:
    """A file-backed task board equivalent to TaskCreate/TaskUpdate."""

    run_id: str
    items: List[TaskItem] = field(default_factory=list)
    schema_version: str = SCHEMA_VERSION
    kind: str = "task-board"
    updated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "kind": self.kind,
            "run_id": self.run_id,
            "updated_at": self.updated_at,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "TaskBoard":
        return cls(
            run_id=payload["run_id"],
            items=[TaskItem.from_dict(item) for item in payload.get("items", [])],
            schema_version=payload.get("schema_version", SCHEMA_VERSION),
            kind=payload.get("kind", "task-board"),
            updated_at=payload.get("updated_at", utc_now()),
        )


@dataclass
class MailMessage:
    """A mailbox message produced by one role for another."""

    id: str
    from_role: str
    to_role: str
    kind: str
    body: str
    artifact_refs: List[str] = field(default_factory=list)
    round_number: Optional[int] = None
    status: str = "queued"
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "from_role": self.from_role,
            "to_role": self.to_role,
            "kind": self.kind,
            "body": self.body,
            "artifact_refs": self.artifact_refs,
            "round_number": self.round_number,
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "MailMessage":
        return cls(
            id=payload["id"],
            from_role=payload["from_role"],
            to_role=payload["to_role"],
            kind=payload["kind"],
            body=payload["body"],
            artifact_refs=list(payload.get("artifact_refs", [])),
            round_number=payload.get("round_number"),
            status=payload.get("status", "queued"),
            created_at=payload.get("created_at", utc_now()),
        )


@dataclass
class ArtifactRecord:
    """A structured artifact index entry shared across the team."""

    id: str
    role: str
    path: str
    summary: str
    created_at: str = field(default_factory=utc_now)
    round_number: Optional[int] = None
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "path": self.path,
            "summary": self.summary,
            "created_at": self.created_at,
            "round_number": self.round_number,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ArtifactRecord":
        return cls(
            id=payload["id"],
            role=payload["role"],
            path=payload["path"],
            summary=payload["summary"],
            created_at=payload.get("created_at", utc_now()),
            round_number=payload.get("round_number"),
            tags=list(payload.get("tags", [])),
        )


@dataclass
class SharedContext:
    """Shared team memory distributed to every role packet."""

    run_id: str
    summary: str = ""
    facts: List[str] = field(default_factory=list)
    decisions: List[str] = field(default_factory=list)
    open_questions: List[str] = field(default_factory=list)
    artifact_index: List[ArtifactRecord] = field(default_factory=list)
    role_summaries: Dict[str, str] = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION
    kind: str = "shared-context"
    updated_at: str = field(default_factory=utc_now)
    last_round: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "kind": self.kind,
            "run_id": self.run_id,
            "summary": self.summary,
            "facts": self.facts,
            "decisions": self.decisions,
            "open_questions": self.open_questions,
            "artifact_index": [artifact.to_dict() for artifact in self.artifact_index],
            "role_summaries": self.role_summaries,
            "updated_at": self.updated_at,
            "last_round": self.last_round,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "SharedContext":
        return cls(
            run_id=payload["run_id"],
            summary=payload.get("summary", ""),
            facts=list(payload.get("facts", [])),
            decisions=list(payload.get("decisions", [])),
            open_questions=list(payload.get("open_questions", [])),
            artifact_index=[
                ArtifactRecord.from_dict(item)
                for item in payload.get("artifact_index", [])
            ],
            role_summaries=dict(payload.get("role_summaries", {})),
            schema_version=payload.get("schema_version", SCHEMA_VERSION),
            kind=payload.get("kind", "shared-context"),
            updated_at=payload.get("updated_at", utc_now()),
            last_round=int(payload.get("last_round", 0)),
        )


@dataclass
class RolePacket:
    """A per-role packet for a single coordination round."""

    run_id: str
    round_number: int
    role: str
    phase: str
    packet_path: str
    report_path: str
    role_file: str
    skill_path: str
    agent_type_hint: str
    tasks: List[str] = field(default_factory=list)
    mailbox_message_ids: List[str] = field(default_factory=list)
    artifact_refs: List[str] = field(default_factory=list)
    write_scopes: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "round_number": self.round_number,
            "role": self.role,
            "phase": self.phase,
            "packet_path": self.packet_path,
            "report_path": self.report_path,
            "role_file": self.role_file,
            "skill_path": self.skill_path,
            "agent_type_hint": self.agent_type_hint,
            "tasks": self.tasks,
            "mailbox_message_ids": self.mailbox_message_ids,
            "artifact_refs": self.artifact_refs,
            "write_scopes": self.write_scopes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "RolePacket":
        return cls(
            run_id=payload["run_id"],
            round_number=int(payload["round_number"]),
            role=payload["role"],
            phase=payload["phase"],
            packet_path=payload["packet_path"],
            report_path=payload["report_path"],
            role_file=payload["role_file"],
            skill_path=payload["skill_path"],
            agent_type_hint=payload.get("agent_type_hint", "default"),
            tasks=list(payload.get("tasks", [])),
            mailbox_message_ids=list(payload.get("mailbox_message_ids", [])),
            artifact_refs=list(payload.get("artifact_refs", [])),
            write_scopes=list(payload.get("write_scopes", [])),
            created_at=payload.get("created_at", utc_now()),
        )


@dataclass
class TeamRound:
    """A single round of team coordination packets."""

    run_id: str
    round_number: int
    phase: str
    status: str = "prepared"
    ready_roles: List[str] = field(default_factory=list)
    packets: List[RolePacket] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)
    completed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "round_number": self.round_number,
            "phase": self.phase,
            "status": self.status,
            "ready_roles": self.ready_roles,
            "packets": [packet.to_dict() for packet in self.packets],
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "TeamRound":
        return cls(
            run_id=payload["run_id"],
            round_number=int(payload["round_number"]),
            phase=payload["phase"],
            status=payload.get("status", "prepared"),
            ready_roles=list(payload.get("ready_roles", [])),
            packets=[RolePacket.from_dict(item) for item in payload.get("packets", [])],
            created_at=payload.get("created_at", utc_now()),
            completed_at=payload.get("completed_at"),
        )


@dataclass
class RoleReport:
    """Structured role output used to update shared team state."""

    run_id: str
    role: str
    round_number: int
    summary: str
    primary_artifact: str
    completed_tasks: List[str] = field(default_factory=list)
    blocked_tasks: List[str] = field(default_factory=list)
    supporting_artifacts: List[str] = field(default_factory=list)
    facts: List[str] = field(default_factory=list)
    decisions: List[str] = field(default_factory=list)
    open_questions: List[str] = field(default_factory=list)
    messages_to_roles: List[MailMessage] = field(default_factory=list)
    notes: str = ""
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "role": self.role,
            "round_number": self.round_number,
            "summary": self.summary,
            "primary_artifact": self.primary_artifact,
            "completed_tasks": self.completed_tasks,
            "blocked_tasks": self.blocked_tasks,
            "supporting_artifacts": self.supporting_artifacts,
            "facts": self.facts,
            "decisions": self.decisions,
            "open_questions": self.open_questions,
            "messages_to_roles": [message.to_dict() for message in self.messages_to_roles],
            "notes": self.notes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "RoleReport":
        return cls(
            run_id=payload["run_id"],
            role=payload["role"],
            round_number=int(payload["round_number"]),
            summary=payload.get("summary", ""),
            primary_artifact=payload["primary_artifact"],
            completed_tasks=list(payload.get("completed_tasks", [])),
            blocked_tasks=list(payload.get("blocked_tasks", [])),
            supporting_artifacts=list(payload.get("supporting_artifacts", [])),
            facts=list(payload.get("facts", [])),
            decisions=list(payload.get("decisions", [])),
            open_questions=list(payload.get("open_questions", [])),
            messages_to_roles=[
                MailMessage.from_dict(item)
                for item in payload.get("messages_to_roles", [])
            ],
            notes=payload.get("notes", ""),
            created_at=payload.get("created_at", utc_now()),
        )


@dataclass
class RunManifest:
    """Run metadata stored under `.codex-harness/runs/<run-id>/`."""

    run_id: str
    domain: str
    goal: str
    default_execution_mode: str
    phase: str
    state: str
    roles: List[str]
    brief_path: str
    task_board_path: str
    mailbox_path: str
    shared_context_path: str
    artifact_root: str
    rounds_root: str
    summary_path: str
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    schema_version: str = SCHEMA_VERSION
    kind: str = "run-manifest"
    input_summary: str = ""
    output_paths: List[str] = field(default_factory=list)
    resume_of: Optional[str] = None
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "kind": self.kind,
            "run_id": self.run_id,
            "domain": self.domain,
            "goal": self.goal,
            "default_execution_mode": self.default_execution_mode,
            "phase": self.phase,
            "state": self.state,
            "roles": self.roles,
            "brief_path": self.brief_path,
            "task_board_path": self.task_board_path,
            "mailbox_path": self.mailbox_path,
            "shared_context_path": self.shared_context_path,
            "artifact_root": self.artifact_root,
            "rounds_root": self.rounds_root,
            "summary_path": self.summary_path,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "input_summary": self.input_summary,
            "output_paths": self.output_paths,
            "resume_of": self.resume_of,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "RunManifest":
        return cls(
            run_id=payload["run_id"],
            domain=payload["domain"],
            goal=payload["goal"],
            default_execution_mode=payload["default_execution_mode"],
            phase=payload["phase"],
            state=payload["state"],
            roles=list(payload.get("roles", [])),
            brief_path=payload["brief_path"],
            task_board_path=payload["task_board_path"],
            mailbox_path=payload["mailbox_path"],
            shared_context_path=payload["shared_context_path"],
            artifact_root=payload["artifact_root"],
            rounds_root=payload["rounds_root"],
            summary_path=payload["summary_path"],
            created_at=payload.get("created_at", utc_now()),
            updated_at=payload.get("updated_at", utc_now()),
            input_summary=payload.get("input_summary", ""),
            output_paths=list(payload.get("output_paths", [])),
            resume_of=payload.get("resume_of"),
            notes=list(payload.get("notes", [])),
            schema_version=payload.get("schema_version", SCHEMA_VERSION),
            kind=payload.get("kind", "run-manifest"),
        )
