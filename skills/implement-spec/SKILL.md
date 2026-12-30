---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code."
disable-model-invocation: true
---

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. This means there is always a **frontier** of tickets which are ready to be grabbed.

Delegate all hands-on work, including debugging, to subagents, each started with a fresh context window.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the spec, tickets, research notes, and previous commits. Don't duplicate information already available via pointers.

**Implementer subagents** run sequentially in the main workspace by default. Use background/parallel implementers only when the work is genuinely independent and a worktree is warranted.

## Steps

1. Read the spec and tickets to understand the task graph.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent returns its findings directly in its reply message (and saves optional markdown notes in a directory outside the repo when accessible). This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch. Before branching, inspect `git log main..<branch>` on any supplied feature branch and compare it with the spec: do not silently carry unrelated commits into the integration branch. Prefer a clean integration branch from `origin/main` and cherry-pick only the spec commits; if the owner explicitly chooses to keep pre-existing commits, record that provenance in the PR body and flag it under Merge Danger. If the issue tracker closes work through PRs, or the user asks for one, open a draft PR once the first ticket's work lands on the integration branch (a branch with no commits ahead of main can't open one), marked as closing the spec and tickets.

4. Use a fresh **implementer subagent** for each ticket. Default to running them sequentially on the integration branch in the main workspace (`Workspace: "inherit"`), with no per-ticket worktree or branch. In branch-first mode, keep strictly one implementer active at a time: end your turn with zero tool calls immediately after `invoke_subagent` to wait for its `<SYSTEM_MESSAGE>` reply (never call status/focus tools to "wait"). Only create a git worktree + branch per implementer when strictly required for genuine parallel editing across independent tracks, or when the user explicitly requests worktrees. Each implementer subagent:
   - confirms it is on the integration branch (or, in worktree mode, its worktree branch based on the integration branch) and resets/updates onto it before starting;
   - calls the Skill tool with `tdd` to build the ticket;
   - commits its work: in branch-first mode directly on the integration branch with a clean tree, or in worktree mode merges the integration branch tip into its own branch before reporting done

5. Once an **implementer subagent** replies, verify its work externally before advancing—the producer never marks itself done. Run global `verify-ticket <ticket> --base <base_sha> [--cmd "<gate>"]` (or `verify-ticket --id <issue> --base <base_sha> --owned "<glob>" --cmd "<gate>"` when no local ticket file exists), which persists `state.json` (`accepted` / `repair` / `blocked` / `exhausted`, `verified_head_sha`, `defect_signature`) in `.git/agent-harness/runs/<scope>/<id>/`. On `repair` (exit `1`), feed the structured defect list + diff into a bounded rework subagent (cap 2–3 attempts; stop as `exhausted` on exit `2` if stalled, or `blocked` on exit `3` for external gates). In worktree mode, merge into the integration branch with a **merger subagent** only after `accepted` (exit `0`).

6. If this changes the **frontier** of available tickets, kick off more **implementer subagents** to work on the new tickets. Run them sequentially by default; parallelize only when the tickets edit independent tracks and worktrees are genuinely warranted.

7. Once all tickets are complete, call the Skill tool with `code-review` on the integration branch (require reviewer subagents to return their complete reports directly in their reply messages, not only via scratch files). Fix all issues raised by the code review in a single fresh **implementer subagent** (in the main workspace on the integration branch by default), then re-run the repo check suite and any earlier ticket gates whose `Owned paths` changed so no stale `verified_head_sha` passes silently.

8. If a draft PR exists, rewrite its body (keeping the closing references), comment the code review's reports on it and mark it ready for review. Otherwise, resolve each ticket the way the issue tracker closes work, and report the integration branch.

9. Clean up any **implementer subagent** worktrees created in worktree mode (none in the default branch-first mode).

## Upstream Sync

- **Upstream:** https://github.com/mattpocock/skills/blob/main/skills/engineering/implement-spec/SKILL.md (base `349eb10755`)
- **Local optimizations to preserve:** Branch-first sequential default in main workspace (`Workspace: "inherit"`); Step 5 external `verify-ticket` gate (state in `.git/agent-harness/runs/`, bounded rework, stall stop, `verified_head_sha`); Step 7 return-path revalidation of modified earlier ticket gates after `code-review` fixes.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
