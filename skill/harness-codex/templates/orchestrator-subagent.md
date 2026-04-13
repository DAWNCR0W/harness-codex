# Orchestrator Template: Delegated Subagents

Use this when the user explicitly asks for delegated or parallel execution.

Required sections:

1. Why delegated subagents are worth the overhead for this domain
2. Which phases can run in parallel and which must stay centralized
3. The round loop:
   - `prepare-round`
   - read `rounds/round-xxxx/round.json`
   - spawn one subagent per ready role
   - wait only when blocked on a role result
   - `ingest-report` for every returned role report
   - repeat until only orchestrator tasks remain
4. How artifacts return to the file-backed run directory
5. How shared context is refreshed between rounds
6. What to do if subagent execution is unavailable or disallowed
7. What to do on timeout, partial completion, or conflicting role outputs
