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
3. **Match remaining layers to vetted trunks** — install only what fits the repo's stack and task:
   - **Clean code & review base** (`Facta-Dev/beautiful-python`): `python-best-practices`, `python-review`, and `python-port` (full 3-skill Beautiful Python set; skip the other 19 General `<app>` workflow skills in that repo). Note: these skills bundle intentionally buggy `evals/*.py` fixtures, so exclude `.agents` in Ruff config if `ruff check .` scans the repo root.
   - **Core toolchain** (`astral-sh/agent-plugins`): `uv` when `uv.lock`/greenfield (skip for `requirements.txt`, `poetry.lock`, `pdm.lock` repos); `ruff` when `ruff.toml`/`[tool.ruff]`/greenfield. Add `ty` **only** when the repo is configured with `ty` — skip `ty` on `mypy`/`pyright` repos (`ty` assumes `ty` everywhere and uses `# ty: ignore[...]`).
   - **Project bootstrap, testing, API & secret safety**:
     - `trailofbits/skills`: `modern-python` only when creating a new project/PEP 723 script or migrating off pip/Poetry/Black/Flake8; `property-based-testing` when testing parsers, serializers, or algebraic invariants with Hypothesis.
     - `getsentry/skills`: `secret-serialization` when adding or reviewing credential fields on `dataclass`/`attrs`/`Pydantic` or structured telemetry sinks.
     - `wdm0006/python-skills`: `designing-python-apis` only when designing a reusable library/SDK public API (skip the other skills in that repo).
   - **Domain libraries** (only when the task uses that library and Step 2 did not already install it):
     - Validation / modeling (`pydantic/skills`): `pydantic` only.
     - FastAPI ecosystem: `fastapi/fastapi` (`fastapi`), `fastapi/sqlmodel` (`sqlmodel`), `fastapi/asyncer` (`asyncer`), `fastapi/typer` (`typer`).
     - Django: `vintasoftware/django-ai-plugins` (`django-safe-migration` for PostgreSQL migrations) and `getsentry/skills` (`django-access-review` for auth/IDOR review).
     - Tabular data (`polars-inc/skills`): `polars` **only** when the repo uses Polars (its prompt claims all Python data work; skip on pandas/stdlib repos).
4. **Check installed**: `npx -y skills ls`. Skip already-installed matches.
5. **Install the rest project-level** — space-separated per repo, or one skill per call (comma-separated `-s "a,b"` fails with `SKILLS_NO_MATCHING_SKILLS`):

   ```
   npx -y skills add <owner>/<repo> --skill "<skill-1>" "<skill-2>" -y
   ```

6. **Done when**: `npx -y skills ls` shows every selected skill under Project Skills, and you report the final list with a one-line why for each.

When the repo already has installed Python skills, treat those as the base set (they reflect its stack) and only add what the current task layer still misses.

Selection bar: when in doubt between a skill and skipping it, skip — wrong domain skills dilute attention more than a missing one costs; the task can re-trigger this selector later.
