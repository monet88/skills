# Novel Translation (`novel-trans`)

The domain for translating full-length web novels into Vietnamese using a coding agent's own reasoning quota while producing outputs fully interchangeable with the **Glossarion Engine**.

## Pipelines & Workspaces

**Glossarion Engine**:
The existing API-driven translation system that extracts glossaries, translates chapters through external LLM endpoints, runs quality checks, and compiles finished books.
_Avoid_: Glossarion API, legacy pipeline, upstream runner

**Agent Translation Pipeline**:
The translation workflow driven by a coding agent and its native subagents using session quota, paired with deterministic **Zero-Token Helpers** that read, prepare, validate, and commit **Translation Workspace** artifacts.
_Avoid_: Agent wrapper, CLI bridge, coding-agent translator

**Zero-Token Helper**:
A deterministic local step that performs mechanical operations — such as chapter unpacking, glossary deduplication, per-chapter term filtering, structural checks, and progress recording — without consuming LLM quota.
_Avoid_: Prep script, utility, glue script

**Translation Workspace**:
The canonical per-novel directory holding all durable translation state, **Canon Glossary**, **Relations Ledger**, translated chapter documents, quality reports, and compiled book outputs, shared seamlessly between the **Glossarion Engine** and the **Agent Translation Pipeline**.
_Avoid_: Output folder, project directory, build folder

## Translation Artifacts

**Prompt Pack**:
The pair of book-specific steering prompts — translator instructions and glossary-extraction instructions — authored and validated from source text before translation begins.
_Avoid_: System prompt, prompt files, novel config

**Canon Glossary**:
The audited, deduplicated table of proper nouns, terms, genders, aliases, and localization decisions locked for a novel before chapter translation starts.
_Avoid_: Term list, dictionary, entity table

**Relations Ledger**:
The chapter-gated record of directional inter-character roles and kinship links used to keep Vietnamese `xưng hô` consistent without leaking future spoilers.
_Avoid_: Relationship file, character graph, pronoun map

**Style Anchor**:
The initial sample translation (typically the first one to two chapters) produced on a new novel for human review of prose voice, `xưng hô`, and naming canon before parallel translation begins.
_Avoid_: Test chapter, pilot run, warm-up chapter

## Execution Units & Gates

**Translation Chunk**:
A bounded milestone of chapters (typically 50–100 chapters or a user-specified range) ending in full quality checks and book compilation so work can pause or resume across sessions and agents.
_Avoid_: Wave, job, batch

**Worker Block**:
A short contiguous run of chapters (typically 3–5) assigned to one translator worker to translate sequentially inside a single context window, preserving scene continuity while allowing parallel blocks across workers.
_Avoid_: Sub-batch, shard, slice

**Carryover**:
The short trailing passage passed from the end of one **Worker Block** into the start of the next to keep tone and `xưng hô` continuous across block boundaries.
_Avoid_: Rolling summary, history window, context dump

**Commit Gate**:
The mandatory deterministic verification step every worker submission must pass — checking structure, length ratio, script residue, and completeness — before replacing a chapter file and advancing **Translation Workspace** progress.
_Avoid_: Post-check, save hook, linter
