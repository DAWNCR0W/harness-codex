# Migration Notes

These notes explain how Claude harness concepts map into Codex.

## Concept Mapping

| Claude Harness | Codex Port |
| --- | --- |
| `.claude/agents/` | `.codex-harness/roles/` |
| `.claude/skills/` | `.codex-harness/skills/` |
| `CLAUDE.md` pointer | `AGENTS.md` pointer block |
| `TeamCreate` | file-backed run + task board |
| `TaskCreate` / `TaskUpdate` | `task-board.json` |
| `SendMessage` | `mailbox.json` + relay |
| `_workspace/` | `.codex-harness/runs/<run-id>/` |
| Team orchestrator | global `harness-codex` skill |

## Deliberate Compatibility Layers

### Team Runtime

The original harness assumes native team creation and member-to-member messaging.
Codex does not provide that exact model, so the runtime persists each coordination artifact to disk.

### Global Skill Ownership

Project-local skills are generated and preserved, but the global skill remains the runtime owner.
This avoids depending on project-local skill auto-discovery.

### Subagent Policy

The original harness strongly prefers teams.
The Codex port still supports delegated agents, but the global skill should only activate them when the user explicitly asks for delegation or parallelism.
The file-backed runtime remains the safe baseline.

## Importing Existing Claude Harnesses

Use the migration command:

```bash
harness-codex migrate-claude           --project-root .           --domain "my domain"           --goal "Port the existing Claude harness"           --trigger "audit this harness"
```

The importer:

1. bootstraps `.codex-harness/`
2. copies `.claude/agents/*.md` into `.codex-harness/roles/`
3. copies `.claude/skills/*` into `.codex-harness/skills/`
4. appends `CLAUDE.md` notes into `.codex-harness/history.md`
5. updates `AGENTS.md` with the Codex pointer block

## Recommended Manual Review After Migration

1. Read `.codex-harness/manifest.json` and confirm role names and triggers.
2. Check whether any copied local skills still mention Claude-only tools.
3. Update the orchestrator document so runtime instructions point to the task board and mailbox.
4. Run `harness-codex validate --project-root .`
