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

---

## Playbook D — Ongoing Incremental Update (e.g., 1–1,000 Done -> New 1,001–1,050)

Use when an existing Glossarion-translated novel receives new chapters and already has `translation_progress.json`, `<glossary.csv>`, and `*_relations_tracker.json`.

1. **Rebuild raw EPUB preserving existing chapter keys:**
   - Keep exact filenames and chapter ordering for `1..N` when rebuilding `<raw.epub>` so `translation_progress.json` does not shift or re-trigger `1..N`.
2. **Extract and merge new-arc glossary terms (`(N+1)..M`):**
   ```bash
   glossarion --json glossary extract -i <raw.epub> -r "<N+1>-<M>" --prompt-file glossary_extract_prompt.md -m "cli/gemini-4-hydrogen" --clean --relations
   ```
   - Merge newly extracted entries into `<glossary.csv>` without overwriting existing `1..N` canon, then run `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts`.
3. **Translate only `(N+1)..M`:**
   ```bash
   glossarion --json novel translate -i <raw.epub> -g <glossary.csv> --prompt-file system_prompt.md -m "cli/gemini-4-hydrogen" -r "<N+1>-<M>" --temperature 0.2 --multipass partial.b2 --relations --fallback-keys
   ```
4. **QA and rebuild:**
   - Run `glossarion --json qa names -s <raw.epub> -t <translated_dir> --fail-on-issues` and `glossarion --json qa scan -s <raw.epub> -t <translated_dir> --mode quick`.
   - Run `glossarion --json epub build -i <translated_dir>` and confirm `glossarion --json novel status -i <slug>` shows `M/M` completed.

*Completion criterion:* New chapters `(N+1)..M` pass `qa names` and `qa scan`, `1..N` remain untouched, and `novel status` reports `M/M` completed.

---

## Playbook E — Blocked / Safety-Filtered (`PROHIBITED_CONTENT`) or Stub `<2KB` Recovery

Use when specific chapters fail safety filters or output `<2KB` stubs. **Do not hardcode any fallback model here; always ask the user which fallback model to use.**

1. **Identify blocked or stub chapters:**
   - Run `glossarion --json qa names -s <raw.epub> -t <translated_dir> --fail-on-issues` and `glossarion --json novel status -i <slug>` to get the exact `<blocked-spec>` (e.g., `56,57`).
2. **Inspect raw source text:**
   - Read the raw chapter text to confirm whether it is a benign false positive (e.g., combat/action scene) vs genuinely sensitive content.
3. **Ask the user for the fallback model, then retry:**
   - Optionally run `glossarion --json config list-models` to show configured models, and ask the user which fallback model to use.
   - Run single-chapter retranslation with the user's chosen model:
     ```bash
     glossarion --json novel retranslate -i <raw.epub> -g <glossary.csv> -m "<user-chosen-fallback-model>" -r "<blocked-spec>" --parallel-chapters 1 --context-mode off --all-selected --no-compile-epub
     ```
4. **Direct recovery if the fallback model also refuses a benign chapter:**
   - Translate the chapter directly into `response_chapter-<NNN>.html` preserving 1-to-1 `<p>` HTML structure and glossary canon, and update that chapter's entry in `translation_progress.json` (`status: "completed"`, `qa_issues: false`).
   - Verify with `glossarion --json qa names -s <raw.epub> -t <translated_dir> --fail-on-issues` and rebuild with `glossarion --json epub build -i <translated_dir>`.

*Completion criterion:* Every previously blocked/stub chapter has complete translated HTML (`>=2KB`), `translation_progress.json` marks it `completed`, and `qa names` passes.

---

## Playbook F — Post-Translation Term / Name Drift & Pronoun Fix

Use when a completed translation has inconsistent proper nouns or wrong character `xưng hô` / gender.

1. **Fix canon and audit glossary:**
   - Update `<glossary.csv>` with the canonical `translated_name` (and gender/role if needed), then pass `glossarion --json glossary audit -i <glossary.csv> --fail-on-conflicts`.
2. **Locate affected chapters:**
   - Run `glossarion --json qa names -s <raw.epub> -t <translated_dir>` to list the exact affected `response_chapter-*.html` files (`<affected-spec>`).
3. **Apply the narrowest fix:**
   - **Pure proper-noun / term spelling drift (no grammar or pronoun change):** apply exact targeted replacement across the flagged HTML files (`0` API tokens), re-run `qa names --fail-on-issues`, and rebuild with `glossarion --json epub build -i <translated_dir>`.
   - **Wrong gender, hierarchy, or `xưng hô` across scenes:** update `*_relations_tracker.json` and `<glossary.csv>`, preview with `--dry-run`, then retranslate only the affected chapters:
     ```bash
     glossarion --json novel retranslate -i <raw.epub> -g <glossary.csv> -r "<affected-spec>" --parallel-chapters 1 --all-selected --compile-epub
     ```

