# Selector snapshot — refresh procedure

Canonical doc for the anti-rot snapshot enforced by `npm run check`
(`scripts/check-skills.mjs`, snapshot: `scripts/selector-snapshot.json`).
The check is offline and deterministic: it asserts two-way agreement between
every upstream trunk/skill name cited by the four selectors
(`skills/{go,python,react,rust}-skill-selector/SKILL.md`) and the pinned
snapshot. It never touches the network and never asserts that upstream names
still exist — that is the refresh's job, done deliberately below.

## What the snapshot covers

Per selector:

- `trunks` — every backticked `owner/repo` literal cited.
- `skills` — every backticked skill name cited (selected, conditional, or
  explicitly skipped by full name), grouped by the trunk the selector
  attributes it to. Attribution is documentation; the check compares the
  selector-level name set.
- `prefixGlobs` — cited prefix families (Go `golang-samber-*` etc.).
- `abbreviations` — cited short forms (React `-optimizer` stands for
  `next-cache-components-optimizer` + `next-partial-prefetching-optimizer`).
- `folderTraps` — cited folder names whose installable name differs
  (Python: folder `api-design` is installable skill `designing-python-apis`
  in `wdm0006/python-skills`; the installable name appears under `skills`,
  the folder literal here).
- `ignoredTokens` — backticked lowercase tokens that are not skill names
  (CLI flags like `-y`, tool names like `mypy`/`pytest`, harness names,
  shorthands like `trailofbits`, `m01`/`m15`, `beautiful-rust`). A new token
  belongs here only if it is verifiably not an installable skill name.

Known special cases: React `impeccable` is installed via its npm CLI, so its
snapshot key is `impeccable (npm CLI)` and no `owner/repo` trunk is cited for
it. Rust `rust-review` is cited for two trunks (`Facta-Dev/beautiful-rust`
selected, `trailofbits/skills` explicitly skipped) and is listed under both.
React `deploy-to-vercel` is cited in plain prose (skip list) and is
forward-checked by literal presence.

## Refresh procedure (after an upstream rename/move/delete)

1. Re-derive live catalogs per trunk, e.g.
   `npx -y skills add samber/cc-skills-golang --list`
   (repeat for every trunk in the snapshot; `impeccable` via its own CLI).
   Installable names are frontmatter `name:`s — folders may differ (see
   `folderTraps`); use the `--list` output, not folder names.
2. Diff live names against each selector's text. Decide per delta: update
   the selector, drop the citation, or add a new conditional/skip citation.
3. Update `scripts/selector-snapshot.json` in the same reviewed change as
   the selector edits: trunks, per-trunk skills, globs, abbreviations,
   folder traps, ignored tokens; bump `snapshotDate`.
4. Run `npm run check` and `npm test`. Both must pass; the check now proves
   selector ↔ snapshot agreement on the refreshed names.
5. Land selector + snapshot together as one deliberate, reviewable commit —
   never refresh the snapshot alone to silence a red check without checking
   the live catalog first.

## Demonstrated red cases (issue #26, 2026-12-13)

Both mutations were applied on `ticket/26-antirot`, captured, then reverted
to green. `npm run check` exit 1 in each case:

Mutated selector name (`golang-how-to` → `golang-how-t0` in Go selector):

```
ERROR: skills/go-skill-selector/SKILL.md: cites name "golang-how-t0" not in scripts/selector-snapshot.json (see docs/selector-snapshot-refresh.md)
ERROR: skills/go-skill-selector/SKILL.md: snapshot name "golang-how-to" is no longer cited (update selector and snapshot together; see docs/selector-snapshot-refresh.md)
```

Snapshot entry removed (`golang-how-to` deleted from snapshot only):

```
ERROR: skills/go-skill-selector/SKILL.md: cites name "golang-how-to" not in scripts/selector-snapshot.json (see docs/selector-snapshot-refresh.md)
```

Final green after revert:

```
check-skills PASS: 15 skills, 1 glossaries, 4 mjs, 95/95 py, 112 snapshot entries
```
