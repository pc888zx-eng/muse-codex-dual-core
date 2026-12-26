# Acceptance Checklist

Use this before a final delivery on a large or high-risk task. Every item is pass, fail, or not applicable with a reason.

## Spec

- The delivered behaviour matches the user's stated goal, item by item.
- Nothing the user asked for was silently dropped, shrunk, or swapped for another approach.
- Edge cases named in the brief are handled or explicitly left open.

## Review

- The full diff from the recorded base commit was read.
- Callers of changed functions were checked.
- Error paths, input boundaries, and cleanup on failure were checked.
- Every Critical or Important finding was fixed and re-reviewed, or adjudicated in the ledger after three fix rounds.
- Suspected bugs were reproduced before being reported as defects.

## Tests

- Test commands were detected, not assumed.
- Tests pass after the final fix round, or the failure is classified as code or environment.
- A bug fix has a test that failed before the fix when the project supports one.
- No test was weakened, skipped, or deleted to make a run pass.

## Safety and permissions

- No money was spent, nothing was sent or posted, nothing was pushed, merged, published, deleted, or cancelled without the user's specific approval for that action.
- Codex ran in workspace-write or read-only sandbox. No bypass flag was used.
- No secret value appears in the brief, the ledger, the code, or the report.

## Delivery

- The deliverable was opened, run, or executed by Muse, not only reported by the implementer.
- The user gets the finished thing first, then a short summary with route, implementer, review verdict, test result, retry count, and open items.
- Blocked or untested parts are named in the delivery message itself.
