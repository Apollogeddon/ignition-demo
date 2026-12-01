"""Checks commit messages against Conventional Commits, as @commitlint/config-conventional did, with the
standard library only, so it runs wherever uv does:

  uv run --no-project scripts/commit_check.py --edit .git/COMMIT_EDITMSG   # lefthook's commit-msg hook
  uv run --no-project scripts/commit_check.py --from origin/main --to HEAD # a branch's commits
  echo "fix(cluster): a title" | uv run --no-project scripts/commit_check.py # stdin: a pull request's title

The header is `type(scope)!: subject`: a known type in lower case, an optional scope, a subject that
doesn't start with a capital or end with a full stop, all within 100 characters. Body and footer lines
keep to 100 characters too (a bare URL may be longer), after a blank line. Merges, reverts and fixups
that git writes itself are skipped. It prints each problem and exits 1 when there's any.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

TYPES = (
    "build",
    "chore",
    "ci",
    "docs",
    "feat",
    "fix",
    "perf",
    "refactor",
    "revert",
    "style",
    "test",
)
MAX_LENGTH = 100
HEADER = re.compile(
    r"^(?P<type>[^(!:\s]+)(?:\((?P<scope>[^()]*)\))?(?P<breaking>!)?: (?P<subject>.*)$"
)
# messages git or a forge writes itself, which config-conventional leaves alone
IGNORED = re.compile(
    r"^(Merge (pull request|branch|remote-tracking branch|tag|.+ into .+)|Merged .+|Revert \".+\"|"
    r"(fixup|squash|amend)! .+|Auto-merged .+)",
)
URL = re.compile(r"^\S*https?://\S+$")


def problems(message: str) -> list[str]:
    """What's wrong with a commit message, as one line per problem; empty when it's fine."""
    lines = [line for line in message.splitlines() if not line.startswith("#")]
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines or not lines[0].strip():
        return ["the message is empty"]
    header = lines[0]
    if IGNORED.match(header):
        return []
    found: list[str] = []
    if len(header) > MAX_LENGTH:
        found.append(f"the header is {len(header)} characters, over {MAX_LENGTH}")
    match = HEADER.match(header)
    if not match:
        found.append(
            "the header isn't `type(scope): subject`, e.g. `fix(cluster): keep the backup claim`"
        )
        return found
    kind, scope, subject = match["type"], match["scope"], match["subject"]
    if kind not in TYPES:
        found.append(f"`{kind}` isn't a type: use one of {', '.join(TYPES)}")
    if scope is not None and not scope.strip():
        found.append("the scope in brackets is empty")
    if not subject.strip():
        found.append("the subject is empty")
    elif subject[0].isupper():
        found.append("the subject starts with a capital letter")
    elif subject.rstrip().endswith("."):
        found.append("the subject ends with a full stop")
    if len(lines) > 1 and lines[1].strip():
        found.append("a blank line must separate the header from the body")
    for number, line in enumerate(lines[2:], start=3):
        if len(line) > MAX_LENGTH and not URL.match(line.strip()):
            found.append(f"line {number} is {len(line)} characters, over {MAX_LENGTH}")
    return found


def messages_between(base: str, head: str) -> list[tuple[str, str]]:
    """Each commit after base up to head, oldest first, as (short hash, message)."""
    out = subprocess.run(
        ["git", "log", "--reverse", "--format=%h%x00%B%x01", f"{base}..{head}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    commits = []
    for record in out.split("\x01"):
        if "\x00" in record:
            sha, body = record.split("\x00", 1)
            commits.append((sha.strip(), body.strip("\n")))
    return commits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check commit messages against Conventional Commits."
    )
    parser.add_argument(
        "--edit",
        type=Path,
        help="a commit message file, as git's commit-msg hook passes it",
    )
    parser.add_argument(
        "--from", dest="base", help="check each commit after this one..."
    )
    parser.add_argument(
        "--to", dest="head", default="HEAD", help="...up to this one (default HEAD)"
    )
    args = parser.parse_args(argv)

    if args.base:
        checked = messages_between(args.base, args.head)
    elif args.edit:
        checked = [("message", args.edit.read_text(encoding="utf-8"))]
    else:
        checked = [("title", sys.stdin.read())]

    failed = 0
    for name, message in checked:
        found = problems(message)
        header = message.splitlines()[0] if message.strip() else ""
        if found:
            failed += 1
            print(f"✖ {name}: {header}")
            for problem in found:
                print(f"    {problem}")
        else:
            print(f"✔ {name}: {header}")
    if failed:
        print(
            f"{failed} of {len(checked)} failed: see https://www.conventionalcommits.org"
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
