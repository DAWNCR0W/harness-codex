"""Drift inspection for `.codex-harness/` projects."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from harness_codex.common import read_json
from harness_codex.runtime.models import TeamRound


@dataclass
class AuditFinding:
    """A single audit issue or warning."""

    level: str
    message: str
    path: str

    def to_dict(self) -> dict:
        return {"level": self.level, "message": self.message, "path": self.path}


@dataclass
class AuditReport:
    """Aggregate report returned by `inspect_project`."""

    findings: List[AuditFinding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(finding.level != "error" for finding in self.findings)

    def add(self, level: str, message: str, path: Path) -> None:
        self.findings.append(AuditFinding(level=level, message=message, path=str(path)))

    def to_dict(self) -> dict:
        return {"ok": self.ok, "findings": [finding.to_dict() for finding in self.findings]}


def inspect_project(project_root: Path) -> AuditReport:
    """Inspect a Codex harness project for missing files and stale pointers."""

    report = AuditReport()
    harness_root = project_root / ".codex-harness"
    manifest_path = harness_root / "manifest.json"

    if not harness_root.exists():
        report.add("error", "Missing .codex-harness directory.", harness_root)
        return report
    if not manifest_path.exists():
        report.add("error", "Missing manifest.json.", manifest_path)
        return report

    manifest = read_json(manifest_path)

    for role in manifest.get("roles", []):
        role_path = harness_root / role["file"]
        if not role_path.exists():
            report.add("error", "Role referenced in manifest is missing.", role_path)

    for skill in manifest.get("skills", []):
        skill_path = harness_root / skill["directory"] / "SKILL.md"
        if not skill_path.exists():
            report.add("error", "Skill referenced in manifest is missing its SKILL.md.", skill_path)

    for orchestrator in manifest.get("orchestrators", []):
        orchestrator_path = harness_root / orchestrator["file"]
        if not orchestrator_path.exists():
            report.add("error", "Orchestrator referenced in manifest is missing.", orchestrator_path)

    agents_path = project_root / "AGENTS.md"
    if not agents_path.exists():
        report.add("warning", "AGENTS.md pointer file is missing.", agents_path)
    else:
        agents_text = agents_path.read_text(encoding="utf-8")
        if ".codex-harness/manifest.json" not in agents_text:
            report.add(
                "error",
                "AGENTS.md does not point to .codex-harness/manifest.json.",
                agents_path,
            )

    runs_root = harness_root / "runs"
    if runs_root.exists():
        for run_dir in sorted(path for path in runs_root.iterdir() if path.is_dir()):
            for required_name in (
                "run-manifest.json",
                "task-board.json",
                "mailbox.json",
                "shared-context.json",
                "shared-context.md",
                "brief.md",
                "summary.md",
            ):
                required_path = run_dir / required_name
                if not required_path.exists():
                    report.add("error", "Run directory is missing a required file.", required_path)
            rounds_root = run_dir / "rounds"
            if not rounds_root.exists():
                report.add("error", "Run directory is missing rounds/ for team packets.", rounds_root)
                continue
            for round_dir in sorted(path for path in rounds_root.iterdir() if path.is_dir()):
                round_manifest_path = round_dir / "round.json"
                if not round_manifest_path.exists():
                    report.add("error", "Round directory is missing round.json.", round_manifest_path)
                    continue
                try:
                    round_manifest = TeamRound.from_dict(read_json(round_manifest_path))
                except Exception as exc:  # pragma: no cover - validation owns the details
                    report.add("error", "Round manifest could not be parsed: {message}".format(message=exc), round_manifest_path)
                    continue
                for packet in round_manifest.packets:
                    packet_path = round_dir / packet.packet_path
                    if not packet_path.exists():
                        report.add("error", "Round packet referenced in round.json is missing.", packet_path)

    return report
