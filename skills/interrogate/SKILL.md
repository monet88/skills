---
name: interrogate
description: "Adversarial review that tries to break a change or design — only findings proven by an executable failing repro survive. Use for adversarial review, stress-testing code, or 'thử bẻ gãy / tìm bug thật'."
---

# Interrogate (Adversarial Proof-Only Review)

Try to break a change, branch, or design. A finding survives **only** when a real run proves it. Report verified findings; do not apply fixes unless asked.

Distinct from `code-review` (Standards + Spec audit) and `ponytail-review` (holistic quality/lean pass): `interrogate` drops every opinion, naming nit, or hypothetical risk and keeps strictly executable failures.

## 1. Frame

- Pin the scope: what the user named, or `git diff --merge-base <base>..HEAD` plus uncommitted changes.
- Restate the intended behavior in 2–3 plain sentences from the user request, commits, and spec/ticket. Ask only if the intent is genuinely ambiguous.

## 2. Attack

Spawn 1–2 fresh adversarial passes (a subagent, and optionally a second `agx` Neon/Carbon pass for high-stakes changes) with the scope, stated intent, and this brief:

> Break this change. Prove every finding with an actual run against the real code: a failing test, minimal repro script, edge-case input, or command output showing wrong behavior. For a design/spec, run a small probe script (e.g., math/boundary/CLI assertion) against the real runtime or assumptions. Place any temporary repro scripts in a scratch directory so the main checkout stays clean. Report each finding with: title, exact command, observed output, and required output per intent. Omit anything you did not execute (no style, naming, or speculative future risks). Zero findings is a valid result.

## 3. Verify Independently

- Re-run every reported repro command locally against the current tree.
- Keep a finding only when the observed output reproduces the failure and actually breaks the stated intent.
- Drop unproven claims and merge findings that share one root cause.

## 4. Output

- **Intent:** 2–3 sentence restatement.
- **Verified Findings:** for each surviving finding — title, exact command, observed output, and how it breaks the intent (or `"No verified findings"` if none survived).
- **Dropped:** count of dropped claims and one-line reason per group.

## Upstream Sync

- **Upstream:** https://github.com/cursor/plugins/blob/main/pstack/skills/interrogate/SKILL.md (base `af458a9`)
- **Local optimizations to preserve:** Model-invoked (no `disable-model-invocation: true`); removed Cursor `arena`/`pstack-models.mdc`/multi-vendor slugs and forced worktrees; runs via fresh subagent or `agx @gw` with scratch repros; description explicitly distinct from `code-review` and `ponytail-review`.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
