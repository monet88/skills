---
name: glossarion
description: Agent-native command-line interface for Glossarion AI novel translation suite. Use when translating light novels, web novels (EPUB, TXT), extracting and applying glossaries, retranslating failed chapters, checking translation quality (QA scan), or compiling translated HTML chapters into EPUB.
---

# glossarion

Agent-native CLI harness for Glossarion novel translation suite. Exposes Glossarion's headless backend (`HeadlessOwner`, `translation_pipeline`, `qa_scan_runtime`, `epub_converter`) directly to AI agents and command-line scripts with JSON output support.

## Pre-Flight Check (Mandatory on First Use in Session)

Before running `glossarion` for the first time in a session, check whether upstream `F:\CodeBase\Glossarion` has new commits:
1. Run `git -C "F:\CodeBase\Glossarion" fetch origin --tags && git -C "F:\CodeBase\Glossarion" status -sb`.
2. If behind `origin/main`: stash local patches (`git stash push`), `git pull --ff-only`, `git stash pop`, audit upstream changes per `F:\CodeBase\Glossarion\cli\AGENTS.md`, update `backend.py` / `glossarion_cli.py` if needed, and pass `python -m pytest -p no:xonsh "F:\CodeBase\Glossarion\cli\tests\test_glossarion_cli.py"` before proceeding.

## Core Capabilities

1. **Novel Translation (`glossarion novel translate`)**:
   - Translates EPUB and TXT files chunk by chunk while preserving `config.json` batch/delay/context defaults unless explicitly overridden.
   - Attaches pre-built glossaries (`--glossary`) and custom system prompts (`--prompt-file`, `--prompt`, or `--profile`).
   - Supports anti-glitch & anti-refusal flags (`--temperature 0.2`, `--multipass partial.b2`, `--fallback-keys`, `--thinking-level low|off`).
   - Supports chapter ranges (`--chapters 1-5` or comma lists `'18,34'`), concurrency (`--parallel-chapters 50`), and anti-rate-limit delays (`--delay 2`).
   - Resumes interrupted translations from saved chunks (`--resume / --no-resume`) or resets failed chapters inline (`--retranslate-failed`).
   - Exits non-zero (`exit 1`) whenever `success` is `False` (translation, chunk, retranslate, glossary extract, manga) so shell `&&` chains fail fast.
   - Supports Multi-Instance key & payload isolation (`--instance <N>`, e.g. `--instance 2`) so multiple novels can be translated concurrently without colliding on `Payloads/`, watchdog files, or API key pools.
   - Compiles finished translated HTML files into a packaged `.epub` and `chapter-<N>.txt` files (`--compile-epub`).

1b. **Stepped N-Chapter Chunk Pipeline (`glossarion novel chunk`)**:
   - Auto-resolves the next `N` untranslated chapters (`--chunk-size 100`: `1-100` -> `101-200` -> `201-300`...) from `translation_progress.json`.
   - Extracts & cleans glossary for that chunk, translates the chunk with `temperature=0.2` and `multipass=partial.b2`, and compiles `.epub` + `chapter-<N>.txt`.
   - Supports `--dry-run` to preview the next chunk range without calling APIs.

2. **Retranslation of Failed Chapters (`glossarion novel retranslate`)**:
   - Resets failed, QA-failed, or specified chapters (`--chapters 3,5`) in `translation_progress.json`, moves their stale translated HTML into `<output>/_retranslate_backup/`, and re-runs translation.
   - Requires an explicit target: pass `-r/--chapters` or `--failed-only`. `--all-selected` without `-r` aborts instead of resetting every chapter, and `--instance <N>` aborts when that slot has no API keys (rather than saving empty chapters).
   - `status: completed` alone proves nothing — a chapter can be completed with a 0-byte or recap `response_chapter-NNN.html`. Spot-check output sizes (>2 KB, real chapters are 10–25 KB) before trusting a batch.
   - QA `potential_truncation` is usually a false positive when the flagged text (translator watermark, `Footnotes:`, hanja) exists in the source `chapter-<N>.txt`. Clear the flag instead of retranslating; only a short output (ratio < 0.6 of source) or a recap reply is a real failure.

3. **Glossary Extraction, Cleaning & Auditing (`glossarion glossary extract` / `clean` / `audit`)**:
   - Scans EPUB or TXT to extract character names, locations, and skills into a dictionary file.
   - Automatically strips bare generic honorific rows (`Sir`, `Lord`, `Master`, `Elder`, etc.) via `--clean / --no-clean` (default `--clean`) or standalone `glossarion glossary clean -i <csv/json> --sync-to <sidecar_path>`.
   - `glossarion glossary audit -i <csv/json> --fail-on-conflicts --json` catches alias-vs-raw collisions, Korean/Pinyin romanization splits, truncated compound-surname rows, non-standard gender tags, and stale descriptions before translation.

