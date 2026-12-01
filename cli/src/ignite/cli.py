"""The ignite command line.

ignite init my-plant [--example | --no-81] [--deploy kubernetes|compose|none] [--single-gateway]
            [--external-database] [--database postgres|sqlserver|mysql]
            [--owner USER] [--repository OWNER/NAME] [--ref REF]
ignite sync [--ref REF] [--check] [--force]
ignite doctor
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ignite import __version__
from ignite.commands import doctor, init, sync
from ignite.template import DEFAULT_REF, DEFAULT_SOURCE, Choices, IgniteError

EXAMPLE = "waterworks"
DOCS = "https://apollogeddon.github.io/ignition-demo/docs/ignite"

ABOUT = f"""\
A project is the template's framework (the gateway image, its configuration, CI, checks and agent
guidance) plus your Ignition projects. Out of the box it's Ignition 8.1 and 8.3, a redundant gateway
pair on Kubernetes, PostgreSQL, Perspective projects and GitHub Actions; init's options change those,
and the rest is yours to edit. What each choice covers, and what isn't supported:
  {DOCS}/choices/
"""

INIT_EXAMPLES = f"""\
examples:
  ignite init my-plant --owner my-org/scada --repository my-org/my-plant
  ignite init my-plant --no-81 --single-gateway       8.3 only, one gateway
  ignite init my-plant --deploy compose --single-gateway   one Docker host
  ignite init my-plant --deploy none                  develop stack only, no production yet
  ignite init my-plant --database sqlserver           an external SQL Server in production
  ignite init demo --example                          the Waterworks example, to explore

