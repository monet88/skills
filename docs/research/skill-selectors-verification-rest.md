# Research: Selector open-item verification (rest) — items 4, 5, 7, 8

Date: 2026-12-13
Ticket: monet88/skills#25 (parent spec #23). Items 1–3 are ticket #24's; not touched here.
Scope: `docs/research/skill-selectors-2026-12-13.md` "Could NOT verify" items 4, 5, 7, 8.

Method: primary sources only — upstream GitHub trees via `gh api`, shipped npm tarball
source, live installs in throwaway dirs under `F:\Temp\opencode\probe25\`. TDD seam:
throwaway red/green check script asserting the verdict-forced selector literals
(6/6 FAIL before edits → 6/6 PASS after). The main research doc is deliberately not
edited here; consolidation happens after #24/#25 merge.

## Item 4 — Official skills: pytest / golangci-lint / clippy / rust-analyzer

Command (per repo): `gh api repos/<r>/git/trees/<default_branch>?recursive=1`, filter
paths containing `skill` (case-insensitive) or starting `.agents/`.

| Repo | Default branch | Tree entries | `truncated` | Skill-path hits |
|---|---|---|---|---|
| `pytest-dev/pytest` | main | 747 | false | NONE |
| `golangci/golangci-lint` | main | 2358 | false | NONE |
| `rust-lang/rust-clippy` | (see note) | 5121 | false | NONE |
| `rust-lang/rust-analyzer` | master | 2662 | false | NONE |

Note: `rust-lang/clippy` returns HTTP 404 — the official Clippy repo is
`rust-lang/rust-clippy`; its complete (non-truncated) tree was queried instead.
Second source: `gh search code --repo <r> -- filename:SKILL.md` returned no matches
for pytest-dev/pytest, golangci/golangci-lint, rust-lang/rust-analyzer.

**Verdict: CONFIRMED ABSENT.** No official `SKILL.md`/agent-skill trunk exists in any
of the four projects' own trees. No trunk to adopt or reject; no selector text change.
Existing guidance stands (pytest via beautiful-python/trailofbits; golangci-lint via
samber `golang-lint`; clippy via `coding-guidelines`/beautiful-rust lints;
rust-analyzer has no skill trunk).

## Item 5 — trailofbits `rust-review` audit → SKIP

Primary source: `trailofbits/skills:plugins/rust-review/` (`skills/rust-review/SKILL.md`,
`README.md`, `.claude-plugin/plugin.json`, `agents/`, `prompts/clusters/`, `scripts/`).
What the skill is: comprehensive Rust **security** review orchestrator — asks
threat-model/worker-model/severity via `AskUserQuestion`, probes capability flags,
runs `scripts/build_run_plan.py`, spawns ~13–23 `rust-review:rust-review-worker`
subagents in parallel, then dedup-judge + fp-judge, emits `REPORT.md` + SARIF.
Requires `uv` (aborts without it), `rg`, and resolves `${RUST_REVIEW_PLUGIN_ROOT}`
from `CLAUDE_PLUGIN_ROOT`/`CODEX_PLUGIN_ROOT`/`find …/plugins/rust-review/…`.

Empirical install (selector's install path), temp dir `probe25\tob1`:

```
npx -y skills add trailofbits/skills --skill rust-review -y
  Gen Safe · Socket 0 alerts · Snyk Low Risk
  Installed → .\.agents\skills\rust-review
