"""The Ignition template: fetching it, reading its manifest, and turning its files into a project's."""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import tempfile
import tomllib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

DEFAULT_SOURCE = "https://github.com/apollogeddon/ignition-demo"
DEFAULT_REF = "main"
MANIFEST = "ignite/manifest.toml"
STARTER = "ignite/starter"
TEMPLATES = "ignite/templates"

CLASSES = ("managed", "seeded", "example", "excluded")

# a block runs from "<comment> ignite: projects..." to "<comment> ignite: end", whatever the comment's indent
BLOCK = re.compile(
    r"(?m)^(?P<open>[ \t]*#[^\n]*\bignite: projects\b[^\n]*\n)(?P<body>.*?)(?P<close>^[ \t]*# ignite: end[^\n]*$)", re.S
)


class IgniteError(Exception):
    """A problem the user can act on: printed without a traceback."""


ALL_LINES = ("8.1", "8.3")
DEPLOYS = ("kubernetes", "compose", "none")
DATABASES = ("postgres", "sqlserver", "mysql")


@dataclass(frozen=True)
class Choices:
    """What a project was made for. The template itself is the default, and runs its own CI as one.

    Each choice gives the project tags (tags()); the manifest's [only.<tag>] paths and a file's
    "ignite: <tag> only" blocks are kept only in a project with that tag, and its "ignite: <tag> instead"
    blocks, commented out in the template, are uncommented there."""

    # the Ignition lines it supports
    lines: tuple[str, ...] = ALL_LINES
    # where production runs: Kubernetes (cluster/), Docker Compose (compose/), or nowhere yet
    deploy: str = "kubernetes"
    # a redundant Master/Backup pair, or one gateway
    gateways: int = 2
    # the database engine, and whether production runs its own (bundled) or uses one it's given
    database: str = "postgres"
    external_database: bool = False

    def tags(self) -> frozenset[str]:
        tags = set(self.lines)
        tags.add(self.deploy if self.deploy != "none" else "no-deploy")
        tags.add("pair" if self.gateways > 1 else "single")
        tags.add(self.database)
        tags.add("external-db" if self.external_database else "bundled-db")
        return frozenset(tags)

    def describe(self) -> str:
        """One line for doctor and init's summary."""
        deploy = {"kubernetes": "Kubernetes", "compose": "Docker Compose", "none": "no production yet"}
        database = {"postgres": "PostgreSQL", "sqlserver": "SQL Server", "mysql": "MySQL"}[self.database]
        # without production, only the develop stack's one gateway and its own database
        gateways = ("a redundant pair" if self.gateways > 1 else "one gateway") if self.deploy != "none" else ""
        where = ("external" if self.external_database else "run by the stack") if self.deploy != "none" else ""
        return (
            f"Ignition {' and '.join(self.lines)}, {deploy[self.deploy]}, "
            + (f"{gateways}, " if gateways else "")
            + database
            + (f" ({where})" if where else "")
        )


DEFAULT_CHOICES = Choices()


@dataclass(frozen=True)
class Block:
    file: str
    line: str


@dataclass(frozen=True)
class Rendered:
    source: str
    path: str


def _line(key: str) -> str:
    """An Ignition line as the manifest names it ("8.1", or "81"), as the project records it ("8.1")."""
    return key if "." in key else f"{key[0]}.{key[1:]}"


@dataclass
class Manifest:
    classes: dict[str, tuple[str, ...]]
    example: str
    blocks: tuple[Block, ...] = ()
    templates: tuple[Rendered, ...] = ()
    # paths only a choice needs, by its tag ("8.1", "kubernetes", ...): a project without it doesn't get them
    only: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # the most specific path first, so it wins
    _order: list[tuple[str, str]] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path) -> Manifest:
        data = tomllib.loads(path.read_text())
        classes = {name: tuple(data.get(name, {}).get("paths", ())) for name in CLASSES}
        manifest = cls(
            classes=classes,
            example=data.get("example", {}).get("name", "example"),
            blocks=tuple(Block(b["file"], b["line"]) for b in data.get("block", ())),
            templates=tuple(Rendered(t["source"], t["path"]) for t in data.get("template", ())),
            # [line."8.1"] in TOML (a bare [line.81] means the same line), and [only.<tag>] for any choice
            only={
                **{_line(line): tuple(v.get("paths", ())) for line, v in data.get("line", {}).items()},
                **{tag: tuple(v.get("paths", ())) for tag, v in data.get("only", {}).items()},
            },
        )
        pairs = [(p.rstrip("/"), name) for name, paths in classes.items() for p in paths]
        manifest._order = sorted(pairs, key=lambda pair: len(PurePosixPath(pair[0]).parts), reverse=True)
        return manifest

    def left_out(self, path: str, choices: Choices) -> bool:
        """Whether a path belongs only to a choice the project didn't make."""
        tags = choices.tags()
        for tag, paths in self.only.items():
            if tag in tags:
                continue
            for entry in paths:
                prefix = entry.rstrip("/")
                if path == prefix or path.startswith(prefix + "/"):
                    return True
        return False

    def classify(self, path: str) -> str | None:
        """The class of a template file, from the most specific path that names it; None if none does."""
        for prefix, name in self._order:
            if path == prefix or path.startswith(prefix + "/"):
                return name
        return None


