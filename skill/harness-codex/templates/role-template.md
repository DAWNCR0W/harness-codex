# Role Template

Use this template for files under `.codex-harness/roles/`.

```markdown
# {Role Name}

## Core Role
One-sentence responsibility.

## Working Principles
- Keep the harness goal visible.
- Produce concrete artifacts.
- Escalate missing dependencies through the mailbox.

## Input / Output Protocol
- Inputs:
  - run brief
  - task board
  - referenced artifacts
- Outputs:
  - one primary artifact
  - concise role summary
  - optional `messages_to_roles`

## Relay Protocol
- target role
- reason
- file refs
- required action

## Error Handling
- missing dependency
- invalid artifact
- blocked rerun

## Collaboration
- how this role hands off to the next role
```
