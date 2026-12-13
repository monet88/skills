# Research: Audit 4 skill selectors (Go / Python / React / Rust)

Date: 2026-12-13
Scope: `skills/go-skill-selector`, `skills/python-skill-selector`, `skills/react-skill-selector`, `skills/rust-skill-selector`
Goal (user): "are the selectors already optimal? Make the agent always write clean, standard code."

Method: every upstream repo/name verified live on 2026-12-13 against primary sources —
GitHub repo trees, raw `SKILL.md` frontmatter, live `npx skills add <repo> --list`
discovery for all 20 cited repos, live CLI `--help`/`install` runs in a temp dir.
No claim below relies on a secondary summary.

## Verdict (pre-edit baseline)

| Selector | Verdict | Severity | One-line reason |
|---|---|---|---|
| `go-skill-selector` | Needs-fix | MEDIUM | All names correct, best structure (live `--list`, orchestrator note); `golang-lint` missing from defaults, `go-port` pairing broken vs upstream, no quality gate in Done |
| `python-skill-selector` | Needs-fix | MEDIUM-HIGH | All names correct (incl. folder-name traps); `python-port` unconditional, `modern-python` bypasses the selector's own `ty` gate, Django general trunk missing, no `--list` step, no gate in Done |
| `react-skill-selector` | Needs-fix | MEDIUM-HIGH | All names correct, strongest Done (hooks check); official `vercel/next.js` trunk omitted, false "15 internal skills" claim for react-doctor, `antislop-code` + `web-design-guidelines` silently omitted |
| `rust-skill-selector` | Needs-fix | MEDIUM | All names correct; wrong General count for cli-rust (20, not 19), `rust-review`/`rust-port` pairing broken, no `domain-*` hint, no gate in Done |

**Pre-edit baseline: none was optimal for the stated goal.** Before the fixes applied below, all four were install-only selectors whose Done
criterion was "`skills ls` shows the skills + report the list", with enforcement living only
inside the installed skills' own text (except React's react-doctor run instruction).
No wrong, dead, or misspelled skill **names** were found — every cited name resolves today.

## 1. Name/existence verification — all cited names exist

Live discovery counts: samber 46, beautiful-go 22, beautiful-python 22, astral 3,
trailofbits 98, getsentry 32, wdm0006 43, pydantic 22, vintasoftware 5,
vercel-labs/agent-skills 9, millionco/react-doctor 16, anti-slop 7, actionbook 38,
beautiful-rust 22, beautiful-cli-rust 23; fastapi/sqlmodel/asyncer/typer/polars
single-skill repos each found.

- **Go**: defaults `golang-how-to`, `golang-error-handling`, `golang-concurrency`,
  `golang-safety`, `golang-testing`, `golang-code-style`, `golang-naming` exist in
  `samber/cc-skills-golang:skills/golang-*/SKILL.md`. Library prefixes exist:
  `golang-samber-{do,hot,lo,mo,oops,ro,slog}`, `golang-spf13-{cobra,viper}`,
  `golang-uber-{dig,fx}`, `golang-grpc`, `golang-graphql`, `golang-swagger`,
  `golang-database`. `go-port` exists (`Facta-Dev/beautiful-go:skills/go-port/SKILL.md`).
- **Folder-name traps** (selector correct, fragile): `vercel-react-best-practices`
  lives in folder `skills/react-best-practices/`, `vercel-composition-patterns` in
  `skills/composition-patterns/` (frontmatter `name:` is what `--skill` matches);
  `designing-python-apis` lives in `wdm0006/python-skills:skills/python/api-design/`.
- **Python**: `astral-sh/agent-plugins:plugins/astral/skills/{uv,ruff,ty}`;
  `trailofbits/skills` `modern-python` + `property-based-testing` (live `--list`);
  `getsentry/skills` `secret-serialization`, `django-access-review`;
  `pydantic/skills:skills/pydantic`; `fastapi/{fastapi,sqlmodel,asyncer,typer}`
  `.agents/skills/*`; `vintasoftware/django-ai-plugins:skills/django-safe-migration`;
  `polars-inc/skills:skills/polars`; beautiful-python trio.
