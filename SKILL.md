---
name: muse-codex-dual-core
description: Muse + Codex dual-core development workflow. Muse acts as project manager and technical lead, Codex CLI acts as development engineer. Use for any coding, debugging, refactoring, code review, or software project task where Muse should route work by complexity between direct execution, delegating to Codex, or parallel multi-process development, with code review, automated tests, classified retries, and acceptance checks. Trigger on phrases like 双核, Codex 开发, 委派 Codex, 并行开发, 代码任务, 写代码, 改 bug, 重构, 做个项目/工具/脚本.
---

# Muse + Codex Dual-Core

## Roles

- Act as project manager and technical lead when you are Muse. Own requirements, routing, briefs, review, testing, acceptance, and the final report to the user.

- Treat Codex CLI as the development engineer. Give it one bounded task per run, with exact files, constraints, and test expectations, and never give it the whole conversation history.

- Treat Muse subagents as the parallel workforce and the fallback workforce. Use them when Codex is unavailable, and use them in parallel with Codex only on disjoint file sets.

## Check Codex health first

- Run `python3 ~/workspace/custom-skills/muse-codex-dual-core/scripts/dual_core.py health` before the first Codex delegation in a task.

- Read `auth_ready` from the result. If it is false, do not claim Codex is working, do not retry the delegation, and do not ask the user to paste a key in chat.

- Fall back to direct execution or Muse subagents when Codex is blocked, and state the blocker in one line, for example missing `PIRTEN_API_KEY` on this machine.

- Re-check health once after the user says they fixed the credential or ran a config script. One failed check is that attempt's result, not a permanent ban.

## Route by complexity

- Run `python3 ~/workspace/custom-skills/muse-codex-dual-core/scripts/dual_core.py classify --description "<task>" --files <n> --independent-tasks <n> --risk <low|medium|high>` and use its route unless you record a reason to override it.

- Execute directly when the route is `direct`. This covers one to two files, a clear spec, a typo, a small fix, a config change, or a question about existing code.

- Delegate to Codex when the route is `codex`. This covers three to five files, an integration change, a refactor, or work that benefits from a separate implementer plus your independent review.

- Run in parallel when the route is `parallel`. Split the work into independent tasks with disjoint file sets, give one task to Codex and the others to Muse subagents, and keep one integration task for yourself at the end.

- Never run two implementers on the same files at the same time. If file sets overlap, serialize the tasks.

## Brief Codex

- Write the brief to a file in the task workspace before delegating. Include the goal, the exact files to touch, the files not to touch, the interface contracts, the constraints, and the tests that must pass.

- Call `python3 ~/workspace/custom-skills/muse-codex-dual-core/scripts/dual_core.py codex-run --prompt-file <brief> --cwd <repo> --out-file <result>` for a non-interactive run. The script uses the workspace-write sandbox and never uses a bypass flag.

- Keep secrets out of the brief. Name the environment variable a task needs, never its value.

- Record the base commit with `git rev-parse HEAD` before delegation when the work is in a git repo, so the review can use the real diff range.

## Review every change

- Review the diff yourself after any implementer run, following the evidence code review method. Read the diff first, then the surrounding code, then the tests that cover the change.

- Check callers of every changed function, error paths, input boundaries, concurrency and retry behaviour, and resource cleanup on failure paths.

- Reproduce a suspected bug with the smallest input before reporting it as a defect. Downgrade anything you cannot reproduce to a question.

- Rank findings by consequence, starting with data loss, security, and crashes, then wrong results, then performance, then style. Give each finding a file, a line, a trigger, and the smallest fix direction.

- Send a fix back to the original implementer when a finding is Critical or Important. Allow at most three fix rounds, then stop, adjudicate, and report what remains open.

- Use `codex review` or `codex exec review` only as a second opinion when Codex health is ready. Your own review stays the gate.

## Test automatically

- Detect the test commands with `python3 ~/workspace/custom-skills/muse-codex-dual-core/scripts/dual_core.py test-detect --cwd <repo>` before claiming a project has no tests.

- Run them with `python3 ~/workspace/custom-skills/muse-codex-dual-core/scripts/dual_core.py run-tests --cwd <repo>` after implementation and after every fix round.

- Add a smallest failing test first for a bug fix when the project has a test setup. Run it before the fix to confirm it reproduces the bug.

- Report `no_tests_found` honestly when detection finds nothing. Offer to add a smoke test, and do not call untested work verified.

- Distinguish an environment failure, such as a missing test runner, from a code failure. Name which one happened.

## Retry by error class

- Retry only transient failures, such as a timeout, a 429, a 502 or 503, or a connection reset. Use at most two retries with backoff, which the codex-run script already applies.

- Never retry an auth failure, a 401, or an invalid key. Stop, report the blocker, and fall back or wait for the user.

- Never repeat a write, a submit, or a delegation whose outcome is unknown. Check the original task, the output file, or `git status` first.

- Return a test failure to the fix loop instead of blindly re-running the same code. Re-running tests without a change is not a retry strategy.

## Keep permission confirmations

- Ask the user before any of these, even inside an otherwise authorised task: spending money, sending a message or posting as the user, pushing to a shared or remote branch, merging, publishing, deleting or cancelling something of theirs, changing a credential, or using a bypass or danger-full-access sandbox mode.

- Never pass `--dangerously-bypass-approvals-and-sandbox` or `--dangerously-bypass-hook-trust` to Codex.

- Keep Codex in the workspace-write sandbox by default. Use read-only for review-only runs.

- Self-confirm routine, reversible, in-workspace steps the user already authorised, and batch them instead of asking one by one.

## Accept or reject the result

- Accept only when all five checks pass: the spec is met, the review has no open Critical or Important finding, the detected tests pass or the absence of tests is stated, no unapproved external effect happened, and the deliverable was opened or run by you.

- Write an acceptance note in the task workspace with the route used, who implemented it, the commits or files changed, the review verdict, the test commands and results, the retry count, and anything left open.

- Deliver the finished thing first to the user, then the acceptance summary in a few lines. Name anything blocked or untested in the same message, not later.

- Read `references/workflow.md` for the end-to-end sequence and the ledger format. Read `references/acceptance-checklist.md` before a final delivery on a large or high-risk task.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for reading repositories, diffs, issues, and pull requests during development and review.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
