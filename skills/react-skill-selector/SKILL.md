---
name: react-skill-selector
description: "Before any React work (new component, feature, page, refactor, or UI in react), pick and install matching React skills at project scope. Triggers on: making a tool/feature in react, new react component/page, react task starting, decide react skills, install react skills"
---

# React skill selector

Before starting any React work in any repo (new component, new feature, new page, refactor, UI polish), pick the right React skills for the task and install the missing ones at project scope. Do this once per task, before writing code.

## Steps

1. **Restate the task** in one line: what is being built or changed, and which layer it lives in (component logic / visual UI / whole feature / library API).
2. **Match layer to skill set** — three different trunks, install per repo as needed:
   - **Logic & perf** (`vercel-labs/agent-skills`): `vercel-react-best-practices` (perf patterns, bundle, data fetching) + `vercel-composition-patterns` (component API, compound components, context). Default base for any real React work.
   - **Diagnostics** (`millionco/react-doctor`): `react-doctor` only. Run `npx react-doctor@latest --verbose --scope changed` after React changes, before commit; full scan (`--scope full`) for cleanup passes. Its other 15 skills are internal tooling for developing react-doctor itself — skip them.
   - **Visual UI** (`impeccable` CLI + `miqdadbadjuber/anti-slop`): `impeccable` for design craft (Operate mode for app UI/dashboards/tools; runs `/impeccable init` + `document` once per repo to write PRODUCT.md/DESIGN.md) + `antislop` + `antislop-ui` as the slop filter (needs DESIGN.md for direction; without one it labels output "draft without direction"). Add `antislop-copywriting`/`antislop-human`/`antislop-layoutmobile` only when the task is copy, accessibility, or responsive layout respectively.
   Skip trunk-specific extras that don't fit the repo (deploy-to-vercel, react-native, view-transitions, vercel-optimize for non-Vercel apps).
3. **Check installed**: `npx -y skills ls`. Skip already-installed matches (for `impeccable`, also confirm `.agents`, `.claude`, `.codex` harness folders and hooks are wired before skipping).
4. **Install the rest project-level**:
   - **`impeccable`** — install via its official CLI (wires native engine + per-edit design-detector hooks for `.agents`, `.claude`, and `.codex` only):

     ```
     npx -y impeccable install -y --providers=agents,claude,codex --scope=project --force
     ```

   - **All other skills** — space-separated per repo, or one skill per call (comma-separated `-s "a,b,c"` fails with `SKILLS_NO_MATCHING_SKILLS`):

     ```
     npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
     ```

5. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, `impeccable hooks status` (`.agents/skills/impeccable/scripts/impeccable[.cmd] hooks status`) confirms hook wiring when `impeccable` was selected, and you report the final list with a one-line why for each.

When the repo already has installed React skills, treat those as the base set (they reflect its stack) and only add what the current task layer still misses.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