- **React**: vercel pair above; `millionco/react-doctor:skills/react-doctor`;
  `miqdadbadjuber/anti-slop` — `antislop`, `antislop-ui`, `antislop-copywriting`,
  `antislop-human`, `antislop-layoutmobile` (+ unmentioned `antislop-code`,
  `antislop-pixel`); `impeccable` = npm `impeccable` v4.13.11, repo `pbakaus/impeccable`.
- **Rust**: defaults `m01-ownership`, `m03-mutability`, `m04-zero-cost`,
  `m06-error-handling`, `m07-concurrency`, `m15-anti-pattern`, `unsafe-checker`,
  `coding-guidelines` exist in `actionbook/rust-skills`. Upstream catalog genuinely
  has **no `m08`** (jumps m07→m09) — selector correctly never cites it.
  `cli-rust-{best-practices,review,port}`, `rust-{port,review,best-practices}` exist.

## 2. Wrong counts / false characterizations

- **Rust L20** claims "19 unrelated General `<app>` skills in each repo". Live:
  beautiful-rust = 22 total = 3 + **19 General ✓**; beautiful-cli-rust = 23 = 3 + **20 General ✗**.
  (Go's "19" for beautiful-go ✓, Python's "19" for beautiful-python ✓.)
- **React L15** "Its other 15 skills are internal tooling" is false. Of react-doctor's
  other 15: 12 `.agents/skills/*` internal + 3 public `skills/` skills — `improve-react`
  (whole-codebase audit → prioritized plans, read-only), `performance` (runtime-trace,
  `disable-model-invocation: true`), `improve-threejs` (non-React). `improve-react`
  is directly relevant to the selector's own "full scan for cleanup passes" route.
- **React L17** skip-list shorthand hides real names `vercel-react-native-skills`,
  `vercel-react-view-transitions`, and omits any decision on `vercel-cli-with-tokens`,
  `web-design-guidelines`, `writing-guidelines`.

## 3. Catalog completeness gaps