*Completion criterion:* `qa names --fail-on-issues` passes with 0 drift and the rebuilt EPUB reflects the corrected terms/pronouns.

---

## Playbook G — Mid-Book Raw Source Language Switch (e.g., EN 1–400 -> KR/CN 401–800)

Use when switching raw source languages mid-series (e.g., continuing from an abandoned English translation into Korean/Chinese raw).

1. **Verify exact 1:1 boundary (`N` -> `N+1`):**
   - Compare chapter titles and opening/closing paragraphs around boundary `N` between the old and new raw sources to prevent off-by-one chapter shifts.
2. **Build a bridge glossary:**
   - Extract terms from the new raw language:
     ```bash
     glossarion --json glossary extract -i <new_raw.epub> -r "<N+1>-<M>" --prompt-file glossary_extract_prompt.md -m "cli/gemini-4-hydrogen" --clean --relations
     ```
   - Map every recurring entity's new-language raw key (Hangul/Hanzi) to the **exact Vietnamese `translated_name`** established in `1..N`, then pass `glossarion --json glossary audit -i <bridge_glossary.csv> --fail-on-conflicts`.
3. **Generate language-matched prompts (`novel-prompt`):**
   - Create and validate a new `system_prompt.md` + `glossary_extract_prompt.md` tailored to the new raw language while keeping the same Vietnamese naming mode and narrative voice.
4. **Translate, QA, and stitch:**
   - Translate `(N+1)..M` with the bridge glossary (`novel translate` or `novel chunk`), run `qa names --fail-on-issues` + `qa scan --mode quick`, stitch `1..N` + `(N+1)..M`, and run `glossarion --json epub build`.

*Completion criterion:* All entities carried over from `1..N` keep identical Vietnamese names in `(N+1)..M`, `qa names` + `qa scan` pass, and the stitched `1..M` EPUB compiles cleanly.


---

## Playbook H — Default: Hybrid Agent + Free-Tier Pool (Agent Locks Canon & QA, Free Pool Pulls Bulk Translation)

Use as the **default workflow** for translating novels: combine coding-agent quota (`novel-trans` / `novel-prompt`) with the free-tier Gemini API key pool (`D:\Novel-Translate\config-free.json`, `--instance 2`, `gemini-3.5-flash-lite`) inside one shared `D:\Novel-Translate\<slug>` workspace. Use gateway (`cli/gemini-4-hydrogen`) **only as fallback** when the free-tier pool is exhausted or specific chapters fail/block.

1. **Initialize & Lock Voice (Agent, once per novel):**
   - Build Prompt Pack (`novel-prompt`) and translate opening `10–20` chapters via `novel-trans` to lock Style Anchor, core Canon Glossary, and pronoun/address rules.
2. **Extract & Audit Glossary per 25–100ch batch (Agent required, 0 free-tier RPD):**
   - Run `novel-trans` `prep-glossary` / `merge-glossary` + `glossarion glossary audit --fail-on-conflicts` so the stronger model keeps proper nouns clean and saves ~75% of free-tier RPD (`gemini-3.5-flash-lite` `glossary extract` suffers 9-column CSV shifts and fabricated Hangul `raw_name`s).
3. **Bulk Translate per 50–100ch batch (Free-tier pool default, `--instance 2`):**
   ```bash
   glossarion novel translate -i <epub> -g <glossary.csv> -c "D:\Novel-Translate\config-free.json" --instance 2 -m gemini-3.5-flash-lite --prompt-file system_prompt.md -o "D:\Novel-Translate\<slug>" -r "<A>-<B>" -t Vietnamese --temperature 0.2 --multipass partial.b2 --relations --no-fallback-keys --no-compile-epub --no-qa-scan
   ```
   - Keep `request_merge_count: 3`, `batch_size: 3`, `delay: 3–6s`, `force_key_rotation: true`, `multipass_mode: true` (`partial.b2` costs ~1 req/30ch). For `>500`-chapter series, use contiguous `-r` ranges (avoid 5+ comma-separated subranges with `partial.b2`) and `--multipass off` on intermediate chunks, running `partial.b2` / `qa scan` once at final QA. Safe sustained budget: `<= 200 req/key/day` (~50% RPD); strictly **1 Google account = 1 free project** (never stack multiple free projects on one Google account).
   - Safe sustained budget: `<= 200 req/key/day` (~50% RPD); strictly **1 Google account = 1 free project**. Every ~700–800 chapters, check key health (`glossarion --json config test-keys -c "D:\Novel-Translate\config-free.json" --instance 2` plus recent failure logs): disable any `429` slot via `glossarion config set-key-enabled -c "D:\Novel-Translate\config-free.json" --slots <slots> --disable` (never delete keys) and keep running on healthy slots; after next-day quota reset, re-test with `--all` and re-enable recovered slots (`--enable`).
   - **On `ALL_FREE_KEYS_EXHAUSTED`:** stop, report completed chapters + remaining gap, and **ask the user whether to continue using agx Gemini Web (step 3b), gateway (`cli/gemini-4-hydrogen`), or coding agent (`novel-trans`)** — never switch silently.
