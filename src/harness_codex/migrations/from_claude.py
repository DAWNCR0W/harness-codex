"""Migration helpers for `.claude/` harness projects."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List

from harness_codex.common import slugify, write_text
from harness_codex.generators.bootstrap import bootstrap_project
from harness_codex.runtime.models import RoleSpec


def _discover_roles(claude_agents_root: Path) -> List[RoleSpec]:
    roles: List[RoleSpec] = []
    for agent_file in sorted(claude_agents_root.glob("*.md")):
        role_name = slugify(agent_file.stem)
        summary = "Imported from {path}".format(path=agent_file.relative_to(claude_agents_root.parent))
        roles.append(
            RoleSpec(
                name=role_name,
                summary=summary,
                skill=role_name,
                built_in_agent="default",
                responsibilities=["Imported from the original Claude harness agent definition."],
            )
        )
    return roles


def migrate_claude_harness(
    project_root: Path,
    *,
    domain: str,
    goal: str,
    triggers: List[str],
    force: bool = False,
) -> Dict[str, object]:
    """Import `.claude/agents`, `.claude/skills`, and `CLAUDE.md` into `.codex-harness/`."""

    claude_root = project_root / ".claude"
    agents_root = claude_root / "agents"
    skills_root = claude_root / "skills"
    claude_md_path = project_root / "CLAUDE.md"

    if not claude_root.exists():
        raise FileNotFoundError("No .claude directory found to migrate.")

    roles = _discover_roles(agents_root) if agents_root.exists() else []
    manifest = bootstrap_project(
        project_root,
        domain=domain,
        goal=goal,
        triggers=triggers,
        roles=roles or None,
        force=force,
    )

    harness_root = project_root / ".codex-harness"
    if agents_root.exists():
        for agent_file in sorted(agents_root.glob("*.md")):
            target = harness_root / "roles" / agent_file.name
            shutil.copy2(agent_file, target)

    if skills_root.exists():
        for skill_dir in sorted(path for path in skills_root.iterdir() if path.is_dir()):
            target_dir = harness_root / "skills" / skill_dir.name
            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(skill_dir, target_dir)

    if claude_md_path.exists():
        write_text(
            harness_root / "history.md",
            harness_root.joinpath("history.md").read_text(encoding="utf-8")
            + "\nImported CLAUDE.md notes:\n\n"
            + claude_md_path.read_text(encoding="utf-8"),
        )

    return manifest

