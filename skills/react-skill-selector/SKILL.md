---
name: react-skill-selector
description: "Before any React work (new component, feature, page, refactor, or UI in react), pick and install matching React skills at project scope. Triggers on: making a tool/feature in react, new react component/page, react task starting, decide react skills, install react skills"
---

# React skill selector

Before starting any React work in any repo (new component, new feature, new page, refactor, UI polish), pick the right React skills for the task and install the missing ones at project scope. Do this once per task, before writing code.

## Steps

1. **Restate the task** in one line: what is being built or changed, and which layer it lives in (component logic / visual UI / whole feature / library API).
2. **Match layer to skill set** — four skill groups, install per repo as needed. When the repo already has installed React skills, treat those as the base set (they reflect its stack) and only add what the current task layer still misses:
   - **Logic & perf** (`vercel-labs/agent-skills`): `vercel-react-best-practices` (perf patterns, bundle, data fetching) + `vercel-composition-patterns` (component API, compound components, context). Default base for any real React work.
   - **Diagnostics** (`millionco/react-doctor`): `react-doctor` only. **Default for any real React work, like the vercel pair above.** Run `npx react-doctor@latest --verbose --scope changed` after React changes, before commit; full scan (`--scope full`, or its public `improve-react` skill for whole-codebase cleanup audits) for cleanup passes; fix score regressions before committing. Skip its 12 `.agents` internal skills (rule-writing/ship/etc.) and `improve-threejs` (non-React); add its public `performance` skill only when runtime perf diagnosis is in scope. Primary alternative installer with optional end-of-turn hooks: `npx react-doctor@latest install` (`--agent-hooks`).
   - **Next.js apps** (`vercel/next.js`): `next-performance` / `next-bundle-optimizer` for slow routes or heavy client JS; `next-cache-components-adoption` + `next-cache-components-optimizer` / `next-partial-prefetching-adoption` + `next-partial-prefetching-optimizer` only when adopting or optimizing those features; `next-dev-loop` to verify runtime behavior after editing app code. Skip this trunk for non-Next React; vercel-react-best-practices already covers general React/Next patterns — don't install both perf trunks for the same task without need.
   - **Visual UI** (`impeccable` CLI + `miqdadbadjuber/anti-slop`): `impeccable` for design craft (Operate mode for app UI/dashboards/tools; runs `/impeccable init` + `document` once per repo to write PRODUCT.md/DESIGN.md) + `antislop` + `antislop-ui` as the slop filter (needs DESIGN.md for direction; without one it labels output "draft without direction"). Add `antislop-copywriting`/`antislop-human`/`antislop-layoutmobile`/`antislop-code` only when the task is copy, accessibility, responsive layout, or code comments respectively. Skip `antislop-pixel` unless reproducing a UI 1:1 from screenshot/link/recording.
   Skip trunk-specific extras that don't fit the repo (`vercel-labs/agent-skills`): `deploy-to-vercel`, `vercel-react-native-skills`, `vercel-react-view-transitions`, `vercel-cli-with-tokens`, `writing-guidelines`, `vercel-optimize` for non-Vercel apps; `web-design-guidelines` overlaps impeccable audit + antislop-human — add only for a Web Interface Guidelines review specifically.
3. **Check installed**: `npx -y skills ls`. Skip already-installed matches (for `impeccable`, also confirm `.agents`, `.claude`, `.codex` harness folders and hooks are wired before skipping).
4. **Install the rest project-level**:
   - **`impeccable`** — install via its official CLI (wires native engine + per-edit design-detector hooks into `.agents` + `.claude` for skills and `.codex/hooks.json` + `.claude/settings.local.json` for hooks; `codex` and `agents` both map to `.agents` — there is no `.codex/skills` — add `--providers=` entries like `opencode,cursor,gemini` if the repo's harness uses them):

     ```
     npx -y impeccable install -y --providers=agents,claude,codex --scope=project --force
     ```

   - **All other skills** — space-separated per repo, or one skill per call (comma-separated `-s "a,b,c"` fails with `SKILLS_NO_MATCHING_SKILLS`). Before running the `-y` install (which auto-proceeds past a security-audit FAIL, exit 0), pre-check each candidate skill's security audit at `skills.sh/<owner>/<repo>/<skill>/security` (or inspect the audit table without `-y`). Abort and require explicit user approval before installing any skill with a CRITICAL or FAIL finding; never pass `--bypass-audit` silently:

     ```
     npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
     ```

5. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, `impeccable hooks status` (`.agents/skills/impeccable/scripts/impeccable[.cmd] hooks status`) confirms hook wiring when `impeccable` was selected — judge only the rows for providers you requested: status also counts user-level manifests outside the project, so extra rows (e.g. `.grok: wired`) do not mean this install wired them — the react-doctor run result is reported, and you report the final list with a one-line why for each.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
