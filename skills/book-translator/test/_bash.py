"""Cross-platform Bash discovery for shell-script contract tests.

The cloud-LLM tests drive `scripts/cloud_llm.sh` through a real Bash. On POSIX
`/bin/bash` exists; on Windows the system `bash.exe` may be WSL (which cannot
consume `F:/...` paths), so prefer an explicit Git Bash install.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

_BASH_CANDIDATES = (
    Path(os.environ.get("CLOUD_LLM_TEST_BASH", ""))
    if os.environ.get("CLOUD_LLM_TEST_BASH")
    else None,
    Path(r"C:/Program Files/Git/bin/bash.exe"),
    Path(r"C:/Program Files/Git/usr/bin/bash.exe"),
)


def bash_executable() -> str:
    """Absolute Bash path, or '/bin/bash' on POSIX, or raise FileNotFoundError."""
    for candidate in _BASH_CANDIDATES:
        if candidate and candidate.is_file():
            return str(candidate)
    found = shutil.which("bash")
    if found and "system32" not in found.lower():
        # shutil.which on Windows can surface WSL's bash.exe, which cannot
        # handle drive-letter paths the way these scripts need.
        return found
    if Path("/bin/bash").exists():
        return "/bin/bash"
    raise FileNotFoundError(
        "bash not found for shell-script tests; set CLOUD_LLM_TEST_BASH"
    )


def run_bash(script: Path, args: list[str], *, cwd: Path, env: dict[str, str], timeout: int):
    return subprocess.run(
        [bash_executable(), str(script), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
