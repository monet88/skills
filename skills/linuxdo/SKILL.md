---
name: linuxdo
description: Search, browse, and read linux.do (linux-do / L站) topics, tags, categories, and latest/top threads via Exa MCP without a login account. Use when the user asks to search linux.do or linux-do, browse a linux.do tag or category (e.g. 开源推广 / tag 2234), check latest or top linux.do posts, or read a linux.do/t/topic URL.
---

Read-only access to `linux.do` (Discourse) powered by `exa-search` MCP (`web_search_exa` and `web_fetch_exa`). Exa reads `linux.do`'s native `.md` views cleanly without Cloudflare blocks or login cookies; use it instead of direct `curl`/HTTP fetches (Cloudflare 403) or generic Google web search (filters out `linux.do`).

## Known Endpoints

| Target | URL | Tag / Name for Search |
| --- | --- | --- |
| Latest / Hot / Top | `https://linux.do/latest`, `/hot`, `/top` | — |
| Development (`开发调优` — category: AI tips, agent workflows, skills/MCP, jailbreaks, OSS tools) | `https://linux.do/c/develop/4` | `"开发调优"` |
| Resources (`资源荟萃` — category: curated OSS repos, software, skills, scripts; skip `网盘资源` subcat) | `https://linux.do/c/resource/14` | `"资源荟萃"` |
| Tech news (`前沿快讯` — category: new models, freshly trending repos/tools) | `https://linux.do/c/news/34` | `"前沿快讯"` |
| Docs / Wiki (`文档共建` — category: deep guides & playbooks) | `https://linux.do/c/wiki/42` | `"文档共建"` |
| Deals / Freebies (`福利羊毛` — category: credits, trials, coupons; heavy on relay ads) | `https://linux.do/c/welfare/36` | `"福利羊毛"` |
| Open-source promo (`#开源推广` — **tag**, not a category; highest self-built repo signal) | `https://linux.do/tag/2234-tag/2234` | `"开源推广"` |
| Core Chinese tags (`#人工智能`, `#软件开发`, `#配置优化`) | `https://linux.do/tag/444-tag/444`, `/1451-tag/1451`, `/1454-tag/1454` | `"人工智能"`, `"软件开发"`, `"配置优化"` |
| ASCII AI/agent tags (direct lowercase slug) | `https://linux.do/tag/{slug}` (e.g. `claudecode`, `antigravity`, `codex`, `cursor`, `vibecoding`, `harness`) | — |
| Category + Tag (preferred to cut noise) | `https://linux.do/tags/c/{slug}/{id}/{tagName}` — literal URL-encoded Chinese tag (e.g. `%E5%BC%80%E6%BA%90%E6%8E%A8%E5%B9%BF`, not `2234-tag`) or lowercase ASCII slug (e.g. `/tags/c/develop/4/claudecode`) | — |
| User topics / activity (`.rss`) | `https://linux.do/u/{username}/activity/topics.rss` (or `/activity.rss` for all replies) | — |
| User topics metadata (`.json` — includes exact `tags[]`, `category_id`, views, likes) | `https://linux.do/topics/created-by/{username}.json` | — |

Any other `https://linux.do/tag/...` or `https://linux.do/c/...` URL works the same way.

## Workflows

### 1. Browse latest, hot, top, tag, category, or user feeds
Call `web_fetch_exa` on the listing URL with `maxCharacters: 4500`–`6000`:
- **High-signal routing:**
  - **OSS repos & tools:** combine `#开源推广` (`/tag/2234-tag/2234/l/top?period=weekly`) + `资源荟萃` (`/c/resource/14/l/top?period=weekly`).
  - **AI tips, agent skills, workflows & tricks:** browse `开发调优` sorted by top (`/c/develop/4/l/top?period=weekly`) to skip `快问快答` Q&A noise.
  - **Cutting ad/chatter noise on broad tags:** pair AI tags with `开发调优` via `/tags/c/develop/4/<tag>` (e.g. `/tags/c/develop/4/claudecode`) — bare tags mix in `福利羊毛` relay promos (`中转站`) and `搞七捻三` chatter. Skip `#作品集` (`1518-tag`), which is mostly `网盘资源` netdisk course dumps rather than code showcases.
