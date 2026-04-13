# Harness Codex Full Port Plan

## 1. Goal

Fully port the core capabilities of `revfactory/harness` into a Codex-native system that is practical for real use.

The bar for this port is not "copy the files." It must satisfy both conditions below:

1. Preserve the original harness user experience and artifact flow as closely as possible.
2. Replace Claude Code-specific concepts such as `.claude-plugin`, `TeamCreate`, `SendMessage`, `TaskCreate`, and `CLAUDE.md` with Codex-native mechanisms such as `spawn_agent`, `send_input`, `wait_agent`, `AGENTS.md`, and a global skill.

The final output of this plan is:

- a global meta-skill installable under `~/.codex/skills/harness-codex`
- a project-local operating system generated under `<project>/.codex-harness/`

Inspired by revfactory/harness.

## 2. Success Criteria

The port counts as complete only if all of the following are true:

- Phase 0 through Phase 7 workflows from `revfactory/harness` work in Codex.
- All six architecture patterns are supported:
  - Pipeline
  - Fan-out / Fan-in
  - Expert Pool
  - Producer / Reviewer
  - Supervisor
  - Hierarchical Delegation
- Fresh bootstrap, extension, maintenance, full rerun, and partial rerun are all supported.
- Project-specific role definitions, skill definitions, orchestrators, history, and evaluation outputs are generated in Codex-native structure.
- The original reference materials such as `skill-writing-guide`, `skill-testing-guide`, `qa-agent-guide`, `team-examples`, `agent-design-patterns`, and `orchestrator-template` are all re-expressed as Codex docs, templates, or scripts.
- Any place where exact parity is impossible because of Codex runtime constraints is absorbed into an explicit compatibility layer.
- The generated harness passes both dry-run and real-run validation across at least three real domains.

## 3. Source of Truth

The port is anchored to these upstream source files:

- `revfactory/harness/README.md`
- `skills/harness/SKILL.md`
- `skills/harness/references/agent-design-patterns.md`
- `skills/harness/references/orchestrator-template.md`
- `skills/harness/references/qa-agent-guide.md`
- `skills/harness/references/skill-testing-guide.md`
- `skills/harness/references/skill-writing-guide.md`
- `skills/harness/references/team-examples.md`

If interpretation becomes ambiguous, prefer the original `SKILL.md` and reference files over the README.

## 4. Core Product Decisions

### 4.1 Porting Strategy

The Codex version is defined as a `Codex Agent-Team Runtime`, not a literal clone of Claude's native team runtime.

- Original default: native agent teams
- Codex default: orchestrator-driven or skill-driven coordination
- Porting approach: keep the team abstraction and emulate it with explicit shared context, mailbox relay, round packets, and optional subagent delegation

### 4.2 Installation Shape

Separate global installation from project-local outputs.

- Global install: `~/.codex/skills/harness-codex`
- Project-local generated assets: `<project>/.codex-harness/`
- The global skill reads and operates the project-local harness.
- Project-local generated skills do not need to be auto-discovered by Codex. The global `harness-codex` skill resolves them through the manifest.

### 4.3 Pointer Mechanism

Replace the original `CLAUDE.md` pointer with an `AGENTS.md` pointer.

- Original role of `CLAUDE.md`: expose harness presence and trigger rules to new sessions
- Codex replacement: record the `.codex-harness/manifest.json` pointer and usage rules in the repository root `AGENTS.md`

## 5. Functional Parity Matrix

