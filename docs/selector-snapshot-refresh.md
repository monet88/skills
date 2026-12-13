# Selector snapshot — refresh procedure

Canonical doc for the anti-rot snapshot enforced by `npm run check`
(helper `scripts/selector-snapshot-check.mjs`, imported by
`scripts/check-skills.mjs`; snapshot: `scripts/selector-snapshot.json`).
The check is offline and deterministic: it asserts two-way agreement between
every upstream trunk/skill name cited by the four selectors
(`skills/{go,python,react,rust}-skill-selector/SKILL.md`) and the pinned
snapshot. It never touches the network and never asserts that upstream names
still exist — that is the refresh's job, done deliberately below.

## What the snapshot covers

Root fields (read by the checker from the JSON — never duplicated as literals
in code):

- `snapshotDate` — `YYYY-MM-DD` pin date; validated by the checker and shown
  in the PASS line.
- `refreshDoc` — path of this doc; the checker verifies the file exists and
  cites it in selector, attribution, missing-key, and date error messages
  (errors occurring before a valid `refreshDoc` can be read — missing/invalid
  JSON or a missing `refreshDoc` itself — report the snapshot path directly).
- `ignoredTokens` — global backticked lowercase tokens that are not skill
  names (currently just the CLI flag `-y`), applied to all selectors.

Per selector:

- `ignoredTokens` — selector-local non-skill tokens (tool names like
  `mypy`/`pytest`, harness names, shorthands like `trailofbits`, `m01`/`m15`,
  `beautiful-rust`). A new token belongs here only if it is verifiably not an
  installable skill name.
- `trunks` — one entry object per attributed trunk:
  - `trunk` — the backticked `owner/repo` literal cited, or a pseudo-trunk
    label for a non-repo source (see Special cases).
  - `skills` — every backticked skill name the selector attributes to this
    trunk (selected, conditional, or explicitly skipped by full name).
  - `prefixGlobs` — cited prefix families attributed to this trunk (Go
    `golang-samber-*` etc. under `samber/cc-skills-golang`). Omitted when empty.
  - `folderTraps` — cited folder names whose installable name differs,
    attributed to their trunk (Python: folder `api-design` is installable
    skill `designing-python-apis` in `wdm0006/python-skills`). Omitted when empty.
  - `proseCitations` — names pinned by whole-word literal presence instead of
    backtick-span membership (React `deploy-to-vercel` under
    `vercel-labs/agent-skills`). Omitted when empty.

Attribution is enforced, not just documented. The checker walks each
selector's backtick spans in order and attributes each skill-name span to the
most recent trunk span seen before it, then compares the derived
`(trunk, name)` pairs against the snapshot's per-trunk pairs in both
directions. Removing one attributed entry therefore fails even when the same
name remains attributed to another trunk — e.g. deleting trailofbits
`rust-review` while beautiful-rust `rust-review` remains is a red check
(demonstrated below). Incidental cross-references written in plain prose
without backticks are not citations and derive no attribution; cite a name
in backticks only at its primary, trunk-attributed mention (insert the trunk
span before it when a later mention must stay backticked).

Backward name checks use exact backtick-span membership (word-boundary safe:
`uv` no longer false-matches inside `uv.lock`), except `proseCitations`,
which use a whole-word literal scan.

There is no `abbreviations` field: the only abbreviation ever pinned was
React's `-optimizer`, which stood for two full names. Both are now cited in
full (`next-cache-components-optimizer`, `next-partial-prefetching-optimizer`)
and pinned as ordinary skills; no other legit abbreviation case exists in
the four selectors, so abbreviation support was removed rather than kept
for hypothetical future cases.

Residual limitation: prose-pinned names are only pinned once listed in
`proseCitations`. A future name first introduced in plain prose (never
backticked, never listed) is invisible to this check until someone backticks
it or lists it — the check cannot know about names it has never seen. The
convention above (backtick every primary citation at its attributed mention)
is what keeps new names visible.

