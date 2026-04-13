# Parity Matrix

This document freezes the source-to-target mapping used by the Codex port.

## Source of Truth

- `revfactory/harness/README.md`
- `skills/harness/SKILL.md`
- `skills/harness/references/agent-design-patterns.md`
- `skills/harness/references/orchestrator-template.md`
- `skills/harness/references/qa-agent-guide.md`
- `skills/harness/references/skill-testing-guide.md`
- `skills/harness/references/skill-writing-guide.md`
- `skills/harness/references/team-examples.md`

## Capability Mapping

| Source Capability | Claude Mechanism | Codex Target | Status | Notes |
| --- | --- | --- | --- | --- |
| Meta-skill trigger | Global `SKILL.md` | Global `skill/harness-codex/SKILL.md` | Exact | Same trigger intent, Codex-specific wording |
| Phase 0 audit | `.claude/*` + `CLAUDE.md` | `.codex-harness/*` + `AGENTS.md` | Adapted | Pointer file changes |
| Agent definitions | `.claude/agents/*.md` | `.codex-harness/roles/*.md` | Adapted | Role files remain markdown |
| Local skills | `.claude/skills/*` | `.codex-harness/skills/*` | Adapted | Global skill resolves them through the manifest |
| Team runtime | `TeamCreate` | File-backed virtual team runtime | Emulated | Task board + mailbox + artifacts |
| Direct teammate messages | `SendMessage` | Mailbox relay | Emulated | Round-based delivery |
| Shared task list | `TaskCreate` / `TaskUpdate` | `task-board.json` | Emulated | Supports dependencies and retries |
| Subagent execution | `Agent` tool | Optional Codex subagents | Adapted | Use only when the user explicitly asks for delegation or parallel work |
| Hybrid orchestration | Phase-level mix | Phase-level mix | Exact | Same pattern, new runtime |
| CLAUDE pointer registration | `CLAUDE.md` | `AGENTS.md` managed block | Adapted | Pointer only |
| `_workspace` reuse | `_workspace/` | `.codex-harness/runs/<run-id>/` | Adapted | Immutable snapshots by run |
| Progressive disclosure | `SKILL.md` + `references/` | Same | Exact | Local/project and global/reference layers remain separate |
| QA guide | QA agent references | `qa-agent-guide-codex.md` + QA role template | Adapted | Cross-boundary checks preserved |
| Testing guide | With-skill vs baseline | Same + CLI validators | Exact | Eval schemas and timing models included |
| Team examples | TeamCreate examples | Codex runtime examples | Adapted | Uses virtual-team vocabulary |
| Evolution loop | Manual updates + CLAUDE.md notes | History file + AGENTS refresh + drift audit | Adapted | Explicit maintenance runbook |

## Unsupported Items

There are no intentionally unsupported features in this port.
Anything that could not map 1:1 was absorbed into one of these compatibility layers:

- virtual team runtime
- mailbox relay
- AGENTS pointer block
- optional delegated-subagent mode

## Important Behavioral Differences

1. Codex has no native peer-to-peer team chat, so role interaction is round-based and persisted on disk.
2. The global skill is always the execution owner. Project-local skills are inputs to that skill, not auto-discovered runtime entry points.
3. Delegated subagents are optional instead of default because Codex execution policies can require explicit user intent.
