"""Start a script module, a named query or a page view the way this template builds them.

Each comes out passing every check (`poe lint`, `type`, `compat`, `test`, `views`, and the named query
tests), so the work left is the logic itself. Run it from `projects/` (`uv run poe scaffold ...`):

    scaffold.py module <project> <name>                     # <project>.<name>: code, __init__, resource, test
    scaffold.py query <project> <group/name> [PARAM:TYPE..]  # named query: query.sql and its resource
    scaffold.py view <project> <Folder/Name> [--url /path]   # page view bound to <project>.<module>.get<Name>()

A view's data comes from one function in a script module (the `--module`, default the view's name in
lower case); scaffold the module first, or the view's binding names a function that doesn't exist yet.
Parameter types for a query: int, long, float, bool or string. Nothing is overwritten.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sanitise import sanitise  # noqa: E402

# Ignition's named query parameter types, as resource.json numbers them
SQL_TYPES = {"int": 2, "long": 3, "float": 5, "bool": 6, "string": 7}
NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


class ScaffoldError(Exception):
    """A request scaffold can't carry out: printed without a traceback."""


def _resource(files: list[str], scope: str, version: int, **attributes: object) -> str:
    resource = {
        "attributes": {"lastModification": {}, "lastModificationSignature": "", **attributes},
        "files": files,
        "overridable": True,
        "restricted": False,
        "scope": scope,
        "version": version,
    }
    return sanitise(json.dumps(resource))


def _write(files: dict[Path, str]) -> list[Path]:
    taken = [path for path in files if path.exists()]
    if taken:
        raise ScaffoldError("already there, so nothing was written: " + ", ".join(map(str, taken)))
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
    return list(files)


def _check_name(value: str, what: str) -> str:
    if not NAME.match(value):
        raise ScaffoldError(f"{value!r} isn't a usable {what}: letters, digits and underscores, starting with a letter")
    return value


def module(root: Path, project: str, name: str) -> list[Path]:
    """A script package with one documented, typed, tested function."""
    _check_name(name, "module name")
    package = root / project / "src" / "ignition" / "script-python" / project / name
    title = name.replace("_", " ")
    code = f'''"""The {title} logic: what the {project} project's views and events call.

Keep each function small and free of view details, so its test can call it directly.
"""

from system.util import getLogger

MYPY = False
if MYPY:
\tfrom typing import Any, Dict

LOGGER = getLogger("{project}.{name}")


def get{name[:1].upper()}{name[1:]}():
\t# type: () -> Dict[str, Any]
\t"""Return what a view shows: replace this with the real data, shaped for the view."""
\tLOGGER.debug("get{name[:1].upper()}{name[1:]}")
\treturn {{"title": "{title.capitalize()}", "items": []}}
'''
    function = f"get{name[:1].upper()}{name[1:]}"
    test = f'''"""Tests for {project}.{name}."""

from {project}.{name}.code import {function}


def test_{name.lower()}_has_a_title() -> None:
\tassert {function}()["title"]
'''
    return _write(
        {
            package / "code.py": code,
            package / "__init__.py": f'"""The {title} logic."""\n\nfrom .code import *\n',
            package / "resource.json": _resource(["code.py", "__init__.py"], "A", 1, hintScope=2),
            root / project / "tests" / f"test_{name.lower()}.py": test,
        }
    )


def query(root: Path, project: str, path: str, params: list[str], database: str) -> list[Path]:
    """A named query with its declared parameters, each used in the SQL as the tests require."""
    parts = path.strip("/").split("/")
    for part in parts:
        _check_name(part, "query path part")
    parameters = []
    for param in params:
        ident, _, kind = param.partition(":")
        _check_name(ident, "parameter name")
        if kind not in SQL_TYPES:
            raise ScaffoldError(f"{param}: give each parameter a type, one of {', '.join(SQL_TYPES)} (as name:int)")
        parameters.append({"identifier": ident, "sqlType": SQL_TYPES[kind], "type": "Parameter"})
    where = "\nWHERE " + "\n  AND ".join(f":{p['identifier']} IS NOT NULL" for p in parameters) if parameters else ""
    sql = (
        f"-- {'/'.join(parts)}: replace with the real query. Each declared parameter must appear as :name,\n"
        f"-- and database/tests runs it against database/init's schema.\nSELECT 1 AS id{where}\n"
    )
    folder = root / project / "src" / "ignition" / "named-query" / Path(*parts)
    resource = _resource(
        ["query.sql"],
        "DG",
        2,
        autoBatchEnabled=False,
        cacheAmount=1,
        cacheEnabled=False,
        cacheUnit="MIN",
        database=database,
        enabled=True,
        fallbackEnabled=False,
        fallbackValue="",
        maxReturnSize=100,
        parameters=parameters,
        permissions=[{"role": "", "zone": ""}],
        type="Query",
        useMaxReturnSize=False,
    )
    return _write({folder / "query.sql": sql, folder / "resource.json": resource})


