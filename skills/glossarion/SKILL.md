---
name: glossarion
description: Agent-native CLI for the Glossarion novel and manga translation suite. Use when translating light/web novels (EPUB, TXT), filling missing chapters, continuing from another group's Vietnamese translation, refining rough Vietnamese prose, extracting/cleaning/auditing glossaries, retranslating failed chapters, choosing QA scan modes, compiling EPUB/TXT outputs, or translating manga.
---

# glossarion

Agent-native CLI for the Glossarion novel & manga translation suite (`glossarion` on PATH).

## 1. Verify & Preflight (`doctor`)

Always start a session by verifying the installed CLI, config decryption, and dependencies:

```bash
command -v glossarion
glossarion --json doctor
```

## 2. Discover & Resolve Before Acting

Use discovery and status commands instead of guessing paths or slugs:

```bash
glossarion --json novel list --limit 20
glossarion --json novel resolve <slug-or-query>
glossarion --json novel status -i <slug-or-epub>
```

Check `exists: true` in `novel status` before assuming a novel has translation state. Inspect config safely with bounded output:

```bash
glossarion --json config show
glossarion --json config show --key prompt_profiles
glossarion --json config list-models
glossarion --json config test-keys -c D:\Novel-Translate\config-free.json --instance 2
```

## 3. Safe Read & QA Checks

- `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts` — catch alias/romanization/truncation conflicts before translating.
- `glossarion --json qa names -s <novel.epub> -t <translated_dir> --fail-on-issues` — fast check for missing glossary names, untranslated chapter headings, markdown leaks, and `<2KB` stub chapters (hyphen-vs-space Romaja variants are reported separately in `formatting_variant_findings`).
- `glossarion --json qa fix -t <translated_dir> [-s <novel.epub>] [--auto-retranslate]` — deterministically fixes `Chapter N:` -> `Chương N:` headings, strips leaked `Split Marker` lines, and detects/retries merged-batch chapters.
- `glossarion --json qa scan -s <novel.epub> -t <translated_dir> --mode quick` — skips LLM `ai_truncation` by default in `quick` mode and on `novel translate` (pass `--ai-truncation` to enable). See QA Scan Mode Selection below.

### QA Scan Mode Selection & Token Cost

`--mode quick`, `--mode strict` (`aggressive`), and `--mode ai-hunter` are **0-token local CPU/RAM** checks: `--mode` only changes cross-chapter duplicate detection, while per-chapter quality checks run identically in every mode. Only `check_ai_truncation_detection` (configured in `config.json`, independent of `--mode`) calls an LLM API (~1 small request per chapter when enabled with a valid key pool).

1. **`--mode quick` — Default after every translation**
   - Catches all core per-chapter defects: word-count ratio mismatch, foreign-script residue, repetition, AI artifacts, broken HTML tags, missing ending punctuation, plus adjacent-chapter duplicates.
2. **`--mode strict` (`aggressive`, uses `datasketch` MinHash LSH) — Run only when suspecting non-adjacent duplicate chapters**
   - Crawl sources with messy/split-part chapter lists prone to re-posting old chapters at distant positions.
   - Multi-batch or merged translation jobs, or manual `translation_progress.json` edits risking index shift (two different chapter numbers holding the same text).
   - Multi-chapter batching where context bleed may have duplicated passages across 2–3 nearby chapters.
3. **`--mode ai-hunter` — Rarely needed; run only on small scopes (`<= 100` chapters)**
   - Use only when AI appears to have paraphrased/recycled the same scene across chapters with low literal overlap (`similarity: 0.30`) that `strict` missed. Never run on multi-hundred-chapter books and never chain immediately after `--mode strict` (CPU/thermal guardrail, `max_workers <= 4`).
4. **`check_ai_truncation_detection` (low token cost, run once before publishing)**
   - Enable when using models prone to early stopping or on long chapters (`> 3,000` words) that may lose 1–2 final paragraphs while still ending with valid punctuation and staying inside `0.7x–1.5x` word-count ratio. Set `"check_ai_truncation_detection": false` in `config.json` when strict 0-token scans are required.

## 4. Intended Write / Translation Paths

Use `--dry-run` first on destructive or batch-mutating commands (`novel chunk`, `novel retranslate`, `glossary clean`, `qa clear`, `config set`, `drive sync`, `share delete`):

```bash
glossarion --json novel retranslate -i <novel.epub> -r "3,5" --all-selected --dry-run
glossarion --json qa clear -t <translated_dir> -r "208,335" --dry-run
```

For concurrent runs alongside the GUI or another CLI job, pass `--instance 2` to isolate `Payloads/` and API key pools. Under `--json`, stdout emits only JSON while progress logs go to stderr.

## 5. Do Not Do Without Explicit User Approval

