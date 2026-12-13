# E2E smoke: selectors followed in throwaway projects (spec #23, ticket #27)

Date: 2026-12-13
Scope: `docs/research/skill-selectors-2026-12-13.md` follow-up — prove each of the
four selectors (`go` / `python` / `react` / `rust`) works **as written** when an
agent follows it end-to-end in a fresh project: restate → (verify catalog) →
select → `skills ls` check → project-level install → small representative change
→ selector-prescribed post-edit gates. One pass per ecosystem in isolated temp
dirs under `F:\Temp\opencode\smoke27\` (the temp-directory isolation pattern of
`tests/acceptance.test.mjs`). This is a one-time verification activity; no
committed automated test, per ticket #27 / spec #23. Consolidation into the main
research doc is ticket #28 — this file is deliberately separate.

Selectors followed at integration tip `50ae9eb` (#24/#25 merged). During the
smoke, #26 merged (`0426ddc`) and fast-forwarded into this branch; its one-line
Python audit-sentence correction (item 8, same sentence as go/react/rust) is the
overlap: the Python pass below ran against the pre-#26 Step 5 wording. No FAIL
occurred during the Python installs, so the wording difference had no practical
effect on the pass. Left untouched here, as instructed.

Tools on this machine: `go 1.27.0`, `golangci-lint v1.64.8` (built with go1.25.5),
Python 3.13.12, `uv 0.12.18`, Node v24.22.3 / npm 11.21.2, `cargo 1.100.1`.
All four toolchains present; nothing was faked. Raw logs: `F:\Temp\opencode\smoke27\logs\`
(not committed).

## Go — PASS (golangci-lint binary runnable in #29 rerun; project gate not configured)

- **Restate:** small stdlib-only Go CLI greeting tool (`-name` flag, exit 2 on blank name).
- **Catalog (Step 2):** `npx -y skills add samber/cc-skills-golang --list` → exit 0, 46 skills.
- **Selection (Step 3):** common defaults (no Go skills pre-installed) +
  `golang-cli` (CLI task): `golang-how-to`, `golang-error-handling`, `golang-concurrency`,
  `golang-safety`, `golang-testing`, `golang-code-style`, `golang-naming`, `golang-lint`,
  `golang-cli`. No `golang-spf13-*`: task uses stdlib `flag`, not cobra/viper/urfave-cli.
  All 9 names present in live catalog.
- **Installed check (Step 4):** `npx -y skills ls` → "No project skills found."
- **Install (Step 5):**
  `npx -y skills add samber/cc-skills-golang --skill "golang-how-to" … "golang-cli" -y` → exit 0, `Installed 9 skills`.
  Audit output included one warning to report per selector text:
  `golang-how-to · Socket · WARN · CRITICAL` ("Review before installing") — installer
  auto-proceeded, exit 0, no `--bypass-audit` passed.
- **Project-scope proof (Step 7):** `npx -y skills ls` lists all 9 under Project Skills,
  `Source: samber/cc-skills-golang`.
- **Change:** `greet.go` (`Greeting` func, sentinel-style error), `main.go` (flag + exit 2),
  `greet_test.go` (2 tests), `go.mod`.
- **Gates (Step 6):**
  - `gofmt -l .` → no output, exit 0.
  - `go vet ./...` → exit 0.
  - `golangci-lint run` → **exit 3, could not run**: first with `go 1.27` directive —
    `the Go language version (go1.25) used to build golangci-lint is lower than the targeted Go version (1.27)`;
    after lowering the directive to `go 1.25` — `could not load export data: internal error in importing "internal/goarch", export data version 4 is greater than maximum supported version 2`.
    Local `golangci-lint v1.64.8` (built go1.25.5) is incompatible with the go1.27 toolchain.
    Reported as gate-not-run, not clean — per selector's own honesty rule.
    (#29 rerun below demonstrates this gate PASS with `GOTOOLCHAIN=go1.25.5`.)
  - `go test ./...` → `ok smoke/greet`, exit 0. `go run . -name world` → `hello, world`.
- **Verdict:** Selector followable as written end-to-end. The only red gate is a local
  binary/toolchain version mismatch, not a selector defect; no selector correction forced.
  Superseded by the #29 addendum: the lint gate is now demonstrated PASS.

## Python — PASS

- **Restate:** greenfield Python package `smoke-greet` (stdlib-only greeting function), uv tooling, Ruff gates; no pre-existing `pyproject.toml`/lockfile cues.
- **Step 2 (bundled-first):** at selection time no `.venv`/installed packages → scan N/A, correctly skipped. After `uv add --dev`, re-ran `uvx library-skills scan --json` → `"skills": []`, no warnings: nothing bundled to install, GitHub path stands.
- **Step 2b (verify trunk names live):** `--list` on all three trunks, exit 0 each;
  `python-best-practices`, `python-review`, `uv`, `ruff`, `modern-python` all present.
- **Selection (Step 3):** `Facta-Dev/beautiful-python`: `python-best-practices` + `python-review`
  (clean-code base); `astral-sh/agent-plugins`: `uv` (greenfield) + `ruff` (greenfield);
  `trailofbits/skills`: `modern-python` (creating a new project). Skipped: `ty` (repo not
  configured with `ty`; selector forbids a second checker), `pydantic`/`fastapi` family/
  `django-*`/`polars` (task uses none), `secret-serialization` (no credential fields),
  `designing-python-apis` (not a reusable SDK API design task).
- **Installed check (Step 4):** "No project skills found."
- **Install (Step 5):** three space-separated calls (one per repo), all exit 0,
  `Installed 2 / 2 / 1 skills`. No audit FAIL/WARN lines in any of the three outputs.
- **Project-scope proof:** `npx -y skills ls` lists all 5 under Project Skills with correct sources.
- **Change:** `uv init --bare`, `uv add --dev ruff pytest`, `smoke_greet/__init__.py`
  (`greeting()` raising `ValueError` on blank), `tests/test_greet.py` (2 tests),
  `[tool.ruff] extend-exclude = [".agents"]` per selector note (beautiful-python
  bundles intentionally buggy `evals/*.py` fixtures under `.agents`).
- **Gates (Step 6, repo-configured checkers only):**
  - `uv run ruff check smoke_greet tests` → `All checks passed!`, exit 0.
  - `uv run ruff format --check smoke_greet tests` → `2 files already formatted`, exit 0.
  - Type checker → **not configured**: no `ty`/`mypy`/`pyright` in pyproject; selector
    forbids adding a second checker, so none was added and none is claimed clean.
  - `uv run python -m pytest -q` → `2 passed`, exit 0.
- **Verdict:** Selector followable as written; every step (including the Step 2
  `.venv` precondition and the `.agents` Ruff exclusion note) behaved as described.
  Overlap with #26: Step 5 audit sentence differed at run time (see header); no FAIL
  occurred, pass unaffected.

## React — PASS (audit FAIL auto-proceed reproduced live)

- **Restate:** change `Button` component API — add `tone` prop (`neutral | primary`)
  driving the class variant. Component-logic layer, non-Next app, no visual redesign in scope.
- **Selection (Step 2):** `vercel-labs/agent-skills`: `vercel-react-best-practices` +
  `vercel-composition-patterns` (default base); `millionco/react-doctor`: `react-doctor`
  (default for any real React work). Skipped with reasons: Next.js trunk (non-Next repo);
  `impeccable` + `antislop` (no visual-UI task — selection bar: when in doubt, skip).
- **Installed check (Step 3):** "No project skills found."
- **Install (Step 4):** two space-separated calls, both exit 0. Audit evidence worth reporting
  per selector text — for `react-doctor` the installer printed:
  `react-doctor · Gen Agent Trust Hub · WARN · MEDIUM · COMMAND EXECUTION`,
  `react-doctor · Snyk · FAIL · CRITICAL`, `Risk: CRITICAL · 2 issues`,
  then auto-proceeded and installed it (exit 0, no `--bypass-audit`). This is the
  #25 item-8 behavior reproduced in a real selector pass.
- **Project-scope proof (Step 5):** `npx -y skills ls` lists all 3 under Project Skills.
  `impeccable` not selected, so the hooks-status check is N/A.
- **Change:** minimal Vite + React 19 + TS scaffold committed as base, then
  `tone?: ButtonTone` prop (default `"neutral"`, `btn-${tone}` class) in `src/Button.tsx`,
  usage updated in `src/App.tsx`.
- **Gate (Step 2 diagnostics):** `npx -y react-doctor@latest --verbose --scope changed` →
  exit 0, `Scanned 2 files`, `Score: 100 / 100`, `No issues found!` Extra sanity (not
  selector-prescribed, labeled as such): `npm run build` (tsc + vite) → exit 0.
- **Verdict:** Selector followable as written; prescribed gate ran green on the changed
  files. The auto-proceed-past-FAIL instruction proved necessary in this very pass.

## Rust — PASS

- **Restate:** small stdlib-only Rust CLI greeting crate (positional name arg, exit 2 on blank).
- **Catalog (Step 2):** `npx -y skills add actionbook/rust-skills --list` → exit 0;
  all 9 selected names present live.
- **Selection (Step 3):** common defaults (none pre-installed) + `domain-cli` (CLI domain):
  `m01-ownership`, `m03-mutability`, `m04-zero-cost`, `m06-error-handling`,
  `m07-concurrency`, `m15-anti-pattern`, `unsafe-checker`, `coding-guidelines`, `domain-cli`.
  Skipped deliberately per selector text: `rust-router` (not default),
  trailofbits `rust-review` (plugin-coupled, name collision), `beautiful-rust`/
  `beautiful-cli-rust` trunks (no porting/review task in scope; actionbook defaults cover it).
- **Installed check (Step 4):** "No project skills found."
- **Install (Step 5):** `npx -y skills add actionbook/rust-skills --skill "m01-ownership" … "domain-cli" -y` → exit 0, `Installed 9 skills`, no audit FAIL/WARN lines.
  Setup slip, recorded honestly: first install ran in the parent temp dir and
  `cargo new smoke-greet` then created a crate subdirectory, where `skills ls` correctly
  showed no project skills. Re-ran the same install command at the crate root;
  `skills ls` there lists all 9 under Project Skills (`Source: actionbook/rust-skills`).
  Selector install instruction itself never failed — the slip was in smoke setup.
- **Change:** `src/main.rs` — `greeting()` returning `Result<String, String>`, `main` with
  `ExitCode`, 2 unit tests.
- **Gates (Step 6):**
  - `cargo fmt --all -- --check` → exit 0 (after one `cargo fmt --all` apply).
  - `cargo clippy --all-targets --all-features -- -D warnings` → exit 0.
  - `cargo test` → `2 passed; 0 failed`, exit 0.
- **Verdict:** Selector followable as written end-to-end; all three prescribed gates green.

## Selector corrections forced by this smoke

None. No selector instruction failed, misled, or could not be followed as written:

- Go `golangci-lint` gate failure is a local binary/toolchain mismatch
  (v1.64.8/go1.25.5 vs go1.27), reported honestly per the selector's existing
  "don't claim clean" rule — the instruction is followable; the environment's
  linter is stale. Re-check on a machine where golangci-lint matches the toolchain.
- React pass reproduced the known auto-proceed-past-FAIL behavior; selector text
  (post-#25) already describes it correctly.
- Python Step 5 audit-sentence wording was corrected by #26 in parallel (merged
  `0426ddc`, fast-forwarded here); left to that ticket per instructions, noted above.
- Rust parent-dir install was a smoke setup slip (crate in subdirectory), corrected
  by reinstalling at the crate root — not a selector text defect.

## Summary

| Ecosystem | Selection | Project-scope install proof | Change | Prescribed gates | Verdict |
|---|---|---|---|---|---|
| Go | defaults + `golang-cli` (9) | `skills ls`: 9/9 | CLI greeting tool + tests | gofmt ✓, vet ✓, test ✓, `not configured: golangci-lint` (no `.golangci.yml`; binary runnable in #29 rerun) | PASS |
| Python | facta pair + `uv`/`ruff` + `modern-python` (5) | `skills ls`: 5/5 | package + tests | ruff check ✓, ruff format ✓, pytest ✓, type checker not configured | PASS |
| React | vercel pair + `react-doctor` (3) | `skills ls`: 3/3 | `tone` prop on Button | react-doctor 100/100 ✓ | PASS |
| Rust | defaults + `domain-cli` (9) | `skills ls`: 9/9 (at crate root) | CLI crate + tests | fmt ✓, clippy ✓, test ✓ | PASS |

Every selector's Done criterion (`skills ls` shows selected skills under Project
Skills + per-gate honest reporting) was satisfiable exactly as written in all four
fresh projects.

## Addendum (#29 reruns, 2026-12-13): Go lint gate + Python final-wording pass

Follow-up to the code-review findings on spec #23. Both reruns in fresh temp
projects under `F:\Temp\opencode\smoke29-*` (not committed).

**Go — `golangci-lint` binary verified runnable (project gate still `not configured`).** The #27 block was purely a
toolchain mismatch: local `golangci-lint v1.64.8` is built with go1.25.5 while
the default toolchain is go1.27.0. Rerun: minimal stdlib greeting project
(`go.mod` directive `go 1.25.0`) with `GOTOOLCHAIN=go1.25.5` (downloads/uses
the toolchain matching the linter binary). Results: `go version` → go1.25.5;
`gofmt -l .` empty output; `go vet ./...` exit 0; `go test ./...` → `ok smoke/greet`,
exit 0; `golangci-lint run ./...` → **exit 0, no findings** under default linters.
Because no project `.golangci.yml` was configured in the throwaway repo, the
project-configured `golangci-lint` gate is still reported as `not configured: golangci-lint`
per `go-skill-selector` Step 6/7.

**Python — minimal smoke rerun following the FINAL selector text** (post-#26
audit wording, which the #27 Python pass predated). Greenfield stdlib
greeting package `smoke-greet` in `F:\Temp\opencode\smoke29-python`: selection
per final text (`Facta-Dev/beautiful-python`: `python-best-practices` +
`python-review`; `astral-sh/agent-plugins`: `uv` + `ruff`;
`trailofbits/skills`: `modern-python`), project-level installs all exit 0
(2/2/1 skills; audit tables showed Safe/Low with no FAIL lines, so the final
Step-5 "report any FAIL / never `--bypass-audit` silently" wording required
no action). `skills ls` lists all 5 under Project Skills with correct
sources. Change: `src/smoke_greet/__init__.py` + tests, dev deps via uv,
`[tool.ruff] extend-exclude = [".agents"]` per selector note. Gates:
`uv run ruff check` → `All checks passed!`; `uv run ruff format --check` →
`2 files already formatted` (after one `ruff format` apply fixing CRLF
introduced by the setup script); `uv run python -m pytest -q` → `2 passed`.
Verdict: PASS under the final wording; no selector correction forced.