- **Go `golang-lint` missing from defaults (MEDIUM)** — the biggest Go gap for the
  clean-code goal. Exists (`samber/cc-skills-golang:skills/golang-lint/SKILL.md`:
  "configuring .golangci.yml… Also use when user mentions golangci-lint, go vet,
  staticcheck"). `golang-code-style` explicitly defers linter config to it.
- **Go `golang-cli` unnamed (LOW-MED)** — Step 1 offers CLI as a domain but no default
  covers it; `golang-cli` exists (cobra/viper/urfave/cli triggers).
- **Go slog: no gap.** `golang-error-handling` covers stdlib slog; `golang-samber-slog`
  is correctly library-gated by the selector.
- **Python Django general trunk missing (MEDIUM)** — selector picks only
  `django-safe-migration` + `django-access-review`. Unmentioned, primary-confirmed:
  `django-expert` (models/views/serializers/ORM/tests), `django-reviewer` (review after
  changes), `django-perf-review` (N+1/queryset review, getsentry).
- **Python pytest official skill: no gap.** No `SKILL.md` in `pytest-dev/pytest`;
  testing guidance comes via beautiful-python / trailofbits.
- **React official `vercel/next.js` trunk omitted (MEDIUM-HIGH for Next repos)** —
  `vercel/next.js:skills/` has 7 skills (live `--list`): `next-performance`,
  `next-bundle-optimizer`, `next-cache-components-adoption`,
  `next-cache-components-optimizer`, `next-partial-prefetching-adoption`,
  `next-partial-prefetching-optimizer`, `next-dev-loop` ("Verify Next.js runtime
  behavior after editing app code"). Cache Components / Partial Prefetching are
  Next-16-specific and not covered by `vercel-react-best-practices`.
- **React `web-design-guidelines` (LOW-MED)** — `vercel-labs/agent-skills:skills/web-design-guidelines`;
  overlaps impeccable audit + `antislop-human`; omission may be dedup but is silent.
- **React `antislop-code` (LOW-MED)** — exists ("when the task writes or edits code
  comments"); selector conditions the other submodules but never mentions this one.
  `antislop-pixel` omission is defensible but silent.
- **Rust `domain-*` trunks unnamed (LOW-MED)** — catalog has `domain-cli`, `domain-web`,
  `domain-cloud-native`, `domain-embedded`, `domain-ml`, `domain-fintech`, `domain-iot`
  mapping 1:1 to Step-1 domains; selector never names them (unlike Go's library bullet).
- **Rust `rust-router` orchestrator omitted (LOW)** — actionbook's all-Rust router
  ("Use for ALL Rust questions… HIGHEST PRIORITY"); Go selector notes its orchestrator,
  Rust selector is silent on its equivalent.
- **Rust official clippy/rust-analyzer skills: none found** in `rust-lang/rust-clippy`
  or `rust-lang/rust-analyzer` (0 `SKILL.md` files in both repos).
  Clippy conventions enter via `coding-guidelines` and beautiful-rust lints.

## 4. Overlap / contradiction analysis

- **Go `go-port` pairing broken (MEDIUM).** `beautiful-go:skills/go-port/SKILL.md`
  ends: "**Pairs with the go-best-practices skill**". Selector says skip it with no
  reason. Skipping is defensible only because samber style skills substitute — unstated.
  Upstream detection signal ignored: "`go.mod` plus `internal/features/` plus
  `.golangci.yml` with depguard rules" → architecture contract applies.
- **Rust same pairing break (MEDIUM), rationale half-present.** `rust-review`/`rust-port`
  pair with `rust-best-practices`; selector skips it citing actionbook overlap but never
  states actionbook substitutes for the pair. Worse with cli-rust:
  `cli-rust-best-practices` states idioms are `beautiful-rust`'s job — selector installs
  cli-rust atop actionbook, skipping the beautiful-rust idiom half.
  Python is the consistent one (installs all 3 beautiful-python skills per its README).
- **Python `ty` gate bypassed by `modern-python` (MEDIUM-HIGH).** Selector gates astral
  `ty` to already-`ty` repos (correct: astral ty SKILL.md "**Always use ty**… Use
  `ty: ignore`, not `type: ignore`"). But trailofbits `modern-python` (selected for
  greenfield/migration) prescribes "mypy / pyright → ty", deleting mypy config, and
  gates on `uv run ty check`. `python-best-practices` meanwhile says
  "`mypy path/ # or: pyright, per the project's choice`". On greenfield the selector
  installs beautiful-python (mypy-leaning) + astral + modern-python (ty-mandating)
  with **no precedence rule**. Fix: repo's configured checker wins; modern-python's
  checker migration applies only to create/migrate tasks.
- **Python greenfield quadruple overlap (MEDIUM)** — beautiful-python, astral `uv`
  ("Always use uv… Don't use uv in Poetry/PDM"), astral `ruff` ("Always use ruff",
  with caveat against reformatting non-Ruff files), modern-python. Selector gates
  uv/ruff by config presence (good); greenfield fires all four. Same precedence fix.
- **Python `polars` narrowing correct** (upstream triggers on any tabular task; selector
  restricts to Polars repos). `secret-serialization` scope correctly narrow.
- **React layered perf without precedence (LOW-MED)** — vercel best-practices +
  react-doctor + impeccable detector + antislop all claim slop/perf. impeccable+antislop
  composition is deliberate and accurate (antislop README: without DESIGN.md output is
  "a draft without direction"; impeccable `document` produces DESIGN.md). No precedence
  when impeccable and antislop pull opposite. react-doctor's `design` subcommand unmentioned.
- **React react-doctor default status ambiguous (MEDIUM)** — vercel pair is "Default base
  for any real React work"; diagnostics bullet never says default, yet installed
  react-doctor SKILL.md says run `--scope changed` after changes, fix regressions before
  commit. Selector should mark it default too.
- **Evals caveat verified.** beautiful-python bundles intentionally bad
  `skills/python-best-practices/evals/.../inventory.py` (mutable defaults, global
  registry) — ruff scanning repo root will lint fixtures. Selector's `.agents`
  exclusion note is correct and retained.

## 5. Clean-code enforcement — selectors install, mostly don't gate

Done criteria (local): Go/Python/Rust = "`skills ls` shows skills + report list".
React adds impeccable `hooks status`. **No Done includes a lint/typecheck/test gate.**
Enforcement inside installed skills is uneven:

| Ecosystem | Gate inside installed skills | In selector? |
|---|---|---|
| Go | beautiful-go: `go vet`, `golangci-lint run`, `go test` — but only installed for port tasks; samber defaults have no lint skill | No |
| Python | beautiful-python: `ruff check`, `ruff format --check`, `mypy # or project's checker`; astral invocation guidance | No (except evals note) |
| Rust | beautiful-rust/cli-rust: `cargo fmt`, `cargo clippy … -D warnings`, `cargo test`. **Actionbook default base has no runnable gate commands** — weakest path | No |
| React | react-doctor skill: run `--scope changed`, fix regressions; impeccable per-edit hook + `impeccable detect` | Partial (run instruction L15, hooks L32; `detect`/tsc/eslint never mentioned) |

Fix applied: uniform post-edit gate step per ecosystem using each upstream's own
verbatim commands, with "repo-configured checker wins" for Python.

## 6. Install/command correctness — all verified live

- `npx skills add <repo> --list` ✓ (`-l, --list` in `--help`; run against all 20 repos).
- Space-separated `--skill "<a>" "<b>"` ✓ (primary `--help` examples).
- Comma claim ✓ reproduced: `--skill "a,b"` → `[SKILLS_NO_MATCHING_SKILLS]`. All four
  selectors' warning is accurate.
- `skills ls` "Project Skills" header ✓ live output.
- `uvx library-skills scan --json` / `install --skill <n> --yes --copy --claude` ✓
  (tiangolo/library-skills v0.0.21 `--help`). Selector's explicit `--claude` is
  redundant-but-harmless (auto-detected when `.claude/` exists).
- `impeccable install -y --providers=agents,claude,codex --scope=project --force` ✓
  live run succeeded. Caveats: `codex` provider also maps to `.agents` (deduped —
  list effectively = agents+claude); installer supports more providers
  (`opencode,cursor,gemini,…`) that selector never offers. Hooks-status path ✓.
- Operate-mode claim ✓ (installed `reference/mode-operate.md`).
- react-doctor flags ✓ (`--verbose`, `--scope changed|full`). Primary installer route
  `npx react-doctor@latest install` (optional `--agent-hooks`) not mentioned.
- **Security-audit silence (LOW).** `skills add` prints Gen/Socket/Snyk assessments
  (a Snyk CRITICAL on `polars` observed live). No selector mentions reviewing audit
  output; `--bypass-audit` flag exists and should never be passed silently.

## 7. Cross-selector consistency

1. **Live catalog vs hardcoded (main inconsistency).** Go/Rust: "`--list` — source of
   truth, never cache it". Python/React: fully hardcoded names, no `--list` step —
   names verified today but will rot silently.
2. **Base-set placement** differs (inside Match for Go/Rust; trailing paragraph for
   Python/React). Same logic, different structure.
3. **Port gating** — Go/Rust gate port skills on port tasks; Python installs
   `python-port` unconditionally, tension with the shared selection bar.
4. **Pairing rationale** — three different policies for the same Facta pattern.
5. **Verify hooks** — only React has a post-change run command; only Python has
   bundled-first step + evals caveat; only Go has orchestrator note.
6. **Frontmatter** — all consistent (`name` = directory, "Before any X work…" +
   "Triggers on:"); `scripts/check-skills.mjs` requires only name+description.
7. Step counts 6/6/5/6; identical selection-bar sentence in all four ✓.

## Edits applied (2026-12-13, this commit)

All selectors:
- New post-edit **quality-gate step** (verbatim upstream commands per ecosystem) and
  Done extended to report gate results ("not configured" ≠ clean).
- Install step: report security-audit FAIL before proceeding; never `--bypass-audit` silently.

Go: `golang-lint` added to defaults; `golang-cli` domain hint; `go-port` pairing
rationale + facta-signs exception (`go-best-practices`/`go-review`).

Python: `python-port` gated to port tasks; type-checker precedence rule (repo checker
wins, `modern-python` migration only on create/migrate); Django trunk extended
(`django-expert`, `django-reviewer`, `django-perf-review`); live `--list` verification
step (2b); base-set sentence moved into Match step.

React: react-doctor characterization corrected (12 internal + public three), marked
default for real work, `improve-react` route noted, primary `install` route noted;
`antislop-code` conditional + `antislop-pixel` skip stated; **Next.js trunk added**
(`vercel/next.js` 7 skills, gated per task, skip for non-Next);
`web-design-guidelines` skip stated; impeccable providers hint (`opencode` etc.);
skip-list names corrected.

Rust: General counts corrected (19 beautiful-rust / 20 beautiful-cli-rust);
`domain-*` hint added; pairing rationale made explicit; `rust-router` note added
(not in defaults, reason stated).

## Verification verdicts — 7 verified + 1 accepted-risk (item 6) (tickets #24–#28; wording corrected #29)

Each item below carries a final verdict; full evidence stays in the linked
verification/smoke files (this section is the consolidated summary only).

| # | Former open item | Final verdict | Evidence |
|---|---|---|---|
| 1 | Do `library-skills`-installed skills appear in `skills ls`? | **YES — verified.** Installed skills surface under Project Skills; Python Done criterion already covers them, no text change forced. | [`skill-selectors-verification-python.md`](skill-selectors-verification-python.md) — Item 1 |
| 2 | Do FastAPI-family wheels bundle `.agents/skills` for `library-skills scan`? | **YES, all four** (`fastapi`, `sqlmodel`, `asyncer`, `typer`) bundle `<pkg>/.agents/skills/<pkg>/SKILL.md`; bundled-first scan advice stands, no text change forced. | [`skill-selectors-verification-python.md`](skill-selectors-verification-python.md) — Item 2 |
| 3 | Multi-skill space-separated install end-to-end? | **YES — verified live** (2-skill `skills add` exit 0, installed + listed); install instructions stand, no text change forced. | [`skill-selectors-verification-python.md`](skill-selectors-verification-python.md) — Item 3 |
| 4 | Official standalone skills (pytest / golangci-lint / clippy / rust-analyzer)? | **CONFIRMED ABSENT** — complete (non-truncated) trees of all four repos contain no `SKILL.md`/agent-skill trunk; no trunk to adopt, existing guidance stands. | [`skill-selectors-verification-rest.md`](skill-selectors-verification-rest.md) — Item 4 |
| 5 | `trailofbits/skills:plugins/rust-review` audit | **SKIP (explicit decision, recorded in `rust-skill-selector` text)** — plugin-coupled (installed via `skills add` it strands subagents/prompts/scripts), name collides with Facta `rust-review`, scope is a heavyweight security audit vs this selector's clean-code goal. | [`skill-selectors-verification-rest.md`](skill-selectors-verification-rest.md) — Item 5 |
| 6 | Live agent-behavior conflicts (`modern-python` vs `beautiful-python` firing together) | **ACCEPTED RISK — not a controlled study.** A controlled agent-conflict run was out of scope for spec #23; the conflict remains inferred from skill texts. Mitigation already in selector text: repo-configured checker wins, `modern-python`'s checker migration applies only to create/migrate tasks. Partial real-world corroboration only: the Python E2E smoke installed both together on greenfield and all prescribed gates passed — this is not a controlled conflict study and does not close the item as verified. | [`skill-selectors-smoke.md`](skill-selectors-smoke.md) — Python pass |
| 7 | Why did `impeccable hooks status` report `.grok: wired` in a 3-provider install? | **EXPLAINED** — not cursor→Grok aliasing. `.grok` is its own provider at shipped 4.13.11; the `wired` row came from a user-level manifest (`~/.grok/hooks/impeccable.json`) via the status command's user-level fallback (falsified with an empty `USERPROFILE`). Selector Done text now says to judge only requested providers' rows. | [`skill-selectors-verification-rest.md`](skill-selectors-verification-rest.md) — Item 7 |
| 8 | Does `skills add -y` auto-proceed past a security-audit FAIL? | **YES — verified.** FAIL is advisory text only in `-y`/non-interactive runs; install completes exit 0. All four selectors corrected (go/react/rust #25, python #26): report any FAIL in the final report or pre-check the `skills.sh/<owner>/<repo>/<skill>/security` page; `--bypass-audit` warning kept. Reproduced in the React E2E smoke. | [`skill-selectors-verification-rest.md`](skill-selectors-verification-rest.md) — Item 8; [`skill-selectors-smoke.md`](skill-selectors-smoke.md) — React pass |

Follow-up integration evidence (spec #23 closeout):

- **Anti-rot snapshot check (#26; per-trunk attribution refactor #29):**
  `scripts/selector-snapshot-check.mjs` (imported by `scripts/check-skills.mjs`)
  verifies the four selectors two-way against the pinned offline snapshot
  `scripts/selector-snapshot.json` (115 entries, attributed per trunk) on every
  `npm run check`; refresh procedure in
  [`docs/selector-snapshot-refresh.md`](../selector-snapshot-refresh.md).
- **E2E smoke (#27):** all four selectors followed as written in fresh temp projects
  passed end-to-end (selection → project install → `skills ls` proof → representative
  change → prescribed gates); sole exception was Go `golangci-lint` blocked by a local
  binary/toolchain mismatch (v1.64.8 vs go1.27), reported honestly, not a selector
  defect. See [`skill-selectors-smoke.md`](skill-selectors-smoke.md).
- **Red case re-demonstrated (#28):** mutated `golang-how-to` → `golang-how-t0` in
  `skills/go-skill-selector/SKILL.md` → `npm run check` exit 1 (name not in snapshot +
  snapshot name no longer cited) → reverted → green (112 snapshot entries at #28;
  115 after the #29 per-trunk refactor, red cases re-demonstrated there).

## Primary sources

- Go: `github.com/samber/cc-skills-golang`, `github.com/Facta-Dev/beautiful-go`
- Python: `github.com/Facta-Dev/beautiful-python`, `github.com/astral-sh/agent-plugins`,
  `github.com/trailofbits/skills`, `github.com/getsentry/skills`,
  `github.com/wdm0006/python-skills`, `github.com/pydantic/skills`,
  `github.com/fastapi/fastapi`, `github.com/fastapi/sqlmodel`, `github.com/fastapi/asyncer`,
  `github.com/fastapi/typer`, `github.com/vintasoftware/django-ai-plugins`,
  `github.com/polars-inc/skills`, `github.com/tiangolo/library-skills`
- React: `github.com/vercel-labs/agent-skills`, `github.com/vercel-labs/skills` (CLI),
  `github.com/millionco/react-doctor`, `github.com/pbakaus/impeccable`,
  `github.com/miqdadbadjuber/anti-slop`, `github.com/vercel/next.js`
- Rust: `github.com/actionbook/rust-skills`, `github.com/Facta-Dev/beautiful-rust`,
  `github.com/Facta-Dev/beautiful-cli-rust`
