---
name: hako
description: "Merge translated .txt chapters into Hako batches and publish/update novels on docln.sbs (create series, upload new chapters, reorder, verify)"
---

# Hako / Docln Publish Workflow

Publish translated Vietnamese novels to `docln.sbs` (type "2" — AI dịch, group "1" — Hako Translation). All scripts live in `D:\novtales-node\scripts`; login credentials for the Docln account are in `scripts/auth-docln.json` (gitignored). Battle-tested on series `28062` (full 806→1065 update, 2026-12-04).

## 0. Fast path: HTTP API (`scripts/docln-api.js`, zero-dep Node ≥18)

Every Docln action is a plain HTTP form (session cookie + `X-XSRF-TOKEN`) — **no browser needed**. `node scripts/docln-api.js <cmd>`:

- `login` — POST `/login` once; cookies cached in `scripts/auth-docln-session.json` (gitignored, auto re-login on 419/expiry)
- `list <seriesId>` / `chapters <bookId>` — manage page + order page parsed
- `create-series <config.json>` — same fields as §3; prints the new seriesId
- `create-volume <seriesId> <title>` / `upload-cover <seriesId> <coverPath>` / `upload-batch <bookId> <file>`
- `upload-range <seriesId> <hakoDir> <start> <end>` — volume-aligned batches, auto-creates missing `Tập N`, skips chapters already present, verifies each batch landed before the next
- `update-chapter <chapterId> <single-chapter.txt>` — converts txt to the stored format `<p id="N">escaped text</p>`; **one chapter per file** (extra `*** Chương` headers in the file get swallowed into the body); title + content replaced, `complete` flag preserved, `reason` optional
- `update-series <config.json>` (needs `seriesId` in config) / `reorder <seriesId>` / `delete-volume <bookId>` (POST `/action/book/destroy` + `delete_reason`)

Verified live 2026-12-04 on series 28062, 12/12 commands (login, list, chapters, create-series fields, create-volume, upload-cover — cover re-encoded to webp by Docln, upload-batch, upload-range full-skip over 806-1065, update-chapter roundtrip, update-series no-op, reorder, delete-volume via `POST /action/book/destroy`). Global throttle 1.2 s/request and 429 backoff (20 s → 40 s) built in; Docln rate-limits bursts hard, so keep the ≥3.8 s gap between batch uploads (`upload-range` handles it). The Chromix flow below is the legacy fallback and documents the endpoint contracts.

### 0.1 Management service: `scripts/hako-api.js` (port 8792)

Same shape as `bookkor-api.js`: persistent JSON service wrapping `docln-api.js` — use it when an agent wants endpoint calls with job polling instead of one-shot CLI invocations. Docs: `scripts/hako-api.README.md`.

- CRUD: `POST /series` (create, config inline), `POST /series/:id/cover {path}`, `POST /series/:id/volume {title}`, `POST /book/:id/upload-batch {path}`, `POST /chapter/:id/update {path}`, `POST /series/:id/upload-range {dir,start,end}`, `POST /series/:id/reorder` — the two range/reorder ops are **pollable jobs** (`GET /job/:id` → `{status,done,total,results[]}`); only **1 mutating job at a time** (409 otherwise).
- `GET /diff/:bookId?dir=<folder>` — local `chapter-N.txt` vs Docln: `missingOnDocln` / `missingLocal` (first step of any "bổ chương" flow: build batches only from `missingOnDocln`).
- **Chapter delete contract (probed 2026-12-13, not fired live):** `GET /action/chapter/<id>/delete` renders the modal with `_token` + `chapter_id` → `POST /action/chapter/destroy` (same pattern as volume destroy). Exposed as `DELETE /chapter/:chapterId` **requiring `{"confirm":"yes"}`**; volume delete is `DELETE /volume/:bookId` with the same guard. The forward-only rule below still applies.

## 1. Transport: Chromix CDP (legacy fallback)

The browser flow (needed only when NOT using the §0 API) goes through `scripts/chromix-launcher.js`:
- `ensureChromix({headless:true})` — Chromix `F:\chromix\chrome.exe`, persistent profile `D:\browser_profile\chromix-docln` (moved from the old `cloak-146` on 2026-12-04), CDP port **9345** (env `CHROMIX_CDP_PORT`).
- `ensureManagePage(seriesId)` — opens/reuses `https://docln.sbs/action/series/<id>/manage`, auto-logs-in from `auth-docln.json` if redirected to `/login`.
- Quick manual start: `node -e 'require("./scripts/chromix-launcher").ensureChromix({headless:true})'`.

