---
name: linuxdo
description: Search, browse, and read linux.do (linux-do / L站) topics, tags, categories, and latest/top threads using optimal task-split routing between OpenCLI (logged-in Chrome) and Exa MCP. Use when the user asks to search linux.do or linux-do, browse a linux.do tag or category (e.g. 开源推广 / tag 2234, 开发调优 / Lv1), check latest or top linux.do posts, or read a linux.do/t/topic URL.
---

Read-only access to `linux.do` (Discourse) splitting work between **OpenCLI** (`opencli linux-do ...` on logged-in Chrome) and **`exa-search` MCP** (`web_search_exa`, `web_fetch_exa`) by what each does best. Never use direct `curl`/HTTP fetches against `linux.do` (Cloudflare 403).

## Optimal Task-Split Routing

| Task | Primary Tool | Why |
| --- | --- | --- |
| Semantic / natural-language search (public, with snippets) | **Exa `web_search_exa`** (`site:linux.do ...`) | Ranks intent & returns highlights; OpenCLI search matches bare keywords in comments and omits snippets. |
| Live/fresh search, Trust-Level search, or exact Discourse filters | **OpenCLI `search`** (`"<query> in:title order:latest"`) | Hits live `/search.json`; pair with `in:title`, `order:latest`, `tags:`, `#category`, `@user`, `after:YYYY-MM-DD`. |
| Live feeds, categories/subcategories, tags, user activity | **OpenCLI `feed` / `categories` / `tags` / `user-*`** | Exact live stats & gated categories (`开发调优 / Lv1`, `深海幽域`); Exa `.md`/`.rss`/`/l/top.json` is fallback if Chrome is offline. |
| Public topic + full replies / multi-page (`?page=2`) / batch URLs | **Exa `web_fetch_exa`** | Returns full OP + one selected page of replies (page 1 by default) without touching Chrome; fetch `?page=2`, `?page=3` for later pages. (`opencli topic` truncates every post to 200 chars; `topic-content` returns post #1 only.) |
| Trust-Level-gated / brand-new unindexed topics, or unstripped OP URLs | **OpenCLI `topic-content <id>`** | Reads `/t/<id>.json?include_raw=true`, preserving raw YouTube/GitHub/site URLs dropped by Exa's onebox view (images appear as `upload://...` refs). |

## Known Endpoints & High-Signal Routing

| Target | OpenCLI / URL | Search / Filter |
| --- | --- | --- |
| Latest / Hot / Top | `opencli linux-do feed --view latest` (or `--view hot`, `--view top`) | `--period weekly` (`daily`, `monthly`, `quarterly`, `yearly`, `all` — `--view top` only) |
| Development (`开发调优` — AI tips, agent workflows, skills/MCP, OSS) | `--category develop` (or `4`, `"开发调优 / Lv1"`) | `"开发调优"` |
| Resources (`资源荟萃` — curated OSS repos, skills, scripts; skip `网盘资源`) | `--category resource` (or `14`) | `"资源荟萃"` |
| Tech news (`前沿快讯` — new models, trending repos/tools) | `--category news` (or `34`) | `"前沿快讯"` |
| Docs / Wiki (`文档共建` — deep guides & playbooks) | `--category wiki` (or `42`) | `"文档共建"` |
| Deals / Freebies (`福利羊毛` — credits, trials; heavy on relay ads) | `--category welfare` (or `36`) | `"福利羊毛"` |
| Open-source promo (`#开源推广` — **tag**, highest self-built repo signal) | `--tag 2234` (Exa: `https://linux.do/tag/2234-tag/2234`) | `"开源推广"` |
| Core Chinese tags (`#人工智能`, `#软件开发`, `#配置优化`) | `--tag 444` / `1451` / `1454` | `"人工智能"`, `"软件开发"`, `"配置优化"` |
| ASCII AI/agent tags (lowercase slug) | `--tag claudecode` (`antigravity`, `codex`, `cursor`, `vibecoding`, `harness`) | — |
| Category + Tag (cut noise) | `opencli linux-do feed --category develop --tag claudecode` | Exa: `/tags/c/develop/4/<tag>` |
| User topics / posts | `opencli linux-do user-topics <user>`, `user-posts <user>` | Exa: `/u/{user}/activity/topics.rss` |

## Workflows

### 1. Browse feeds, categories, tags & users
- **OpenCLI:** `opencli linux-do feed --view latest --limit 20` (swap `--view latest` for `--view hot`, or `--view top --period weekly`; optional `--category <name|slug|id|"Parent / Child">`, `--tag <name|slug|id>`, `--order created|activity|views|posts|likes|op_likes`), `opencli linux-do categories --subcategories`, `opencli linux-do tags --limit 50`, `opencli linux-do user-topics <user> --limit 10`, `opencli linux-do user-posts <user> --limit 10`.
- **High-signal routing:** combine `#开源推广` (`--tag 2234 --view top --period weekly`) + `资源荟萃` (`--category resource`), or `开发调优` (`--category develop --view top --period weekly`) to skip `快问快答` Q&A noise. Pair broad AI tags with `--category develop`; skip `#作品集` (`1518-tag`, mostly `网盘资源` course dumps).
- **Exa fallback (when Chrome/OpenCLI is offline):** `web_fetch_exa` on `.md` (`maxCharacters: 4500`–`6000`), `.rss` (exact `/t/topic/<id>` URLs + OP bodies), or `<base_url>/l/top.json?period=weekly|monthly` (`maxCharacters: 120000`, parse `"topics":[` via Python `json.JSONDecoder.raw_decode`).

### 2. Search topics
- Default to Exa `web_search_exa` for all public keyword/topic searches; invoke `opencli` only for live feeds, Discourse filters, or Trust-Level-gated threads.
- **Semantic / natural-language (public):** `web_search_exa` (`numResults: 8`–`10`) with `site:linux.do <query>` or `site:linux.do "<TagOrCategoryName>" <query>`. Include common L站 Chinese terms (`开源推广`, `反重力` for Antigravity, `CPA` for CLIProxyAPI, `反代`, `中转`, `破甲`/`破限` for jailbreak/unlock).
- **Live / filtered / Trust-Level search:** `opencli linux-do search "<query> in:title order:latest" --limit 15` (always prefer `in:title` or Discourse filters like `tags:`, `#develop`, `@user` so results aren't diluted by comment matches).

### 3. Read a topic and replies
- **Public thread + full replies:** `web_fetch_exa` on `https://linux.do/t/topic/<id>` (`maxCharacters: 3000`–`8000`; append `?page=2`, `?page=3` for replies past post #20).
- **Gated / brand-new / raw OP Markdown & links:** `opencli linux-do topic-content <id>` (returns `{"ok":true,"data":[{"content":"..."}]}`; pass `-f plain` for raw Markdown). Use `opencli linux-do topic <id> --limit 20` only when you need quick ~200-char summaries of gated first-page replies.
- **Extracting GitHub repos & original images:** match both literal `github.com/owner/repo` URLs and Discourse onebox `GitHub - owner/repo:` headings. If Exa `.md` drops links or hides images, fetch `https://linux.do/t/topic/<id>.rss` for raw markdown links, or `https://linux.do/t/topic/<id>.json` (`maxCharacters: 60000`) for `https://cdn3.ldstatic.com/original/...` URLs (`cdn3.ldstatic.com` serves HTTP `200` directly with a standard browser `User-Agent`). For tall screenshot tutorials (`>2800px` tall), slice vertically into overlapping ~`2200px` tiles (`150px` overlap) in `<artifact_dir>/scratch/` and delegate tile reading to parallel read-only `self` subagents.

## Output & Limits

- Return exact topic URLs, titles, authors, dates, and concrete takeaways grounded in the fetched posts.
- Keep OpenCLI read-only by default (never post/reply/like unless explicitly requested), and use `OPENCLI_CLOSE_OWNED_TAB=1` or `--site-session ephemeral` to avoid persistent background tabs.
- **OpenCLI rate-limit guardrails (logged-in Chrome):** run `opencli linux-do` calls **serially** (never fan out parallel OpenCLI calls; batch public reads with `web_fetch_exa` instead), stay under a conservative local cap of **<=15–20 req/min (<=80 req / 5 min)** since Cloudflare edge thresholds vary by IP/session, and on **HTTP `403 / LOGIN_WALL`, HTTP `429`, or a Cloudflare challenge, stop immediately without retrying**, fall back to Exa MCP for public threads, and resume OpenCLI only after a cooldown once the server/browser session clears the challenge.
- If `opencli` reports `extensionConnected: false` or an auth error, run `opencli doctor` or fall back to Exa MCP for public threads and clearly note if a thread is Trust-Level-gated.