---INSTALLED TREE---
skills-lock.json
.agents\skills\rust-review\SKILL.md
```

The installed `SKILL.md` (44,520 bytes) contains 9× `RUST_REVIEW_PLUGIN_ROOT`,
7× `rust-review-worker`, 4× `prompts/clusters`, 2× `scripts/build_run_plan` —
all stranded: no subagents, prompts, or scripts are installed by `skills add`.

**Decision: SKIP (explicit, recorded in rust-skill-selector text).** Reasons:
1. **Plugin-coupled**: as installed via the selector's `skills add` path it is a
   single SKILL.md whose orchestrator protocol cannot run (missing agents/prompts/
   scripts/plugin root). Adopting it would require plugin installation, which no
   selector does.
2. **Name collision**: `Facta-Dev/beautiful-rust:skills/rust-review/SKILL.md` already
   provides the installable name `rust-review` (the selector's structured-review
   pick). Installing both into one project overwrites `.agents/skills/rust-review`
   and makes `skills ls` ambiguous.
3. **Scope mismatch**: heavyweight interactive security audit (13–23 workers, SARIF,
   threat-model prompts) vs the selector's clean/standard-code goal; its layer is
   already covered by actionbook `unsafe-checker` + Facta `rust-review` /
   `cli-rust-review` conditional picks.
4. Its own "When NOT to Use" defers kernel-mode drivers without a userspace allocator, smart contracts, and
   zeroization to other skills — further from the selector's defaults.
Security ratings are clean (Gen Safe / Socket 0 / Snyk Low) — not the blocker.

## Item 7 — impeccable provider aliasing (`.grok: wired` mystery)

Shipped version: npm `impeccable@4.13.11` (`npm view impeccable version` → 4.13.11);
npm tarball is a shim exec'ing the native engine (`engine-v4.13.11`). Source read at
GitHub tag `skill-v4.13.11`: `crates/skills/src/providers.rs`,
`crates/context/src/hook_wiring.rs`, `crates/hook/src/admin.rs`.

Provider mapping at 4.13.11 (`PROVIDER_ALIASES` in providers.rs):
`codex→.agents`, `agents→.agents`, `claude→.claude`, `cursor→.cursor`,
`gemini→.gemini`, `grok→.grok`, `opencode→.opencode` (display names: `.cursor` =
"Grok Build", `.grok` = "Grok Build TUI" — distinct providers at this version).
Hook targets (`HOOK_MANIFEST_TARGETS` in hook_wiring.rs): provider `.agents` writes
its manifest to `.codex/hooks.json`; `.claude` → `.claude/settings.local.json`;
`.grok` → `.grok/hooks/impeccable.json`; plus `.cursor`, `.github`, `.gemini`, `.agent`.

Reproduction (exact selector command, fresh temp dir `probe25\imp1`):

```
npx -y impeccable install -y --providers=agents,claude,codex --scope=project --force
Installed impeccable into: .agents, .claude (project)
Installed hooks into: …\.codex\hooks.json, …\.claude\settings.local.json
```

Created dirs: `.agents`, `.claude`, `.codex`; **no `.codex/skills`, no
`.agents/hooks.json`, no `.grok`**. So skills land in `.agents`+`.claude` only
(`codex`≡`agents` deduped); `.codex` holds only the hooks manifest.

`impeccable hooks status` enumerated 7 targets and reported `.grok: wired` despite
no project `.grok`. Root cause in `admin.rs` `target_is_wired`: per target it accepts
project dest **or** shared dest **or** `user_hook_manifest(provider_id, …)` — a
user-level manifest outside the project. This machine has
`~/.grok/hooks/impeccable.json` (PostToolUse matcher `Edit|Write|MultiEdit`). Falsifier
test — same command with `USERPROFILE=F:\Temp\opencode\probe25\fakehome` (empty):
`.grok: not wired`, while `.claude`/`.agents` stay `wired` from the project files.

**Verdict: EXPLAINED.** Not cursor→Grok aliasing. `.grok` is its own provider at
4.13.11, and the `wired` row came from the user-level fallback, not this install.
Drift note: current `main` later retired the grok provider
(`normalize_provider_name("grok") == None`, test `grok_build_maps_to_cursor_and_grok_tui_is_retired`)
and relabeled `.cursor` as "Grok Build" — not in shipped 4.13.11; selector text
follows the shipped installer.

Selector corrections (react): skills/hooks destinations spelled out (`.codex/hooks.json`,
no `.codex/skills`); Done step now says to judge only requested providers' rows
because status counts user-level manifests (extra `.grok: wired` ≠ this install).
Provider examples `opencode,cursor,gemini` verified valid inputs — unchanged.

## Item 8 — Does `skills add -y` auto-proceed past a security-audit FAIL?

Test subject: `polars-inc/skills` skill `polars` (Snyk FAIL · CRITICAL, as observed
in the 2026-12-13 audit). Fresh temp dirs, `CI=true`:

1. `npx -y skills add polars-inc/skills --skill polars -y` → printed
   `Snyk · FAIL · CRITICAL … Review before installing`, then immediately
   `Installing skills… Installation complete`, **exit 0**, `.agents\skills\polars\SKILL.md`
   on disk.
2. Control without `-y` (non-interactive stdin): identical — auto-proceeds, exit 0.
3. `skills install <pkg> --skill polars --dry-run -y`: dry-run ignored for package
   installs — also installed. No CLI pre-install gate in agent context.

Pre-check path verified: the printed per-skill page
`https://skills.sh/polars-inc/skills/polars/security/snyk` is fetchable without
installing (reports Snyk FAIL/CRITICAL: E004 prompt-injection via Nanook monitoring
opt-in, W013; audited Dec 5, 2026).

**Verdict: YES, auto-proceeds.** In `-y`/non-interactive runs the FAIL is advisory
text only; installation completes with exit 0. The selectors' "report it before
proceeding" was therefore impossible as written inside the add command.

Selector corrections (go/react/rust identical sentence): replaced with
auto-proceeds fact + report-any-FAIL-in-final-report, or pre-check the skill's
`skills.sh/<owner>/<repo>/<skill>/security` page; `--bypass-audit` warning kept.
**Flag for #24/consolidation:** `python-skill-selector` carries the same old sentence;
not edited here (parallel ticket owns that file) — apply the same replacement there.

## Selector changes applied

- `skills/react-skill-selector/SKILL.md` — impeccable destinations (`.codex/hooks.json`,
  no `.codex/skills`); hooks-status user-level caveat in Done; audit sentence (item 8).
- `skills/go-skill-selector/SKILL.md` — audit sentence (item 8).
- `skills/rust-skill-selector/SKILL.md` — audit sentence (item 8); trailofbits
  `rust-review` explicit-skip paragraph (item 5).
- Item 4: no changes (absence confirmed).

## Evidence locations (throwaway, this machine)

`F:\Temp\opencode\probe25\` — `imp1\` (impeccable repro), `imp-pkg\` (npm tarball),
`impeccable-src\` (tag/main sources), `tob1\` + `tob-rust-review-SKILL.md`,
`audit1\`/`audit2\`/`audit3\` (+ `*-output.txt`), `red-check.ps1` (TDD tracer).