{DOCS}/commands/#ignite-init
"""


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ignite",
        description="Start an Ignition-as-code repository from the Ignition template, and keep its framework current.",
        epilog=ABOUT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"ignite {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    p = commands.add_parser(
        "init",
        help="make a new project from the template",
        description="Make a new project from the template.\n\n" + ABOUT,
        epilog=INIT_EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("path", type=Path, help="the folder to make it in (new, or empty)")
    p.add_argument("--name", help="the system's name, for the README (default: the folder's name)")
    what = p.add_mutually_exclusive_group()
    what.add_argument(
        "--example",
        action="store_true",
        help=f"include the {EXAMPLE.title()} example (a live plant model, its pages and data) instead of the starter",
    )
    what.add_argument(
        "--no-81",
        dest="lines",
        action="store_const",
        const=("8.3",),
        default=("8.1", "8.3"),
        help="8.3 only: leave out 8.1's seed, event scripts, adapter, stubs and CI (starter projects)",
    )
    p.add_argument(
        "--deploy",
        choices=("kubernetes", "compose", "none"),
        default="kubernetes",
        help="where production runs: kubernetes (cluster/: OpenTofu, the ignition-failover chart, a deploy "
        "pipeline), compose (compose/: one Docker host, one gateway, behind Caddy), or none for a project "
        "with only the develop stack for now (default: kubernetes)",
    )
    p.add_argument(
        "--single-gateway",
        dest="gateways",
        action="store_const",
        const=1,
        default=2,
        help="one gateway instead of a redundant Master/Backup pair",
    )
    p.add_argument(
        "--external-database",
        action="store_true",
        help="production uses a PostgreSQL server you run (a managed one, say) instead of one the stack "
        "runs: external_database in the example tfvars, and scripts/db-init.sh applies its schema",
    )
    p.add_argument(
        "--database",
        choices=("postgres", "sqlserver", "mysql"),
        default="postgres",
        help="the database engine (default: postgres). SQL Server and MySQL are external in production, "
        "and the develop stack runs the same engine; the schema and named queries are yours to write in "
        "its SQL, and the named-query tests check only their parameters. Not with --example",
    )
    p.add_argument("--owner", help="the GitHub user or @org/team that reviews everything, for CODEOWNERS")
    p.add_argument("--repository", help="the GitHub repository it will live in, as owner/name, for SECURITY.md")
    p.add_argument("--ref", default=DEFAULT_REF, help=f"the template's branch, tag or commit (default: {DEFAULT_REF})")
    p.add_argument("--source", default=DEFAULT_SOURCE, help="the template: a git URL, or a local checkout")
    p.add_argument("--force", action="store_true", help="write into a folder that isn't empty")
    p.add_argument("--no-git", dest="git", action="store_false", help="don't run git init")

    p = commands.add_parser(
        "sync",
        help="update the framework files to the template at a ref",
        description="Update the framework files to the template at a ref, for the choices the project was made "
        "with (ignite.toml). A framework file you've changed is kept and reported; your own files are never "
        "touched.",
        epilog=f"{DOCS}/sync/",
    )
    p.add_argument("--ref", help="the template's branch, tag or commit (default: the one recorded in ignite.toml)")
    p.add_argument("--source", help="the template, if not the one recorded in ignite.toml")
    p.add_argument("--check", action="store_true", help="change nothing; exit 1 if the framework files are behind")
    p.add_argument("--force", action="store_true", help="overwrite framework files the project has changed too")
    p.add_argument("--path", type=Path, default=Path(), help="the project (default: here)")

    p = commands.add_parser(
        "doctor",
        help="check the tools a project needs, and the project's setup",
        description="Check the tools a project needs for its choices, and its setup; print what it was made for, "
        "with the docs for each choice. It changes nothing.",
    )
    p.add_argument("--path", type=Path, default=Path(), help="the project (default: here)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "init":
            return _init(args)
        if args.command == "sync":
            return _sync(args)
        return _doctor(args)
    except IgniteError as error:
        print(f"ignite: {error}", file=sys.stderr)
        return 2


def _init(args: argparse.Namespace) -> int:
    target: Path = args.path
    name = args.name or target.resolve().name
    written = init(
        target,
        name=name,
        source=args.source,
        ref=args.ref,
        example=args.example,
        owner=args.owner,
        repository=args.repository,
        force=args.force,
        git=args.git,
        choices=(
            choices := Choices(
                lines=args.lines,
                deploy=args.deploy,
                gateways=args.gateways,
                database=args.database,
                # production runs only PostgreSQL itself
                external_database=args.external_database or args.database != "postgres",
            )
        ),
    )
    what = f"the {EXAMPLE.title()} example" if args.example else "the starter project"
    print(f"Made {name} in {target} with {what}: {len(written)} files.")
    print(f"For {choices.describe()}.")
    print()
    print("Next:")
    print(f"  cd {target}")
    print("  scripts/setup-git.sh                    # the resource sanitiser (setup-git.ps1 on Windows)")
    print("  npm ci                                  # the commit hooks")
    print("  cp develop/.env.example develop/.env    # then set its passwords")
    print("  docker compose -f develop/docker-compose.yml up -d --build")
    print()
    print("Later, `ignite sync` brings the framework files up to a newer template.")
    return 0


def _sync(args: argparse.Namespace) -> int:
    report = sync(args.path, ref=args.ref, source=args.source, check=args.check, force=args.force)
    verb = "would be" if args.check else ""
    for label, paths in (
        ("updated", report.updated),
        ("added", report.added),
        ("removed", report.removed),
    ):
        for path in paths:
            print(f"{label + (' ' + verb if verb else ''):<17} {path}")
    for path in report.edited:
        print(f"{'kept (changed)':<17} {path}: you've changed it; --force replaces it with the template's")
    for path in report.deleted:
        print(f"{'kept (deleted)':<17} {path}: you've deleted it; it stays deleted")
    counts = f"{len(report.updated)} updated, {len(report.added)} added, {len(report.removed)} removed"
    if args.check:
        print(f"{'Behind' if report.changes else 'Up to date with'} the template at {report.commit[:12]}: {counts}")
        return 1 if report.changes else 0
    print(f"Synced with the template at {report.commit[:12]}: {counts}, {len(report.edited)} kept as you changed them")
    return 0


def _doctor(args: argparse.Namespace) -> int:
    tools, notes = doctor(args.path)
    missing = False
    for tool, version in tools:
        mark = "ok  " if version else ("FAIL" if tool.required else "--  ")
        missing |= version is None and tool.required
        print(f"{mark} {tool.command:<8} {version or ('missing' if tool.required else 'not installed (optional)')}")
        if version is None:
            print(f"     {'':<8} for {tool.purpose}")
    for note in notes:
        print(f"note {note}")
    return 1 if missing else 0
