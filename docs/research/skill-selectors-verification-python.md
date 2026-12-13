# Verification: Python selector open items 1–3 (spec #23, ticket #24)

Date: 2026-12-13
Scope: `docs/research/skill-selectors-2026-12-13.md` "Could NOT verify" items 1–3 (Python only; items 4, 5, 7, 8 belong to #25).
Selector under test: `skills/python-skill-selector/SKILL.md`
Method: live runs in throwaway temp dirs under `F:\Temp\opencode\verify24\` against
primary sources only — a real `uv` venv with the FastAPI-family wheels installed,
real `library-skills` install, real `skills ls` listing, real multi-skill
space-separated `skills add` end-to-end. No inference from `--help` text.
Tools: `uv 0.12.18`, Python 3.13.12 (venv CPython 3.13.9), `skills` CLI 1.10.1,
`library-skills` via `uvx` (latest at run time).

## Item 1 — Do `library-skills`-installed skills appear in `skills ls`? **YES — verified, selector unchanged**

Setup (item 2's project, reused): `uv venv`, `uv pip install fastapi sqlmodel asyncer typer`.

Before install:

```
$ npx -y skills ls
No project skills found.
Try listing global skills with -g
```

Install one bundled skill exactly as the selector's Step 2 prescribes
(`--copy` on Windows):

```
$ uvx library-skills install --skill fastapi --yes --copy
 Copied:  fastapi (fastapi) -> .agents\skills\fastapi
Installed 1 skill target(s).
```

After install — the skill surfaces under "Project Skills" in the standard listing
the selector's Done criterion (Step 7) checks:

```
$ npx -y skills ls
Project Skills

fastapi .\.agents\skills\fastapi
  Agents: Amp, Antigravity, Antigravity CLI, Codex, Cursor +6 more  Source: untracked
```

Also verified with the selector's `--claude` variant (`.claude/` present):
`uvx library-skills install --skill typer --yes --copy --claude` copied to both
`.agents\skills\typer` and `.claude\skills\typer`, and `skills ls` then listed both
`fastapi` and `typer` under Project Skills (`Source: untracked`).

**Verdict:** Step 7's Done criterion (`npx -y skills ls` shows every selected skill
under Project Skills) already covers `library-skills`-installed skills.
**No correction forced; Done criterion marked verified, left unchanged.**

## Item 2 — Do FastAPI-family packages bundle agent skills? **YES, all four — verified, selector unchanged**

Installed into a fresh venv (`fastapi==0.168.0`, `sqlmodel==0.0.50`,
`asyncer==0.0.20`, `typer==0.29.3`). Walking `.venv/Lib/site-packages` found exactly
4 `SKILL.md` files, one per package, each at `<pkg>/.agents/skills/<pkg>/SKILL.md`
(frontmatter `name:` matches the folder/package in all four):

```
.venv\Lib\site-packages\typer\.agents\skills\typer\SKILL.md
.venv\Lib\site-packages\sqlmodel\.agents\skills\sqlmodel\SKILL.md
.venv\Lib\site-packages\fastapi\.agents\skills\fastapi\SKILL.md
.venv\Lib\site-packages\asyncer\.agents\skills\asyncer\SKILL.md
```

`uvx library-skills scan --json` in that project discovered all four from the
installed environment (paths point into site-packages, `warnings: []`):

```
"skills": [
  {"name": "asyncer",  "package": "asyncer",  "version": "0.0.20",  "path": "...site-packages\\asyncer\\.agents\\skills\\asyncer"},
  {"name": "fastapi",  "package": "fastapi",  "version": "0.168.0", "path": "...site-packages\\fastapi\\.agents\\skills\\fastapi"},
  {"name": "sqlmodel", "package": "sqlmodel", "version": "0.0.50",  "path": "...site-packages\\sqlmodel\\.agents\\skills\\sqlmodel"},
  {"name": "typer",    "package": "typer",    "version": "0.29.3",  "path": "...site-packages\\typer\\.agents\\skills\\typer"}
]
```

**Verdict:** The selector's Step 2 bundled-first scan (`uvx library-skills scan --json`,
then `install --skill "<name>" --yes`) gives correct advice for the whole FastAPI
family (`fastapi`, `sqlmodel`, `asyncer`, `typer`): an agent following it in a repo
with these deps installed will find version-matched bundled skills and can skip the
Step 5 GitHub install for them, as Step 2/Step 3 already instruct.
**No correction forced; bundled-first step marked verified, left unchanged.**

## Item 3 — Multi-skill space-separated install end-to-end? **YES — verified, selector unchanged**

Fresh temp project (`git init`), names confirmed live first via
`npx -y skills add getsentry/skills --list` (32 skills; both
`django-access-review` and `secret-serialization` listed). Then the selector's
Step 5 form verbatim:

```
$ npx -y skills add getsentry/skills --skill "secret-serialization" "django-access-review" -y
●  Selected 2 skills: django-access-review, secret-serialization
◇  Installed 2 skills
│  ✓ django-access-review (copied)    → .\.agents\skills\django-access-review
│  ✓ secret-serialization (copied)    → .\.agents\skills\secret-serialization
(exit 0; security audit printed: both Safe / 0 alerts / Low Risk)
```

Confirmation:

```
$ npx -y skills ls
Project Skills

django-access-review .\.agents\skills\django-access-review
  Agents: ...  Source: getsentry/skills
secret-serialization .\.agents\skills\secret-serialization
  Agents: ...  Source: getsentry/skills
```

Both skill directories exist on disk with their `SKILL.md` + references, and a
`skills-lock.json` was written.

**Verdict:** Step 5's space-separated `--skill "<a>" "<b>"` instruction works
end-to-end (not just per `--help` examples); the comma-form warning in the same
step was already reproduced live in the 2026-12-13 audit.
**No correction forced; install instructions marked verified, left unchanged.**

## Selector changes

None. All three verdicts confirm the current text of
`skills/python-skill-selector/SKILL.md` (Step 2 bundled-first scan, Step 5
space-separated install, Step 7 Done criterion). Per spec #23 ("corrections only
where an open item's verdict proves current text wrong"), the selector is
untouched; items 1–3 are marked verified by this document.

## Raw logs

Captured during the run under `F:\Temp\opencode\verify24\` (`00-venv.log`,
`01-install-fastapi-family.log`, `02-sitepackages-scan.log`,
`03-library-skills-scan.log`, `05`–`08` skills-ls/library-skills logs,
`09-multi-list-getsentry.log`, `10-multi-install.log`, `11-multi-skills-ls.log`).
Throwaway temp dirs; not committed.