Known special cases: React `impeccable` is installed via its npm CLI, so its
trunk entry is the pseudo-trunk label `impeccable (npm CLI)` — not an
`owner/repo` span, so it is exempt from trunk-spans and per-trunk attribution
and is checked at selector level (backtick presence) only. Rust `rust-review`
is cited for two trunks (`Facta-Dev/beautiful-rust` selected,
`trailofbits/skills` explicitly skipped) and is listed under both; the
per-trunk attribution check keeps the two entries distinct. React
`deploy-to-vercel` is backticked in the skip list and additionally pinned
under `proseCitations`, so removing or renaming the literal fails the check
even though its attribution segment is shared with other skip-list names.

## Refresh procedure (after an upstream rename/move/delete)

1. Re-derive live catalogs per trunk, e.g.
   `npx -y skills add samber/cc-skills-golang --list`
   (repeat for every trunk in the snapshot; `impeccable` via its own CLI).
   Installable names are frontmatter `name:`s — folders may differ (see
   `folderTraps`); use the `--list` output, not folder names.
2. Diff live names against each selector's text. Decide per delta: update
   the selector, drop the citation, or add a new conditional/skip citation.
   New primary citations go in backticks at the mention attributed to their
   trunk; incidental cross-references stay in plain prose.
3. Update `scripts/selector-snapshot.json` in the same reviewed change as
   the selector edits: per-trunk skills, globs, folder traps, prose
   citations, ignored tokens; bump `snapshotDate`.
4. Run `npm run check` and `npm test`. Both must pass; the check now proves
   selector ↔ snapshot agreement on the refreshed names.
5. Land selector + snapshot together as one deliberate, reviewable commit —
   never refresh the snapshot alone to silence a red check without checking
   the live catalog first.

## Demonstrated red cases (#26, re-demonstrated after refactor #29)

All mutations were applied, captured, then reverted to green.
`npm run check` exit 1 in each case (2026-12-13):

Mutated selector name (`golang-how-to` → `golang-how-t0` in Go selector):

```
ERROR: skills/go-skill-selector/SKILL.md: cites name "golang-how-t0" not in scripts/selector-snapshot.json (see docs/selector-snapshot-refresh.md)
ERROR: skills/go-skill-selector/SKILL.md: snapshot name "golang-how-to" is no longer cited in backticks (update selector and snapshot together; see docs/selector-snapshot-refresh.md)
ERROR: skills/go-skill-selector/SKILL.md: cites name "golang-how-t0" attributed to trunk "samber/cc-skills-golang" not in scripts/selector-snapshot.json (see docs/selector-snapshot-refresh.md)
ERROR: skills/go-skill-selector/SKILL.md: snapshot name "golang-how-to" attributed to trunk "samber/cc-skills-golang" is no longer cited under that trunk (update selector and snapshot together; see docs/selector-snapshot-refresh.md)
```

Snapshot attribution removed (trailofbits `rust-review` deleted from the
snapshot only, while beautiful-rust `rust-review` remains):

```
ERROR: skills/rust-skill-selector/SKILL.md: cites name "rust-review" attributed to trunk "trailofbits/skills" not in scripts/selector-snapshot.json (see docs/selector-snapshot-refresh.md)
```

(Removing a plain snapshot entry, e.g. `golang-how-to`, likewise fails with
`cites name "golang-how-to" not in scripts/selector-snapshot.json`.)

Prose-pinned name mutated (`deploy-to-vercel` → `deploy-to-verce1` in React
selector):

```
ERROR: skills/react-skill-selector/SKILL.md: snapshot prose-cited name "deploy-to-vercel" is no longer present (update selector and snapshot together; see docs/selector-snapshot-refresh.md)
```

Final green after revert:

```
check-skills PASS: 15 skills, 1 glossaries, 5 mjs, 95/95 py, 115 snapshot entries (snapshot 2026-12-13)
```