def view(root: Path, project: str, path: str, url: str | None, module_name: str | None) -> list[Path]:
    """A page view whose data is one call into a script module, optionally mapped to a URL."""
    parts = path.strip("/").split("/")
    for part in parts:
        _check_name(part, "view path part")
    name = parts[-1]
    module_name = module_name or name.lower()
    function = f"get{module_name[:1].upper()}{module_name[1:]}"
    perspective = root / project / "src" / "com.inductiveautomation.perspective"
    label = {
        "meta": {"name": "Title"},
        "position": {"shrink": 0},
        "propConfig": {"props.text": {"binding": {"config": {"path": "view.custom.data.title"}, "type": "property"}}},
        "props": {"style": {"classes": "Section/Title"}},
        "type": "ia.display.label",
    }
    body = {
        "custom": {},
        "params": {},
        "propConfig": {
            "custom.data": {
                "binding": {
                    "config": {"expression": "now(30000)"},
                    "transforms": [{"code": f"\treturn {project}.{module_name}.{function}()", "type": "script"}],
                    "type": "expr",
                }
            }
        },
        "props": {"defaultSize": {"height": 600, "width": 800}},
        "root": {
            "children": [label],
            "meta": {"name": "root"},
            "props": {"direction": "column", "style": {"classes": "Layout/Page", "gap": "20px", "overflow": "auto"}},
            "type": "ia.container.flex",
        },
    }
    folder = perspective / "views" / Path(*parts)
    written = _write(
        {
            folder / "view.json": json.dumps(body, indent=2, sort_keys=True) + "\n",
            folder / "resource.json": _resource(["view.json"], "G", 1),
        }
    )
    if url:
        config = perspective / "page-config" / "config.json"
        pages = json.loads(config.read_text("utf-8")) if config.is_file() else {"pages": {}}
        if url in pages.setdefault("pages", {}):
            raise ScaffoldError(f"{url} is already a page in {config}; the view was written, but not mapped")
        pages["pages"][url] = {"title": name, "viewPath": "/".join(parts)}
        pages["pages"] = dict(sorted(pages["pages"].items()))
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps(pages, indent=2, sort_keys=True) + "\n", "utf-8")
        written.append(config)
    return written


def main(argv: list[str] | None = None) -> int:
    """Run one scaffold from the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    kinds = parser.add_subparsers(dest="kind", required=True)
    p = kinds.add_parser("module", help="a script package with a test")
    p.add_argument("project")
    p.add_argument("name")
    p = kinds.add_parser("query", help="a named query")
    p.add_argument("project")
    p.add_argument("path", help="group/name")
    p.add_argument("params", nargs="*", help="name:type (int, long, float, bool, string)")
    p.add_argument("--database", default="demo", help="the database connection (default: demo)")
    p = kinds.add_parser("view", help="a page view bound to a script module")
    p.add_argument("project")
    p.add_argument("path", help="Folder/Name, such as Page/Pumps")
    p.add_argument("--url", help="map it to this page URL in page-config, such as /pumps")
    p.add_argument("--module", help="the script module its data comes from (default: the name in lower case)")
    args = parser.parse_args(argv)
    root = Path.cwd()
    if not (root / args.project / "src").is_dir():
        print(f"scaffold: there's no project {args.project!r} here (run it from projects/)", file=sys.stderr)
        return 2
    try:
        if args.kind == "module":
            written = module(root, args.project, args.name)
        elif args.kind == "query":
            written = query(root, args.project, args.path, args.params, args.database)
        else:
            written = view(root, args.project, args.path, args.url, args.module)
    except ScaffoldError as error:
        print(f"scaffold: {error}", file=sys.stderr)
        return 2
    for path in written:
        print(f"wrote {path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