3b. **agx Lane (user-chosen; zero API-key cost, sequential on Helium):**
   ```bash
   # Preferred multi-chunk runner: owns gateway, writes append-mode gateway-<A>-<B>-p<N>.log,
   # runs agx sync (+ login --cdp -y if logged out), gates with agx_canary.py, and stops on 2x non-Helium replies.
   python -X utf8 <glossarion_skill_dir>/scripts/agx_run.py \
     --source-epub "D:\novtales-node\<slug>\<slug>.epub" --source-dir "D:\novtales-node\<slug>" \
     --glossary "D:\Novel-Translate\Glossary\<slug>\<slug>_glossary.csv" \
     --prompt-file "D:\novtales-node\<slug>\system_prompt.md" \
     --workspace "D:\Novel-Translate\<slug>" --range "<A>-<B>" --chunk 50 --log-dir "D:\Novel-Translate\_agx-test\<slug>"
   ```
   - Single-chunk manual run: start foreground `agx gateway start -e low --feature-mode chat` inside a persistent daemon (`IsDaemon: true`; `--daemon` and `Start-Process` exit with ephemeral Windows shells, and omitting those flags defaults to slow `effort=high` `remy` mode), run `agx_canary.py --chapter <src chapter-A.txt> --system-file <system_prompt.md> --heal` (always pass the novel's real `system_prompt.md` — bare prompts trigger copyright-refusal summaries), then `glossarion novel translate -c D:\Novel-Translate\config-agx.json -m agx/gemini-helium --parallel-chapters 1 --delay "2-4" --context-mode off --no-compile-epub --no-qa-scan`.
   - **Measured LoM2 throughput (2026-12-19, 14×50-ch chunks, 868 ch on Helium low/chat):** glossary extract 868 ch in **790 s (~13 min)**; main pass mean **1,422 s (23.7 min)** / 50 ch (`≈28.4 s/ch`, `≈126 ch/h`, range 1,209–1,815 s); retry pass mean **286 s (4.8 min)**; all-in incl. retry **≈34.2 s/ch** (`≈105 ch/h`).
   - Session drift: the gateway caches session state (goes stale after ≈2 h → `3.5 Flash-Lite` fallback, 85–175 s, HTTP 200 error stubs) and Google sessions can also log out (`Auth status: not logged in`). Fix = `agx sync` (plus `agx login --cdp -y` if logged out, `--cdp-login` if headless fails) + gateway restart. Send chapters that fail twice to `novel-trans` (5/868 hit copyright refusal summaries on LoM2).
   - **Glossary extraction concurrency on `agx`:** keep `batch_size: 4` (max `6`) and `glossary_request_merge_count: 4` (measured on MEMORIZE 525 ch: `batch_size: 50, merge: 5` dropped to `44%` HTTP `200` with `20/36` `500/502` timeouts; `batch_size: 4, merge: 4` hit `133/134` = `99.3%` HTTP `200` at `20–38 s`). Keep temporary `-c` config copies inside `D:\Novel-Translate\` (not `_agx-logs\`), because `glossarion` writes `Glossary\` beside the config file. When appending a second source with shifted romanization, reuse `novel-trans merge-glossary --prefer-canon`; new terms can also introduce truncated honorific prefixes (`bà Jenna`, `tịch Gandalf`, ...), so pass `glossarion glossary audit --fail-on-conflicts` before `novel translate`.
   - **Core `v9.15.34` notes:** `STREAMING_DEFAULT` is now `True`, so any new `agx` config must explicitly keep all 4 streaming toggles (`enable_streaming`, `allow_batch_stream_logs`, `allow_authgpt_batch_stream_logs`, `stream_thinking_logs`) set to `false`; unnumbered Gemini IDs like `gemini-helium` are handled as Gemini 3+/4 (`cb0593760`).
4. **Zero-Token QA, Surgical Repair & Build (Agent):**
   - Run `glossarion qa scan --mode quick` + `glossarion qa names`; patch minor `flash-lite` defects directly at 0 tokens (missing `<h1>`, English headings, CJK/Hangul notes, canon spelling), retranslate blocked/truncated/climax chapters on coding-agent quota (`novel-trans`), then run `glossarion epub build`.
- **Two-lane parallelism:** Run Book A bulk translation in the background (`--instance 2`, `config-free.json`) while the agent works concurrently on Book B (`novel-trans`) or Book A's glossary/QA.

*Completion criterion:* `qa scan --mode quick` passes with `0` failures, `qa names` shows `0` untranslated headings / leaks / stubs, and `<Title>.epub` + `chapter-<N>.txt` compile cleanly.
