# Changelog

All notable changes to `@monet88/skills` are documented in this file.

## [Unreleased]

### Removed
- Removed **`agent-browser-skill-forge`**, its acceptance test suite (`tests/agent-browser-skill-forge.test.mjs`, the forge suite in `tests/acceptance.test.mjs`), `tests/fixtures/fixture_server.py`, the local `.agent-forge/` workspace and its `.gitignore` entry, and the orphaned `tests/fixtures/research-golden.json` (leftover from the removed ask-impeccable research parity test).

### Added
- **Anti-rot snapshot check for the four language skill selectors**: `scripts/selector-snapshot.json` (115 pinned trunk/skill entries, attributed per trunk) verified two-way against selector text by `scripts/selector-snapshot-check.mjs` (imported by `scripts/check-skills.mjs`) on every `npm run check` (offline, no network); refresh procedure in `docs/selector-snapshot-refresh.md`.
- **Selector verification + E2E smoke evidence** (spec #23 closeout): `docs/research/skill-selectors-verification-python.md` (items 1–3), `docs/research/skill-selectors-verification-rest.md` (items 4, 5, 7, 8), and `docs/research/skill-selectors-smoke.md` (all four selectors followed end-to-end in fresh temp projects; #29 addendum demonstrates the Go `golangci-lint` gate and reruns Python under the final wording); consolidated final verdicts for the eight former open items in `docs/research/skill-selectors-2026-12-13.md` (7 verified + 1 accepted-risk: item 6 controlled agent-conflict study recorded as accepted risk, out of scope).

### Changed
- **Selector snapshot checker refactor (spec #23 review fixes)**: snapshot logic extracted to `scripts/selector-snapshot-check.mjs`; snapshot restructured to per-trunk attributed entries with global `ignoredTokens` hoisted to the root and empty arrays omitted; React selector now cites `next-cache-components-optimizer`/`next-partial-prefetching-optimizer` in full (abbreviation support removed — no other legit case) and pins `deploy-to-vercel` by backticks + prose citation; backward checks are backtick-span based (prose-pinned names excepted via whole-word scan).
- Optimized the four language skill selectors (`go`/`python`/`react`/`rust-skill-selector`) per `docs/research/skill-selectors-2026-12-13.md`: post-edit quality gates in every Done criterion, `golang-lint`/`golang-cli` and Django/Next.js trunk additions, Python type-checker precedence + live `--list` verification, corrected react-doctor characterization and General-skill counts, security-audit reporting.
- **Selector text corrections from the verification pass**: security-audit auto-proceed wording in all four selectors (installer proceeds past a FAIL in `-y`/non-interactive runs — report any FAIL in the final report or pre-check the skill's `skills.sh/.../security` page), explicit skip of trailofbits `rust-review` in `rust-skill-selector` (plugin-coupled, name collision with Facta `rust-review`), and `impeccable` hook destinations (`.codex/hooks.json`, no `.codex/skills`) plus the hooks-status user-level-manifest caveat in `react-skill-selector`.

## [2026-11-08]

### Added
- **`novel-prompt`** (`skills/novel-prompt`):
  - Added full skill package for generating, auditing, and validating Glossarion prompt packs (`system_prompt.md`, `glossary_extract_prompt.md`, and optional `glossary_refinement_user_prompt.md`) for Vietnamese long-form fiction translation across Korean Murim, Chinese wuxia/xianxia/xuanhuan, Western fantasy, LitRPG, and hybrid genres.
  - Distilled Vietnamese literary syntax and anti-translationese mechanics (`references/vietnamese-literary-craft.md`, `references/prompt-templates.md`, `SKILL.md`) directly into the model-facing `STYLE` block of `system_prompt.md`:
    - Topic–Comment (`Đề–Thuyết`) clause ordering and serial verb chains (`chuỗi động từ nối tiếp`).
    - Semantic aspect control (eliminating mechanical past-tense `"đã"`, stative/habitual `"đang"`, and conversational `"sẽ"`) and directional verb complements (`ra, vào, lên, xuống, đi, lại`).
    - Anti-nominalization (`"sự/việc..."`), active-voice preference over `"bị/được... bởi"` calques, expressive classifiers (`nỗi, niềm, mối, cơn, luồng`), possessive pruning, and anti-synonym-stacking.
    - Spoken dialogue separation from narration with character-fitted Vietnamese sentence-final modal particles (`à, ừ, nhỉ, nhé, đấy, thôi, mà, chứ, cơ, sao, đâu, ạ`).
  - Included `scripts/validate_prompt_pack.py` mechanical format validator and comprehensive genre/glossary/multilingual reference guides.

## [2026-09-17]

### Added
- **`image-prompt-guide`** (`skills/image-prompt-guide`):
  - Added image generation and editing prompt optimization skill with translate-first search, real provenance, and packaged test suite (`tests/image-prompt-guide.test.mjs`).
- Added repository installation guide in `README.md` (`npx skills@latest add monet88/skills`).

### Removed
- Removed deprecated `pinchtab` and `browseract` skills.

## [2026-08-28]

### Added
- **`agent-browser-skill-forge`** (`skills/agent-browser-skill-forge`):
  - Forges reusable skill packages and direct API clients from live website exploration via `agent-browser`, with RAE-derived verification invariants, recursive credential redaction, and black-box acceptance tests.
- **`ask-impeccable`** (`skills/ask-impeccable`):
  - Coordinator workflow for delegating UI/UX commands inside coding workers.