- Do **not** run `novel retranslate --all-selected` without an explicit `-r/--chapters` range.
- Do **not** run `qa clear --all` without verifying flagged chapters are false positives (e.g., `potential_truncation` text exists in source `chapter-<N>.txt`).
- Do **not** publish or upload (`drive sync`, `share upload`, `share delete`) unless requested.
- Do **not** pass `cli/commandcode/*` or `cli/ds/deepseek-flash`; prefer `cli/gemini-4-hydrogen` (or configured fallback `cli/claude-sonnet-5-5`). For free-tier Gemini keys, pass `-c D:\Novel-Translate\config-free.json --instance 2 -m gemini-3.5-flash-lite` (manage keys via `config import-keys`, `config set-key-enabled`, `config test-keys`).
- Do **not** pass `--pixeldrain-key` on the CLI when `PIXELDRAIN_API_KEY` env var can be used.

## 6. Specialized Playbooks & Canonical Examples

For multi-step recovery, continuation, or prose-editing workflows, read [`references/playbooks.md`](references/playbooks.md) before running commands:

- **Playbook A — Missing Chapters (Gap-Fill):** Inventory gaps, verify boundary alignment against raw, translate only the missing `-r` ranges with the existing glossary, QA, merge, and rebuild EPUB.
- **Playbook B — Continue From Existing Vietnamese Chapters (e.g., 250/1,000 VI):** Audit 1:1 alignment up to boundary `N`, canon-lock proper nouns from `1..N` VI before `glossary audit`, match style via `novel-prompt`, translate `(N+1)..M`, QA, and stitch.
- **Playbook C — Refine Rough Vietnamese (MTL / Convert):** Prefer translating fresh from raw if available (using VI only for name canon); if VI-only, run `novel translate` with the VI->VI Editor prompt and audit `word_count_ratio` (`0.85–1.15`).
- **Playbook D — Ongoing Update (`1..N` Done -> `(N+1)..M`):** Preserve `1..N` EPUB keys, extract/audit glossary for `(N+1)..M` only, translate `(N+1)..M`, QA, and rebuild EPUB.
- **Playbook E — Blocked / Stub Chapter Recovery:** Inspect raw chapter, **ask the user which fallback model to use** before retrying `novel retranslate`, or translate directly into `response_chapter-<NNN>.html` if benign content is still refused.
- **Playbook F — Post-Translation Drift & Pronoun Fix:** Audit glossary, use `qa names` to scope files, patch pure spelling drift directly (`0` tokens) or retranslate only affected `-r` chapters for pronoun/gender fixes.
- **Playbook G — Mid-Book Source Language Switch (e.g., EN -> KR/CN):** Align `N` -> `N+1`, bridge new-language raw keys to established `1..N` Vietnamese names, refresh prompts via `novel-prompt`, translate, QA, and stitch.
- **Playbook H — Hybrid Agent + Free-Tier Pool:** Agent creates prompt pack, translates opening 10–20 ch + extracts/audits glossary (`novel-trans`), offloads 50–100 ch bulk translation to `config-free.json --instance 2` (`gemini-3.5-flash-lite`), then takes back zero-token QA, surgical repair, and `epub build`.

```bash
# 1. Stepped 100-chapter pipeline (extract glossary -> clean -> translate -> compile EPUB + TXT)
glossarion --json novel chunk -i "D:\novtales-node\<slug>\<slug>.epub" -n 100 --prompt-file system_prompt.md --glossary-prompt-file glossary_extract_prompt.md -m "cli/gemini-4-hydrogen"

# 2. Retranslate specific failed chapters safely (single-chapter, no request merging)
glossarion --json novel retranslate -i "D:\novtales-node\<slug>\<slug>.epub" -g "D:\Novel-Translate\Glossary\<slug>\<slug>_glossary.csv" -m "cli/gemini-4-hydrogen" -r "4,5" --parallel-chapters 1 --context-mode off --all-selected --compile-epub

# 3. Run QA name-drift check and compile EPUB + chapter-<N>.txt
glossarion --json qa names -s "D:\novtales-node\<slug>\<slug>.epub" -t "D:\Novel-Translate\<slug>" --fail-on-issues && glossarion --json epub build -i "D:\Novel-Translate\<slug>"
```

## 7. Upstream Maintenance (Only When Updating `F:\CodeBase\Glossarion`)

If `git -C "F:\CodeBase\Glossarion" fetch origin --tags && git -C "F:\CodeBase\Glossarion" status -sb` shows new upstream commits, pull with `--ff-only`, audit the 5 seams in `F:\CodeBase\Glossarion\cli\AGENTS.md`, and run `python -m pytest -p no:xonsh F:\CodeBase\Glossarion\cli\tests\test_glossarion_cli.py -q`.
