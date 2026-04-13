# Harness Codex

Harness Codex is a Codex-native harness system for building and running project-specific agent teams.

It keeps the core product idea of `revfactory/harness`, but ports it into a model that Codex can execute reliably with:

- a global skill
- a file-backed team runtime
- explicit shared context
- round-based coordination
- optional delegated subagents

Inspired by [revfactory/harness](https://github.com/revfactory/harness).

## What This Repository Provides

This repository ships two layers:

1. A Python package and CLI that create, validate, and manage `.codex-harness/` project scaffolds.
2. A global Codex skill under `skill/harness-codex/` that knows how to operate those scaffolds, including delegated subagent team runs.

The Python package owns the file-backed runtime.
The global skill owns the live Codex orchestration behavior.

## Core Model

The central abstraction is an agent team, not an isolated subagent.

Because Codex does not provide Claude-style hidden team state, this repository makes team state explicit:

- `shared-context.json` and `shared-context.md` store durable team memory
- `task-board.json` stores work ownership and dependency state
- `mailbox.json` stores peer-to-peer role messages
- `rounds/round-xxxx/packets/*.md` store per-role work orders
- `rounds/round-xxxx/reports/*.json` store structured role outputs

This lets the same logical team run in three modes:

- `virtual-team`
- `delegated-subagents`
- `hybrid`

## Repository Layout

```text
harness-codex/
├── README.md
├── plan.md
├── docs/
├── skill/
│   └── harness-codex/
├── src/
│   └── harness_codex/
└── tests/
```

Important paths:

- [skill/harness-codex/SKILL.md](/Users/macbook/Documents/GitHub/harness-codex/skill/harness-codex/SKILL.md): global meta-skill source
- [src/harness_codex/cli.py](/Users/macbook/Documents/GitHub/harness-codex/src/harness_codex/cli.py): CLI entry point
- [src/harness_codex/runtime/lifecycle.py](/Users/macbook/Documents/GitHub/harness-codex/src/harness_codex/runtime/lifecycle.py): run and round lifecycle
- [docs/runtime.md](/Users/macbook/Documents/GitHub/harness-codex/docs/runtime.md): runtime contract
- [docs/parity-matrix.md](/Users/macbook/Documents/GitHub/harness-codex/docs/parity-matrix.md): source-to-target mapping

## Install

### 1. Install the Python package

```bash
python3 -m pip install -e .
```

### 2. Install the global skill

If you want the skill to be available as `/harness`, install it under `~/.codex/skills/harness`:

```bash
rm -rf ~/.codex/skills/harness
mkdir -p ~/.codex/skills
cp -R skill/harness-codex ~/.codex/skills/harness
```

If needed, change the installed frontmatter name from `harness-codex` to `harness`.

## What Gets Generated

Bootstrapping a project creates this structure:

```text
<project>/
├── AGENTS.md
└── .codex-harness/
    ├── manifest.json
    ├── history.md
    ├── roles/
    ├── skills/
    ├── orchestrators/
    ├── eval/
    └── runs/
```

Each run then creates:

```text
.codex-harness/runs/<run-id>/
├── brief.md
├── run-manifest.json
├── task-board.json
├── mailbox.json
├── shared-context.json
├── shared-context.md
├── artifacts/
├── rounds/
│   └── round-xxxx/
│       ├── round.json
│       ├── packets/
│       └── reports/
└── summary.md
```

## Quickstart

### Bootstrap a project harness

```bash
harness-codex bootstrap \
  --project-root . \
  --domain "code review" \
  --goal "Coordinate architecture, implementation, and QA specialists" \
  --trigger "build a code review harness" \
  --trigger "rerun only the QA phase"
```

### Create a run

```bash
harness-codex new-run \
  --project-root . \
  --brief "Review the checkout flow and produce architecture and QA findings."
```

### Inspect the ready task set

```bash
harness-codex ready \
  --project-root . \
  --run-id <run-id>
```

### Prepare the next team round

```bash
harness-codex prepare-round \
  --project-root . \
  --run-id <run-id>
```

### Ingest a structured role report

```bash
harness-codex ingest-report \
  --project-root . \
  --run-id <run-id> \
  --report-path /absolute/path/to/report.json
```

### Reset selected work for a targeted rerun

```bash
harness-codex rerun \
  --project-root . \
  --run-id <run-id> \
  --role qa \
  --reason "Need one more QA pass."
```

### Validate the harness

```bash
harness-codex validate --project-root .
```

### Import an existing Claude harness

```bash
harness-codex migrate-claude \
  --project-root . \
  --domain "documentation" \
  --goal "Bring the existing harness into the Codex runtime" \
  --trigger "audit this documentation harness"
```

## Delegated Subagent Execution

The file-backed runtime is implemented in Python.
Real Codex subagent execution is implemented in the global skill.

That split matters:

- the CLI prepares round state and manages files
- the global skill reads `round.json`
- the global skill spawns one subagent per ready role packet when delegated execution is requested
- each subagent writes a structured role report
- the report is ingested back into the run

This means the repository supports both:

- deterministic local runtime testing through the CLI
- live delegated team execution through Codex and the installed skill

## Execution Modes

### `virtual-team`

Safe default.
Everything runs through the explicit file-backed team runtime.

### `delegated-subagents`

Used when the user explicitly wants real delegated or parallel agent execution.
The round protocol stays the same, but role work is executed by actual Codex subagents.

### `hybrid`

Use this when collection work benefits from delegation but review or consolidation should stay centralized.

## Why Shared Context Matters

The main behavioral difference between isolated subagents and a real agent team is shared working memory.

Harness Codex solves that directly:

- every role sees the same round packet structure
- every role receives the same shared-context snapshot
- every role can message peers through the mailbox contract
- every completed report updates the shared team memory for the next round

That is the mechanism that makes this a team runtime rather than a pile of independent workers.

## CLI Commands

Available commands:

- `bootstrap`
- `new-run`
- `advance-run`
- `mail`
- `relay`
- `ready`
- `prepare-round`
- `ingest-report`
- `rerun`
- `audit`
- `validate`
- `migrate-claude`

## Current Status

Implemented and verified:

- project bootstrap
- manifest generation
- AGENTS pointer generation
- task board
- mailbox relay
- shared context
- round packet generation
- structured role report ingestion
- targeted rerun reset
- schema validation
- drift inspection
- delegated-subagent execution contract in the global skill

The repository is intended to be usable today for:

- scaffold generation
- file-backed team execution
- delegated team orchestration through the installed global skill

## Verification

Run the test suite:

```bash
python3 -m pytest -q
```

## Documentation

- [Runtime](docs/runtime.md)
- [Parity Matrix](docs/parity-matrix.md)
- [Migration Notes](docs/migration-notes.md)
- [Examples](docs/examples/research-harness.md)
