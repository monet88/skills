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

3. **Match**: read each skill's description against the task line. Select a skill when its triggers overlap the task's domain, the crates involved, or the errors expected. When the repo already has installed Rust skills, treat those as the base set (they reflect its stack); otherwise start from the common defaults `m01-ownership`, `m03-mutability`, `m04-zero-cost`, `m06-error-handling`, `m07-concurrency`, `m15-anti-pattern`, `unsafe-checker`, `coding-guidelines`. Domain trunks from the same `--list`: `domain-cli` for CLI/TUI, `domain-web` for services, `domain-cloud-native`/`domain-embedded`/`domain-ml`/`domain-fintech`/`domain-iot` only when the Step-1 domain matches.
   - **Optional specialized trunks** (always pass `--skill` explicitly to skip the unrelated General `<app>` skills in each repo — 19 in `beautiful-rust`, 20 in `beautiful-cli-rust`):
     - **CLI / TUI apps** (`Facta-Dev/beautiful-cli-rust`): `cli-rust-best-practices` + `cli-rust-review` (add `cli-rust-port` only when porting a shell/other CLI to Rust). Respect the repo's existing exit-code/JSON schema if already defined. Note: upstream expects `beautiful-rust` for idioms/clippy.toml — skip it only when the actionbook defaults above (m01-ownership through m15-anti-pattern and coding-guidelines) are installed or selected in this run.
     - **Porting / structured review** (`Facta-Dev/beautiful-rust`): `rust-port` only when porting from C/C++/Python/Go/JS/TS into Rust; `rust-review` when a structured Rust code-review checklist is needed. Both upstream-pair with `rust-best-practices` — skip it only when the actionbook defaults (m01-ownership through m15-anti-pattern and coding-guidelines) are installed or selected to substitute for it; otherwise install `rust-best-practices` alongside them, or use `rust-best-practices` instead of the actionbook set if the repo already follows beautiful-rust's `lints/` clippy pack.
4. **Check installed**: `npx -y skills ls`. Skip already-installed matches.
5. **Install the rest project-level** — space-separated per repo, or one skill per call (comma-separated `-s "a,b,c"` fails with `SKILLS_NO_MATCHING_SKILLS`). Before running the `-y` install (which auto-proceeds past a security-audit FAIL, exit 0), pre-check each candidate skill's security audit at `skills.sh/<owner>/<repo>/<skill>/security` (or inspect the audit table without `-y`). Abort and require explicit user approval before installing any skill with a CRITICAL or FAIL finding; never pass `--bypass-audit` silently:

   ```
   npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
   ```

6. **After edits, run and pass all configured gates** before declaring the task done, and report results per gate: `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets --all-features -- -D warnings`, `cargo test --workspace`. If a gate isn't configured in the repo, say so — don't claim clean on a red gate.
7. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, gate results are reported, and you report the final list with a one-line why for each.

`actionbook/rust-skills` `rust-router` exists in the actionbook catalog as an all-Rust router; it is not in the defaults — its catch-all priority competes with the m-skills' error-code triggers. Add it only if the repo already uses it.

`trailofbits/skills` `rust-review` is skipped deliberately: it is a plugin-coupled security audit (installed via `skills add` it lands as `SKILL.md` alone, stranding its `rust-review:*` subagents, `prompts/clusters/`, and `scripts/`), its name collides with beautiful-rust's `rust-review` above, and unsafe-checker + Facta rust-review/cli-rust-review already cover this selector's review layer.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
