---
name: implement-agx
description: "Implement the result of /to-spec and /to-tickets via agx (@gw Code Mode) instead of host implementer subagents."
disable-model-invocation: true
---

You have been provided a spec and its associated tickets, describing how to implement the spec.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

The tickets are a **task graph** with blocking relationships, producing a **frontier** of ready tickets.

## Execution Model (`agx` + `@gw` Code Mode)

Keep the host agent as a thin coordinator: preflight, task-graph scheduling, `agx_task_start` dispatch, local git/worktree/merge/PR plumbing, and final verification. Execute all hands-on exploration, ticket implementation, debugging, two-axis code review, and review fixes remotely in **Gemini Web via `agx` MCP (`@gw` Code Mode)** — never fall back to implementing tickets directly on host subagents unless the user explicitly approves.

Follow `C:\Users\monet\.gemini\config\rules\agx-gemini-web.md` as the single source of truth for `@gw` endpoints, Code Mode (`PascalCase` native `agy` vs `camelCase` `agy-fast` keys), model routing (`Neon High` for implement/fix/review; `Carbon High` only for deep plan/advisor), concurrency (`<=2`), and `flash_lite` polling (`agx_task_status` only).

- **Fresh context:** Start every exploration, ticket, review axis, and review-fix pass with a fresh `agx_task_start` (omit `conversation`); use `agx_task_reply` only to continue or rework that same task.
- **SSE-drop recovery:** If an `agx` task fails or drops SSE, inspect `git status --short`, `git log -n 2`, and targeted tests locally *before* retrying — an in-flight `@gw` Code Mode command may still finish on disk.
- **Safety gates & bounded loop:** Never auto-approve confirmation cards (`needs_approval`) — surface verbatim `interactive_prompts` to the user and reply only after explicit consent. Persist per-ticket state outside the conversation via `verify-ticket` (stored in `.git/agent-harness/runs/<scope>/<id>/state.json`: `base_sha`, `attempt`, `defect_signature`, `verified_head_sha`, `status`: `accepted` / `repair` / `blocked` / `exhausted`). Cap rework at **2–3 rounds** per ticket, passing the structured defect work-order (`verdict-attempt-<k>.json` + diff) rather than a generic retry prompt; stop immediately as `exhausted` if the same `defect_signature` repeats twice (stalled), or as `blocked` when missing hardware, credentials, or user approval.

## Steps

1. **Preflight.** Confirm the issue tracker is configured. Read `C:\Users\monet\.gemini\config\rules\agx-gemini-web.md` and `agx_task_start.json`. Verify `agx status` is logged in (run `agx sync` if stale; stop and ask user to log in if expired) and resolve live 16-hex `mode_id`s via `agx models` (or `agx_mcp_model`). Verify `@gw` at `http://127.0.0.1:7676/healthz` (`ok == true`, `codeMode == true`); if down, start `Start-ScheduledTask -TaskName "GeminiWorkspace"` and re-check `https://gw.monet.uno/healthz`, stopping to notify the user if it stays down. Define the read-only `agx-relay` subagent.

2. **Map the task graph.** Read the spec and tickets to establish blocking edges and the initial ready frontier.

3. **(Optional) Explore via `agx`.** If tickets need codebase or doc reconnaissance, dispatch a fresh read-only `@gw` task using **1 Code Mode `execute` call** combining `tools.batch_search`, `tools.quick_outline`, and `tools.read_slices` (with `cwd` set to the repo) to map exact files, symbols, line ranges, and test seams. Save its markdown notes **outside the repo root** (e.g. `<repo_parent>/.worktrees/<repo>-notes.md`) so every ticket worker can read it by pointer.

4. **Create the integration branch.** Before branching, inspect `git log main..<branch>` on any supplied feature branch and compare it with the spec: do not silently carry unrelated commits into the integration branch. Prefer a clean integration branch from `origin/main` and cherry-pick only spec commits; if the owner explicitly chooses to keep pre-existing commits, record that provenance in the PR body and flag it under Merge Danger. If the issue tracker closes work through PRs (or the user asks for one), open a draft PR once the first ticket lands on the integration branch in step 6, marked as closing the spec and tickets.

