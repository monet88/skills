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
glossarion --json config placeholders [--name <placeholder>]
glossarion --json glossary gender -i <glossary.csv> [--conflicts-only]
```

## 3. Safe Read & QA Checks

- `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts` — catch alias/romanization/truncation conflicts before translating.
- `glossarion --json glossary gender -i <glossary.csv> [--conflicts-only]` — inspect tracked gender conflicts and `exclude` (`Exclude Gender Column`) decisions.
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

Use `--dry-run` first on destructive or batch-mutating commands (`novel chunk`, `novel retranslate`, `glossary clean`, `glossary gender`, `glossary refine`, `qa clear`, `config set`, `config placeholders`, `drive sync`, `share delete`):

```bash
glossarion --json novel retranslate -i <novel.epub> -r "3,5" --all-selected --dry-run
glossarion --json qa clear -t <translated_dir> -r "208,335" --dry-run
glossarion --json glossary gender -i <glossary.csv> --raw-name "<name>" --decision exclude --dry-run
glossarion --json glossary refine -g <glossary.csv> --types "character,terms" --dry-run
glossarion --json config set --no-surnames --dry-run
glossarion --json config placeholders --name surname_tracking_instruction --conditions "entry_type:surnames" --dry-run
```

For concurrent runs alongside the GUI or another CLI job, pass `--instance 2` to isolate `Payloads/` and API key pools. Under `--json`, stdout emits only JSON while progress logs go to stderr.
- **agx Gemini Web (`config-agx.json`, `-m agx/gemini-4-hydrogen`):** agx's `hydrogen` / gateway `gemini-4-hydrogen` is the Gemini Web fast slot, now served by **Helium** (Hydrogen's next generation; the gateway log shows `gemini-4-hydrogen -> Helium`, which is expected). Launch foreground `agx gateway start -e low --feature-mode chat` inside a persistent daemon (`IsDaemon: true`; `--daemon` and `Start-Process` both die with the ephemeral Windows shell, and omitting `-e low --feature-mode chat` defaults to slow `effort=high` `remy` agent mode). Before **every** chunk run `python -X utf8 <skill_dir>/scripts/agx_canary.py --chapter <src chapter-N.txt> --system-file <novel system_prompt.md> --heal` (exit `0` healthy, `1` stub/refusal/short/parity/slow, `2` gateway down). Always pass the novel's real `system_prompt.md`: with a bare prompt Gemini Web refused *Lord of Mysteries 2* as copyrighted and returned a 1.1 KB summary with `<Elicitation>` chips (longer than 400 chars, so `_classify_short_web_stub()` does not catch it; `qa scan` word-count ratio does), while the literary-translator prompt translated it fully. A degraded gateway session answers HTTP 200 with `"I encountered an error..."` stubs, 85–175 s replies, or silently falls back to `4 Hydrogen` / `3.5 Flash-Lite` in the gateway log, even with plenty of Ultra quota left: the gateway caches Gemini Web session state and it goes stale after ≈2 h of continuous use. Fix = `agx sync` + gateway restart (`agx login --cdp -y` failed in that state and is not needed; use `agx login --cdp-login` only when sync reports logged out). For multi-hour runs, restart the gateway with `agx sync` before every 50-chapter chunk. Then run `--parallel-chapters 1 --delay "2-4" --context-mode off --no-compile-epub --no-qa-scan` with `"request_merging_enabled": false`.
  - **Measured throughput (2026-12-18, low/chat, real `system_prompt.md` + compressed glossary):** *Lord of Mysteries 2* ch 264–313 (50 ch, mean 1,705 EN words) on Helium: glossary extract **61 s** (parallel), translate **1,387 s** (≈23 min, ≈27.7 s/chapter all-in); request mean 23.2 s, median 21.3 s, p90 27 s, max 55.5 s (≈13.6 s per 1,000 EN words). Earlier 10-ch run on 4 Hydrogen (~2,100 words): 340 s. Estimate a chunk as `80 s + N × (13.5 s × kwords + 3 s)` ≈ `80 s + N × 27 s` for 1.7–2.1k-word chapters: 50 ch ≈ 24 min, 100 ch ≈ 46 min (≈130 ch/h). Add one `-r` retry pass per chunk (≈2.5 min): 4/50 chapters (8%) hit Gemini Web `prohibited` filters, were marked `qa_failed` with header-only files, and all 4 succeeded on an immediate re-run of the same range; send chapters that fail twice to `novel-trans`.
- **Scattered gap recovery (`>= 3` chapters):** When intermediate chapters are already `completed` on disk, delete the bad stub files/progress entries and run one `-r "first-last"` pass instead of a comma list so EPUB/glossary setup runs once.

## 5. Do Not Do Without Explicit User Approval

- Do **not** run `novel retranslate --all-selected` without an explicit `-r/--chapters` range.
- Do **not** run `qa clear --all` without verifying flagged chapters are false positives (e.g., `potential_truncation` text exists in source `chapter-<N>.txt`).
- Do **not** publish or upload (`drive sync`, `share upload`, `share delete`) unless requested.
- **Default translation path (`Playbook H`):** Extract/audit glossary on agent quota (`novel-trans`), then offload bulk translation to free-tier Gemini keys (`-c D:\Novel-Translate\config-free.json --instance 2 -m gemini-3.5-flash-lite --no-fallback-keys`; manage keys via `config import-keys`, `config set-key-enabled`, `config test-keys`). Use gateway `cli/gemini-4-hydrogen` (or fallback `cli/claude-sonnet-5-5`) **only as fallback** when the free-tier pool is exhausted or chapters fail/block. **When `glossarion novel translate` stops early with `error_code: "ALL_FREE_KEYS_EXHAUSTED"`:** report completed chapters + remaining gap, and **ask the user whether to continue using agx Gemini Web (`config-agx.json`, after a passing canary), gateway (`cli/gemini-4-hydrogen`), or coding agent (`novel-trans`)** — never switch silently. Do **not** pass `cli/commandcode/*` or `cli/ds/deepseek-flash`.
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
- **Playbook H — Default: Hybrid Agent + Free-Tier Pool / agx Lane:** Agent creates prompt pack, translates opening 10–20 ch + extracts/audits glossary (`novel-trans`), offloads 50–100 ch bulk translation to `config-free.json --instance 2` (`gemini-3.5-flash-lite --no-fallback-keys`) or, when the user chooses agx, to `config-agx.json` behind `agx_canary.py`, then takes back zero-token QA, surgical repair, and `epub build`. (Gateway `cli/gemini-4-hydrogen` is fallback-only.)

```bash
# 1. Default bulk translation chunk (after agent-side novel-trans glossary audit)
glossarion --json novel translate -i "D:\novtales-node\<slug>\<slug>.epub" -g "D:\Novel-Translate\Glossary\<slug>\<slug>_glossary.csv" -c "D:\Novel-Translate\config-free.json" --instance 2 -m "gemini-3.5-flash-lite" --prompt-file system_prompt.md -o "D:\Novel-Translate\<slug>" -t Vietnamese -r "1-100" --temperature 0.2 --multipass partial.b2 --relations --no-fallback-keys --no-compile-epub --no-qa-scan

# 2. Retranslate specific failed chapters safely (config-free default; swap -m "cli/gemini-4-hydrogen" without -c only as fallback)
glossarion --json novel retranslate -i "D:\novtales-node\<slug>\<slug>.epub" -g "D:\Novel-Translate\Glossary\<slug>\<slug>_glossary.csv" -c "D:\Novel-Translate\config-free.json" --instance 2 -m "gemini-3.5-flash-lite" -r "4,5" --parallel-chapters 1 --context-mode off --all-selected --compile-epub

# 3. Run QA name-drift check and compile EPUB + chapter-<N>.txt
glossarion --json qa names -s "D:\novtales-node\<slug>\<slug>.epub" -t "D:\Novel-Translate\<slug>" --fail-on-issues && glossarion --json epub build -i "D:\Novel-Translate\<slug>"
```

## 7. Upstream Maintenance (Only When Updating `F:\CodeBase\Glossarion`)

If `git -C "F:\CodeBase\Glossarion" fetch origin --tags && git -C "F:\CodeBase\Glossarion" status -sb` shows new upstream commits, pull with `--ff-only`, audit the 5 seams in `F:\CodeBase\Glossarion\cli\AGENTS.md`, and run `python -m pytest -p no:xonsh F:\CodeBase\Glossarion\cli\tests\test_glossarion_cli.py -q`.
