# Glossarion Translation Playbooks

Standard workflows for gap-filling, continuing from another group's Vietnamese chapters, and refining rough Vietnamese prose.

---

## Playbook A — Missing Chapters (Gap-Fill)

Use when an existing Vietnamese translation is missing specific chapters or arcs while a raw source (`EPUB` or `TXT`) is available.

1. **Inventory missing chapters and check state:**
   - Check `glossarion --json novel status -i <slug>` and list `chapter-*.txt` in the Vietnamese folder to list exact missing chapter numbers (`<gap-spec>`, e.g., `45,83,120-125`).
2. **Verify boundary alignment before translating:**
   - Spot-check the chapter immediately before and after each gap against the raw source. If a fan translation split or merged earlier chapters, fix the numbering shift first so raw chapter numbers match target chapter numbers 1:1.
3. **Ensure glossary coverage for the gap ranges:**
   - Reuse the existing audited `<glossary.csv>`. If gaps sit past the range covered by that glossary, run `glossarion --json glossary extract -i <raw.epub> -r "<gap-range-or-tail>" --prompt-file glossary_extract_prompt.md -m "cli/gemini-4-hydrogen" --clean --relations`, merge new terms, and run `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts`.
4. **Translate only the missing chapters:**
   - For isolated 1–3 chapter holes in an existing Glossarion project:
     ```bash
     glossarion --json novel retranslate -i <raw.epub> -g <glossary.csv> -m "cli/gemini-4-hydrogen" -r "<gap-spec>" --parallel-chapters 1 --context-mode off --all-selected --no-compile-epub
     ```
   - For larger missing ranges (or fresh fill into a staging output directory):
     ```bash
     glossarion --json novel translate -i <raw.epub> -g <glossary.csv> --prompt-file system_prompt.md -m "cli/gemini-4-hydrogen" -r "<gap-spec>" --temperature 0.2 --multipass partial.b2 --relations --fallback-keys --no-compile-epub
     ```
5. **QA, merge, and rebuild:**
   - Run `glossarion --json qa names -s <raw.epub> -t <translated_dir> --fail-on-issues` and `glossarion --json qa scan -s <raw.epub> -t <translated_dir> --mode quick` (use `--mode strict` if the gaps came from messy multi-source crawls).
   - Export/merge the filled `chapter-<N>.txt` files into the Vietnamese novel directory, then rebuild with `glossarion --json epub build -i <translated_dir>`.

*Completion criterion:* Every missing chapter exists in sequence, passes `qa names` and `qa scan`, and compiles cleanly with zero chapter gaps.

---

## Playbook B — Continue From Existing Vietnamese Chapters (e.g., 250 / 1,000 Chapters)

Use when another group translated chapters `1..N` into Vietnamese and you are translating `(N+1)..M` from raw (`EPUB` / `TXT`) while keeping names and tone consistent.

1. **Audit 1:1 alignment through boundary `N`:**
   - Compare opening (`1–3`), mid, and boundary (`N`, e.g., `250`) Vietnamese chapters against the raw EPUB. Resolve any prologue offset, split chapters (`83.1`/`83.2`), or merged chapters before generating prompts or glossaries.
2. **Canon-Lock the glossary from `1..N`:**
   - Sample `1..N` Vietnamese chapters paired with raw `1..N` to record established proper nouns, titles, sects/factions, realms, skills, and pronoun conventions.
   - Extract raw terms for the continuation range:
     ```bash
     glossarion --json glossary extract -i <raw.epub> -r "<N+1>-<M>" --prompt-file glossary_extract_prompt.md -m "cli/gemini-4-hydrogen" --clean --relations
     ```
   - Merge into one canonical CSV where **existing `1..N` Vietnamese canon overrides** any conflicting newly extracted translation, then pass:
     ```bash
     glossarion --json glossary audit -i <canon_glossary.csv> --fail-on-conflicts
     ```
3. **Build style-matched prompts (`novel-prompt`):**
   - Sample `1..N` Vietnamese chapters (early + near boundary `N`) to capture narrator voice, dialogue register, and `xưng hô`. Generate and validate `system_prompt.md` and `glossary_extract_prompt.md` anchored to that style.
