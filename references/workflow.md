# Dual-Core Workflow

## End-to-end sequence

1. Intake. Restate the goal in one line, list the deliverable, the repo or folder, and any deadline or constraint the user gave.
2. Health. Run the health command from SKILL.md. Record Codex ready or blocked, with the blocker code.
3. Route. Run the classify command. Record route, score, and reasons in the ledger.
4. Plan. Split the work into tasks with one owner each: Muse direct, Codex, or a Muse subagent. Mark file sets and dependencies.
5. Brief. Write one brief file per delegated task. A brief holds goal, files to touch, files to avoid, contracts, constraints, and required tests.
6. Implement. Run one implementer per file set at a time. Parallel runs need disjoint file sets.
7. Review. Muse reviews the full diff range from the recorded base commit. Findings are ranked and reproduced where possible.
8. Fix loop. The original implementer fixes Critical and Important findings. At most three rounds, each followed by a scoped re-review.
9. Test. Run the detected test commands after implementation and after the last fix round.
10. Accept. Fill the acceptance checklist, then deliver the finished thing plus a short summary.

## Ledger format

Keep one ledger file per task in its workspace, named dual-core-ledger.md.

- Line 1: task title, date, repo path.
- Route: route, score, reasons, and any override with its reason.
- Health: Codex version, provider, model, auth_ready, blockers.
- Tasks: one line per task with owner, file set, base commit, status.
- Review: verdict, findings count by severity, fix rounds used.
- Tests: commands run, pass or fail, environment failures named separately.
- Retries: count, error class, outcome.
- Acceptance: accepted or rejected, open items, user confirmations obtained.

## Parallel split rules

- Split by module or by layer, never by random file halves of one module.
- Give shared contracts, such as types, schemas, or API shapes, to Muse to fix first, then let implementers build against them.
- Reserve the integration task, wiring, migration order, final test run, for Muse.
- Merge parallel results by reviewing each diff separately before combining them.

## Fallback rules

- Codex blocked on auth: Muse or subagents implement, the ledger records the fallback, and the user hears the blocker once.
- Codex fails twice on transient errors: stop delegating that task, implement directly, and record the error class.
- No tests detected: add or offer a smoke test for new behaviour, and label the delivery untested if the user declines.
