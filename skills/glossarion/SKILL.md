---
name: glossarion
description: Agent-native command-line interface for Glossarion AI novel translation suite. Use when translating light novels or web novels (EPUB, TXT), extracting/cleaning/auditing glossaries, retranslating failed chapters, checking translation quality (QA scan), compiling EPUB/TXT outputs, or translating manga.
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
```

## 3. Safe Read & QA Checks

- `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts` — catch alias/romanization/truncation conflicts before translating.
- `glossarion --json qa names -s <novel.epub> -t <translated_dir> --fail-on-issues` — fast check for missing glossary names, markdown leaks, and `<2KB` stub chapters.
- `glossarion --json qa scan -s <novel.epub> -t <translated_dir> --mode quick` — default to `--mode quick`; never chain `--mode ai-hunter` right after `--mode strict` (CPU/thermal guardrail).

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
- Do **not** pass `cli/commandcode/*` or `cli/ds/deepseek-flash`; prefer `cli/gemini-4-hydrogen` (or configured fallback `cli/claude-sonnet-5-5`).
- Do **not** pass `--pixeldrain-key` on the CLI when `PIXELDRAIN_API_KEY` env var can be used.

## 6. Three Canonical Examples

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