5. **Dispatch frontier tickets to fresh `agx` implementers (sequentially by default).** Default to branch-first: work through the frontier one ticket at a time, directly on `<integration-branch>` in the main workspace (`Workspace: "inherit"`), with no per-ticket worktree or branch. Only when tickets require genuine parallel editing across independent tracks, or the user explicitly requests worktrees, create an isolated worktree **outside the repo root** (e.g. `<repo_parent>/.worktrees/<repo>-t<id>`) on its own `<ticket-branch>` from the current `<integration-branch>` tip (`git worktree add <wt> -b <ticket-branch> <integration-branch>`), with at most `<=2` concurrent runners and only for tickets that edit independent tracks. For each ready ticket:
   - Dispatch a fresh `agx-relay` (`Model: "flash_lite"`) calling `agx_task_start` with a concise `@gw` prompt specifying:
     - **Path/branch fence**: in branch-first mode the target is the repo root and the working branch is `<integration-branch>` (never switch to or touch `main`); in parallel worktree mode the target is `<wt>` and the branch is `<ticket-branch>` (never touch `main` or the main checkout). Pass `cwd: "<target>"` to every `agy-fast` tool, absolute `<target>` paths to file tools, and `Set-Location '<target>'` in `run_command`.
     - **Pointers**: spec, ticket, exploration notes path, `GLOSSARY.md`/ADRs, target files/seams, and exact test/check commands.
     - **Code Mode & TDD**: read `tdd/SKILL.md` if needed; use PascalCase keys for `tools.read_file`/`write_file`/`edit_file`/`run_command` and camelCase for `tools.batch_search`/`apply_edits`/`run_checks`. Build in tight vertical red→green slices at the agreed seams, batching file reads, atomic `tools.apply_edits`, `tools.run_checks`/`tools.run_command`, committing cleanly on the working branch (merging `<integration-branch>` tip into `<ticket-branch>` only in worktree mode) into minimal Code Mode `execute` calls (using `poll_execution` for >45s runs).
     - **Receipt format**: `<=40 lines` reporting commit SHA(s), changed files, verification commands + pass/fail output, and any blockers or open questions.
   - Resolve `needs_approval` via explicit user confirmation and `needs_input` via spec/ticket answers (or user decision) using `agx_task_reply`.

6. **Verify externally and integrate each completed ticket.** The producer never decides it is done: after every ticket reply (or SSE recovery), run local verification outside `@gw` via global `verify-ticket <ticket> --base <base_sha> [--cmd "<gate>"]` (or `verify-ticket --id <issue> --base <base_sha> --owned "<glob>" --cmd "<gate>"` when no local ticket file exists). Advance the frontier only on `accepted` (exit `0`, recording `verified_head_sha`). In branch-first mode accepted commits already sit on `<integration-branch>`; in worktree mode merge `<ticket-branch>` into `<integration-branch>` only after verification passes (for a non-trivial merge conflict, dispatch a focused `@gw` task in `<wt>` to merge `<integration-branch>` into `<ticket-branch>` and re-verify before merging back). Open the draft PR once the first ticket lands on `<integration-branch>` if required.

7. **Advance the frontier.** Recompute unblocked tickets after each ticket lands on `<integration-branch>` and dispatch newly ready tickets. Run them sequentially in the default branch-first mode; use parallel slots (`<=2` live Carbon/Neon) only in genuine worktree mode until every ticket is on the integration branch.

8. **Integration check, two-axis `agx` code review, and fix pass.** Run the repo's full check/test suite on `<integration-branch>` so review inspects a green build. Then run a two-axis read-only review over `git diff --merge-base <base>..HEAD` using fresh parallel `@gw` tasks matching `code-review` (**Axis 1: Standards** — repo standards + Fowler smell baseline from `code-review/SKILL.md`; **Axis 2: Spec** — missing requirements, scope creep, wrong behavior, quoting spec lines). Run each axis via **1–2 Code Mode `execute` calls** reading the diff and changed files directly (`Promise.all` on `tools.read_file`); shard into batches (`<=2` concurrent) only for massive diffs. Present `## Standards` and `## Spec` side by side without merging or reranking, then fix all verified issues in a single fresh `@gw` implementer pass (directly on `<integration-branch>` in the main workspace by default; only use a fresh worktree off `<integration-branch>` in genuine parallel mode and merge back), re-run the repo check suite and any earlier ticket gates whose `Owned paths` were modified (preventing stale `verified_head_sha` approvals) until green.

9. **Publish and clean up.** If a draft PR exists, rewrite its body (preserving closing references), comment the two-axis code review reports on it, and mark it ready for review. Otherwise resolve each ticket the way the issue tracker closes work and report the integration branch. Remove any temporary implementer worktrees created in worktree mode (`git worktree remove` + `git worktree prune`; none in the default branch-first mode), clean temporary scratch notes, and verify `git worktree list` shows only the main checkout.

## Upstream Sync

- **Upstream:** Derived from https://github.com/mattpocock/skills/blob/main/skills/engineering/implement-spec/SKILL.md (base `349eb10755`)
- **Local optimizations to preserve:** Remote execution via `agx` (`@gw` Code Mode, `Neon High` / `Carbon High`), `flash_lite` polling, SSE-drop recovery, branch-first default, external local `verify-ticket` gate outside `@gw`, structured defect rework with stall/blocked stops, and post-review return-path revalidation.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