- **`.md` listing URLs** (default): compact table/list of ~15–20 topics with title, author, reply/view counts, and timestamp (omits `/t/topic/<id>` links).
- **`.rss` feed URLs** (append `.rss`, e.g. `.../2234.rss`, `hot.rss`, `u/{user}/activity/topics.rss`): returns exact `/t/topic/<id>` URLs and full OP bodies in one call (fewer items per fetch, real-time; still fetch via Exa since direct `curl` gets 403).
- **`.json` top/latest listings (1-call exact URLs + stats):** Fetch `<base_url>/l/top.json?period=weekly|monthly` with `maxCharacters: 120000` (Discourse's leading `users` array is ~55 KB before `"topics":[`, so smaller caps yield 0 topics). Parse `"topics":[` from the spilled output file with Python `json.JSONDecoder.raw_decode` to get ~25 exact `/t/topic/<id>` URLs, `like_count`, `op_like_count`, `views`, `created_at`, and `tags[]` without follow-up searches.
- **Sort & time-window endpoints** (any tag or category URL works):
  - Top by Discourse score (likes + replies + views, no login needed): `<base_url>/l/top?period=daily|weekly|monthly|quarterly|yearly|all`
  - Most replies / most OP likes: `<base_url>/l/latest?order=posts`, `<base_url>/l/latest?order=op_likes`
  - Pagination: append `&page=1` (or `?page=1`)

### 2. Search topics (forum-wide or scoped to a tag/category)
Call `web_search_exa` (default `numResults: 8`–`10` to keep results inline instead of overflowing to disk):
- Forum-wide: `site:linux.do <query>`
- Scoped to a tag or category: `site:linux.do "<TagOrCategoryName>" <query>` (for example, `site:linux.do "开源推广" antigravity OR cliproxyapi`)
- Unknown tag URL: call `web_fetch_exa` on the tag URL first (`maxCharacters: 500`) to read its `# #<TagName>` heading, then query with that tag name.
- Include common L站 Chinese terms alongside English names when relevant (`开源推广`, `反重力` for Antigravity, `CPA` for CLIProxyAPI, `反代`, `中转`, `破甲`/`破限` for jailbreak/unlock).

### 3. Read a full topic and replies
- If you already have `https://linux.do/t/topic/<id>`, call `web_fetch_exa` with `maxCharacters: 3000`–`4500` when scanning metadata/links, or `8000` for deep thread reads. Append `?page=2`, `?page=3` to read replies beyond post #20.
- If you only have a title from a listing in step 1 (listing `.md` views omit `/t/topic/<id>` links), first resolve its URL with `web_search_exa` (`site:linux.do "<exact title>"`), then fetch the topic URL with `web_fetch_exa`.
- **Checking a topic's exact tags & stats:** topic `.md` views omit tags, and `/t/topic/<id>.json` places `tags` after `post_stream` (truncating on long threads). Fetch `https://linux.do/topics/created-by/{author}.json` using the OP's username to read exact `tags[]`, `category_id`, views, and likes cleanly.
- **Extracting GitHub repos:** Discourse `.md` views render link oneboxes as `GitHub - owner/repo:` in addition to literal `github.com/owner/repo` URLs — match both when collecting repos.
- **Recovering stripped links & original images:** Exa `.md` topic views sometimes drop GitHub onebox URLs or hide images in multi-image posts. Fetch `https://linux.do/t/topic/<id>.rss` for raw markdown links, or `https://linux.do/t/topic/<id>.json` (`maxCharacters: 60000`) to extract `https://cdn3.ldstatic.com/original/...` URLs from `cooked` HTML (`cdn3.ldstatic.com` serves HTTP `200` directly with a standard browser `User-Agent`, no cookies needed). For tall L站 screenshot tutorials (`>2800px` tall), slice vertically into overlapping ~`2200px` tiles (`150px` overlap) in `<artifact_dir>/scratch/` and delegate tile reading to parallel read-only `self` subagents.

## Output & Limits

- Return exact topic URLs, titles, authors, dates, and concrete takeaways grounded in the fetched posts.
- Public topics only (user has no `linux.do` account): treat public results as complete scope. Skip login-gated or Trust-Level-restricted threads (an anonymous HTTP `404` means out-of-scope restricted content)—never attempt browser/cookie login, ask for credentials, or report private/gated posts as unchecked gaps or caveats. Brand-new public posts may still lag slightly behind live forum search (use `.rss` or `/l/latest` when freshness matters).
