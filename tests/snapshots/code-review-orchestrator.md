# Code Review Orchestrator

## Goal
Review the checkout flow.

## Default Execution Mode
`virtual-team`

Use actual subagents only when the user explicitly asks for delegated or parallel agent work. Otherwise, execute the same plan through the file-backed agent-team runtime.

## Supported Runtime Modes
- `virtual-team`
- `delegated-subagents`
- `hybrid`

## Supported Architecture Patterns
- pipeline
- producer-reviewer

## Role Map
| Role | Codex Agent Type | Local Skill | Responsibility |
| --- | --- | --- | --- |
| analyst | explorer | domain-analysis | Frames the code review problem, extracts constraints, and structures the work. |
| builder | worker | artifact-build | Produces the main artifacts for the code review harness. |
| qa | default | quality-gate | Cross-checks boundary contracts and validates harness outputs. |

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