| Source Capability | Original Mechanism | Codex Target | Parity Strategy |
| --- | --- | --- | --- |
| Meta-skill trigger | `SKILL.md` + plugin metadata | global `harness-codex` skill | Exact |
| Phase 0 audit | `.claude/agents`, `.claude/skills`, `CLAUDE.md` scan | `.codex-harness/roles`, `.codex-harness/skills`, `AGENTS.md` scan | Adapted |
| Domain analysis | orchestrator reads the codebase and user request | same | Exact |
| User sophistication detection | prompt logic in the skill | same | Exact |
| Execution mode selection | team / subagent / hybrid | virtual-team / delegated-subagents / hybrid | Adapted |
| Agent teams | native team runtime | explicit agent-team runtime | Emulated |
| Direct teammate messaging | `SendMessage` | mailbox relay | Emulated |
| Shared task board | `TaskCreate` | file-backed task board + run manifest | Emulated |
| Six architecture patterns | native team/subagent patterns | same patterns on top of the explicit runtime | Adapted |
| Agent definition generation | `.claude/agents/*.md` | `.codex-harness/roles/*.md` + optional agent metadata | Adapted |
| Skill generation | `.claude/skills/*` | `.codex-harness/skills/*` consumed by the global skill | Adapted |
| Progressive disclosure | `SKILL.md` + `references/` | same | Exact |
| Orchestrator templates | team / subagent / hybrid templates | Codex runtime templates | Adapted |
| Data passing protocols | message / task / file / return-value | relay / task-board / file / return-value | Adapted |
| Error handling | orchestrator rules | same | Exact |
| Team size guidance | docs | same | Exact |
| CLAUDE pointer registration | `CLAUDE.md` | `AGENTS.md` | Adapted |
| Follow-up rerun support | `_workspace` reuse | `.codex-harness/runs/*` reuse | Adapted |
| Structure validation | file scan | same plus schema validation | Exact |
| Skill execution tests | with-skill vs baseline | same | Exact |
| Trigger validation | should-trigger / should-not-trigger | same | Exact |
| Dry run tests | logical phase simulation | same | Exact |
| Feedback-driven evolution | manual edits + changelog | same | Exact |
| Maintenance workflow | drift detection and sync | same | Exact |
| QA guide | team-oriented QA role | Codex QA role with relay model | Adapted |
| Team examples | Claude-oriented examples | Codex-oriented examples | Adapted |

## 6. Codex Agent-Team Runtime

The largest difference in the original harness is the native team primitive. To port that fully, the runtime layer must come first.

### 6.1 Runtime Model

The Codex Agent-Team Runtime follows these principles:

- The orchestrator or global skill acts as the coordination hub.
- Direct hidden peer state sharing is replaced with explicit shared context.
- Inter-role communication is represented through mailbox relay and structured reports.
- Collaboration is round-based rather than live chat-based.
- The same logical team can run in `virtual-team`, `delegated-subagents`, or `hybrid` mode while keeping the same packet and report contracts.

### 6.2 Runtime Components

Required components:

1. `run manifest`
   - tracks run id, phase, participating roles, state, input summary, and output paths
2. `task board`
   - stores work units, dependencies, state, owner role, retry count, and claim metadata
3. `mail relay`
   - stores structured inter-role requests and review messages
4. `shared context`
   - stores summary, durable facts, decisions, open questions, artifact index, and role summaries
5. `artifact store`
   - stores per-phase outputs, intermediate artifacts, evaluation logs, and comparison results
6. `scheduler`
   - controls fan-out rounds, review rounds, merge rounds, and rerun rounds
7. `resume engine`
   - resumes interrupted runs or partially reruns selected phases or tasks
8. `drift inspector`
   - detects mismatch between manifests and actual files

### 6.3 Team Communication Emulation

Replace native teammate messaging with:

- required `messages_to_roles` output in structured role reports
- mailbox relay driven by the orchestrator or global skill
- refreshed shared-context packets for the next round

This does not replicate direct chat literally, but it preserves the functional behaviors needed for reviewer feedback, expert consultation, and supervisor-driven redistribution.

### 6.4 Task Board Contract

The JSON task board standardizes the equivalent of `TaskCreate`:

- `id`
- `title`
- `phase`
- `owner_role`
- `depends_on`
- `status`
- `claimed_by`
- `claimed_at`
- `input_refs`
- `output_refs`
- `retry_count`
- `notes`

### 6.5 Run Lifecycle

The runtime state machine must support at least:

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

## 7. Target Repository Structure

The `harness-codex` repository itself should use this layout:

```text
harness-codex/
├── plan.md
├── README.md
├── docs/
│   ├── parity-matrix.md
│   ├── runtime.md
│   ├── migration-notes.md
│   └── examples/
├── skill/
│   └── harness-codex/
│       ├── SKILL.md
│       ├── agents/
│       │   └── openai.yaml
│       ├── references/
│       ├── templates/
│       ├── schemas/
│       └── scripts/
├── src/
│   ├── runtime/
│   ├── generators/
│   ├── validators/
│   ├── eval/
│   └── migrations/
└── tests/
    ├── unit/
    ├── integration/
    ├── fixture-projects/
    └── snapshots/
```

Each generated project harness should use:

```text
<project>/.codex-harness/
├── manifest.json
├── history.md
├── roles/
│   └── *.md
├── skills/
│   └── <skill-name>/
│       ├── SKILL.md
│       └── references/
├── orchestrators/
│   └── <domain>-orchestrator.md
├── eval/
│   ├── prompts/
│   ├── assertions/
│   └── results/
└── runs/
    └── <run-id>/
        ├── brief.md
        ├── run-manifest.json
        ├── task-board.json
        ├── mailbox.json
        ├── shared-context.json
        ├── shared-context.md
        ├── artifacts/
        ├── rounds/
        ├── logs/
        └── summary.md
```

## 8. Workstreams

### WS1. Source Inventory and Parity Spec

Goal: specify the original behavior without omissions.

- extract a feature inventory from every original reference
- write the parity matrix
- classify each feature as exact / adapted / emulated / unsupported
- record every collision with Codex constraints

Outputs:

- `docs/parity-matrix.md`
- `docs/migration-notes.md`

### WS2. Runtime Foundation

Build the Codex Agent-Team Runtime.

- define the run manifest schema
- define the task board schema
- define the mailbox schema
- define the shared-context and round/report schemas
- define the scheduler contract
- define retry and resume policy
- define partial rerun policy

Outputs:

- `src/runtime/*`
- `skill/harness-codex/schemas/*`
- `docs/runtime.md`

### WS3. Prompt and Role System

Redesign the original `.claude/agents/*.md` pattern into a Codex role system.

- author role templates
- define built-in role mapping rules
- define role metadata format
- convert team communication protocol into relay protocol
- include a QA role template

Outputs:

- `skill/harness-codex/templates/role-template.md`
- `skill/harness-codex/templates/qa-role-template.md`
- `skill/harness-codex/references/agent-design-patterns-codex.md`

### WS4. Skill Generation System

Port the original skill generation workflow into Codex.

- define skill metadata template
- define strong, explicit description-writing rules
- define progressive disclosure rules
- define `scripts/`, `references/`, and `assets/` separation rules
- implement the mechanism where the global meta-skill reads local harness skills

Outputs:

- `skill/harness-codex/templates/skill-template.md`
- `skill/harness-codex/references/skill-writing-guide-codex.md`
- `src/generators/skill-generator/*`

### WS5. Orchestrator Templates

Rewrite the original orchestrator templates for Codex.

- virtual-team orchestrator template
- delegated-subagent orchestrator template
- hybrid orchestrator template
- context confirmation and rerun template
- AGENTS pointer template

Outputs:

- `skill/harness-codex/templates/orchestrator-team.md`
- `skill/harness-codex/templates/orchestrator-subagent.md`
- `skill/harness-codex/templates/orchestrator-hybrid.md`
- `skill/harness-codex/templates/agents-pointer.md`

### WS6. Validation and Eval Harness

Implement the original testing guidance as Codex-native validation and evaluation.

- structure validator
- trigger validator
- with-skill vs baseline evaluator
- assertion grading schema
- timing capture schema
- comparator / analyzer / grader prompt templates

Outputs:

- `src/validators/*`
- `src/eval/*`
- `skill/harness-codex/references/skill-testing-guide-codex.md`

### WS7. Evolution and Maintenance Loop

Port Phase 7 into Codex operations.

- feedback intake format
- history update format
- drift inspection
- sync repair flow
- maintenance runbook

Outputs:

- `skill/harness-codex/templates/history-template.md`
- `skill/harness-codex/templates/maintenance-runbook.md`
- `src/runtime/drift-inspector/*`

### WS8. Docs, Examples, and Fixture Projects

Rewrite `team-examples` and the README around Codex.

- research harness example
- code review harness example
- documentation harness example
- product development harness example
- QA-heavy integration harness example

Outputs:

- `docs/examples/*`
- `tests/fixture-projects/*`
- `README.md`

## 9. Detailed Phase Plan

### Phase A. Discovery and Design Freeze

Goal: lock scope before implementation starts.

- complete the source feature inventory
- write the parity matrix
- approve the target architecture
- reach either zero unsupported items or explicit emulation strategy for every gap

Done when:

- every original heading is mapped in the parity matrix with no unexplained omissions

### Phase B. Runtime and Schema Implementation

Goal: complete the minimum executable unit of the Agent-Team Runtime.

- run manifest
- task board
- mailbox relay
- shared context
- round packet and report model
- scheduler
- rerun and resume

Done when:

- a mock fixture project can run 2-role, 3-role, and review rounds

### Phase C. Generator Layer

Goal: make the harness scaffold fully generatable.

- project bootstrap
- role generator
- skill generator
- orchestrator generator
- AGENTS pointer patch generator

Done when:

- an empty project can receive the full `.codex-harness/` scaffold