@dataclass
class Template:
    """A checked-out template: its files (as git lists them) and its manifest."""

    root: Path
    commit: str
    manifest: Manifest

    def files(self) -> list[str]:
        """Every file git tracks or would track: committed, staged or new, but not ignored."""
        out = _git(self.root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
        return sorted(f for f in out.split("\0") if f and (self.root / f).is_file())

    def starter(self) -> dict[str, Path]:
        base = self.root / STARTER
        return {p.relative_to(base).as_posix(): p for p in sorted(base.rglob("*")) if p.is_file()}


def _git(cwd: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout
    except FileNotFoundError as error:
        raise IgniteError("git isn't installed, and ignite needs it to fetch the template") from error
    except subprocess.CalledProcessError as error:
        raise IgniteError(f"git {' '.join(args)} failed: {error.stderr.strip() or error.stdout.strip()}") from error


@contextmanager
def fetch(source: str, ref: str) -> Iterator[Template]:
    """The template at ref: a local folder as it is (for working on the template itself), or a git URL fetched
    at that branch, tag or commit into a temporary folder, removed afterwards."""
    local = Path(source).expanduser()
    if local.is_dir():
        root = local.resolve()
        commit = _git(root, "rev-parse", "HEAD").strip()
        yield _open(root, commit)
        return
    with tempfile.TemporaryDirectory(prefix="ignite-") as tmp:
        root = Path(tmp)
        _git(root, "init", "-q")
        _git(root, "fetch", "-q", "--depth", "1", source, ref)
        _git(root, "checkout", "-q", "FETCH_HEAD")
        yield _open(root, _git(root, "rev-parse", "HEAD").strip())


def _open(root: Path, commit: str) -> Template:
    manifest = root / MANIFEST
    if not manifest.is_file():
        raise IgniteError(f"{root} has no {MANIFEST}: is it the Ignition template, at a release with ignite?")
    return Template(root=root, commit=commit, manifest=Manifest.load(manifest))


def projects(target: Path) -> list[str]:
    """The project's Ignition projects: every projects/<name> with a src folder."""
    return sorted(p.parent.name for p in (target / "projects").glob("*/src") if p.is_dir())


def render_blocks(text: str, block: Block, names: list[str]) -> str:
    """The file with its ignite block listing these projects."""
    lines = "".join(block.line.format(name=name) + "\n" for name in names)
    rendered, count = BLOCK.subn(lambda m: m["open"] + lines + m["close"], text)
    if count != 1:
        raise IgniteError(f"{block.file} should have one '# ignite: projects' block, but has {count}")
    return rendered


def normalise(path: str, data: bytes, blocks: tuple[Block, ...]) -> bytes:
    """What a framework file is compared by: line endings as LF, and its ignite block emptied, as the block
    follows the project's own folders rather than the template."""
    data = data.replace(b"\r\n", b"\n")
    if any(b.file == path for b in blocks):
        text = data.decode()
        data = BLOCK.sub(lambda m: m["open"] + m["close"], text).encode()
    return data


def digest(path: str, data: bytes, blocks: tuple[Block, ...]) -> str:
    return hashlib.sha256(normalise(path, data, blocks)).hexdigest()


# Markdown the template writes for itself and for projects at once, in HTML comments the docs never show:
#   <!-- ignite: template --> ... <!-- ignite: end -->   the template's own: dropped from a project
#   <!-- ignite: example --> ... <!-- ignite: end -->    about the example: kept only in a project that has it
#   <!-- ignite: project
#   ...
#   -->                                                  a project's own version: uncommented there
SECTION = re.compile(
    r"(?m)^[ \t]*<!-- ignite: (?P<kind>template|example) -->[ \t]*\n(?P<body>.*?)^[ \t]*<!-- ignite: end -->[ \t]*\n",
    re.S,
)
PROJECT = re.compile(r"(?m)^[ \t]*<!-- ignite: project[ \t]*\n(?P<body>.*?)^[ \t]*-->[ \t]*\n", re.S)
RENDERED = (".md",)
# CSS has no line comments: its sections are /* ignite: template */ or /* ignite: example */ ... /* ignite: end */
CSS_SECTION = re.compile(
    r"(?m)^[ \t]*/\* ignite: (?P<kind>template|example) \*/[ \t]*\n(?P<body>.*?)^[ \t]*/\* ignite: end \*/[ \t]*\n",
    re.S,
)
# Any other text file can mark what one choice needs, with its own comment syntax (worded so ruff doesn't
# take the markers for commented-out code):
#   # ignite: 8.1 only  ...  # ignite: end 8.1       kept only in a project with the tag (8.1, kubernetes, pair...)
#   # ignite: single instead                         an alternative to the template's own: commented out here,
#   # redundancy = false                             uncommented in a project with the tag, and dropped from
#   # ignite: end single                             the others
ONLY = re.compile(r"(?m)^[ \t]*# ignite: (?P<tag>[\w.+-]+) only[^\n]*\n(?P<body>.*?)^[ \t]*# ignite: end[^\n]*\n", re.S)
INSTEAD = re.compile(
    r"(?m)^[ \t]*# ignite: (?P<tag>[\w.+-]+) instead[^\n]*\n(?P<body>.*?)^[ \t]*# ignite: end[^\n]*\n", re.S
)
UNCOMMENT = re.compile(r"(?m)^([ \t]*)# ?")
# and Markdown, the same with HTML comments: <!-- ignite: 8.1 only --> ... <!-- ignite: end 8.1 -->, and
# <!-- ignite: single instead ... --> for an alternative, hidden in the template
MD_ONLY = re.compile(
    r"(?m)^[ \t]*<!-- ignite: (?P<tag>[\w.+-]+) only -->[ \t]*\n(?P<body>.*?)"
    r"^[ \t]*<!-- ignite: end [^\n]*-->[ \t]*\n",
    re.S,
)
MD_INSTEAD = re.compile(
    r"(?m)^[ \t]*<!-- ignite: (?P<tag>[\w.+-]+) instead[ \t]*\n(?P<body>.*?)^[ \t]*-->[ \t]*\n", re.S
)


def has(tags: frozenset[str], tag: str) -> bool:
    """Whether a project's tags include a marker's tag; "kubernetes+pair" needs both."""
    return all(part in tags for part in tag.split("+"))


def _resolve(text: str, tags: frozenset[str]) -> str:
    text = ONLY.sub(lambda m: m[0] if has(tags, m["tag"]) else "", text)
    return INSTEAD.sub(lambda m: UNCOMMENT.sub(r"\1", m["body"]) if has(tags, m["tag"]) else "", text)


def render(path: str, data: bytes, *, example: bool, choices: Choices = DEFAULT_CHOICES) -> bytes:
    """A template file as a project gets it: its Markdown's ignite sections resolved, the blocks of choices
    it didn't make dropped, and the alternatives it chose uncommented; other files as they are."""
    tags = choices.tags()
    if b"# ignite: " in data and not path.endswith(RENDERED):
        try:
            text = data.decode()
        except UnicodeDecodeError:
            return data
        resolved = _resolve(text, tags)
        if resolved != text:
            if path.endswith(".py"):  # a dropped block can leave more blank lines than ruff's two
                resolved = re.sub(r"\n{4,}", "\n\n\n", resolved)
            data = resolved.encode()
    if path.endswith(".css") and b"/* ignite: " in data:
        text = CSS_SECTION.sub(lambda m: m["body"] if m["kind"] == "example" and example else "", data.decode())
        return re.sub(r"\n{3,}", "\n\n", text).encode()
    if not path.endswith(RENDERED) or b"<!-- ignite: " not in data:
        return data
    text = data.decode()
    text = MD_ONLY.sub(lambda m: m["body"] if has(tags, m["tag"]) else "", text)
    text = MD_INSTEAD.sub(lambda m: m["body"] if has(tags, m["tag"]) else "", text)
    text = SECTION.sub(lambda m: m["body"] if m["kind"] == "example" and example else "", text)
    text = PROJECT.sub(lambda m: m["body"], text)
    # a dropped section can leave two blank lines behind
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.encode()


def copy(
    source: Path, destination: Path, *, path: str = "", example: bool = False, choices: Choices = DEFAULT_CHOICES
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    if path:
        data = source.read_bytes()
        rendered = render(path, data, example=example, choices=choices)
        if rendered != data:
            destination.write_bytes(rendered)
