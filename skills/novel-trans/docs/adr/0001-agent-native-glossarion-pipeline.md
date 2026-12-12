# Agent-native Glossarion pipeline as a standalone skill

We will build `novel-trans` as an independent skill in `F:\CodeBase\skills\skills\novel-trans` where the active coding agent (and its native subagents/workers) executes all LLM steps directly on session quota, supported by thin local Python **Zero-Token Helpers** inside the skill that import deterministic modules from `F:\CodeBase\Glossarion\src` and call existing 0-token `glossarion` CLI commands. This delivers full artifact compatibility with `D:\Novel-Translate\<slug>` and cross-agent resume (Antigravity, Claude Code, Codex, OMP, and the **Glossarion Engine**) without modifying upstream Glossarion or bloating the in-house `glossarion` CLI.

## Considered Options

- **Extend `book-translator` skill**: Rejected because `book-translator` targets bilingual interleaved EPUBs (`[[PARA_N]]`, `glossary.json`, `state.json`), whereas our novel workflow requires Vietnamese-only Glossarion HTML/EPUB/TXT artifacts, `novel-prompt` packs, `*_glossary.csv`, `*_relations_tracker.json`, and downstream Hako/`novel.monet.uno` compatibility.
- **Headless CLI provider inside Glossarion (`claude -p` / `codex exec` subprocesses)**: Rejected because per-batch subprocess startup adds heavy overhead, breaks whenever vendor CLI flags drift, and cannot use IDE-hosted coding agents that lack a headless `-p` mode (such as Antigravity sessions and `/swarm`).
- **Add agent prep/commit subcommands to `F:\CodeBase\Glossarion\cli`**: Rejected for v1 to keep `novel-trans` self-contained and syncable via `npx skills` without expanding `glossarion` CLI's surface area or coupling it to agent-specific staging workflows.

## Consequences

- `novel-trans` stays portable across every coding agent harness while writing 100% interchangeable **Translation Workspace** artifacts (`response_*.html`, `translation_progress.json`, `Glossary/*`, `<Title>.epub`, `chapter-<N>.txt`), allowing mid-book handoff between any coding agent and the **Glossarion Engine**.
- Helper scripts inside `novel-trans/scripts/` depend on internal Python modules in `F:\CodeBase\Glossarion\src` (`Chapter_Extractor`, `ChapterSplitter`, `glossary_compressor`, `relations_tracking`, `extract_glossary_from_epub`, `ProgressManager`), so upstream Glossarion updates must be checked against those imports with a local contract test.
- Input normalization requires an `.epub` container (auto-built via `D:\novtales-node\scripts\build-epub.py` when a source folder has only `chapter-*.txt`) so extraction, QA, and EPUB compilation share one code path.
