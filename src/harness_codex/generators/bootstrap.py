"""Project bootstrap and AGENTS pointer generation."""

from __future__ import annotations

from pathlib import Path
import shutil
from typing import Dict, List, Optional

from harness_codex.common import (
    DEFAULT_EXECUTION_MODES,
    DEFAULT_PATTERNS,
    SCHEMA_VERSION,
    read_json,
    slugify,
    utc_now,
    write_json,
    write_text,
)
from harness_codex.generators.templates import (
    default_roles,
    render_agents_pointer,
    render_history_markdown,
    render_orchestrator_markdown,
    render_role_markdown,
    render_skill_markdown,
)
from harness_codex.runtime.models import RoleSpec

MANAGED_START = "<!-- harness-codex:start -->"
MANAGED_END = "<!-- harness-codex:end -->"


def _upsert_agents_pointer(project_root: Path, block: str) -> None:
    agents_path = project_root / "AGENTS.md"
    if agents_path.exists():
        existing = agents_path.read_text(encoding="utf-8")
        if MANAGED_START in existing and MANAGED_END in existing:
            prefix = existing.split(MANAGED_START, 1)[0].rstrip()
            suffix = existing.split(MANAGED_END, 1)[1].lstrip()
            updated = "\n\n".join(part for part in [prefix, block, suffix] if part)
        else:
            updated = existing.rstrip() + "\n\n" + block
    else:
        updated = "# AGENTS\n\n" + block
    write_text(agents_path, updated)


def bootstrap_project(
    project_root: Path,
    *,
    domain: str,
    goal: str,
    triggers: List[str],
    roles: Optional[List[RoleSpec]] = None,
    default_execution_mode: str = "virtual-team",
    patterns: Optional[List[str]] = None,
    force: bool = False,
) -> Dict[str, object]:
    """Create `.codex-harness/` and the files a global Codex skill can consume."""

    harness_root = project_root / ".codex-harness"
    manifest_path = harness_root / "manifest.json"

    if manifest_path.exists() and not force:
        raise FileExistsError(
            "Harness already exists at {path}; use force=True to overwrite.".format(
                path=manifest_path
            )
        )

    selected_roles = roles or default_roles(domain)
    selected_patterns = patterns or list(DEFAULT_PATTERNS)
    domain_slug = slugify(domain)
    orchestrator_relative_path = "orchestrators/{slug}-orchestrator.md".format(
        slug=domain_slug
    )

    if force and harness_root.exists():
        shutil.rmtree(harness_root)

    (harness_root / "roles").mkdir(parents=True, exist_ok=True)
    (harness_root / "skills").mkdir(parents=True, exist_ok=True)
    (harness_root / "orchestrators").mkdir(parents=True, exist_ok=True)
    (harness_root / "eval" / "prompts").mkdir(parents=True, exist_ok=True)
    (harness_root / "eval" / "assertions").mkdir(parents=True, exist_ok=True)
    (harness_root / "eval" / "results").mkdir(parents=True, exist_ok=True)
    (harness_root / "runs").mkdir(parents=True, exist_ok=True)

    for role in selected_roles:
        write_text(
            harness_root / "roles" / "{name}.md".format(name=role.name),
            render_role_markdown(role, domain, goal),
        )
        skill_root = harness_root / "skills" / role.skill / "references"
        skill_root.mkdir(parents=True, exist_ok=True)
        write_text(
            harness_root / "skills" / role.skill / "SKILL.md",
            render_skill_markdown(role.skill, role, domain, goal),
        )
        write_text(
            skill_root / "README.md",
            "# {skill}\n\nAdd role-specific references here.\n".format(skill=role.skill),
        )

    orchestrator_text = render_orchestrator_markdown(
        domain,
        goal,
        selected_roles,
        default_execution_mode=default_execution_mode,
        patterns=selected_patterns,
    )
    write_text(harness_root / orchestrator_relative_path, orchestrator_text)
    write_text(harness_root / "history.md", render_history_markdown(domain, goal))
    write_text(
        harness_root / "eval" / "prompts" / "README.md",
        "# Eval Prompts\n\nStore human-like test prompts here.\n",
    )
    write_text(
        harness_root / "eval" / "assertions" / "README.md",
        "# Eval Assertions\n\nStore assertion definitions or scripts here.\n",
    )
    write_text(
        harness_root / "eval" / "results" / "README.md",
        "# Eval Results\n\nStore grading and timing outputs here.\n",
    )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "kind": "codex-harness-manifest",
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "domain": domain,
        "goal": goal,
        "triggers": triggers,
        "default_execution_mode": default_execution_mode,
        "supported_execution_modes": list(DEFAULT_EXECUTION_MODES),
        "supported_patterns": selected_patterns,
        "roles": [role.to_dict() for role in selected_roles],
        "skills": [
            {
                "name": role.skill,
                "directory": "skills/{skill}".format(skill=role.skill),
                "summary": "Project-local skill for the {role} role.".format(role=role.name),
            }
            for role in selected_roles
        ],
        "orchestrators": [
            {
                "name": "{slug}-orchestrator".format(slug=domain_slug),
                "file": orchestrator_relative_path,
                "mode": default_execution_mode,
            }
        ],
        "history_file": "history.md",
        "eval_root": "eval",
        "runs_root": "runs",
        "pointer_file": "../AGENTS.md",
        "compatibility_layers": {
            "team_runtime": "file-backed shared-context agent team runtime",
            "pointer_mechanism": "AGENTS.md",
            "task_board": "JSON task board",
            "mail_relay": "JSON mailbox with direct peer relay",
        },
    }
    write_json(manifest_path, manifest)
    _upsert_agents_pointer(
        project_root,
        render_agents_pointer(domain, ".codex-harness/{path}".format(path=orchestrator_relative_path)),
    )
    return manifest


def load_or_bootstrap(project_root: Path) -> Dict[str, object]:
    """Load the existing manifest if present."""

    manifest_path = project_root / ".codex-harness" / "manifest.json"
    return read_json(manifest_path)
