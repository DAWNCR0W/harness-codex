"""Text templates used by the bootstrap and migration flows."""

from __future__ import annotations

from typing import Iterable, List

from harness_codex.common import DEFAULT_EXECUTION_MODES, DEFAULT_PATTERNS
from harness_codex.runtime.models import RoleSpec


def default_roles(domain: str) -> List[RoleSpec]:
    """Return a conservative default role set for a new harness."""

    return [
        RoleSpec(
            name="analyst",
            summary="Frames the {domain} problem, extracts constraints, and structures the work.".format(domain=domain),
            skill="domain-analysis",
            built_in_agent="explorer",
            responsibilities=[
                "Turn the user request into domain-specific requirements.",
                "Identify reusable context from the codebase or repository.",
                "Feed a concise brief to the downstream roles.",
            ],
        ),
        RoleSpec(
            name="builder",
            summary="Produces the main artifacts for the {domain} harness.".format(domain=domain),
            skill="artifact-build",
            built_in_agent="worker",
            responsibilities=[
                "Generate the main deliverables from the analyst brief.",
                "Persist intermediate artifacts in .codex-harness/runs/.",
                "Hand structured outputs back to the orchestrator.",
            ],
        ),
        RoleSpec(
            name="qa",
            summary="Cross-checks boundary contracts and validates harness outputs.".format(domain=domain),
            skill="quality-gate",
            built_in_agent="default",
            responsibilities=[
                "Compare inputs, outputs, and references instead of only checking for file existence.",
                "Report missing contracts, drift, and risky assumptions.",
                "Approve completion or request a targeted rerun.",
            ],
        ),
    ]


def render_role_markdown(role: RoleSpec, domain: str, goal: str) -> str:
    """Render a role definition under `.codex-harness/roles/`."""

    responsibilities = "\n".join(
        "- {line}".format(line=line) for line in role.responsibilities
    ) or "- Clarify the work before handing it off."
    return """# {title}

## Core Role
{summary}

## Working Principles
- Keep the {domain} goal in view: {goal}
- Prefer concrete artifacts over abstract commentary.
- Treat the run's shared context as the team's memory, not as optional notes.
- When you need input from another role, write a mailbox request instead of assuming private access.
- Keep every output small enough for the orchestrator to relay and merge without re-reading the whole repository.

## Input / Output Protocol
- Inputs:
  - The current run brief in `.codex-harness/runs/<run-id>/brief.md`
  - The shared team memory in `.codex-harness/runs/<run-id>/shared-context.md`
  - Your current round packet in `.codex-harness/runs/<run-id>/rounds/round-xxxx/packets/<role>.md`
  - The run manifest and task board for dependency status
  - Any referenced artifacts from previous roles
- Required outputs:
  - A primary artifact under `.codex-harness/runs/<run-id>/artifacts/`
  - A structured role report under `.codex-harness/runs/<run-id>/rounds/round-xxxx/reports/<role>.json`
  - Optional mailbox messages in the role report when another role must react

## Responsibilities
{responsibilities}

## Shared Context Rules
- Add only durable facts, decisions, and open questions that another role can build on immediately.
- Do not repeat the full brief; append deltas that changed the team's understanding.
- Reference artifacts by repository-relative path so later rounds can reuse them without reinterpretation.

## Relay Protocol
- Use `messages_to_roles` in the structured role report when you need review, clarification, or handoff.
- Reference files by repository-relative path.
- If a dependency is missing, mark the task as blocked instead of fabricating the input.

## Error Handling
- If a required source is missing, report the exact file or run artifact that is absent.
- Retry only once for deterministic file or parsing problems, then escalate through the mailbox.

## Collaboration
- Assume the orchestrator may execute this role sequentially or with actual Codex subagents.
- The team contract is the same in both modes: shared context snapshot in, structured role report out.
- Keep your output deterministic so reruns can replace only the affected artifacts.
""".format(
        title=role.name.replace("-", " ").title(),
        summary=role.summary,
        domain=domain,
        goal=goal,
        responsibilities=responsibilities,
    )


def render_skill_markdown(skill_name: str, role: RoleSpec, domain: str, goal: str) -> str:
    """Render a project-local skill file."""

    return """---
name: {skill_name}
description: "{domain} harness skill for the {role_name} role. Use when the user asks to build, extend, audit, rerun, or maintain the {domain} workflow and this role's specialty is required."
---

# {skill_title}

{role_name} uses this skill to execute the {domain} harness goal: {goal}

## Workflow
1. Read `.codex-harness/manifest.json` to understand the current harness contract.
2. Read the active run brief, shared context, and your current round packet before producing work.
3. Produce one primary artifact and keep any supporting notes under the current run's `artifacts/` directory.
4. Emit a structured role report JSON with summary, completed tasks, facts, decisions, open questions, and follow-up messages.
5. If another role must act, emit `messages_to_roles` entries with file references and clear next steps.

## Quality Bar
- Explain why an action is required when the reasoning is not obvious.
- Prefer progressive disclosure: keep this file short and push details into references when they grow.
- Preserve deterministic filenames so reruns can replace outputs surgically.
- Shared context updates must be additive and useful to another specialist, not just status narration.

## Output Contract
- Summary: 5 lines or fewer
- Primary artifact: markdown or JSON under the run artifact directory
- Structured role report: JSON under the current round's `reports/` directory
- Follow-up requests: mailbox-compatible notes grouped by target role
""".format(
        skill_name=skill_name,
        domain=domain,
        role_name=role.name,
        goal=goal,
        skill_title=skill_name.replace("-", " ").title(),
    )


