---
name: book-translator
version: 2.0.0
description: |-
  Fork of fredchu/book-translator, retargeted for Vietnamese by default but accepting
  any target language. Translate full-length books (EPUB) with literary tone fidelity
  and cross-chapter coherence, preserving EPUB structure as a bilingual (source +
  translation interleaved) EPUB. Use when the user
  says "dịch sách", "dịch truyện", "dịch novel", "dịch ebook", "book translate",
  "bilingual epub", or gives an .epub expecting literary translation. Main session
  extracts an OPF spine manifest plus a per-book glossary and style anchor, then
  dispatches parallel subagents (each gets glossary, style anchor, and last-paragraph
  carryover for coherence); the first item is previewed for tone confirmation before
  fanning out the rest. Produces a bilingual .epub with manifest/glossary/state for
  resume.
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
  - Agent
  - AskUserQuestion
mutating: true
---

# Book Translator (multi-language fork, default Vietnamese)

Literary EPUB → bilingual EPUB translator, target language defaults to **Vietnamese** and accepts any target. Forked from
fredchu/book-translator (zh-TW edition) — ported prompts, audits, and structural
labels to Vietnamese; the coherence machinery (glossary lock, style anchor,
carryover, audit gates) is unchanged. Optimized for novels and long-form
non-fiction where tone fidelity and cross-chapter consistency matter.

## Triggers

Real user phrases that should route here:

- "dịch sách này", "dịch truyện", "dịch novel", "dịch ebook", "dịch cả quyển"
- "bilingual epub", "book translate", "translate this novel"
- user gives an `.epub` path with literary-translation intent

**Not for:**

- Short posts / tweets / a single paragraph → use `baoyu-translate` (quick mode)
- SRT subtitles → use a subtitle translator
- PDF/DOCX generic document translation (no coherence needed, single-language OK) → use a generic `translate-book` skill
- Financial-transcript verbatim translation → out of scope

## Differentiation from `translate-book`

| Dimension | translate-book | book-translator |
|-----------|---------------|-----------------|
| Input | PDF/DOCX/EPUB | EPUB only |
| Subagent model | Sonnet | **Sonnet 4.6** (default fan-out) / Opus 4.7 (ch.01 anchor + escalation) / local Ollama (opt-in) |
| Output | Translation (single language) | **Bilingual** (source + translation interleaved) |
| Coherence | None | Glossary + style anchor + carryover + spot-check |
| Quality gate | None | **Cross-modal eval** (Gemini 2.x Pro + GPT-4o, avg ≥ 8.0) |
| Resume | None | `state.json` |
| Domain | Generic | Literary (tone-critical) |

## Translation provider (engine)

The primary engine is **subagents** dispatched via the agent `Agent`/`Task`
tool (parallel fan-out, default concurrency 5). Works with any harness that
can spawn subagents (Claude Code, omp, Codex, Antigravity, …). Best quality
for literary tone.

### Antigravity harness (`swarm` mode)

When running in **Antigravity** (where the `swarm` tool is available) AND either **(a) the book has ≥ 20 `translate` chapters** OR **(b) the user asks to pin a specific model or manage quota across a long run**, explicitly use the `swarm` tool instead of one-off `invoke_subagent` calls:

