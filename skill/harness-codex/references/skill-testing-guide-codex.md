# Skill Testing Guide for Codex

Use the same evaluation logic as the original harness with Codex-specific storage.

## Eval Layers

1. structure validation
2. run creation sanity check
3. with-skill vs baseline comparison
4. assertion grading
5. trigger precision check

## Recommended Workspace

```text
.codex-harness/
└── eval/
    ├── prompts/
    ├── assertions/
    └── results/
```

## Timing Capture

Keep `total_tokens`, `duration_ms`, and `total_duration_seconds` per run or per delegated role.

## Assertion Rule

Assertions should prove the skill's value, not only that output exists.
