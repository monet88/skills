---
name: rust-skill-selector
description: "Before any Rust work (new tool, crate, feature, or module in rust), pick and install matching actionbook/rust-skills skills at project scope. Triggers on: making a tool in rust, new rust project/crate/module, rust task starting, decide rust skills, install rust skills"
---

# Rust skill selector

Before starting any Rust work in any repo (new tool, new crate, new feature, new module), pick the right `actionbook/rust-skills` skills for the task and install the missing ones at project scope. Do this once per task, before writing code.

## Steps

1. **Restate the task** in one line: what is being built, in what domain (CLI / web service / async runtime / FFI / parsing / DB / etc.).
2. **List the catalog** — the source of truth, never cache it:

   ```
   npx -y skills add actionbook/rust-skills --list
   ```

3. **Match**: read each skill's description against the task line. Select a skill when its triggers overlap the task's domain, the crates involved, or the errors expected. When the repo already has installed Rust skills, treat those as the base set (they reflect its stack); otherwise start from the common defaults `m01-ownership`, `m03-mutability`, `m04-zero-cost`, `m06-error-handling`, `m07-concurrency`, `m15-anti-pattern`, `unsafe-checker`, `coding-guidelines`.
   - **Optional specialized trunks** (always pass `--skill` explicitly to skip the 19 unrelated General `<app>` skills in each repo):
     - **CLI / TUI apps** (`Facta-Dev/beautiful-cli-rust`): `cli-rust-best-practices` + `cli-rust-review` (add `cli-rust-port` only when porting a shell/other CLI to Rust). Respect the repo's existing exit-code/JSON schema if already defined.
     - **Porting / structured review** (`Facta-Dev/beautiful-rust`): `rust-port` only when porting from C/C++/Python/Go/JS/TS into Rust; `rust-review` when a structured Rust code-review checklist is needed. Skip `rust-best-practices` (overlaps `actionbook/rust-skills` `m01`–`m15`).
4. **Check installed**: `npx -y skills ls`. Skip already-installed matches.
5. **Install the rest project-level** — space-separated per repo, or one skill per call (comma-separated `-s "a,b,c"` fails with `SKILLS_NO_MATCHING_SKILLS`):

   ```
   npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
   ```

6. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, and you report the final list with a one-line why for each.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
