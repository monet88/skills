---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current feature branch (never directly on `main`/`master`), then run global `verify-ticket` (`<ticket-file> --base <base_sha> [--cmd "<gate>"]` or `--id <slug> --owned "<glob>" --cmd "<gate>"`) to verify branch fence, path scope, and automated checks externally before proceeding. On `repair` (exit `1`), fix the reported defects (stop on `exhausted` exit `2` or `blocked` exit `3`).

Then call the Skill tool with "code-review" to review all commits made in this session. Commit any fixes on top and re-run `verify-ticket` until `accepted`.

## Upstream Sync

- **Upstream:** https://github.com/mattpocock/skills/blob/main/skills/engineering/implement/SKILL.md (base `349eb10755`)
- **Local optimizations to preserve:** Feature-branch fence (never directly on `main`/`master`); mandatory external `verify-ticket` run before and after `code-review` stopping cleanly on `accepted` (`0`), `exhausted` (`2`), or `blocked` (`3`).
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
