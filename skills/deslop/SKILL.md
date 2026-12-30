---
name: deslop
description: "Remove AI-generated code slop and clean up code style on the current branch diff without changing behavior. Use when asked to deslop, clean AI slop, or tidy a branch before committing."
---

# Remove AI Code Slop

Inspect the current branch diff (`git diff --merge-base main..HEAD`, a user-specified base ref, or uncommitted changes) and remove AI-generated slop introduced in the change.

## Focus Areas

- Extra comments that narrate obvious lines or break local file style
- Defensive checks or `try/catch` blocks abnormal for trusted internal code paths
- Type-escape casts (`as any`, `!!`, `# type: ignore`) added only to silence the checker
- Deeply nested control flow that simplifies cleanly with early returns
- Dead helpers, unused parameters, or abstractions added for a single call site
- Patterns inconsistent with the surrounding file and codebase

## Guardrails

- Keep behavior unchanged unless fixing a clear bug.
- Stay strictly within files touched by the branch/change; prefer minimal, focused edits over broad rewrites.
- Re-run the narrowest relevant typecheck or test after cleanup to confirm behavior is intact.
- Keep the final summary concise (1-3 sentences).

## Upstream Sync

- **Upstream:** https://github.com/cursor/plugins/blob/main/cursor-team-kit/skills/deslop/SKILL.md (base `af458a9`)
- **Local optimizations to preserve:** Multi-language type-escape checks (`as any`, `!!`, `# type: ignore`, dead helpers); `git diff --merge-base main..HEAD` scope; mandatory narrow check/test rerun after cleanup; model-invoked.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
