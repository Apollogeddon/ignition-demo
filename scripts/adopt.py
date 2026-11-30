"""Bring an existing Ignition project's scripts into this template's checks.

Scripts written in the Designer use `system.*` without importing it, have no `__init__.py`, and
were never linted or type-checked, so the first `poe lint` and `poe type` on a real project fail
everywhere. This makes the mechanical changes, and records what's left as a baseline, so the
project passes its checks today and every new or edited line meets the full rules.

Run it from `projects/` (`uv run poe adopt`):

    adopt.py [--check] [--baseline] [PROJECT_DIR...]

Each script package (a folder with a code.py, under <project>/src/ignition/script-python) gets:

- `import system` when the code uses `system.*` and doesn't import it. Jython accepts it, and the
  Ignition API stubs then type every call.
- an `__init__.py` that re-exports its code.py (`from .code import *`), as Ignition imports a
  package through it, and both files listed in its resource.json.

With --baseline it then records what the rules still find:

- ruff: a `# ruff: noqa: <codes>` line at the top of each file that breaks a rule, listing only
  the rules it breaks. Fix a file, delete its line, and it's held to every rule again.
- basedpyright: its own baseline, `.basedpyright/baseline.json` (`basedpyright --writebaseline`),
  which it reads on every run and shrinks as errors are fixed.

--check changes nothing and exits 1 listing the scripts that need the mechanical changes.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tokenize
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sanitise import sanitise  # noqa: E402

FILE_NOQA = re.compile(r"^# ruff: noqa: .*\n", re.M)
DOCSTRING = re.compile(r'^\s*(?:#[^\n]*\n|\s)*(?:"""|\'\'\')\s*([^\n]*?)\s*(?:"""|\'\'\'|$)', re.M)


def _uses_system_unimported(text: str) -> bool:
    """Whether code (not its strings or comments) uses `system.x` without an `import system`."""
    try:
        tokens = [
            tok
            for tok in tokenize.generate_tokens(io.StringIO(text).readline)
            if tok.type in (tokenize.NAME, tokenize.OP)
        ]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return False
    uses = imports = False
    for i, tok in enumerate(tokens):
        if tok.type != tokenize.NAME or tok.string != "system":
            continue
        before = tokens[i - 1].string if i else ""
        after = tokens[i + 1].string if i + 1 < len(tokens) else ""
        if before == "import":
            imports = True
        elif after == "." and before not in (".", "from"):
            uses = True
    return uses and not imports


def packages(project: Path) -> list[Path]:
    """Every script package of one Ignition project (folders with a code.py)."""
    base = project / "src" / "ignition" / "script-python"
    return sorted(code.parent for code in base.rglob("code.py")) if base.is_dir() else []


def _insert_after_header(text: str, line: str) -> str:
    """The text with a line added after its leading comments and module docstring, where imports go."""
    lines = text.splitlines(keepends=True)
    i = 0
    while i < len(lines) and (lines[i].startswith("#") or not lines[i].strip()):
        i += 1
    if i < len(lines) and lines[i].lstrip().startswith(('"""', "'''")):
        quote = lines[i].lstrip()[:3]
        closed = lines[i].count(quote) >= 2  # a one-line docstring opens and closes
        i += 1
        while not closed and i < len(lines):
            closed = quote in lines[i]
            i += 1
        lines.insert(i, "\n" + line)
    else:
        lines.insert(i, line + ("\n" if lines[i:] else ""))
    return "".join(lines)


def import_system(code: Path, *, write: bool) -> bool:
    """Add `import system` where the code uses it without importing it; whether it needed one."""
    text = code.read_text("utf-8")
    if not _uses_system_unimported(text):
        return False
    if write:
        code.write_text(_insert_after_header(text, "import system\n"), "utf-8")
    return True


def _init_text(package: Path) -> str:
    """An __init__.py that re-exports code.py, with the first line of code.py's docstring as its own."""
    match = DOCSTRING.match((package / "code.py").read_text("utf-8"))
    summary = match[1] if match and match[1] else f"The {package.name} script package."
    return f'"""{summary}"""\n\nfrom .code import *\n'


def ensure_init(package: Path, *, write: bool) -> bool:
    """Give a package its re-exporting __init__.py, listed with code.py in its resource.json."""
    init = package / "__init__.py"
    resource = package / "resource.json"
    listed: list[str] = []
    data: dict | None = None
    if resource.is_file():
        data = json.loads(resource.read_text("utf-8"))
        listed = data.get("files", []) if isinstance(data, dict) else []
    missing = [name for name in ("code.py", "__init__.py") if name not in listed]
    needed = not init.is_file() or (data is not None and bool(missing))
    if needed and write:
        if not init.is_file():
            init.write_text(_init_text(package), "utf-8")
        if data is not None and missing:
            data["files"] = listed + missing
            resource.write_text(sanitise(json.dumps(data)), "utf-8")
    return needed


def ruff_baseline(root: Path, sources: list[Path]) -> int:
    """Write a file-level noqa for the rules each file still breaks; how many files got one."""
    for path in sources:  # start from the file as it is, without an older baseline line
        text = path.read_text("utf-8")
        if FILE_NOQA.search(text):
            path.write_text(FILE_NOQA.sub("", text, count=1), "utf-8")
    out = subprocess.run(
        ["ruff", "check", "--output-format", "json", "--exit-zero", *map(str, sources)],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    codes: dict[Path, set[str]] = {}
    for finding in json.loads(out or "[]"):
        if finding.get("code"):
            codes.setdefault(Path(finding["filename"]).resolve(), set()).add(finding["code"])
    for path, found in codes.items():
        line = "# ruff: noqa: {}\n".format(", ".join(sorted(found)))
        path.write_text(line + path.read_text("utf-8"), "utf-8")
    return len(codes)


def main(argv: list[str] | None = None) -> int:
    """Adopt the given projects' scripts (default: every project here)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("projects", nargs="*", type=Path, help="project folders (default: every */src here)")
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 if a script needs adopting")
    parser.add_argument("--baseline", action="store_true", help="record what ruff and basedpyright still find")
    args = parser.parse_args(argv)
    root = Path.cwd()
    projects = args.projects or sorted(p.parent for p in root.glob("*/src") if p.is_dir())

    pending: list[str] = []
    for project in projects:
        for package in packages(project):
            rel = package.relative_to(root) if package.is_relative_to(root) else package
            if import_system(package / "code.py", write=not args.check):
                pending.append(f"{rel}/code.py: uses system without importing it")
            if ensure_init(package, write=not args.check):
                pending.append(f"{rel}: no __init__.py re-exporting code.py, or not listed in resource.json")
    for line in pending:
        print(("needs " if args.check else "fixed ") + line)
    if args.check:
        return 1 if pending else 0

    if args.baseline:
        sources = [p.resolve() for project in projects for p in (project / "src").rglob("*.py")]
        subprocess.run(["ruff", "check", "--fix", "--exit-zero", *map(str, sources)], cwd=root, check=True, capture_output=True)
        subprocess.run(["ruff", "format", *map(str, sources)], cwd=root, check=True, capture_output=True)
        files = ruff_baseline(root, sources)
        print(f"ruff: {files} file(s) got a '# ruff: noqa' line for the rules they still break")
        subprocess.run(["basedpyright", "--writebaseline"], cwd=root, check=False, capture_output=True)
        print("basedpyright: wrote .basedpyright/baseline.json")
    print(f"{len(pending)} change(s); now run `uv run poe lint`, `type`, `compat` and `test`")
    return 0


if __name__ == "__main__":
    sys.exit(main())
