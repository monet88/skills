---
name: create-verification-skill
description: "Generate a repo-local E2E verification skill (Launch, Doctor, Drive, Evidence, Cleanup, feature map) that drives the real app like a user. Use when asked to build a test harness or E2E verification skill (tạo bộ test E2E)."
---

# Create a Verification Skill

Build a repo-local skill that drives the real application the way a user does — launching it, exercising core journeys, capturing proof artifacts, and cleaning up safely — written for a cold agent arriving mid-task.

## 1. Interview the Repo First

Inspect the codebase before asking the user:

- **Surface:** web UI, Electron/desktop app, Android app, CLI/TUI, HTTP/SSE service, or library. Pick the primary surface and note secondary ones.
- **Run:** documented start/build command, ports, env vars, seed data, auth, and readiness signal.
- **Drive:** prefer existing project harnesses first (tests, CLI scripts, curl endpoints). Otherwise pick the right local driver on Windows:
  - Web / Electron UI → **Playwright MCP** (live browser snapshots, screenshots, traces)
  - Native Windows desktop UI → **`computer-use`**
  - Android / emulator → **`adb` + MuMu Player / `uiautomator2`** (APK install, activity launch, logcat, `VmRSS`, screenshots)
  - CLI / API / service → **`pwsh` / Python subprocess / `curl.exe`**
- **Observe:** concrete proof artifacts (screenshots, transcripts, JSON responses, DB rows, exit codes, `VmRSS`/VRAM).
- **Isolate:** check whether two instances conflict on ports, profiles, lockfiles (`gpu.lock`), or shared user sessions; if so, document refusal to double-drive.

Fix or report a broken base build before generating — never author a skill against a checkout that cannot start.

## 2. Generate the Repo-Local Skill

Create `.agents/skills/verify-<app>/SKILL.md` (with valid YAML frontmatter: `name: verify-<app>` and a crisp trigger `description`) containing six grounded sections with zero placeholders:

- **Launch:** exact build/start command from a clean state (including migrations/seed) and the real readiness check (usable state, not just an open port).
- **Doctor:** one read-only preflight check answering "is this instance healthy and owned by us?" (process/device reachable, expected build/commit, auth valid).
- **Drive:** concrete commands/selectors from this repo (prefer ARIA/test-id/resource-id/route handles over raw pixel coordinates).
- **Evidence:** where artifacts are written (under `.scratch/verify-<app>/` so `git status` stays clean) and proof rules — exercise the real user path, capture both action and resulting side effects (DB rows, files, SSE events, UI state), and mock only at true external boundaries.
- **Cleanup:** stop only the PID / background task started by this run (`Stop-Process -Id <pid>`, `adb` force-stop of target package, never global `taskkill /IM node.exe` or `python.exe`); clean scratch state while preserving proof artifacts.
- **Helpers:** any bundled helper script is executable directly from `pwsh` with its exact invocation shown; wire its check command into global `verify-ticket --cmd "<helper>"` when running ticket gates.

## 3. Seed the Feature Map

Create `.agents/skills/verify-<app>/features/README.md` plus one file for each of the top 3–5 user-facing journeys. Every feature file uses four H2 sections:

- `## Sub-features`
- `## How to get to it (user POV)`
- `## Driving it with <harness>`
- `## Gotchas`

Never weaken a journey to hide missing preconditions; record failing preconditions under `Gotchas`.

## 4. Prove the Generated Skill End-to-End

Before handing off, execute the generated skill once from scratch: **Launch → Doctor → Drive 1 mapped feature → Capture Evidence → Cleanup**, then verify the evidence artifacts still exist after cleanup. Fix anything that fails and clean up after failed attempts too. Any step proven only on a stand-in (e.g., MuMu emulator instead of physical ARM64 hardware, or local mock instead of live tunnel) must be listed explicitly as unverified on the real target.

## Upstream Sync

- **Upstream:** https://github.com/cursor/plugins/blob/main/pstack/skills/create-verification-skill/SKILL.md (base `af458a9`)
- **Local optimizations to preserve:** Model-invoked (no `disable-model-invocation: true`); targets `.agents/skills/verify-<app>/` instead of `.cursor/skills/`; Windows drivers (Playwright MCP, `computer-use`, `adb`/MuMu, `pwsh`/PID cleanup without `tmux` or global `taskkill`); wires helpers into global `verify-ticket --cmd`.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