## 2. Merge translated .txt → Hako batches

Canonical tool: `node D:\Novel-Translate\epub-to-txt\merge-hako.js "<folder with chapter txts>"` → writes `hako/chuong_XXX-YYY.txt` (20 chapters/file) next to the sources.

Format rules (Docln `batch-store` enforces them):
- Each chapter starts with a line `*** Chương N: Title`, body directly below; max **20 chapters/file**, file ≤ **5 MB**, `.txt` only.
- Sanitize scene breaks: a line of `***` inside the body becomes `---` — Docln splits false chapters on bare `***`.
- Strip null bytes; UTF-8; dedupe chapters by number (newest mtime wins).

**Updating an existing 100-chapter-volume series:** make batches **volume-aligned** (e.g. for 806–1065: 806-825 … 886-900 | 901-920 … 981-1000 | 1001-1020 … 1061-1065) so each file never straddles a volume boundary. Verify before upload: header count == range, no stray `***` lines left in bodies, headers match `Chương N` numbering 1:1.

## 3. Upload a NEW novel (create series + everything)

1. Write `D:\Novel-Translate\<slug>\docln-series.json`: `title` (VI), `altname`, `author`, `type:"2"`, `group_id:"1"`, `status:"1"`, `genres[]`, `summary`, `coverPath`, `chaptersPerVolume:100` (**number, not string**), `hakoDir`, `slug`.
2. `node scripts/hako-create-series.js <config.json>` — creates the series, writes `seriesId` back into the config, uploads the cover, auto-builds volumes from `hakoDir`, uploads all batches, then reorders.
3. If the series already exists, put its numeric `seriesId` in the config first — the script then goes straight to the manage page and skips creation (skip re-upload of complete volumes by listing only missing batch files).

## 4. Upload chapter UPDATES to an existing series

Preferred flow (verified 2026-12-04; use omp `browser` on `app:'http://127.0.0.1:9345'` or any CDP client):
1. Open the manage page, expand the target volume (`#book-<id> h3`), click "Thêm nhiều chương" (`a[href*="batch-create"]`) — it opens the modal form `form[action$="/action/chapter/batch-store"]` with hidden `book_id` + file input `chapters_file`.
2. Upload file, assert `book_id` matches and `files[0].size` ≤ 5 MB, submit, **wait for the POST `/action/chapter/batch-store` response: HTTP 200 + `{status:'success'}`**.
3. Wait ~4 s, reload, and verify the volume's last chapter link (`a[href*="-chuong-<end>-"]`) is visible **before** uploading the next batch. Never resubmit a batch after a 200 success — chapters land via a server queue that can lag the DOM.
4. Missing volumes: create from the manage page form `form[action$="/action/book/store"]` (`series_id` + `title` = `Tập N`, title is **required** — empty gives 422 `Cần phải nhập title`). A 200 with unparseable JSON can still have succeeded — re-check the DOM for `#book-* h3` before retrying, or you create duplicates.

Legacy per-novel scripts (all have constants hardcoded at the top — edit before reuse): `hako-upload-series.js` (`NOVEL_CONFIGS`), `hako-batch-uploader.js` (`BOOK_ID`/`FILES_TO_UPLOAD`), `hako-check.js` and `reorder-all-volumes.js` (both pin series `28625`), `hako-upload-missing.js`, `hako-upload-all.js`, `prepare-hako-both.js`, `sanitize-hako.js`. They also auto-reorder chapter order after uploading.

## 5. Reorder + verify

- Reorder: `node scripts/reorder-all-volumes.js` (edit the pinned seriesId) — sorts chapters inside every volume by their `Chương N` number via `/action/book/<id>/order`.
- Verify on the public page `https://docln.sbs/ai-dich/<id>-<slug>`: unique chapter numbers == expected count, strictly in order, no gaps; open the last chapter and confirm the body renders (non-zero length).

## Cautions

- Rate limits: Docln returns 429 "Too Many Attempts." — wait 20 s and retry; keep ≥3.8 s between batch uploads (or just use `docln-api.js`/`hako-api.js`, which handle both).
- Never delete volumes/chapters on Docln to "fix" an upload; upload corrects forward only. (Verified delete endpoints exist — `POST /action/book/destroy`, `POST /action/chapter/destroy` — but reserve them for intentional removals, never as an upload correction.)
- `docln-series.json` doubles as config for `novel.monet.uno` (`cf-upload.js`) — keep `slug` pinned there.
- Chapters publish instantly (no moderation queue); double-check the target series ID before the first batch.