1. Call `swarm{action:"models"}` first to inspect live models and quota. Pin bulk translators and the verifier to the user-requested cost-saving model (e.g., `gemini-4-hydrogen-low`, or leave `model` unset to match the coordinator's model when no cost override was requested); reserve stronger tiers (e.g., `gemini-4-neon-high`) for the Ch. 1–2 style anchor and single-chapter escalation after a failed marker retry. If a worker exhausts quota, hot-switch it with `swarm{action:"model"}` instead of killing and re-adding.
2. Keep a lean, reusable pool on `workspace: "inherit"` (so gitignored book directories remain directly accessible): **`translator-1`..`translator-5`** plus **one `verifier`** — never spawn one worker per chapter.
3. Split ownership cleanly:
   - **`verifier`** exclusively owns `extract_epub.py`, building per-chapter prompts (filter glossary via `dispatch.select_terms_for_text` and omit `chapter_titles_zh` on long books + inject 200-char carryover), running `validate_translation` / `extract_aligned_translation` / `translation_log` / `state.json` updates, post-batch romanization & Han-leak scans, `assemble.py`, and `audit_suite.py` (on Windows, always invoke scripts with `python -X utf8`).
   - **`translator-1`..`translator-5`** write raw `[[PARA_N]]` output directly to `chapters/item_NNN_raw.txt` and post only a 1-line `[done]` handoff to `@verifier` (never paste full chapter text onto the board, and avoid `@all` for routine traffic).
4. For short books (`< 20` `translate` chapters) or non-Antigravity harnesses (Claude Code, OMP, Codex), keep using standard `Agent` / `Task` / `invoke_subagent` fan-out.

Removed from this fork: the upstream author's personal `agent-orch` quota gate
(macOS path) and the omlx/Ollama/cloud-vLLM offline engines. The offline provider
scripts (`providers/`, `translate_book_ollama.py`, `cloud_llm.sh`) still ship for
reference and have been made language-neutral in their prompts, but their local
model defaults were tuned for zh-TW — treat offline mode as best-effort for
Vietnamese and verify one chapter before trusting a full offline run.

## Contract

Given an EPUB and target language (default: Vietnamese, `vi`; any language accepted — audits read `target_lang` from the run's state.json), this skill:

1. Reads the entire book, extracts a glossary (characters / places / terms / chapter titles / style anchor).
2. Auto-populates per-book nav overrides from glossary chapter titles.
3. Translates chapter 1 in the main session as the **style sample**.
4. Asks the user to confirm tone / edit glossary before fan-out.
5. Dispatches parallel subagents (Sonnet 4.6 default, concurrency 5; Opus 4.7 on validation escalation) to translate remaining `translate` spine items — each receives glossary + style sample + last-paragraph carryover.
6. Assembles a full-fidelity bilingual EPUB from the full OPF spine: original XHTML paths, OPF idrefs, CSS, fonts, images, class names, and internal href targets are preserved; Vietnamese sibling paragraphs are inserted after source text blocks.
7. Runs structural QA (`structural_audit.py`), bilingual coverage QA (`bilingual_coverage_audit.py`), href resolution QA (`href_resolve_audit.py`), translation placeholder/length QA (`translation_quality_audit.py`), and a separate translation spot-check pass (random 5 paragraphs + character name audit) before shipping.
8. Crash-safe: every step persists to `{book}_state.json`; re-running resumes from last completed chapter.

## Architecture

```
Main session (any agent harness; strongest available model for ch.01 anchor)
├── 1. extract_epub.py book.epub → full OPF spine manifest v2   (deterministic)
├── 2. glossary build (LLM call in main session)               (latent)
│      └── reads full book → glossary.json
├── 2.5. populate translations_extra nav_overrides             (deterministic)
├── 3. translate ch.01 in main session → style_sample          (latent)
├── 4. INTERACTIVE PREVIEW GATE                                (user-in-loop)
│      └── print ch.01 preview → user [confirm | edit glossary | edit style]
├── 5. Agent dispatch ch.02 .. ch.N (concurrency 5)            (parallel subagents, Sonnet 4.6 default)
│      └── each gets: chapter + glossary + style_sample + carryover
├── 6. assemble.py → bilingual.epub                            (deterministic)
├── 7. structural_audit.py → spine/image/state completeness     (deterministic)
└── 8. spot-check (random 5 paragraphs + name audit)           (latent)
```

### Shared deterministic modules

Cross-cutting deterministic logic lives in named modules; all read/write
call sites delegate so behaviour stays consistent across extract,
dispatch, assemble, and audits.

**Content / EPUB I/O:**
- **`scripts/content_blocks.py`** — canonical "what counts as a paragraph".
  `TEXT_TAGS`, `BLOCK_TAGS`, `walk_text_nodes`, `extract_blocks`,
  `extract_paragraphs`, `strip_non_content`, `TextBlock`/`ImageBlock`.
  Used by `dispatch.html_to_paragraphs` / `dispatch.html_to_blocks` (thin
  wrappers), `assemble._text_nodes_for_bilingual`,
  `bilingual_coverage_audit`. `translation_quality_audit` audits already-
  marked `class="src"` pairs, not raw paragraphs — intentionally outside.
- **`scripts/epub_reader.py`** — EPUB-zip reader (context manager).
  `EPUBReader`, `OPFPackage`, `ManifestItem`, `find_opf_path`.
  Tolerant of missing `container.xml` AND missing `.opf` (returns `None`).
  Used by `extract_epub.py`, `bilingual_coverage_audit.py`,
  `translation_quality_audit.py`.
- **`scripts/manifest.py`** — manifest v2 normalization + persistence.
  `SpineEntry` dataclass, `normalize_entries(manifest)`, `chapters_from_spine`,
  `entry_original_path`, `load`, `save`. Consolidates v2 spine reading +
  legacy `chapters[]` backfill that was previously duplicated in
  extract / assemble / structural_audit / state.

**Persistence:**
- **`scripts/translations_extra.py`** — `translations_extra.json` owner.
  `TRANSLATIONS_EXTRA_FILENAME`, `load`, `save`, `write_nav_overrides`.
  `glossary.write_translations_extra_nav_overrides` is now a back-compat
  alias.
- **`scripts/glossary.py`** gains `load_glossary` + the moved register
  lookup `REGISTER_HINTS_PATH` / `resolve_register_override` /
  `resolve_register_rules` (previously in dispatch.py).
- **`scripts/state.py`** — `ChapterEntry` dataclass owns the
  `output_strategy` mutation invariant. The four mark_* helpers
  (`mark_done` / `mark_failed` / `mark_source_ready` / `mark_dropped`)
  delegate so the invariant is preserved uniformly. State.json on disk
  shape unchanged.

**Assemble pipeline (split from the former 770-line god module):**
- **`scripts/assemble.py`** — thin orchestrator. `assemble(book_dir, out_path)`
  sequences manifest load → spine entries → preflight → per-entry bilingual
  rewrite → nav build → archive write.
- **`scripts/bilingual_rewriter.py`** — `insert_bilingual(src_html, entry,
  translations)` does per-paragraph source/Vietnamese interleaving.
  `STRUCTURAL_LABELS_ZH_TW` lives here.
- **`scripts/nav_builder.py`** — `build_nav_xhtml`, `nav_path`,
  `patch_toc_ncx`, `missing_nav_zh_warnings`, `source_ncx_path`. Generates
  the bilingual nav and patches NCX for legacy readers.
- **`scripts/archive_writer.py`** — `write_from_source_archive` (default,
  overlays rewritten files onto source EPUB) and `write_standalone_archive`
  (fallback when source archive isn't accessible).
- **`scripts/opf_builder.py`** — `build_minimal_opf` + `fallback_opf_path`
  for the standalone path.

**Audit interface:**
- **`scripts/audit_result.py`** — canonical `AuditResult(name, status,
  failures, details)` dataclass + `.passed` / `.format_lines()`. Replaces
  the divergent shapes that the 4 audits previously returned.
- **`scripts/audit_suite.py`** — `run_all(source, output, book_dir)`,
  `all_passed`, `format_summary`. CLI: `python3 -m scripts.audit_suite ...`
  or `python3 scripts/audit_suite.py ...`.
- Each audit module retains its legacy `audit(...) -> tuple[bool, list[str]]`
  for back-compat, plus a `run(...) -> AuditResult` that audit_suite calls.

### 4 Coherence Mechanisms

1. **Glossary injection** — main session reads full book → JSON of characters / places / terms; every subagent prompt receives it.
2. **Style anchor** — chapter 1 translated in main session becomes the reference style; every subagent prompt includes the first 500 chars as anchor.
3. **Last-paragraph carryover** — each subagent gets the last 200 chars of the *previous chapter's translation* so the opening flows.
4. **Spot-check pass** — after all chapters complete, main session samples 5 random paragraphs and cross-references character name appearances against glossary. Mismatches → flag, do not auto-fix (avoid silent corruption).

### Model selection discipline

| Stage | Model | Why |
|---|---|---|
| Glossary build (full-book read) | Sonnet 4.6 | Throughput; the LLM is summarizing structured fields, not producing literary text. |
| Ch.01 style sample (main session) | **Opus 4.7** | The translation here becomes the style anchor for every subsequent subagent. Pay for quality once. |
| Ch.02..ch.N fan-out (subagent batch) | **Sonnet 4.6** (default) | Bulk throughput. The style anchor + glossary + carryover constrain Sonnet's register adequately for business / popular-science / general non-fiction books. |
| Escalation on validation reject | Opus 4.7 | Retry with the same prompt but better model when Sonnet fails marker alignment, leaks persona, or produces refusal language (non-AUP). |
| Spot-check pass (random 5 paragraphs) | Sonnet 4.6 | Lightweight read; main session calls inline. |

**Why not Opus everywhere?** Token cost. Bocky's 9-book field baseline (Opus
default) ran at ~12h / book because 100+ chunks × Opus eats the 5h Anthropic
quota window 2-3 times per book. Sonnet for fan-out cuts the token cost ~5x
without dropping below the literary-tone-fidelity floor for our scope
(business / popular-science). For literary fiction or
philosophy-heavy texts (Taleb / Mandelbrot register), override to Opus default
via `model: "opus"` on the Agent dispatch.

**How to override per book**: the orchestrating session sets `model:` on the
Agent tool call. There is no config file — model selection is a per-dispatch
decision the main session makes based on the book's domain and the user's
quality preference for that batch.

## Workflow

### Step 1: Collect parameters

- `book_path` — required, must be `.epub`
- `target_lang` — default `vi` (Vietnamese; diacritics mandatory). Any ISO code accepted; `zh*` targets relax the Han-leak audit gate.
- `source_lang` — source language, auto-detect from the EPUB (`en`, `ja`, `zh`, `ko`, …)
- `style_hint` — optional user override of style anchor
- `concurrency` — default 5; max 10 (provider rate-limit safety)
- `out_dir` — default same dir as input

### Step 2: Extract full OPF spine

```bash
python3 {baseDir}/scripts/extract_epub.py "<book_path>" --out "<out_dir>"
```

`extract_epub.py` delegates `META-INF/container.xml` lookup + OPF parsing to
`scripts/epub_reader.py` (shared with the audit scripts) and manifest v2
spine normalization to `scripts/manifest.py` (`SpineEntry` +
`normalize_entries` + `chapters_from_spine`). The rest of the extraction
pipeline (asset copy, XHTML mirror, manifest.json write) stays in
`extract_epub.py`.

Produces `<out_dir>/<book_stem>/source.opf`, verbatim asset directories
(`css/`, `fonts/`, `images/`), original XHTML copies under `xhtml/`,
compatibility files in `chapters/item_NNN.html`, and `manifest.json`.
The manifest source of truth is `spine[]`, not `chapters[]`. Every original OPF
spine item is represented unless it is explicitly `drop_explicit` with a
non-empty reason. The compatibility `chapters[]` list contains only
`translate` items for current dispatch tooling.
Each spine entry records the original EPUB package path (`original_path`) and
original OPF idref (`original_idref`) so assembly can emit the source layout
instead of synthetic chapter filenames.

Output strategies:

- `translate` — require `item_NNN_translation.txt`; assemble bilingual source /
  translation interleaving.
- `source_only` — no translation file required; preserve source content in the
  output spine.
- `nav_generated` — omit source nav and regenerate EPUB nav/NCX from represented
  output spine.
- `drop_explicit` — omit only with a visible, non-empty reason.

Default policy: body prose, epilogue, and English structural prose use
translation files. Structural pages may be kept `source_only` only when they
are genuinely image-only or deliberately listed in
`translations/source_only.json`; the assembler no longer invents placeholder
translations for missing paragraphs. The source nav is replaced with a
deterministic bilingual nav at the original nav path.

### Step 3: Build glossary

Main session reads the full book content (concatenate chapter texts), then makes one inline LLM call to extract characters / places / terms / style_anchor. Result written to `<out_dir>/<book_stem>/glossary.json`.

Schema:

```json
{
  "characters": {"Napoleon": "Napoléon", "Snowball": "Snowball"},
  "places": {"Animal Farm": "Trại vật nuôi"},
  "terms": {"Beasts of England": "Quái vật nước Anh"},
  "chapter_titles_zh": {"CHAPTER 1": "Chương 1"},
  "style_anchor": {
    "register": "literary plain prose",
    "avoid": ["translationese", "cliché-stuffed prose", "over-formal register"],
    "prefer": ["spoken rhythm", "light irony", "short sentences"]
  }
}
```

### Step 2.5: Auto-populate nav overrides (MANDATORY — every spine item)

After glossary build, the main session calls
`translations_extra.write_nav_overrides(glossary, manifest, book_dir)` to
populate `<book_dir>/translations_extra.json::nav_overrides` from the
glossary's `chapter_titles_zh` field.
(`glossary.write_translations_extra_nav_overrides` is a back-compat alias.)
This drives both nav rendering AND bilingual chapter title display in the
assembled EPUB. If `translations_extra.json` already exists, existing keys
are preserved (user overrides are not clobbered).

**Contract — every spine item must have a Vietnamese nav label.**

`assemble.py` runs in `strict_nav=True` mode by default and **aborts with
`ValueError`** if any spine item's nav label would render English-only after
applying nav_overrides + glossary chapter_titles_zh + the built-in
`STRUCTURAL_LABELS_ZH_TW` (Vietnamese labels; covers `Cover`/`Title Page`/`Copyright`/
`Dedication`/`Acknowledgments`/`Notes`/`Index`/`About the Author` etc.).
This covers three categories explicitly:

1. **Body chapters** — pulled from `chapter_titles_zh` automatically; if the
   glossary missed one, the main session must add it before assembly.
2. **Image/plate pages** (book.opf often lists 10-30 plate inserts whose source
   labels are long photo captions) — they have no canonical glossary entry, so
   the main session must write a short Vietnamese label per plate
   (e.g. `"Mảng: Arthur Rock"`) into `nav_overrides` keyed by the source idref.
3. **Front-/back-matter structural pages** (Foreword, Preface, Epigraph,
   Appendix, Timeline) — fall back to `STRUCTURAL_LABELS_ZH_TW` when the title
   matches; otherwise add to `nav_overrides`.

If the assembler aborts, the error message lists every missing idref + the
fallback English label it saw — fix `translations_extra.json` and re-run. The
`strict_nav=False` escape hatch exists only for low-level fixtures inside
the skill's own test suite; never call assembly with it from production
workflows.

### Step 4: Translate ch.01 inline (style sample)

Main session translates chapter 1 directly (not via subagent) so the resulting translation becomes the canonical style anchor.

### Step 5: Interactive preview gate

Use `AskUserQuestion` tool to present:

```
=== Chapter 1 preview ===
[ORIGINAL] <first 300 chars>
[TRANSLATION] <first 300 chars of Vietnamese>

=== Glossary ===
<json dump, top 10 entries>
```

Options: `[c]onfirm and continue` / `[g]lossary edit` / `[s]tyle edit` / `[r]e-translate ch.1`.

On `[c]`: set `state.style_confirmed = true`, proceed. On `[g]`/`[s]`: accept user input, update glossary.json, retranslate ch.1. On `[r]`: regenerate ch.01 with current glossary/style.

**Bypass condition**: if `state.style_confirmed == true` (resume case), skip the gate.

### Step 6: Parallel subagent dispatch (translate items only)

Use the `Agent` tool with `model: "sonnet"` for ch.02+ (see "Model selection
discipline" below), batch size = `concurrency` (default 5). Each task's
prompt is produced by `dispatch.build_subagent_prompt(...)` and includes:

- Glossary (mandatory translations)
- Style anchor (first 500 chars of ch.01 translation)
- Carryover (last 200 chars of ch.<N-1> translation)
- **Source paragraphs wrapped with `[[PARA_1]]`..`[[PARA_N]]` markers**
- Verification rules requiring the subagent to echo every marker followed by
  its translation, starting the response with `[[PARA_1]]` (no preface)

After each subagent returns, the main session:

1. Calls `dispatch.validate_translation(raw, chapter_html)` to surface warnings
   (missing/extra markers, refusal language, preface leak).
2. On a clean run: calls `dispatch.extract_aligned_translation(raw, N)` to get
   the plain translation text, then `state.mark_done(state, chapter_id, text)`.
3. On misalignment: retry the chapter once with the same prompt; if it still
   misaligns, escalate to Opus (see Phase 4) or mark `aup_refused` if the
   response contains refusal language; mark `failed` otherwise.

#### Retry / escalation discipline (post Phase 1-3 upgrades)

After each subagent returns, the main session runs:

1. `warnings = dispatch.validate_translation(raw, chapter_html)`
2. If `warnings` contains an entry starting with `AUP_REFUSED:` →
   `state.mark_aup_refused(state, chapter_id, reason=warnings[0])`. Do not retry.
3. If `warnings` is empty → `dispatch.extract_aligned_translation(raw, N)` →
   `state.mark_done(state, chapter_id, text)`.
4. If `warnings` contains marker misalignment OR refusal language (other than
   AUP) OR preface leak → retry **once** with the same subagent prompt.
5. If retry still fails → escalate: re-dispatch with `model: "opus"` (Phase 4).
6. If escalation also fails → `state.mark_failed(state, chapter_id, error)`.

Marker misalignment is the most common warning; preface leak is usually fixed
by `strip_known_leak_prefixes` before the marker parse, so it rarely surfaces
as a real warning unless the leak text contained no marker at all.

### Step 7: Assemble bilingual EPUB

```bash
python3 {baseDir}/scripts/assemble.py \
  --book "<out_dir>/<book_stem>/" \
  --out "<book_stem>_bilingual.epub"
```

`assemble.py` is a thin orchestrator that sequences four sibling modules:
- `bilingual_rewriter.insert_bilingual` does per-paragraph source/Vietnamese interleaving
- `nav_builder.build_nav_xhtml` + `patch_toc_ncx` generate the bilingual nav
- `archive_writer.write_from_source_archive` (default) or
  `write_standalone_archive` (fallback) writes the output EPUB
- `opf_builder.build_minimal_opf` is used only by the standalone path

Per-page structure: original English text nodes keep their source classes and
also receive `src`; inserted Vietnamese sibling paragraphs receive
`tgt tgt-zh` plus the inherited source classes. Original relative paths and
internal hrefs are not rewritten.

**Auto-bundled translations payload.** `assemble.py` writes two things into
`<opf_dir>/translations/` inside the output EPUB so audits can read them:

1. **Every `*.json` under `<book_dir>/translations/`** — user-authored payloads
   (custom `source_only.json` lists, `register_hints.json`, etc.) are copied
   verbatim into `OEBPS/translations/`.
2. **Auto-generated `source_only.json`** — if the user has not authored one,
   assembly scans every rewritten `source_only` spine item, collects the
   `class="src"` paragraphs that have no zh sibling, and writes their text
   into `source_only.json`. This satisfies both
   `translation_quality_audit.py` and `bilingual_coverage_audit.py` (both
   load the same file from the EPUB to whitelist intentionally-English
   paragraphs like endnote citations).

Assembly fails closed: any `translate` item missing its `item_NNN_translation.txt`
is a hard error. Source-only pages are emitted without translation, and explicit
drops require a reason.

### Step 8: Audit gates

All 4 deterministic audits run together via `audit_suite`:

```bash
python3 {baseDir}/scripts/audit_suite.py \
  --source "<book_path>" \
  --output "<book_stem>_bilingual.epub" \
  --book-dir "<out_dir>/<book_stem>"
```

`audit_suite.run_all(...)` returns `list[AuditResult]`; the orchestrator can
aggregate via `all_passed(results)` and report via `format_summary(results)`.
Each `AuditResult(name, status, failures, details)` is the canonical shape —
the audits previously returned three different shapes, now unified.

Individual audits remain runnable standalone if you want one gate at a time:

```bash
python3 {baseDir}/scripts/structural_audit.py \
  --source "<book_path>" \
  --output "<book_stem>_bilingual.epub" \
  --book-dir "<out_dir>/<book_stem>"

python3 {baseDir}/scripts/bilingual_coverage_audit.py \
  --source "<book_path>" \
  --output "<book_stem>_bilingual.epub"

python3 {baseDir}/scripts/href_resolve_audit.py \
  --output "<book_stem>_bilingual.epub"

python3 {baseDir}/scripts/translation_quality_audit.py \
  --output "<book_stem>_bilingual.epub"
```

`structural_audit.py` checks source-vs-output spine representation, missing
translations for translate items, state schema validity, cover page presence,
source-only image preservation, and at least one body chapter.

`bilingual_coverage_audit.py` and `translation_quality_audit.py` share OPF
lookup + spine walking through `scripts/epub_reader.py` (context manager);
`bilingual_coverage_audit.py` additionally shares the paragraph-walking
algorithm through `scripts/content_blocks.py`. A missing or malformed
EPUB package is reported as an audit failure rather than raising — this is
the canonical tolerant behavior.

**Backward incompatibility (2026-09-09).** `source_only.json` entries now carry an
explicit `{src_text, reason}` and bare strings are ignored (with one stderr
warning). The old bare-string format encoded the rule "no zh sibling means
exempt", which is what let 506 echoed or misaligned paragraphs through the gate
in earlier books. Consequence: **re-running the audits against an EPUB assembled
by an older version reports many failures** — those EPUBs carry the old list
format. Assemble and audit run together in the normal pipeline, so this only
bites when auditing a previously shipped file; re-assemble it first.

`bilingual_coverage_audit.py` fails when a long English content paragraph lacks
an adjacent Han-character sibling, **except** when the paragraph's text is
listed in `OEBPS/translations/source_only.json` inside the EPUB (same exception
contract as `translation_quality_audit.py`). `href_resolve_audit.py` fails when
any internal XHTML link target is missing from the EPUB zip.
`translation_quality_audit.py` fails on Round-2-style placeholders,
model-control-token leaks, the synthetic `Bản dịch:` prefix, span-concatenated
headings, clearly truncated target paragraphs, Simplified residue, or unlisted
source-only paragraphs. Borderline short targets that look like titles or compact
complete sentences are reported as `WARN` for human review without blocking the
gate; index-like entries remain `FAIL` because the corpus shows frequent alignment
errors there. This grading has an inherent ambiguity: a 50–150-character,
single-sentence source truncated to about 21% can still look like a legitimate
compact translation and become WARN (266-paragraph corpus exposure, about 2% of
body prose). It never becomes PASS, so unattended runs must inspect the persisted
`state.json.audit_warnings`; the driver also returns/logs the warning count.

The bilingual rewriter never prepends Han text merely to satisfy coverage. If a
model returns English/reference text, it is preserved honestly. Assembly emits a
`source_only.json` exception only with `src_text` plus a non-empty reason derived
from paragraph location (bibliography/index/notes/publication metadata) or an
explicit manifest source-only strategy. A missing target sibling alone is not an
exception reason. Long unexplained English output therefore fails
`bilingual_coverage_audit.py`; short identifiers and non-Latin notes may remain
unchanged without being sent through page-role inference.

### Step 9: Translation spot-check

Main session samples 5 random paragraphs across chapters:

- Character names match glossary entries
- No obvious omission (translation paragraph count vs. source)
- Tone matches style anchor

Report findings; do not auto-fix.

### Step 10: Per-chapter translation log

After each subagent return + validation, the main session calls
`translation_log.write_log_entry(...)` to persist the full prompt, raw
response, parsed translation, validation warnings, model, and marker counts
under `<book_dir>/translation_log/<chapter_id>.json`.

When an audit catches a regression in a single chapter, repair it offline
without re-dispatching the subagent:

```bash
python3 <skills-dir>/book-translator/scripts/replay_chapter.py \
    --book-dir <out_dir>/<book_stem> \
    --chapter item_007 \
    --rewrite-translation-file
```

Then re-run `assemble.py` on the same `book_dir`; the rewritten translation
file will be picked up.

## State machine (`state.json`)

```json
{
  "book": "animal_farm.epub",
  "started": "2026-05-14T03:00:00Z",
  "target_lang": "vi",
  "glossary_built": true,
  "style_confirmed": false,
  "chapters": {
    "item_001": {"output_strategy": "source_only", "status": "source_ready"},
    "item_002": {"output_strategy": "translate", "status": "done", "translation_hash": "abc123", "carryover": "...last 200 chars..."},
    "item_003": {"output_strategy": "drop_explicit", "status": "dropped", "reason": "promotional page omitted"}
  }
}
```

Allowed `output_strategy`: `translate`, `source_only`, `nav_generated`,
`drop_explicit`. Allowed `status`: `pending`, `in_progress`, `done`, `failed`,
`source_ready`, `dropped`. The unstructured status `skipped` is invalid.

Resume: re-running on the same book reads `state.json` → skip `done` and
`source_ready` → retry `failed` once → process `pending`.

**Mutation invariant**: `output_strategy` is the spine item's identity and
is preserved across status mutations. `scripts/state.py::ChapterEntry`
owns this invariant — the module-level `mark_done` / `mark_failed` /
`mark_source_ready` helpers all delegate to a single dataclass that
guarantees `output_strategy` is never silently dropped. `mark_dropped`
is the explicit exception (it replaces `output_strategy` with
`drop_explicit`).

## Phase 3 — Cross-modal eval gate (deferred to first real translation)

The quality gate evaluates a real Opus-4.7 translation output, not the SKILL.md
scaffold. Running it on a synthetic / scaffold-stage sample tests the wrong
thing.

When this skill is **invoked from within an agent main session** (the typical
case), the main-session LLM runs the eval through the **`Agent` tool**, NOT the
Python adapter / `claude --print` subprocess. Some harnesses have nesting detection that
blocks recursive `claude` CLI calls, so the subprocess path will hang.

**In-CC flow** (use this when the user types `/skillify book-translator` or
`run cross-modal eval` from inside a CC session):

1. Pick a representative chapter (default fixture: Animal Farm Ch.I → `ch_03`).
2. After translating, save the translated text to `<out_dir>/<book>/chapters/ch_NN_translation.txt`.
3. Main session builds the eval prompt via
   `scripts.slots.base.build_eval_prompt(skill_text, task_description)`.
4. Main session spawns **two `Agent` calls in parallel** (single message,
   multiple tool uses):
   - **Slot A**: `subagent_type=general-purpose`, `model=opus`, prompt = the eval prompt.
   - **Slot B**: `subagent_type=general-purpose` with a Bash call invoking
     the `codex-dispatch` helper (optional external skill; skip Slot B if unavailable)
     (MODE=verifier, task = the eval prompt) — an OpenAI-based independent
     second opinion, kept from upstream; optional.
5. Parse both JSON replies with `scripts.slots.base.parse_score_json`,
   aggregate with `scripts.aggregator.aggregate`, persist via
   `scripts.receipt.write_receipt`.

**From a plain shell** (non-CC) flow:

```bash
python3 -m scripts.cross_modal_eval \
  --task "Translate Chapter 1 of Animal Farm to Vietnamese with plain literary register" \
  --output <out_dir>/animal_farm/chapters/ch_03_translation.txt
```

That CLI uses `ClaudeCodeSlotA.score()` which shells out to `claude --print` —
fine outside CC, hangs inside CC.

Pass criteria (both flows): avg ≥ 8.0 across 5 dimensions, no model scores any
dimension < 5. If fail, iterate `SUBAGENT_PROMPT_TEMPLATE` in
`scripts/dispatch.py`.

The deterministic pipeline (full-spine extract → assemble → structural audit)
is tested separately from LLM translation quality. Those deterministic tests do
not need an LLM.

## Translation style discipline

> Source: upstream fork's Bocky 2026-05-14 field validation — the rules below were
> measured to significantly lift prose quality with Opus-class anchors, and are
> baked into `SUBAGENT_PROMPT_TEMPLATE` rules plus the default `style_anchor`
> hints in `GLOSSARY_PROMPT` (Vietnamese wording).

### Layout invariants (handled by `assemble.py`)

- **Each source paragraph is immediately followed by its Vietnamese sibling**,
  per-paragraph interleave (not chapter-level).
- **Poems / quotes / lists / blockquotes / preformatted code / definition lists**
  are treated the same way — `dispatch.html_to_paragraphs` /
  `dispatch.html_to_blocks` (thin wrappers over `scripts/content_blocks.py`
  `extract_paragraphs` / `extract_blocks`) capture `<p>, <h1-h6>, <blockquote>,
  <li>, <pre>, <dt>, <dd>` into translation, images keep position via
  `BLOCK_TAGS`; the same `TEXT_TAGS` list is the single source of truth for
  `assemble._text_nodes_for_bilingual` and `bilingual_coverage_audit`. Anything
  that slips through is caught by the spot-check.

### Vietnamese translation rules (baked into the subagent prompt)

1. **Natural Vietnamese prose first**: translate meaning, not surface syntax;
   break long source sentences into short natural ones.
2. **Preserve the author's first person**: `I asked AI...` → "Tôi đã hỏi AI…",
   never "tác giả hỏi AI…" — narrative closeness is the voice's core.
3. **Dialogue / jokes / wordplay keep their register and humor**: wit, deadpan,
   self-mockery must survive; rhyme may be re-arranged to rhyme in Vietnamese.
4. **Proper nouns / abbreviations**: keep Latin-script abbreviations (AI, LLM,
   RLHF, AGI) verbatim; transliterate names once, consistently, per glossary.
5. **Register: narrative plain prose, not academic**: short sentences, spoken
   rhythm, concrete examples over stiff literary clichés.
6. **Diacritics are mandatory** — no ASCII-only "chat spelling".

### Why this is gated up-front

Without these rules, default Opus drifts: (a) first person becomes "tác giả",
losing the narrative voice; (b) dialogue turns into textbook register; (c)
translated acronyms lose recall for the reader; (d) overall register drifts
toward essay prose. The Phase 3 cross-modal eval is the last gatekeeper.

## Output

This skill writes to:

- `<out_dir>/<book_stem>/glossary.json` — extracted glossary (per book)
- `<out_dir>/<book_stem>/state.json` — resume state
- `<out_dir>/<book_stem>/spec_terms.json` — **optional, user-authored**: per-book
  `{"terms": {source: Vietnamese}}` table agreed before translation starts. Loaded by
  `dispatch.load_fixed_terms()` and appended to the offline system prompt as lookup
  data (not as another rule). Absent file = previous behaviour.
  **Only the terms a chunk actually contains are injected**
  (`dispatch.select_terms_for_text`), so the table can be large without bloating
  every prompt: measured on a 328-term table over 260 chunks, the full table is
  6954 chars per chunk while the matching terms average 113 — a 98.4% reduction,
  and only 2 of 260 chunks match nothing. Broadcasting the whole table instead
  dilutes attention and the model reads past the instructions it needs.
  Matching is whole-token and case-sensitive for capitalised terms only, so
  `Weeks` (a physician) does not match "weeks" while `gut` still matches a
  sentence-initial "Gut". Matching normalizes straight/curly apostrophes,
  hyphen variants, and diacritics on both sides without rewriting the stored
  source key; an ALL-CAPS source spelling may match a Title Case proper key.

### Building a small, decision-focused term list

`scripts/build_terms.py` does **not** author an authoritative term table. It
combines mechanical candidates with one or more LLM proposal JSON files and
writes a ranked review queue. Source text is the judge of whether a key exists;
LLM proposals are always labelled `proposed_*`, and only the user may approve them.
Bibliography, index, notes, and publication-metadata pages are excluded from the
existence population. Missing proposals are retained under
`dropped_proposals`, never silently discarded.

```bash
python3 scripts/build_terms.py \
  --source source.epub \
  --proposals llm-proposals.json \
  --out terms-review.json
```

Proposal JSON may be a top-level list, `{"proposals": [...]}`,
`{"terms": [...]}`, or a conventional `{"terms": {source: zh}}` mapping. Rows
accept `en`, `zh`, and `group`, plus optional `entity_id`, `distinguish_from`,
`user_decided`, and `east_asian`. The last three make the reason for human
review explicit; East Asian names are marked to restore the original Han name
rather than accept phonetic transliteration. OpenCC and the validated
Simplified trigger set are mandatory: if either is unavailable, building fails
instead of silently skipping the zh check.

**This whole comparison path is optional** (decided 2026-09-09). The pipeline
does not translate a calibration chapter, and `build_terms.py` runs fine
without any of these flags — it just falls back to weaker ranking signals
(proposal-backed distinction, proper nouns, multi-word terms, low-frequency
words) instead of measured translation impact. Use it only for a book where
the ordering is worth an extra chapter of GPU time.

When aligned with-table and without-table chapter translations already exist,
provide all three aligned files explicitly:

```bash
python3 scripts/build_terms.py \
  --source whole-book.epub --proposals llm-proposals.json \
  --comparison-source chapter-source.txt \
  --baseline-translation chapter-without-terms.txt \
  --termed-translation chapter-with-terms.txt \
  --out terms-review.json
```

The three comparison files must contain the **same paragraph array in the same
order**, serialized as UTF-8 with one blank line between paragraphs. Save
`chapter-source.txt` from the exact paragraph list sent to the translator,
before chunking; do not reconstruct it later from raw EPUB nodes or chapter
HTML. Those representations can split one logical paragraph into many nodes
(measured 161/140 nodes versus 70 translated paragraphs), and unequal counts
fail closed. **The supported way to produce `chapter-source.txt` is `--comparison-chapter`**,
which reads `<book_dir>/chapters/item_NNN.html` through the same
`dispatch.html_to_paragraphs` the translator itself calls, so the array is
aligned by construction rather than by luck:

```bash
python3 scripts/build_terms.py \
  --source whole-book.epub --proposals llm-proposals.json \
  --comparison-chapter "<book_dir>/chapters/item_007.html" \
  --baseline-translation chapter-without-terms.txt \
  --termed-translation chapter-with-terms.txt \
  --out terms-review.json
```

`--comparison-source` takes a pre-saved array when you already have one.
`--comparison-page` remains an advanced alternative only when its extracted
node count is already known to align exactly; prefer the other two.

The ranking then uses `translation_change_count`—how many source occurrences
changed to the proposed wording—not raw source frequency. Every row includes
`ranking_reasons`. Without that experiment, explicit distinction/user-decision
metadata and word frequency are proxies: Zipf ≥4.3 is excluded as common;
3.3–4.3 is sent to human review only when backed by an LLM/user proposal or
when the mechanical candidate is a proper noun or multiword phrase; pure
mechanical mid-frequency single words remain reference. Zipf <3.3 is retained
as reference. Mechanical n-grams whose first or last token is a stopword are
removed. Proposal-backed rows sort ahead of pure mechanical rows; raw body
frequency is only the final tie-break and is disclosed as
`frequency_tiebreak:not_impact_evidence`, never presented as impact evidence.
The builder keeps a proposal spelling when it occurs literally; only missing
Title Case/sentence-case and narrow demonym variants are rewritten. Rewrites
choose the most frequent source spelling, preferring lowercase on ties, so a
title encountered first cannot turn a broadly matching lowercase key into a
case-sensitive one. A high
occurrence count alone never makes a term important.

The report also lists person-name token collisions, same-entity duplicate renderings
conflicts, Simplified trigger characters using the sentence-gate trigger set,
and mechanical extractor coverage by people/institutions/concepts. Generated
single-name forms are admitted only when unique within the book's person-name
population; true collisions remain manual. Do not copy `proposed_zh` into
`spec_terms.json` without user approval.
- `<out_dir>/<book_stem>/manifest.json` — full OPF spine manifest v2
- `<out_dir>/<book_stem>/chapters/item_NNN.html` — extracted source spine items
- `<out_dir>/<book_stem>/chapters/item_NNN_translation.txt` — per-item translation for `translate` items
- `<out_dir>/<book_stem>/translation_log/<chapter_id>.json` — per-chapter prompt, raw response, parsed translation, validation warnings, model, and marker counts
- `<out_dir>/<book_stem>/cover.jpg` (or `.png`) — extracted cover image, embedded into the output EPUB by `assemble.py` (3-strategy lookup: EPUB 3 `properties="cover-image"` → EPUB 2 `meta name="cover"` → id-contains-"cover" image)
- `<out_dir>/<book_stem>/images/` — every inline image from the source EPUB, flattened to bare filenames. `assemble.py` calls `html_to_blocks()` to interleave text-translation pairs with standalone image blocks (`<div><img/></div>` and `<figure>` wrappers); inline decorative imgs inside `<p>text<img/></p>` are dropped as visual markers
- `<out_dir>/<book_stem>_bilingual.epub` — final bilingual EPUB (the only artifact the user needs to keep)

All paths under user-provided `out_dir` (default: directory of input epub). The skill does NOT write to the agent's skills directory, system cache, git, or any other location.

## Fixtures

Two roles, kept distinct:

- **Deterministic test fixture** (pytest, `test/test_extract_epub.py` + `test/test_e2e.py`):
  `~/ghkb/interested/bilingual_book_maker/test_books/animal_farm.epub` — public-domain,
  ~50K input tokens, 10 body chapters. Stable, free to test against on every commit.
- **First-real-run target** is your choice — any book you legally own. Use the
  Phase 3 cross-modal eval to validate translation quality on the first chapter
  before fanning out to the rest of the book. The full pipeline (extract → glossary
  → style sample → subagent fan-out → assemble → 5 audit gates) is book-agnostic.

## Distribution

Disclaimer: this skill is intended for **public-domain works or books you
legally own**. Do not use it to translate copyrighted material you do not have
the right to reproduce. Per-book overrides (custom dedication / acknowledgments
paragraph translations, custom nav labels) live in
`<book_dir>/translations_extra.json` and `<book_dir>/spec_terms.json` — never in this repo.
