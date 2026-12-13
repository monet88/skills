---
name: go-skill-selector
description: "Before any Go work (new tool, module, feature, or file in go), pick and install matching samber/cc-skills-golang skills at project scope. Triggers on: making a tool in go, new go project/module, go task starting, decide go skills, install go skills"
---

# Go skill selector

Before starting any Go work in any repo (new tool, new module, new feature, new file), pick the right `samber/cc-skills-golang` skills for the task and install the missing ones at project scope. Do this once per task, before writing code.

## Steps

1. **Restate the task** in one line: what is being built, in what domain (CLI / web service / gRPC / DB / concurrent pipeline / library, etc.).
2. **List the catalog** — the source of truth, never cache it:

   ```
   npx -y skills add samber/cc-skills-golang --list
   ```

3. **Match**: read each skill's description against the task line. Select a skill when its triggers overlap the task's domain, the libraries involved, or the problems expected. When the repo already has installed Go skills, treat those as the base set (they reflect its stack); otherwise start from the common defaults `golang-how-to`, `golang-error-handling`, `golang-concurrency`, `golang-safety`, `golang-testing`, `golang-code-style`, `golang-naming`, `golang-lint`. Library-specific skills (`golang-samber-*`, `golang-spf13-*`, `golang-uber-*`, `golang-grpc`, `golang-graphql`, `golang-swagger`, `golang-database`) only when the task touches that library. Add `golang-cli` when the task builds or modifies a CLI (cobra/viper/urfave/cli → also the matching `golang-spf13-*`).
   - **Porting to Go** (`Facta-Dev/beautiful-go`): add `go-port` only when porting code from C/C++/Python/Rust/Java/JS/TS into Go (always pass `--skill "go-port"` explicitly; skip `go-best-practices` and the 19 General `<app>` skills in that repo only when samber's style and lint skills — golang-code-style, golang-naming, golang-lint — are installed or selected to substitute for it; otherwise install the upstream pair `go-port` + `go-best-practices`). Exception: if the repo shows the facta sign (`go.mod` + `internal/features/` + `.golangci.yml` with depguard rules), add `go-best-practices` too (and `go-review` for review tasks).
4. **Check installed**: `npx -y skills ls`. Skip already-installed matches.
5. **Install the rest project-level** — space-separated per repo, or one skill per call (comma-separated `-s "a,b,c"` fails with `SKILLS_NO_MATCHING_SKILLS`). Before running the `-y` install (which auto-proceeds past a security-audit FAIL, exit 0), pre-check each candidate skill's security audit at `skills.sh/<owner>/<repo>/<skill>/security` (or inspect the audit table without `-y`). Abort and require explicit user approval before installing any skill with a CRITICAL or FAIL finding; never pass `--bypass-audit` silently:

   ```
   npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
   ```

6. **After edits, run and pass all configured gates** before declaring the task done, and report results per gate: `gofmt -l .` (must return empty output), `go vet ./...`, `golangci-lint run` (when a project `.golangci.yml` is configured; if none is configured, report "not configured: golangci-lint" rather than claiming clean), `go test ./...`.
7. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, all configured gates pass (empty `gofmt -l .` output and exit 0, or "not configured: <gate>"), and you report the final list with a one-line why for each.

`samber/cc-skills-golang`'s `golang-how-to` is the set's own orchestrator: once installed it re-routes follow-up Go tasks to further skills in the set, so later tasks may only need a `skills ls` check instead of a full re-selection.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
