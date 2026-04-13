---
name: harness-codex
description: "Meta-skill for designing, generating, migrating, auditing, rerunning, and maintaining project-specific harnesses in Codex. Use when the user asks to build or evolve a harness, audit or sync an existing harness, rerun a phase, or bring revfactory/harness-style workflows into Codex."
---

# Harness Codex

Harness Codex ports the revfactory/harness product model into Codex.
The goal is not to imitate Claude-only primitives literally, but to recreate the same user experience and operating model in a form that Codex can run reliably.

The key abstraction in revfactory/harness is not "subagents" by themselves. It is an agent team.
This Codex port keeps that principle.
Individual roles do not share hidden process state directly, but they do operate on the same `shared-context` snapshot, the same `mailbox`, and the same round packet contract.
In other words, the collaboration unit is `shared context + direct mailbox + round packets`, not a single isolated agent.

Inspired by revfactory/harness.

## Core Principles

1. The global execution owner is always this `harness-codex` skill.
2. Project-local outputs always live under `<project>/.codex-harness/`.
3. `AGENTS.md` is a pointer file, not a duplicated spec store.
4. The default execution mode is `virtual-team`.
5. Real Codex subagents are activated only when the user explicitly asks for delegation, subagents, or parallel execution.
6. A harness is not a one-time scaffold. It is an evolving operating system with accumulated runs and history.
7. Shared team memory lives in `shared-context.json` and `shared-context.md`.
8. Direct inter-role collaboration lives in `mailbox.json` and round packet/report files.

## When To Use This Skill

- "Set up a harness for this project"
- "Build a Codex harness for this repository"
- "Port revfactory/harness to Codex"
- "Audit this existing harness"
- "Sync the manifest and the AGENTS pointer"
- "Rerun only the QA phase"
- "Add a new specialist role to the current harness"

Do not force this skill onto a simple code edit or a narrow one-off question.

## Phase 0: Current-State Audit

Always start by reading:

1. `<project>/.codex-harness/manifest.json`
2. `<project>/.codex-harness/history.md`
3. `<project>/AGENTS.md`
4. The latest run under `<project>/.codex-harness/runs/` if relevant
5. The latest run's `shared-context.json`, `shared-context.md`, and `rounds/round-0001/` if relevant

Then classify the job:

- Fresh build: `.codex-harness/` does not exist
- Extension: the harness exists, but roles, skills, or orchestrators must change
- Operations: audit, sync, rerun, or maintenance request
- Migration: `.claude/` or `CLAUDE.md` still exists

If no harness exists, start with bootstrap.
If a harness exists, summarize drift and scope before changing anything.

## Phase 1: Domain Analysis

Summarize the following briefly:

- domain
- end goal
- repeating task types
- required role split
- reusable code, docs, and skill context
- user sophistication level

If the user appears less familiar with the system, do not drop terms like eval, assertion, or schema without enough context.

## Phase 2: Architecture and Execution Mode Selection

This Codex port supports three execution modes:

| Mode | Default | When to use it |
| --- | --- | --- |
| `virtual-team` | Yes | Most harness builds, audits, and maintenance work |
| `delegated-subagents` | Conditional | The user explicitly asks for delegation, subagents, or parallel team execution |
| `hybrid` | Conditional | Collection work benefits from parallelism, but consolidation should remain centrally coordinated |

### Selection Rules

1. Prefer `virtual-team` first.
2. Use `delegated-subagents` only when the user explicitly wants real parallel delegation, the role boundaries are clear, and Codex subagent execution is allowed.
3. Use `hybrid` when collection and consolidation deserve different execution models.
4. In every mode, shared team memory is carried through the same `shared-context` snapshot.
5. Role inputs are distributed through round packets, and outputs are collected through structured role reports.

### Automatic Delegated-Subagent Execution

If the user explicitly asks for delegation, subagents, or parallel team execution, do not stop at scaffold generation. Actually run the team.

Important:

- `spawn_agent` and related tools are Codex runtime tools. They are not called directly by the Python CLI; they are called by this global skill.
- That means the final auto-team runtime layer lives in this skill and the orchestrator contract, not inside the Python package alone.

Execution loop:

1. Run `harness-codex prepare-round --project-root <project> --run-id <run-id>` to prepare the round.
2. Read `rounds/round-xxxx/round.json` and inspect the packet metadata for each ready role.
3. Spawn one real Codex subagent per packet.
4. Give each subagent at least:
   - the packet markdown path
   - the required report path
   - the role definition path
   - the local skill path
   - the allowed write scopes
   - the artifact path rules
5. As soon as a subagent finishes, ingest its result with `harness-codex ingest-report --project-root <project> --run-id <run-id> --report-path <abs-path>`.
6. Once the round closes, run `ready` again and prepare the next round if more role work remains.
7. If only orchestrator or integration tasks remain, the main agent may finish them directly, or delegate them too if the user wants that mode.

Default subagent prompt rules:

- Perform only the role described in the packet.
- Write the structured role report only to the packet's `report_path`.
- Do not modify files outside the packet's `write_scopes`.
- Use `messages_to_roles` in the role report if another role is needed.
- If blocked, still produce a report and fill `blocked_tasks` and `open_questions` instead of exiting empty-handed.

### Pattern Selection

The port continues to support all six patterns:

- Pipeline
- Fan-out / Fan-in
- Expert Pool
- Producer / Reviewer
- Supervisor
- Hierarchical Delegation

Read `references/agent-design-patterns-codex.md` only when pattern-specific guidance is needed.

## Phase 3: Role Definition Generation

Role definitions always live under `<project>/.codex-harness/roles/*.md`.

Each role definition must include at least:

- core role
- working principles
- input / output protocol
- relay protocol
- error handling
- collaboration
- shared-context update rules
- structured role report rules

If there is a QA role, also consult `templates/qa-role-template.md` and `references/qa-agent-guide-codex.md`.

## Phase 4: Project-Local Skill Generation

Each role gets a local skill under `<project>/.codex-harness/skills/<skill-name>/SKILL.md`.

Principles:

- Keep the main body short.
- Explain why the workflow exists, not only what it does.
- Push larger details into `references/`.
- Define output format and rerun-friendliness together.

Use `references/skill-writing-guide-codex.md` when deeper authoring guidance is needed.

## Phase 5: Orchestrator and Pointer Generation

Always create:

- `<project>/.codex-harness/orchestrators/<domain>-orchestrator.md`
- a managed pointer block in `<project>/AGENTS.md`
- `<project>/.codex-harness/runs/<run-id>/shared-context.json`
- `<project>/.codex-harness/runs/<run-id>/shared-context.md`
- `<project>/.codex-harness/runs/<run-id>/rounds/round-0001/`

The pointer should keep only:

- manifest path
- default orchestrator path
- when to invoke the global `harness-codex` skill
- when real subagents are allowed
- where shared context and mailbox live
- where to inspect round packet and report files

Do not duplicate the entire harness specification inside `AGENTS.md`.

## Phase 6: Validation and Eval

After building or updating a harness, check:

1. structure validation
2. pointer validation
3. role / skill / orchestrator reference consistency
4. run scaffold generation
5. eval directory presence
6. shared-context / mailbox / task-board / round schema consistency
7. role report contract consistency

Prefer these CLI commands when possible:

```bash
python3 -m harness_codex.cli validate --project-root <project>
python3 -m harness_codex.cli audit --project-root <project>
```

If you need eval-specific guidance, read `references/skill-testing-guide-codex.md`.

## Phase 7: Evolution and Maintenance

When the harness work is done, update:

1. `.codex-harness/history.md`
2. the manifest's `updated_at`
3. orchestrators or roles if the structure changed
4. any detected drift immediately

For maintenance requests, use `templates/maintenance-runbook.md` as the base workflow.

## File Contracts

### Project Root

- `AGENTS.md`
- `.codex-harness/manifest.json`
- `.codex-harness/history.md`

### During Execution

- `.codex-harness/runs/<run-id>/brief.md`
- `.codex-harness/runs/<run-id>/run-manifest.json`
- `.codex-harness/runs/<run-id>/task-board.json`
- `.codex-harness/runs/<run-id>/mailbox.json`
- `.codex-harness/runs/<run-id>/shared-context.json`
- `.codex-harness/runs/<run-id>/shared-context.md`
- `.codex-harness/runs/<run-id>/rounds/round-0001/packets/<role>.md`
- `.codex-harness/runs/<run-id>/rounds/round-0001/reports/<role>.json`
- `.codex-harness/runs/<run-id>/artifacts/`
- `.codex-harness/runs/<run-id>/summary.md`

### Round Packet Contract

Each role packet must include at least:

- run id
- round number
- role
- agent type hint
- phase
- task list
- mailbox inbox
- shared-context snapshot
- artifact references
- role definition path
- local skill path
- required role report path
- allowed write scopes

### Role Report Contract

Each role report must include at least:

- summary
- facts
- decisions
- open questions
- messages to roles
- completed tasks
- blocked tasks
- primary artifact
- supporting artifacts

## Script Usage Rules

Use these wrappers when needed:

- `scripts/bootstrap_project.py`
- `scripts/validate_project.py`
- `scripts/new_run.py`
- `scripts/prepare_round.py`
- `scripts/ingest_report.py`
- `scripts/rerun.py`
- `scripts/resume_run.py`

All of these assume the `harness_codex` package is installed.

## Generation Order

1. audit
2. domain summary
3. mode + pattern decision
4. role generation
5. local skill generation
6. orchestrator generation
7. AGENTS pointer update
8. validation
9. history update

## Additional References

- `references/agent-design-patterns-codex.md`
- `references/qa-agent-guide-codex.md`
- `references/skill-writing-guide-codex.md`
- `references/skill-testing-guide-codex.md`
- `references/team-examples-codex.md`
