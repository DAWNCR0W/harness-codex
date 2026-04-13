# Maintenance Runbook

Use this for audit, sync, rerun, and drift repair requests.

1. Read manifest, history, AGENTS, and the latest run.
2. Run structure validation.
3. Classify the change:
   - pointer repair
   - manifest drift
   - role update
   - local skill update
   - orchestrator update
   - targeted rerun
4. Apply the smallest safe fix.
5. Re-run validation.
6. Append a history entry.
