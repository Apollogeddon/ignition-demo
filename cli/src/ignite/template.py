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
    # paths only an Ignition line needs, by line: a project without that line doesn't get them
    lines: dict[str, tuple[str, ...]] = field(default_factory=dict)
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
            # [line."8.1"] in TOML; a bare [line.81] means the same line
            lines={_line(line): tuple(v.get("paths", ())) for line, v in data.get("line", {}).items()},
        )
        pairs = [(p.rstrip("/"), name) for name, paths in classes.items() for p in paths]
        manifest._order = sorted(pairs, key=lambda pair: len(PurePosixPath(pair[0]).parts), reverse=True)
        return manifest

    def line_only(self, path: str, lines: tuple[str, ...]) -> bool:
        """Whether a path belongs only to an Ignition line the project doesn't have."""
        for line, paths in self.lines.items():
            if line in lines:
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
# Any other text file can mark lines only an Ignition line needs, with its own comment syntax:
#   # ignite: 8.1 only  ...  # ignite: end 8.1      dropped from a project without 8.1
# (worded so ruff doesn't take the markers for commented-out code)
LINE = re.compile(
    r"(?m)^[ \t]*# ignite: (?P<line>\d+\.\d+) only[^\n]*\n(?P<body>.*?)^[ \t]*# ignite: end[^\n]*\n", re.S
)
ALL_LINES = ("8.1", "8.3")
# and Markdown, the same with HTML comments: <!-- ignite: 8.1 only --> ... <!-- ignite: end 8.1 -->
MD_LINE = re.compile(
    r"(?m)^[ \t]*<!-- ignite: (?P<line>\d+\.\d+) only -->[ \t]*\n(?P<body>.*?)"
    r"^[ \t]*<!-- ignite: end [^\n]*-->[ \t]*\n",
    re.S,
)


def _drop_lines(text: str, lines: tuple[str, ...]) -> str:
    def keep(match: re.Match[str]) -> str:
        return match[0] if match["line"] in lines else ""

    return LINE.sub(keep, text)


def render(path: str, data: bytes, *, example: bool, lines: tuple[str, ...] = ALL_LINES) -> bytes:
    """A template file as a project gets it: its Markdown's ignite sections resolved, and any line-only
    blocks of a line it doesn't have dropped; other files as they are."""
    if b"# ignite: " in data and not path.endswith(RENDERED) and set(lines) != set(ALL_LINES):
        try:
            text = _drop_lines(data.decode(), lines)
        except UnicodeDecodeError:
            return data
        if path.endswith(".py"):  # a dropped block can leave more blank lines than ruff's two
            text = re.sub(r"\n{4,}", "\n\n\n", text)
        data = text.encode()
    if path.endswith(".css") and b"/* ignite: " in data:
        text = CSS_SECTION.sub(lambda m: m["body"] if m["kind"] == "example" and example else "", data.decode())
        return re.sub(r"\n{3,}", "\n\n", text).encode()
    if not path.endswith(RENDERED) or b"<!-- ignite: " not in data:
        return data
    text = data.decode()
    text = MD_LINE.sub(lambda m: m["body"] if m["line"] in lines else "", text)
    text = SECTION.sub(lambda m: m["body"] if m["kind"] == "example" and example else "", text)
    text = PROJECT.sub(lambda m: m["body"], text)
    # a dropped section can leave two blank lines behind
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.encode()


def copy(
    source: Path, destination: Path, *, path: str = "", example: bool = False, lines: tuple[str, ...] = ALL_LINES
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    if path:
        data = source.read_bytes()
        rendered = render(path, data, example=example, lines=lines)
        if rendered != data:
            destination.write_bytes(rendered)
