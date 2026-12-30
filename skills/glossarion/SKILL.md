---
name: glossarion
description: Agent-native CLI for the Glossarion novel, manga, and video subtitle translation suite. Use when translating light/web novels (EPUB, TXT), filling missing chapters, continuing from another group's Vietnamese translation, refining rough Vietnamese prose, extracting/cleaning/auditing glossaries, retranslating failed chapters, choosing QA scan modes, compiling EPUB/TXT outputs, translating manga, or probing/transcribing/translating video/audio subtitles.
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
- `glossarion --json glossary links -g <glossary.csv>` — list `same_character` links stored in the relations tracker sidecar.
- `glossarion --json qa names -s <novel.epub> -t <translated_dir> -g <glossary.csv> --fail-on-issues` — fast check for missing glossary names, untranslated chapter headings, markdown leaks, and `<2KB` stub chapters (always pass `-g` when `<translated_dir>` is nested as `<parent>/<sub-ws>`; hyphen-vs-space Romaja variants are reported separately in `formatting_variant_findings`).
- `glossarion --json qa fix -t <translated_dir> [-s <novel.epub>] [--auto-retranslate]` — deterministically fixes `Chapter N:` -> `Chương N:` headings, strips leaked `Split Marker` lines, and detects/retries merged-batch chapters.
- `glossarion --json qa scan -s <novel.epub> -t <translated_dir> --mode quick` — skips LLM `ai_truncation` by default in `quick` mode and on `novel translate` (pass `--ai-truncation` to enable). Read results from `<translated_dir>/validation_results.json` (JSON list; avoid redirecting stderr via `*>`). See QA Scan Mode Selection below.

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

Use `--dry-run` first on destructive or batch-mutating commands (`novel chunk`, `novel retranslate`, `novel update-epub`, `glossary clean`, `glossary gender`, `glossary refine`, `qa clear`, `qa ignore`, `qa unignore`, `config set`, `config placeholders`, `drive sync`, `share delete`):

```bash
glossarion --json novel retranslate -i <novel.epub> -r "3,5" --all-selected --dry-run
glossarion --json novel update-epub -s <old.epub> -n <new.epub> [--output-dir <dir>] --dry-run
glossarion --json qa clear -t <translated_dir> -r "208,335" --dry-run
glossarion --json qa ignore -t <translated_dir> -r "208,335" --dry-run
glossarion --json glossary gender -i <glossary.csv> --raw-name "<name>" --decision exclude --dry-run
glossarion --json glossary link -g <glossary.csv> --main "<raw_main>" --alias "<raw_alias>"
glossarion --json glossary history track --on -g <glossary.csv>
glossarion --json glossary refine -g <glossary.csv> --types "character,terms" --dry-run
glossarion --json config set --no-surnames --dry-run
glossarion --json config placeholders --name surname_tracking_instruction --conditions "entry_type:surnames" --dry-run
```

For illustrated EPUBs where original artwork should stay untouched (no OCR/image translation), pass `--no-image-translation` on `novel translate` (sets both config and `ENABLE_IMAGE_TRANSLATION=0` for the run and restores the previous env afterwards). For concurrent runs alongside the GUI or another CLI job, pass `--instance 2` to isolate `Payloads/` and API key pools. Under `--json`, stdout emits only JSON while progress logs go to stderr.
- **agx Gemini Web (`config-agx.json`, `-m agx/gemini-helium`):** `helium` / gateway `gemini-helium` is the Gemini Web fast slot (replaces Hydrogen; gateway log shows `gemini-helium -> Helium`). For multi-chunk runs, use `scripts/agx_run.py` (per-chunk `agx sync` + fresh gateway + append-mode `gateway-<A>-<B>-p<N>.log` + `agx_canary.py` + downgrade watchdog); details and measured LoM2 throughput live in [`references/playbooks.md`](references/playbooks.md) (Playbook H step 3b). When editing scripts here, test against `F:\CodeBase\skills\...` before syncing installed copies with `npx skills update`.
- **Scattered gap recovery (`>= 3` chapters):** When intermediate chapters are already `completed` on disk, delete the bad stub files/progress entries and run one `-r "first-last"` pass instead of a comma list so EPUB/glossary setup runs once.
- **Workspace task hygiene & subcommands:** Before patching or retranslating a workspace manually, run `manage_task(list)` and kill any stale job touching that same workspace (avoids overwriting `response_ch_*.html` / `translation_progress.json`). On long runs, set `NotificationTimeoutSeconds` instead of polling loops, and run `glossarion --help` / `<group> --help` instead of guessing subcommand names.
- **Merging & header cache checks (19+/retry):** Pass `--no-request-merging` (or set `request_merging_enabled: false` / `request_merge_count: 1` in config, or use `--parallel-chapters 1`) when translating 19+/gore novels or recovering skipped/merged chapters so one flagged chapter cannot drag neighboring chapters into `PROHIBITED_CONTENT`/`SPLIT_FAILED` or swallow adjacent text (`DISABLE_CHAPTER_MERGING=1` only disables EPUB extraction merging of `Section`/`Chapter` pairs, **not** API request merging). After header translation, verify `translated_headers.txt` has `0` source Hangul/CJK entries before bulk runs (`translate_headers_standalone.py` can still report `Successfully translated: N` while keeping untranslated source fallbacks).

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
- **Playbook E — Blocked / Stub Chapter Recovery:** Auto-recover without asking: inspect raw chapter, patch minor foreign-script/heading/metadata residue in place (`qa fix` + surgical edit), and retranslate heavy/blocked failures (`word_count_mismatch`, `PROHIBITED_CONTENT`, raw-script copy, truncated output) directly into `response_chapter-<NNN>.html` via `novel-trans`.
- **Playbook F — Post-Translation Drift & Pronoun Fix:** Audit glossary, use `qa names` to scope files, patch pure spelling drift directly (`0` tokens) or retranslate only affected `-r` chapters for pronoun/gender fixes.
- **Playbook G — Mid-Book Source Language Switch (e.g., EN -> KR/CN):** Align `N` -> `N+1`, bridge new-language raw keys to established `1..N` Vietnamese names, refresh prompts via `novel-prompt`, translate, QA, and stitch.
- **Playbook H — Default: Hybrid Agent + Free-Tier Pool / agx Lane:** Agent creates prompt pack, translates opening 10–20 ch + extracts/audits glossary (`novel-trans`), offloads 50–100 ch bulk translation to `config-free.json --instance 2` (`gemini-3.5-flash-lite --no-fallback-keys`) or, when the user chooses agx, to `config-agx.json` behind `agx_canary.py`, then automatically fixes minor `qa_failed` in place (`qa fix` + surgical script), retranslates heavy/blocked `qa_failed` via `novel-trans` without asking, runs zero-token QA, and runs `epub build`. (Gateway `cli/gemini-4-hydrogen` is fallback-only.)

