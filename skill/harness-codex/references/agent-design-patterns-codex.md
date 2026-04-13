# Agent Design Patterns for Codex

Codex keeps the same six logical architecture patterns as the original harness, but the runtime changes.

## Execution Modes

### Virtual Team

Default mode.
The orchestrator owns coordination and persists each step to disk.

Use when:

- the user asked for a harness but not explicit delegation
- transparency and rerun safety matter most
- roles can exchange work through files and summaries

### Delegated Subagents

Optional mode.
Use only when the user explicitly asks for delegated or parallel agent work.

Use when:

- the workload is embarrassingly parallel
- a real concurrency boost matters
- role handoffs are simple enough to serialize back into the run directory

### Hybrid

Mix modes by phase.
Typical shape:

- fan-out collection with delegated subagents
- fan-in synthesis and review in virtual-team rounds

## Pattern Guidance

### Pipeline

Use when outputs clearly depend on the previous stage.
Default runtime: `virtual-team`

### Fan-out / Fan-in

Use when collection or generation can happen independently and merge later.
Default runtime: `hybrid` or `delegated-subagents`

### Expert Pool

Use when the orchestrator must select specialists based on the current need.
Default runtime: `virtual-team`

### Producer / Reviewer

Use when quality gates are explicit and rework loops must be targeted.
Default runtime: `virtual-team`

### Supervisor

Use when work must be redistributed dynamically.
Default runtime: `virtual-team`

### Hierarchical Delegation

Use when a top-level role breaks work into nested subproblems.
Default runtime: `hybrid`

## Role Splitting Rule

Create a separate role only when at least one of these is true:

- the work can run independently
- the role needs a different quality bar
- the role reads a materially different context slice
- the role is reusable across multiple future runs

## Output Convention

Every role should emit:

- one primary artifact
- one concise summary
- optional mailbox requests for other roles
