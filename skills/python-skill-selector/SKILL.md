---
name: python-skill-selector
description: "Before any Python work (new project, script, feature, package, or module in python), pick and install matching Python skills at project scope. Triggers on: making a tool/app in python, new python project/script/package/module, python task starting, decide python skills, install python skills"
---

# Python skill selector

Before starting any Python work in any repo (new project, script, package, feature, or module), pick the right Python skills for the task and install the missing ones at project scope. Do this once per task, before writing code.

## Steps

1. **Restate the task and repo stack** in one line: what is being built, its domain (CLI / web API / library / data / script), and existing toolchain cues from `pyproject.toml` or lockfiles (`uv.lock` vs `poetry.lock`/`pdm.lock`, `ty` vs `pyright`/`mypy`, installed frameworks).
2. **Check bundled library skills first** (only when the repo already has a `.venv` or installed packages):

   ```
   uvx library-skills scan --json
   ```

   When a task-relevant dependency ships its own version-matched skill (`fastapi`, `typer`, `sqlmodel`, `asyncer`, etc.), install it from the local environment:

   ```
   uvx library-skills install --skill "<skill-name>" --yes
   ```

   Add `--copy` on Windows if symlinks are unavailable, and `--claude` when `.claude/` is present. Skip GitHub installation in Step 5 for any skill satisfied here.

2b. **Verify trunk names live** before installing from GitHub in Step 5 (skill names are frontmatter `name:`s; folders may differ — e.g. `wdm0006/python-skills` folder `api-design` is skill `designing-python-apis`):

   ```
   npx -y skills add <owner>/<repo> --list
   ```

3. **Match remaining layers to vetted trunks** — install only what fits the repo's stack and task. When the repo already has installed Python skills, treat those as the base set (they reflect its stack) and only add what the current task layer still misses:
   - **Clean code & review base** (`Facta-Dev/beautiful-python`): `python-best-practices` + `python-review` (skip the other 19 General `<app>` workflow skills in that repo). Add `python-port` **only when porting into Python** (upstream pairs it with `python-best-practices`). Note: these skills bundle intentionally buggy `evals/*.py` fixtures, so exclude `.agents` in Ruff config if `ruff check .` scans the repo root.
   - **Core toolchain** (`astral-sh/agent-plugins`): `uv` when `uv.lock`/greenfield (skip for `requirements.txt`, `poetry.lock`, `pdm.lock` repos); `ruff` when `ruff.toml`/`[tool.ruff]`/greenfield. Add `ty` **only** when the repo is configured with `ty` — skip `ty` on `mypy`/`pyright` repos (`ty` assumes `ty` everywhere and uses `# ty: ignore[...]`). **Type-checker precedence: the repo's configured checker wins.** `trailofbits` modern-python (below) proposes migrating mypy/pyright → `ty`; apply that only when the task creates or migrates a project — on existing mypy/pyright repos keep the configured checker (beautiful-python: `mypy # or the project's configured checker`). Never install both `ty` and a mypy/pyright skill set for one repo.
   - **Project bootstrap, testing, API & secret safety**:
     - `trailofbits/skills`: `modern-python` only when creating a new project/PEP 723 script or migrating off pip/Poetry/Black/Flake8; `property-based-testing` when testing parsers, serializers, or algebraic invariants with Hypothesis.
     - `getsentry/skills`: `secret-serialization` when adding or reviewing credential fields on `dataclass`/`attrs`/`Pydantic` or structured telemetry sinks.
     - `wdm0006/python-skills`: `designing-python-apis` only when designing a reusable library/SDK public API (skip the other skills in that repo).
   - **Domain libraries** (only when the task uses that library and Step 2 did not already install it):
     - Validation / modeling (`pydantic/skills`): `pydantic` only.
     - FastAPI ecosystem: `fastapi/fastapi` (`fastapi`), `fastapi/sqlmodel` (`sqlmodel`), `fastapi/asyncer` (`asyncer`), `fastapi/typer` (`typer`).
     - Django: `vintasoftware/django-ai-plugins` (`django-expert` for general Django/DRF work — models, views, serializers, tests; `django-safe-migration` for PostgreSQL migrations; `django-reviewer` for a review pass after Django changes) and `getsentry/skills` (`django-access-review` for auth/IDOR review; `django-perf-review` for N+1/ORM performance review).
     - Tabular data (`polars-inc/skills`): `polars` **only** when the repo uses Polars (its prompt claims all Python data work; skip on pandas/stdlib repos).
4. **Check installed**: `npx -y skills ls`. Skip already-installed matches.
5. **Install the rest project-level** — space-separated per repo, or one skill per call (comma-separated `-s "a,b"` fails with `SKILLS_NO_MATCHING_SKILLS`). Before running the `-y` install (which auto-proceeds past a security-audit FAIL, exit 0), pre-check each candidate skill's security audit at `skills.sh/<owner>/<repo>/<skill>/security` (or inspect the audit table without `-y`). Abort and require explicit user approval before installing any skill with a CRITICAL or FAIL finding; never pass `--bypass-audit` silently:

   ```
   npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
   ```

6. **After edits, run the repo's configured gates** and report results per checker: `ruff check` on changed paths + `ruff format --check` on edited files when Ruff is the repo's configured formatter (don't reformat untouched files, and skip Ruff formatting on repos that use another formatter or none); type-check with the repo's configured checker only (`ty check` / `mypy` / `pyright` — never add a second checker); `pytest` per repo config. If a gate isn't configured, say so — don't claim clean.
7. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, gate results are reported per checker, and you report the final list with a one-line why for each.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