```bash
# 1. Default bulk translation chunk (after agent-side novel-trans glossary audit)
glossarion --json novel translate -i "D:\novtales-node\<slug>\<slug>.epub" -g "D:\Novel-Translate\Glossary\<slug>\<slug>_glossary.csv" -c "D:\Novel-Translate\config-free.json" --instance 2 -m "gemini-3.5-flash-lite" --prompt-file system_prompt.md -o "D:\Novel-Translate\<slug>" -t Vietnamese -r "1-100" --temperature 0.2 --multipass partial.b2 --relations --no-fallback-keys --no-compile-epub --no-qa-scan

# 2. Retranslate specific failed chapters safely (config-free default; swap -m "cli/gemini-4-hydrogen" without -c only as fallback)
glossarion --json novel retranslate -i "D:\novtales-node\<slug>\<slug>.epub" -g "D:\Novel-Translate\Glossary\<slug>\<slug>_glossary.csv" -c "D:\Novel-Translate\config-free.json" --instance 2 -m "gemini-3.5-flash-lite" -r "4,5" --parallel-chapters 1 --context-mode off --all-selected --compile-epub

# 3. Run QA name-drift check and compile EPUB + chapter-<N>.txt
glossarion --json qa names -s "D:\novtales-node\<slug>\<slug>.epub" -t "D:\Novel-Translate\<slug>" --fail-on-issues && glossarion --json epub build -i "D:\Novel-Translate\<slug>"
```

## 7. Video & Audio Subtitles (`glossarion video`, v9.15.35+)

Probe tracks and existing progress before translating:

```bash
glossarion --json video probe -i <video.mkv>
glossarion --json video status -i <video.mkv> [-o <output_dir>]
```

Run headless subtitle translation or speech transcription (always preview with `--dry-run` first):

```bash
# Existing embedded track (use --sub-file <sub.srt> for external subtitle; --track <idx> required for --source ocr)
glossarion --json video translate -i <video.mkv> -c <config.json> --source existing --track 2 -t Vietnamese --output-mode mux --dry-run

# Speech transcription (local KoboldCpp Whisper GPU/CPU or API transcription key)
glossarion --json video translate -i <video.mkv> -c <config.json> --source transcribe --backend local --source-lang auto -t Vietnamese --output-mode mux [--container same|mkv] [--format same|srt|ass|vtt] [--style-mode keep|custom] [--font-file <font.ttf>] [-g <glossary.csv>] [-m <model>] [-o <output_dir>] [--parallel-chapters <N>] [--delay <sec>] [--temperature <T>] [--instance <N>]
```

Constraints: `--sub-file` and `--track` are mutually exclusive and cannot be combined with `--source transcribe`; `--source ocr` requires `--track <stream_index>`. Use `--output-mode files` to write standalone subtitle files without muxing. `video status -o <dir>` checks `<dir>/video_job.json` and falls back to `<dir>/<stem>/video_job.json`.

## 8. Upstream Maintenance (Only When Updating `F:\CodeBase\Glossarion`)

If `git -C "F:\CodeBase\Glossarion" fetch origin --tags && git -C "F:\CodeBase\Glossarion" status -sb` shows new upstream commits, pull with `--ff-only`, audit the 5 seams in `F:\CodeBase\Glossarion\cli\AGENTS.md`, and run `python -m pytest -p no:xonsh F:\CodeBase\Glossarion\cli\tests\test_glossarion_cli.py -q`.