4. **QA Quality & Name-Drift Scanners (`glossarion qa scan` / `names` / `clear`)**:
   - `qa scan`: checks translated chapters against source for AI hallucinations, leftover foreign characters, and repetitive sentences (`--mode quick|strict|ai-hunter|custom`, `--workers <N>`).
   - `qa names`: fast pre-filter check for missing canonical glossary names in translated chapters, stray markdown headers (`## ` / `**`), and `<2KB` stub chapters (`--fail-on-issues`).
   - `qa clear`: clears verified false-positive `qa_failed` flags in `translation_progress.json` (`-r "208,335"` or `--all`).

5. **EPUB Compilation (`glossarion novel compile` / `glossarion epub build`)**:
   - Reassembles translated HTML chapter folders into a valid `.epub` file (pass `--title "<Book Title>"` to update `metadata.json` before compiling) and exports `chapter-<N>.txt` files.

6. **Configuration & Profile Management (`glossarion config list-profiles`, `list-models`, `save-profile`, `show`, `set`)**:
   - Lists available prompt profiles (`active_profile`) and configured model routes (`custom_prefix_routes`) from `config.json`.
   - Inspects sanitized config (`config show`, secrets redacted) and updates settings (`config set -m ... --temperature 0.2 --set key=val`) while preserving encrypted keys and syncing `%TEMP%\_MEI*\config.json`.
   - Saves custom `system_prompt.md` and `glossary_extract_prompt.md` into `config.json` (`prompt_profiles` + `glossary_prompt_profiles.balanced_full`) and syncs to `%TEMP%\_MEI*\config.json` via `glossarion config save-profile`.

7. **Google Drive Sync, Share via Link & Library (`glossarion drive`, `glossarion share`, `glossarion library`)**:
   - `glossarion drive status|login|logout|config|sync`: OAuth2 PKCE login, configure sync mode (`compiled|full|full_raw`) & Drive folder, and sync output folders or compiled EPUB/PDFs (also auto-syncs on `compile_translated_epub` when enabled & signed in).
   - `glossarion share status|upload|links|delete`: Upload compiled EPUB/PDFs to `gdrive`, `gofile`, `litterbox`, `send`, `pixeldrain`, or `transferit` handoff (`--accept-consent`).
   - `glossarion library list`: List completed and raw books registered in the Glossarion Library.

## Quick Reference

```bash
# 0. Stepped 100-chapter chunk pipeline (extract glossary -> clean -> translate -> compile EPUB/TXT)
glossarion novel chunk \
  --input "path/to/novel.epub" \
  --chunk-size 100 \
  --prompt-file "path/to/system_prompt.md" \
  --glossary-prompt-file "path/to/glossary_extract_prompt.md" \
  --model "cli/gemini-4-hydrogen" \
  --json

# 1. Translate an EPUB with a glossary and auto-compile
glossarion novel translate \
  --input "path/to/novel.epub" \
  --glossary "path/to/glossary.json" \
  --model "cli/gemini-4-hydrogen" \
  --profile "Korean_BeautifulSoup" \
  --target-lang "Vietnamese" \
  --chapters 1-5 \
  --parallel-chapters 2 \
  --compile-epub \
  --json

# 2. Retranslate failed or specific chapters
glossarion novel retranslate \
  --input "path/to/novel.epub" \
  --chapters "3,5" \
  --all-selected \
  --json

# 3. Extract, clean & audit glossary from a novel
glossarion glossary extract \
  --input "path/to/novel.epub" \
  --model "cli/gemini-4-hydrogen" \
  --prompt-file "path/to/glossary_prompt.txt" \
  --chapters "1-10" \
  --target-lang "Vietnamese" \
  --output "path/to/glossary.json" \
  --json
glossarion glossary audit --input "path/to/glossary.csv" --fail-on-conflicts --json

# 4. Compile translated folder back into an EPUB (optionally updating title)
glossarion epub build \
  --input "path/to/translated_folder" \
  --output "finished.epub" \
  --title "Vietnamese Title" \
  --json

# 5. Run QA Scan, Name-Drift Check & Clear False-Positive Flags
glossarion qa scan \
  --source "path/to/novel.epub" \
  --translated "path/to/translated_folder" \
  --mode quick \
  --json
glossarion qa names \
  --source "path/to/novel.epub" \
  --translated "path/to/translated_folder" \
  --fail-on-issues \
  --json
glossarion qa clear \
  --translated "path/to/translated_folder" \
  --chapters "208,335" \
  --json

# 6. Check live glossary, translation (including stub_chapters <2KB), & QA status
glossarion novel status --input "path/to/novel.epub" --json

# 7. Save custom prompts into config.json and list profiles/models
glossarion config save-profile -n "<Name>" --system-prompt-file system_prompt.md --glossary-prompt-file glossary_extract_prompt.md --activate --json
glossarion config list-profiles --json
glossarion config list-models --json

# 8. Translate manga (supports --ocr-provider, --font, -g/--glossary, --profile, --delay, -r, --glossary-only)
glossarion manga translate -i "path/to/manga_dir" -m "cli/gemini-4-hydrogen" --ocr-provider custom-api -s English -t Vietnamese --inpaint-method local --profile Manga_KR -g "path/to/glossary.csv" --delay 0.2 --font "C:/Windows/Fonts/segoeuib.ttf" --json
```
