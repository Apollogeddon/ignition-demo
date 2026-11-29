#!/usr/bin/env python3
"""SessionStart hook: installs the repository's git hooks (lefthook: commitlint on commit-msg, the checks on
pre-commit) in a fresh clone, where nobody ran `npm install` and so `prepare` never installed them.

It needs the root `node_modules` (`npm ci`, which needs a GitHub Packages token for @apollogeddon/forgejs).
Without it, it says so once and carries on: CI's `commits / lint` still checks every commit.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])


def main() -> None:
    hooks = ROOT / ".git" / "hooks"
    if (hooks / "commit-msg").exists() and (hooks / "pre-commit").exists():
        return
    lefthook = ROOT / "node_modules" / ".bin" / "lefthook"
    if not lefthook.exists() or not shutil.which("node"):
        print(
            "The git hooks aren't installed and node_modules is missing, so commits aren't checked locally: "
            "run `npm ci` (it needs a GitHub Packages token), or keep commit subjects to 100 characters.",
        )
        return
    result = subprocess.run(
        [str(lefthook), "install"], cwd=ROOT, capture_output=True, text=True, timeout=60, check=False
    )
    if result.returncode != 0:
        print(f"lefthook install failed: {result.stderr.strip() or result.stdout.strip()}", file=sys.stderr)


if __name__ == "__main__":
    main()
