# Upstream Customizations & Merge Checklist

Reference for preserving local Harness, Windows, and multi-host optimizations whenever pulling upstream updates from `mattpocock/skills` or `cursor/plugins`.

## 1. Ported from `cursor/plugins` (base `af458a9`, kept model-invoked)

| Skill | Upstream URL | Local optimizations to preserve on merge |
| :--- | :--- | :--- |
| `skills/verify-this` | `https://github.com/cursor/plugins/blob/main/cursor-team-kit/skills/verify-this/SKILL.md` | Windows/multi-host surfaces (Playwright MCP, `computer-use`, `adb` / MuMu Player / `uiautomator2`, `VmRSS`, shell transcript); `<scratch>/verify-this/` instead of `/tmp/`; model-invoked with EN+VN triggers. |
| `skills/deslop` | `https://github.com/cursor/plugins/blob/main/cursor-team-kit/skills/deslop/SKILL.md` | Multi-language type-escape checks (`as any`, `!!`, `# type: ignore`, dead helpers); `git diff --merge-base main..HEAD` scope; mandatory narrow check/test rerun after cleanup; model-invoked. |
| `skills/benchmark-checklist` | `https://github.com/cursor/plugins/blob/main/pstack/skills/benchmark-checklist/SKILL.md` + `.../principle-explain-the-number/SKILL.md` | Removed `disable-model-invocation: true`; merged pre-registered decision threshold + noise floor from `explain-the-number`; replaced Linux-only tools (`uptime`/`nproc`/`strace`) with Windows/Android/GPU equivalents (`nvidia-smi`, `cProfile`/`py-spy`, ORT profiling JSON, `VmRSS`, `adb`). |
| `skills/interrogate` | `https://github.com/cursor/plugins/blob/main/pstack/skills/interrogate/SKILL.md` | Removed `disable-model-invocation: true`, Cursor `arena`/`pstack-models.mdc`/multi-vendor slugs, and forced worktrees; runs via fresh subagent or `agx @gw` with scratch repros; description explicitly separated from `code-review` and `ponytail-review`. |
| `skills/create-verification-skill` | `https://github.com/cursor/plugins/blob/main/pstack/skills/create-verification-skill/SKILL.md` | Removed `disable-model-invocation: true`; targets `.agents/skills/verify-<app>/` instead of `.cursor/skills/`; Windows drivers (Playwright MCP, `computer-use`, `adb`/MuMu, `pwsh`/PID cleanup without `tmux` or global `taskkill`); wires helpers into global `verify-ticket --cmd`. |

## 2. Customized from `mattpocock/skills` (base `349eb10755`) + custom `implement-agx`

| Skill | Upstream URL | Local optimizations to preserve on merge |
| :--- | :--- | :--- |
| `skills/to-tickets` | `https://github.com/mattpocock/skills/blob/main/skills/engineering/to-tickets/SKILL.md` | Machine-checkable `<local-ticket-template>` (`Blocks` symmetric with `Blocked by`, concrete `Owned paths` dir/`**` globs without `...` or prose, optional `Resource locks`, split `Auto checks` with explicit `cwd` vs `Manual gates`); Step 6 running global `lint-spec` before handoff. |
| `skills/implement` | `https://github.com/mattpocock/skills/blob/main/skills/engineering/implement/SKILL.md` | Branch fence (never directly on `main`/`master`); mandatory external `verify-ticket` run before and after `code-review`, stopping cleanly on `accepted` (`0`), `exhausted` (`2`), or `blocked` (`3`). |
| `skills/implement-spec` | `https://github.com/mattpocock/skills/blob/main/skills/engineering/implement-spec/SKILL.md` | Branch-first sequential default on main checkout (`Workspace: "inherit"`); Step 5 external `verify-ticket` gate (`.git/agent-harness/runs/<scope>/<id>/state.json`, bounded rework, stall stop, `verified_head_sha`); Step 7 re-running affected ticket gates after `code-review` fixes to prevent stale approvals. |
| `skills/implement-agx` | Derived from `https://github.com/mattpocock/skills/blob/main/skills/engineering/implement-spec/SKILL.md` | Remote execution via `agx` (`@gw` Code Mode, `Neon High` / `Carbon High`), `flash_lite` polling, SSE-drop recovery, branch-first default, external local `verify-ticket` gate outside `@gw`, structured defect rework with stall/blocked terminal stops, and post-review return-path revalidation. |
| `skills/retro` | `https://github.com/mattpocock/skills/blob/main/skills/engineering/retro/SKILL.md` + `https://github.com/cursor/plugins/blob/main/pstack/skills/correct/SKILL.md` | Added 5-tier repeated-mistake escalation ladder (`Architecture -> Types -> Deterministic check/lint naming the replacement -> Behavior test -> Docs last`) and mandatory red-proof on a real past mistake for any class occurring `>=2` times. |