def render_orchestrator_markdown(
    domain: str,
    goal: str,
    roles: Iterable[RoleSpec],
    *,
    default_execution_mode: str,
    patterns: Iterable[str],
) -> str:
    """Render the project-local orchestrator specification."""

    role_rows = "\n".join(
        "| {name} | {agent} | {skill} | {summary} |".format(
            name=role.name,
            agent=role.built_in_agent,
            skill=role.skill,
            summary=role.summary,
        )
        for role in roles
    )
    pattern_list = "\n".join("- {pattern}".format(pattern=pattern) for pattern in patterns)
    mode_note = (
        "Use actual subagents only when the user explicitly asks for delegated or parallel agent work. "
        "Otherwise, execute the same plan through the file-backed agent-team runtime."
    )
    return """# {title} Orchestrator

## Goal
{goal}

## Default Execution Mode
`{mode}`

{mode_note}

## Supported Runtime Modes
{modes}

## Supported Architecture Patterns
{patterns}

## Role Map
| Role | Codex Agent Type | Local Skill | Responsibility |
| --- | --- | --- | --- |
{role_rows}

## Workflow
### Phase 0: Audit
- Read `.codex-harness/manifest.json`, `.codex-harness/history.md`, and `AGENTS.md`.
- Detect whether this is a fresh build, extension, rerun, or maintenance request.

### Phase 1: Domain Analysis
- Clarify the requested outcome and identify reusable repository context.
- Pick the minimum set of roles required for the run.

### Phase 2: Runtime Preparation
- Create or resume a run under `.codex-harness/runs/<run-id>/`.
- Materialize the task board, mailbox, shared context, and artifact directories.

### Phase 3: Role Execution
- In `virtual-team` mode, execute each role round-by-round and persist every packet, role report, and artifact.
- In `delegated-subagents` mode, run `prepare-round`, spawn one Codex subagent per ready role from `round.json`, and ingest each role report immediately after completion.
- In `hybrid` mode, keep independent collection work parallel and reserve consensus work for orchestrated rounds.
- Treat `shared-context.json` plus peer mailbox messages as the canonical team memory across all modes.
- Use the packet metadata as the subagent contract: role file, local skill path, report path, agent type hint, and allowed write scopes.

### Phase 4: Review and Integration
- Ask the QA role to compare boundaries, not just presence.
- Consolidate artifacts into the final deliverable and summary.

### Phase 5: Evolution
- Append the change to `.codex-harness/history.md`.
- If the harness structure changed, refresh `AGENTS.md` and the manifest.

## File Contracts
- Run brief: `.codex-harness/runs/<run-id>/brief.md`
- Task board: `.codex-harness/runs/<run-id>/task-board.json`
- Mailbox: `.codex-harness/runs/<run-id>/mailbox.json`
- Shared context: `.codex-harness/runs/<run-id>/shared-context.json` and `.md`
- Team rounds: `.codex-harness/runs/<run-id>/rounds/round-xxxx/round.json`
- Role packets: `.codex-harness/runs/<run-id>/rounds/round-xxxx/packets/<role>.md`
- Role reports: `.codex-harness/runs/<run-id>/rounds/round-xxxx/reports/<role>.json`
- Artifacts: `.codex-harness/runs/<run-id>/artifacts/`

## Rerun Policy
- Targeted feedback updates only the touched role artifacts, shared-context deltas, and dependent integration tasks.
- Full reruns create a new run directory and preserve the previous run as an immutable snapshot.

## Maintenance Prompts
- "Audit this harness"
- "Sync the manifest and AGENTS pointer"
- "Rerun only the QA phase"
- "Add a new specialist role to the existing harness"
""".format(
        title=domain.replace("-", " ").title(),
        goal=goal,
        mode=default_execution_mode,
        mode_note=mode_note,
        modes="\n".join(
            "- `{mode}`".format(mode=mode) for mode in DEFAULT_EXECUTION_MODES
        ),
        patterns=pattern_list,
        role_rows=role_rows,
    )


def render_history_markdown(domain: str, goal: str) -> str:
    """Render the initial history file."""

    return """# Harness History

| Date | Change | Reason |
| --- | --- | --- |
| TODO | Initial `{domain}` harness bootstrap | {goal} |
""".format(domain=domain, goal=goal)


def render_agents_pointer(domain: str, orchestrator_path: str) -> str:
    """Render the managed block inserted into AGENTS.md."""

    return """<!-- harness-codex:start -->
## Harness: {domain}

- Manifest: `.codex-harness/manifest.json`
- Default orchestrator: `{orchestrator_path}`
- Trigger the global `harness-codex` skill when the user asks to build, extend, audit, rerun, or maintain this harness.
- Team memory lives in `.codex-harness/runs/<run-id>/shared-context.*` and `mailbox.json`.
- Round coordination lives in `.codex-harness/runs/<run-id>/rounds/round-xxxx/`.
- If delegated or parallel agent execution is required, prefer actual Codex subagents only when the user explicitly asks for that mode. Otherwise keep the same workflow in the file-backed agent-team runtime.
<!-- harness-codex:end -->""".format(
        domain=domain,
        orchestrator_path=orchestrator_path,
    )