4. **Translate `(N+1)..M`:**
   - Run explicit range translation (or stepped 100-chapter chunks with `--skip-glossary` once the canon glossary is locked):
     ```bash
     glossarion --json novel translate -i <raw.epub> -g <canon_glossary.csv> --prompt-file system_prompt.md -m "cli/gemini-4-hydrogen" -t Vietnamese -r "<N+1>-<M>" --temperature 0.2 --multipass partial.b2 --relations --fallback-keys
     ```
     ```bash
     # Alternative stepped 100-chapter loop:
     glossarion --json novel chunk -i <raw.epub> -n 100 -r "<N+1>-<end>" -g <canon_glossary.csv> --prompt-file system_prompt.md -m "cli/gemini-4-hydrogen" --skip-glossary
     ```
5. **QA and stitch:**
   - Run `glossarion --json qa names -s <raw.epub> -t <translated_dir> --fail-on-issues` and `glossarion --json qa scan -s <raw.epub> -t <translated_dir> --mode quick`.
   - Stitch `1..N` (original VI) + `(N+1)..M` (newly translated) in sequential order, verify chapter headers/formatting, and compile the final EPUB.

*Completion criterion:* Glossary conflicts = 0, `(N+1)..M` passes `qa names` and `qa scan`, and the stitched `1..M` output has continuous numbering with consistent canon names across the boundary `N`.

---

## Playbook C — Refine / Polish Rough Vietnamese Translation (MTL / Convert)

Choose the branch based on whether a clean raw source exists:

### Branch C1 — Raw source IS available (Preferred)
Do **not** post-edit broken Vietnamese prose: editing cannot recover mistranslations, swapped subjects, or omitted sentences from bad MTL/convert. Extract only preferred proper-noun names from the rough Vietnamese text (if readers expect them), lock them into the glossary, and translate fresh from the raw source using **Playbook B**.

### Branch C2 — Vietnamese-only (No raw available, or explicit minimal polish request)
1. **Prepare input and canon glossary:**
   - Package the rough Vietnamese chapters into a clean `.epub` or `.txt` (`<vi_rough.epub>`).
   - Build a glossary CSV mapping inconsistent convert/MTL terms and variants to approved Vietnamese display names, then run `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts`.
2. **Create `editor_system_prompt.md` (VI -> VI Editor Mode):**
   Save a dedicated plain-text system prompt following Glossarion's prompt contract (no Markdown `#` headings, end with `{split_marker_instruction}`):
   ```text
   ROLE
   You are a Vietnamese literary editor polishing a rough Vietnamese novel draft into natural, fluent Vietnamese prose.

   EDITING RULES
   - Rewrite awkward machine-translated or convert phrasing into idiomatic Vietnamese while preserving 100% of plot facts, character actions, dialogue meaning, and narrative POV.
   - Do not summarize, skip clauses, merge/drop paragraphs, or invent new details.
   - Enforce every supplied glossary display name exactly and keep scene-local xưng hô consistent across dialogue and narration.
   - Preserve exact HTML <p>...</p> paragraph structure 1-to-1 with the input.

   {split_marker_instruction}
   ```
3. **Run Glossarion in VI -> VI edit mode:**
   ```bash
   glossarion --json novel translate -i <vi_rough.epub> -g <glossary.csv> --prompt-file editor_system_prompt.md -m "cli/gemini-4-hydrogen" -t Vietnamese --temperature 0.2 --multipass off --fallback-keys
   ```
   Pass `--multipass partial.b2` only if the input contains heavy unstandardized convert terms that require a second glossary pass.
4. **Verify against accidental summarization or expansion:**
   - Run `glossarion --json qa scan -s <vi_rough.epub> -t <refined_dir> --mode quick` and `glossarion --json qa names -s <vi_rough.epub> -t <refined_dir> --fail-on-issues`.
   - Inspect `validation_results.csv` / `.json` specifically for `word_count_ratio` outside `0.85–1.15` (catches dropped paragraphs or hallucinated padding), retranslate flagged outliers with `novel retranslate`, then run `glossarion --json epub build -i <refined_dir>`.

*Completion criterion:* All chapters pass `qa names`, all `word_count_ratio` outliers (`<0.85` or `>1.15`) are verified or retranslated, and the final EPUB builds cleanly.
