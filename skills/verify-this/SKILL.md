---
name: verify-this
description: "Verify a claim with fresh local evidence: restate it falsifiably, capture baseline and treatment, compare artifacts, and return VERIFIED, NOT VERIFIED, or INCONCLUSIVE. Use when asked to verify, prove a fix works, check real behavior, or measure before/after impact."
---

# Verify This

Verification is not a recap. It proves or disproves a specific claim with repeatable evidence.

## When To Use

- The user asks "verify this", "prove it works", "did this fix it", "check xem", or "show me the evidence".
- A bug fix needs a before/after repro.
- A UI, CLI, API, Android/emulator, performance, or memory claim needs real measurement.
- A unit test passes but the user-visible behavior still needs confirmation.

Do not use this for vague claims like "the code is cleaner". Ask for a measurable claim first.

## Workflow

1. Restate the claim in falsifiable form: condition, metric, and threshold.
2. Pick the smallest local surface that can disprove it.
3. Capture a baseline from the old state: merge base, parent commit, failing branch, or current broken repro.
4. Capture treatment from the changed state with the same command, data, warmup, and environment.
5. Compare raw artifacts: numbers, screenshots, terminal transcripts, HTTP responses, profiles, heap/RSS snapshots, or test output.
6. Return exactly one verdict: `VERIFIED`, `NOT VERIFIED`, or `INCONCLUSIVE`.

## Local Surfaces

- Code behavior: focused unit/integration tests or a minimal repro script.
- CLI/TUI behavior: shell transcript, exit codes, and captured stdout/stderr.
- Web/Desktop UI behavior: Playwright MCP snapshots/screenshots/traces or desktop `computer-use` screenshots.
- Android behavior: `adb` commands, MuMu Player / emulator screenshots, `uiautomator2` dumps, or `VmRSS`/logcat captures.
- API behavior: local HTTP/SSE/RPC request and response diff.
- Performance: same-machine baseline/treatment timings or CPU profiles.
- Memory: heap or `VmRSS` snapshots before and after the suspected operation.

## Artifact Layout

When safe to write artifacts, store them in a scratch directory (never leave untracked test clutter in the repo):

```text
<scratch>/verify-this/<claim-slug>/
├── claim.md
├── timeline.md
├── baseline/
├── treatment/
├── diff/
└── verdict.md
```

If artifacts may contain sensitive code, prompts, screenshots, HTTP bodies, or heap data, keep only the minimal inline evidence unless the user agrees to disk storage.

## Verdict Rules

- `VERIFIED`: baseline and treatment differ in the predicted direction, by the claimed threshold, with no obvious confound.
- `NOT VERIFIED`: the behavior is unchanged, moves the wrong way, or misses the threshold.
- `INCONCLUSIVE`: no valid baseline, noisy signal, failed measurement, or an environment difference invalidates the comparison.

## Output

Use this shape:

```text
VERIFIED | NOT VERIFIED | INCONCLUSIVE
Claim: <falsifiable claim>

Evidence:
<metric/artifact>: baseline=<...>, treatment=<...>, delta=<...>, threshold=<...>

Reasoning:
<one tight paragraph naming the evidence and any confounds>
```

Do not soften a negative result. A clear `NOT VERIFIED` is useful.

## Upstream Sync

- **Upstream:** https://github.com/cursor/plugins/blob/main/cursor-team-kit/skills/verify-this/SKILL.md (base `af458a9`)
- **Local optimizations to preserve:** Windows/multi-host surfaces (Playwright MCP, `computer-use`, `adb` / MuMu Player / `uiautomator2`, `VmRSS`, shell transcript); `<scratch>/verify-this/` instead of `/tmp/`; model-invoked with EN+VN triggers.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
