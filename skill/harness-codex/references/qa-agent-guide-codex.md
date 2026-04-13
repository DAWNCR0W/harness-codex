# QA Agent Guide for Codex

The QA role should verify boundary coherence, not only existence.

## High-value checks

- producer artifact vs user brief
- generated route list vs referenced links
- API contract vs consuming code or documentation
- requested scope vs delivered scope

## Rules

1. Read both sides of a boundary in the same pass.
2. Report exact file paths and mismatched fields.
3. Prefer targeted reruns over full reruns when the defect is localized.
4. In delegated mode, merge QA evidence back into the run directory instead of keeping it only in subagent output.