### Phase D. Execution Layer

Goal: make the generated harness work in real Codex sessions.

- global meta-skill execution
- generated manifest loading
- round-based role orchestration
- delegated subagent orchestration
- artifact persistence

Done when:

- fan-out / fan-in, producer-reviewer, and supervisor flows run end-to-end

### Phase E. Evaluation Layer

Goal: quantify harness quality.

- with-skill vs baseline
- assertion grading
- trigger eval
- dry-run and maintenance eval

Done when:

- at least three domains show quality improvement or stability benefit relative to baseline

### Phase F. Documentation and Release

Goal: package the repository as an installable and operable product.

- README
- examples
- migration notes
- release checklist

Done when:

- a new user can install the global skill, bootstrap a harness, run it, rerun it, and maintain it using the README alone

## 10. Architecture Decisions

### 10.1 Generated Roles Are Project-Local

Role definitions vary by project and therefore belong under `.codex-harness/roles/`.

### 10.2 The Global Skill Owns Execution

Actual orchestration logic is always owned by the global `harness-codex` skill.

Why:

- Codex already has a global skill and tool environment
- assuming local generated skills are auto-discovered is fragile
- one global skill reading the local manifest is safer and more deterministic

### 10.3 `AGENTS.md` Is a Pointer, Not a Duplicate Spec

Keep the original `CLAUDE.md` philosophy.

- do not duplicate the full harness inside `AGENTS.md`
- keep only the trigger rules and the `.codex-harness/manifest.json` pointer

### 10.4 Team Messaging Is Turn-Based

Codex does not have native peer messaging, so team relay is modeled as explicit turn- or round-based communication.

### 10.5 All Patterns Stay Supported

Do not classify any original pattern as unsupported. Instead, adapt the implementation strategy:

- Pipeline: exact support
- Fan-out / Fan-in: exact support
- Expert Pool: exact support
- Producer / Reviewer: exact support
- Supervisor: emulated through orchestrator-managed redistribution
- Hierarchical Delegation: adapted with nested subagent rounds

## 11. Testing and Validation Plan

Testing is split into four layers.

### 11.1 Unit Tests

- schema validation
- task board transitions
- mailbox relay formatting
- generator output shape
- AGENTS pointer generation

### 11.2 Integration Tests

- fixture project bootstrap
- run execution
- rerun
- partial rerun
- maintenance audit

### 11.3 Comparative Evals

- with harness vs without harness
- Codex orchestration only vs generated harness
- trigger precision and recall

### 11.4 Golden Snapshot Tests

- generated role files
- generated skill files
- generated orchestrator files
- generated manifest
- evaluation result schema

## 12. Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Codex lacks native team collaboration | core feature gap | build explicit agent-team runtime with shared context and round relay |
| Generated local skills are not auto-discovered | execution instability | keep execution inside one global meta-skill |
| Context bloat from generated docs | degraded performance | enforce progressive disclosure and per-file budgets |
| Orchestrator becomes too complex | brittle runs | separate runtime, generator, validator, and docs layers |
| Partial reruns corrupt state | hard-to-debug failures | immutable run snapshots and explicit resume contract |
| Trigger collisions with other Codex skills | wrong tool selection | maintain a trigger eval suite and near-miss queries |

## 13. Milestones

### M1. Parity Freeze

- all source features catalogued
- architecture approved
- no unresolved parity ambiguity

### M2. Runtime Alpha

- explicit agent-team runtime implemented
- run lifecycle works in a fixture project

### M3. Generator Alpha

- scaffold generation works
- AGENTS pointer generation works

### M4. End-to-End Beta

- generated harness executes real multi-agent runs
- rerun and maintenance flow work

### M5. Full Parity Release

- docs complete
- eval suite complete
- all source capabilities mapped and tested

## 14. Exit Criteria

The project is complete only if:

- every user task described by the original harness README and `SKILL.md` can be performed in Codex
- no core source feature is missing
- every non-exact behavior is implemented as an adapted or emulated strategy
- a Codex user can install globally, bootstrap a project harness, run it, rerun it, audit it, and evolve it using the repository outputs alone

## 15. First Execution Order

Implementation order stays fixed:

1. complete source inventory and parity matrix
2. implement runtime schemas and the agent-team runtime
3. build the generator layer
4. build the orchestrator templates
5. build the validation and eval layer
6. finalize examples and docs
7. run end-to-end validation across at least three fixture or real projects

Changing the order makes it too easy to end up with docs without runtime, or runtime without generator and evaluation support.
