"""Check that projects/library/README.md lists every style class the library defines, and no others.

    styles.py [--readme library/README.md] [--classes library/src/com.inductiveautomation.perspective/style-classes]

Run from projects/ (uv run poe styles). A class is a folder with a style.json; the README names each in
backticks. Exits 1 listing the classes missing from the README, and the names it lists that don't exist.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NAME = re.compile(r"`((?:[A-Z][A-Za-z0-9]*/)*[A-Z][A-Za-z0-9]*)`")


def defined(classes: Path) -> set[str]:
    """Every style class under the folder, as its path name (Hmi/Alarm/High)."""
    return {style.parent.relative_to(classes).as_posix() for style in classes.rglob("style.json")}


def listed(readme: str, groups: set[str]) -> set[str]:
    """The class names the README mentions, among the groups the library has."""
    return {name for name in NAME.findall(readme) if name.split("/")[0] in groups}


def main(argv: list[str] | None = None) -> int:
    """Compare the catalog with the classes."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--readme", type=Path, default=Path("library/README.md"))
    parser.add_argument("--classes", type=Path, default=Path("library/src/com.inductiveautomation.perspective/style-classes"))
    args = parser.parse_args(argv)
    classes = defined(args.classes)
    groups = {name.split("/")[0] for name in classes}
    readme = args.readme.read_text("utf-8")
    # the catalog is the "Style classes" section; the components above it are views, not classes
    start = readme.find("## Style classes")
    named = listed(readme[start:] if start >= 0 else readme, groups)
    missing, extra = sorted(classes - named), sorted(named - classes)
    for name in missing:
        print(f"not in {args.readme}: {name}")
    for name in extra:
        print(f"in {args.readme}, but there's no such class: {name}")
    print(f"{len(classes)} style classes: {len(missing)} missing from the README, {len(extra)} listed but not defined")
    return 1 if missing or extra else 0


if __name__ == "__main__":
    sys.exit(main())
