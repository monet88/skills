# @monet88/skills

A curated collection of production-ready skills for AI coding agents (Claude Code, Cursor, Antigravity, Eve, Codex, etc.).

## Installation

### 1. Using `skills` CLI (Recommended)

Install directly via the standard agent skills manager:

```bash
# Add all skills to the current project
npx skills@latest add monet88/skills

# Install globally (user-level across all projects)
npx skills@latest add monet88/skills -g

# Install a specific skill only
npx skills@latest add monet88/skills --skill ask-impeccable

# Target a specific agent (e.g., claude-code, cursor)
npx skills@latest add monet88/skills --agent claude-code
```

List available skills in this repo without installing:
```bash
npx skills@latest add monet88/skills --list
```

---

### 2. Manual Installation

Clone this repository and copy the desired skill folder from `skills/<skill-name>` into your agent's skills directory:

| Agent | Global Skills Path | Project-level Skills Path |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/skills/` | `.claude/skills/` |
| **Antigravity / Gemini** | `~/.gemini/antigravity/skills/` | `.gemini/skills/` |
| **Cursor** | `~/.cursor/skills/` | `.cursor/skills/` |

---

## Included Skills

| Skill | Description |
| :--- | :--- |
| [`ask-impeccable`](skills/ask-impeccable) | Coordinator for Impeccable UI/UX workflows executed inside coding workers. |
| [`benchmark-checklist`](skills/benchmark-checklist) | Vet benchmarks, speedups, latency, VRAM/RSS, CER, or throughput measurements with limiter, tuning, error, and repeatability evidence (Windows/Android/GPU adapted from `cursor/plugins/pstack`). |
| [`book-translator`](skills/book-translator) | Multi-language fork of fredchu/book-translator (default target: Vietnamese): literary EPUB → bilingual EPUB with glossary lock, style anchor, carryover, and 5 fail-closed audit gates. |
| [`create-verification-skill`](skills/create-verification-skill) | Generate a repo-local E2E verification skill (`Launch`, `Doctor`, `Drive`, `Evidence`, `Cleanup`, `Helpers`, feature map) for Windows/Playwright/MuMu `adb`/`computer-use` (adapted from `cursor/plugins/pstack`). |
| [`deslop`](skills/deslop) | Remove AI-generated code slop on the current branch diff across TS/Kotlin/Python/Rust and re-verify with the narrowest check (adapted from `cursor/plugins/cursor-team-kit`). |
| [`glossarion`](skills/glossarion) | Agent-native CLI for the Glossarion novel & manga translation suite (`doctor`, `novel`, `glossary`, `qa`, `epub`, `manga`, `config`, `drive`, `share`). |
| [`go-skill-selector`](skills/go-skill-selector) | Before any Go work (tool, module, feature, or file), pick and install matching `samber/cc-skills-golang` skills (plus optional `Facta-Dev/beautiful-go@go-port`) at project scope. |
| [`image-prompt-guide`](skills/image-prompt-guide) | Design, rewrite, critique, and optimize prompts for image generation and editing models, including reverse-engineering a prompt from a reference image. |
| [`implement`](skills/implement) | Single-ticket implementation workflow extended with global external Harness verification (`verify-ticket`) before and after `code-review` (customized from `mattpocock/skills`). |
| [`implement-agx`](skills/implement-agx) | Branch-first spec & ticket DAG execution offloaded to Gemini Web via `agx` (`@gw` Code Mode) with external `verify-ticket` state machine, stall stop, and return-path revalidation. |
| [`implement-spec`](skills/implement-spec) | Branch-first spec & ticket DAG execution via fresh implementer subagents with external `verify-ticket` gates, bounded rework loop, and return-path revalidation (customized from `mattpocock/skills`). |
| [`interrogate`](skills/interrogate) | Adversarial proof-only review where only findings reproduced by an executable failing run survive (adapted from `cursor/plugins/pstack`). |
| [`kvpn`](skills/kvpn) | Operate the Kaspersky VPN Unlimited user-space rotating proxy (`kvpn`), WireGuard locations, split-tunnel exclusions, and Windows System Proxy. |
| [`linuxdo`](skills/linuxdo) | Search, browse, and read `linux.do` (L站) topics, categories, tags, and latest/top threads using OpenCLI (logged-in Chrome: live feeds, filtered/Trust-Level search, raw OP reads) and Exa MCP (semantic search, full public thread discussions). |
| [`novel-prompt`](skills/novel-prompt) | Create, audit, and optimize Glossarion prompt packs (`system_prompt.md`, `glossary_extract_prompt.md`, optional `glossary_refinement_user_prompt.md`) for Vietnamese fiction translation across Murim, wuxia, xianxia, fantasy, LitRPG, showbiz, Japanese LN and hybrids. |
| [`novel-trans`](skills/novel-trans) | Agent-native Glossarion novel translation pipeline using coding-agent quota with **Zero-Token Helpers** for glossary compression, relations gating, **Commit Gate** validation, QA, and EPUB/TXT compilation. |
| [`python-skill-selector`](skills/python-skill-selector) | Before any Python work (project, script, package, feature, or module), pick and install vetted Python skills at project scope (`uvx library-skills`, Beautiful Python clean-code base, Astral toolchain, and domain libraries). |
| [`react-skill-selector`](skills/react-skill-selector) | Before any React work (component, feature, page, refactor, or UI), pick and install matching React skills at project scope (`vercel-labs/agent-skills`, `react-doctor`, `impeccable`, `anti-slop`). |
| [`retro`](skills/retro) | Session retrospective extended with the 5-tier repeated-mistake escalation ladder and red-proof rule from `pstack/correct` (customized from `mattpocock/skills`). |
| [`rust-skill-selector`](skills/rust-skill-selector) | Before any Rust work (tool, crate, feature, or module), pick and install matching `actionbook/rust-skills` skills (plus optional `beautiful-cli-rust` / `beautiful-rust` trunks) at project scope. |
| [`to-tickets`](skills/to-tickets) | Tracer-bullet ticket generator extended with machine-checkable `Blocks`, `Owned paths`, `Resource locks`, `Auto checks`/`Manual gates` split, and global `lint-spec` pre-handoff gate (customized from `mattpocock/skills`). |
| [`verify-this`](skills/verify-this) | Falsifiable baseline-vs-treatment claim verification returning `VERIFIED`, `NOT VERIFIED`, or `INCONCLUSIVE` across shell, Playwright MCP, `computer-use`, and MuMu `adb` (adapted from `cursor/plugins/cursor-team-kit`). |
| [`video-clone`](skills/video-clone) | Clone, remix, or motion-transfer an existing video via Google Flow V2V (`flow edit`, 3–15s) or Create mode (`flow video` First+Last + `gptimg` face-swap) with `360p`/`720p` generation and `1080p` upscaling. |
| [`vids`](skills/vids) | Generate, edit, animate, extend, or upscale AI videos and generate/edit images via `vids`, `flow` (Omni 1.2 V2V + `p0UkFb` upscale), and `gptimg` backed by the shared ShardBrowser pool. |

---

## Development & Testing

Run the test suite:

```bash
npm test
```
