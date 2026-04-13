# Codex Agent-Team Runtime

Harness Codex uses a file-backed runtime to emulate the collaboration features that `revfactory/harness` relied on in Claude.

## Design Goal

Keep the original collaboration model without pretending Codex exposes the same primitives.
The runtime must be transparent, inspectable, resumable, and safe to rerun.
The key design goal is to preserve the original "agent team" behavior by making shared context explicit instead of implicit.

## Core Components

### 1. Manifest

`<project>/.codex-harness/manifest.json`

Stores:

- domain and goal
- trigger phrases
- execution modes
- supported patterns
- role metadata
- local skills
- orchestrator definitions
- compatibility layer notes

### 2. Run Manifest

`<project>/.codex-harness/runs/<run-id>/run-manifest.json`

Stores:

- run state
- active phase
- selected roles
- key file paths
- shared context path
- rounds root
- resume linkage
- human notes

### 3. Task Board

`<project>/.codex-harness/runs/<run-id>/task-board.json`

Each task includes:

- `id`
- `title`
- `phase`
- `owner_role`
- `depends_on`
- `status`
- `input_refs`
- `output_refs`
- `retry_count`
- `notes`

### 4. Mailbox

`<project>/.codex-harness/runs/<run-id>/mailbox.json`

The mailbox replaces peer-to-peer team chat.
Messages are queued by role, relayed by the orchestrator, and marked as delivered when consumed.

### 5. Shared Context

`<project>/.codex-harness/runs/<run-id>/shared-context.json`
`<project>/.codex-harness/runs/<run-id>/shared-context.md`

This is the team's durable shared memory.
Every role packet receives the same shared-context snapshot for its round.

It stores:

- evolving summary
- durable facts
- decisions
- open questions
- artifact index
- per-role summaries
- last completed round number

### 6. Team Rounds

`<project>/.codex-harness/runs/<run-id>/rounds/round-xxxx/`

Each round contains:

- `round.json`: round manifest and ready role list
- `packets/<role>.md`: the role-specific work order
- `reports/<role>.json`: the structured role response

Each packet entry in `round.json` also carries the metadata needed for real Codex subagent spawning:

- role definition path
- local skill path
- report path
- agent type hint
- allowed write scopes

### 7. Artifact Store

`<project>/.codex-harness/runs/<run-id>/artifacts/`

This directory stores intermediate and final outputs for the run.
Because every run gets its own directory, reruns do not corrupt previous evidence.

## Run State Machine

Supported states:

- `created`
- `prepared`
- `running`
- `awaiting_review`
- `awaiting_user_input`
- `blocked`
- `completed`
- `partially_completed`
- `failed`
- `archived`

## Execution Modes

### `virtual-team`

Default mode.
The orchestrator executes roles in rounds and persists each transition to disk.
The team still behaves like a single collaborative unit because every round is driven by the same shared context plus direct mailbox messages.

Use when:

- the user wants a harness but did not explicitly ask for delegated execution
- transparent auditability matters more than raw concurrency
- the role outputs are easy to pipeline through files

### `delegated-subagents`

Optional mode.
The orchestrator hands role contracts to actual Codex subagents and merges the results back into the run directory.

Use when:

- the user explicitly asks for delegation, subagents, or parallel work
- the task benefits from true parallel exploration
- the extra runtime overhead is worth it

### `hybrid`

Mix the two modes by phase.
Typical pattern:

- parallel collection with delegated subagents
- consolidation and review in virtual-team rounds

## Drift Inspection

`harness-codex audit` checks:

- manifest existence
- referenced role files
- referenced local skill files
- orchestrator presence
- `AGENTS.md` pointer integrity
- required files for each existing run
- round packet file presence for saved rounds

## Validation Scope

`harness-codex validate` checks:

- manifest schema shape
- run manifest schema shape
- task board schema shape
- mailbox schema shape
- shared context schema shape
- round manifest schema shape
- role report schema shape
- missing files reported by the drift inspector

## Round Lifecycle

1. `new-run` creates the run directory, task board, mailbox, shared context, and artifact store.
2. `prepare-round` finds ready tasks, snapshots shared context, relays queued mailbox messages, and writes per-role packets.
3. In delegated mode, the global skill reads `round.json`, spawns one subagent per ready packet, and hands that packet contract to the subagent.
4. Roles write artifacts and emit structured role reports.
5. `ingest-report` updates task state, appends artifact references, updates shared context, and queues any follow-up peer messages.
6. When all ready roles have reported, the round closes and the run transitions to `awaiting_review` or `completed`.
7. `rerun` resets selected tasks and downstream dependents without destroying prior round evidence.

## Why Files Instead of Hidden State

This port treats inspectability as a feature.
If a run fails, the task board, mailbox, shared context, round packets, role reports, artifacts, and summary remain on disk.
That makes partial reruns and post-mortem review straightforward.
