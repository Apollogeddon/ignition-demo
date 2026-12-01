"""ignite's commands: init, sync and doctor."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from ignite.state import FILE, State
from ignite.template import (
    DEFAULT_CHOICES,
    Choices,
    IgniteError,
    Template,
    copy,
    digest,
    fetch,
    projects,
    render,
    render_blocks,
)

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]*$")
REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


# ---------------------------------------------------------------------------------------------------- init


def init(
    target: Path,
    *,
    name: str,
    source: str,
    ref: str,
    example: bool,
    owner: str | None,
    repository: str | None,
    force: bool,
    git: bool,
    choices: Choices = DEFAULT_CHOICES,
) -> list[str]:
    """Make a new project in target from the template; returns what it wrote, for the summary."""
    if not NAME.match(name):
        raise IgniteError(f"{name!r} isn't a usable name: use letters, digits, spaces, dots, dashes or underscores")
    if repository and not REPOSITORY.match(repository):
        raise IgniteError(f"{repository!r} isn't a GitHub repository: give it as owner/name")
    check_choices(choices, example=example)
    if target.exists() and any(target.iterdir()) and not force:
        raise IgniteError(f"{target} isn't empty: choose a new folder, or pass --force to write into it")

    with fetch(source, ref) as template:
        manifest = template.manifest
        unclassified = [f for f in template.files() if manifest.classify(f) is None]
        if unclassified:
            raise IgniteError("the template has files its manifest doesn't place: " + ", ".join(unclassified[:10]))
        target.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        for path in template.files():
            kind = manifest.classify(path)
            if kind == "excluded" or (kind == "example" and not example) or manifest.left_out(path, choices):
                continue
            copy(template.root / path, target / path, path=path, example=example, choices=choices)
            written.append(path)
        if not example:
            for path, file in template.starter().items():
                if manifest.left_out(path, choices):
                    continue
                copy(file, target / path, path=path, choices=choices)
                written.append(path)
        owner_line = f"@{owner.lstrip('@')}" if owner else "@your-github-user"
        for rendered in manifest.templates:
            text = (template.root / "ignite/templates" / rendered.source).read_text()
            text = text.replace("__NAME__", name).replace("__OWNER__", owner_line)
            text = text.replace("__REPOSITORY__", repository or "your-org/your-repository")
            (target / rendered.path).parent.mkdir(parents=True, exist_ok=True)
            (target / rendered.path).write_text(text)
            written.append(rendered.path)
        _write_blocks(target, template)

        state = State(
            source=source,
            ref=ref,
            commit=template.commit,
            name=name,
            example=manifest.example if example else "none",
            managed=_managed_digests(target, template, choices),
            choices=choices,
        )
        state.save(target)

    if git and not (target / ".git").exists() and shutil.which("git"):
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=target, check=False)
    return sorted(set(written))


def _write_blocks(target: Path, template: Template) -> None:
    names = projects(target)
    for block in template.manifest.blocks:
        path = target / block.file
        if path.is_file():
            path.write_text(render_blocks(path.read_text(), block, names))


def check_choices(choices: Choices, *, example: bool) -> None:
    """Refuse a combination the template can't make."""
    if not choices.lines or any(line not in ("8.1", "8.3") for line in choices.lines):
        raise IgniteError(f"{choices.lines} aren't Ignition lines the template supports: 8.1 and 8.3")
    if choices.gateways not in (1, 2):
        raise IgniteError("a project has one gateway or a redundant pair")
    if choices.deploy == "compose" and choices.gateways > 1:
        raise IgniteError("Docker Compose runs one gateway: add --single-gateway, or deploy to Kubernetes")
    if choices.database != "postgres" and not choices.external_database:
        raise IgniteError(f"production runs only PostgreSQL itself: a {choices.database} database is external")
    if example:
        needs = {
            "8.1's event scripts (leave out --no-81)": "8.1" in choices.lines,
            "PostgreSQL (its schema, seed data and named queries are PostgreSQL's)": choices.database == "postgres",
        }
        missing = [need for need, met in needs.items() if not met]
        if missing:
            raise IgniteError("the Waterworks example needs " + " and ".join(missing))


def _managed_files(template: Template, choices: Choices = DEFAULT_CHOICES) -> list[str]:
    manifest = template.manifest
    return [f for f in template.files() if manifest.classify(f) == "managed" and not manifest.left_out(f, choices)]


def _managed_digests(target: Path, template: Template, choices: Choices = DEFAULT_CHOICES) -> dict[str, str]:
    blocks = template.manifest.blocks
    return {
        path: digest(path, (target / path).read_bytes(), blocks)
        for path in _managed_files(template, choices)
        if (target / path).is_file()
    }


# ---------------------------------------------------------------------------------------------------- sync


@dataclass
class SyncReport:
    updated: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    # changed in the project: left alone (or overwritten with --force)
    edited: list[str] = field(default_factory=list)
    # deleted in the project, still in the template: left deleted
    deleted: list[str] = field(default_factory=list)
    commit: str = ""

    @property
    def changes(self) -> bool:
        return bool(self.updated or self.added or self.removed)


def _decide(*, local: str | None, recorded: str | None, new: str | None, force: bool) -> tuple[str | None, str | None]:
    """What sync does with one framework file, from its digest in the project (local), as ignite last wrote
    it (recorded) and in the template (new); None where it isn't there. Returns the report list it goes in
    (None for nothing to report) and the digest to record for it (None to record none)."""
    if new is None:  # the template dropped it
        if local is None:
            return None, None
        return ("removed", None) if local == recorded or force else ("edited", None)
    if local is None and recorded is not None and not force:
        return "deleted", recorded  # the project removed it: respected
    if local == new:
        return None, new  # already current
    if local is not None and local != recorded and not force:
        return "edited", recorded  # changed in the project: kept, and still flagged next time
    return ("added" if local is None else "updated"), new


def sync(target: Path, *, ref: str | None, source: str | None, check: bool, force: bool) -> SyncReport:
    """Bring the project's framework files up to the template at ref (default: the ref it was made from)."""
    state = State.load(target)
    report = SyncReport()
    with fetch(source or state.source, ref or state.ref) as template:
        blocks = template.manifest.blocks
        report.commit = template.commit
        names = projects(target)
        new_files = set(_managed_files(template, state.choices))
        managed: dict[str, str] = {}

        for path in sorted(new_files | set(state.managed)):
            local = target / path
            content = (
                render(
                    path, (template.root / path).read_bytes(), example=state.example != "none", choices=state.choices
                )
                if path in new_files
                else None
            )
            action, record = _decide(
                local=digest(path, local.read_bytes(), blocks) if local.is_file() else None,
                recorded=state.managed.get(path),
                new=digest(path, content, blocks) if content is not None else None,
                force=force,
            )
            if record:
                managed[path] = record
            if action:
                getattr(report, action).append(path)
            if check or action not in ("added", "updated", "removed"):
                continue
            if action == "removed":
                local.unlink()
                continue
            assert content is not None
            block = next((b for b in blocks if b.file == path), None)
            if block:
                content = render_blocks(content.decode(), block, names).encode()
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(content)

        if not check:
            # a new project folder belongs in the image, the build context and the develop stack too
            for block in blocks:
                file = target / block.file
                if file.is_file():
                    file.write_text(render_blocks(file.read_text(), block, names))
            state.commit = template.commit
            if ref:
                state.ref = ref
            if source:
                state.source = source
            state.managed = managed
            state.save(target)
    return report


# ---------------------------------------------------------------------------------------------------- doctor


@dataclass(frozen=True)
class Tool:
    command: str
    purpose: str
    required: bool
    version: tuple[str, ...] = ("--version",)


TOOLS = (
    Tool("git", "version control, and fetching the template", True),
    Tool("docker", "the develop stack and the gateway image", True),
    Tool("uv", "the projects' checks and the scripts", True),
    Tool("node", "the commit hooks (npm ci)", False),
    Tool("tofu", "deploying to Kubernetes", False, ("version",)),
    Tool("kubectl", "working with a cluster", False, ("version", "--client")),
)
# the tools a choice makes required
REQUIRED_BY = {"kubernetes": ("tofu", "kubectl")}

DOCS = "https://apollogeddon.github.io/ignition-demo/docs"
# where each choice is documented, for doctor's notes
CHOICE_DOCS = {
    "kubernetes": f"{DOCS}/components/cluster/",
    "compose": f"{DOCS}/components/compose/",
    "none": f"{DOCS}/ignite/choices/#no-production-yet",
    "single": f"{DOCS}/components/cluster/#one-gateway",
    "external-db": f"{DOCS}/components/cluster/#an-external-database",
    "sqlserver": f"{DOCS}/ignite/choices/#the-database",
    "mysql": f"{DOCS}/ignite/choices/#the-database",
}


def tools_for(choices: Choices | None) -> tuple[Tool, ...]:
    """The tools, with the ones the project's choices need marked required."""
    needed = {name for tag in (choices.tags() if choices else ()) for name in REQUIRED_BY.get(tag, ())}
    return tuple(Tool(t.command, t.purpose, t.required or t.command in needed, t.version) for t in TOOLS)


def doctor(target: Path) -> tuple[list[tuple[Tool, str | None]], list[str]]:
    """Each tool and its version (None when missing), and notes on the project itself."""
    state = State.load(target) if (target / FILE).is_file() else None
    found: list[tuple[Tool, str | None]] = []
    for tool in tools_for(state.choices if state else None):
        path = shutil.which(tool.command)
        version = None
        if path:
            try:
                out = subprocess.run([path, *tool.version], capture_output=True, text=True, timeout=20, check=False)
                version = (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr) else "found"
            except (OSError, subprocess.TimeoutExpired):
                version = "found"
        found.append((tool, version))
    notes: list[str] = []
    node = dict((tool.command, version) for tool, version in found).get("node")
    too_old = node_too_old(node, _engines_node(target))
    if too_old:
        notes.append(too_old)
    if state:
        notes.append(f"made from {state.source} at {state.ref} ({state.commit[:12]}), example: {state.example}")
        notes.append(f"made for {state.choices.describe()}")
        for tag in sorted(state.choices.tags() | {state.choices.deploy}):
            if tag in CHOICE_DOCS:
                notes.append(f"{tag}: {CHOICE_DOCS[tag]}")
        if not (target / ".git" / "hooks" / "commit-msg").exists():
            notes.append("the git hooks aren't installed: run `npm ci`")
        if (target / ".git").exists() and not _git_filter_set(target):
            notes.append("the resource sanitiser isn't set up: run scripts/setup-git.sh")
    else:
        notes.append(f"no {FILE} here: not a project made with `ignite init`")
    if shutil.which("docker"):
        running = subprocess.run(["docker", "info"], capture_output=True, check=False).returncode == 0
        if not running:
            notes.append("docker is installed but its daemon isn't running")
    return found, notes


def _engines_node(target: Path) -> str | None:
    """The Node versions the project's package.json asks for, if it says."""
    try:
        return json.loads((target / "package.json").read_text())["engines"]["node"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _numbers(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", text)[:3])


def node_too_old(found: str | None, wanted: str | None) -> str | None:
    """A note when the installed Node is older than a ">=x[.y[.z]]" engines range; None when it's new
    enough, or either side is unknown (other kinds of range aren't checked)."""
    if not found or not wanted:
        return None
    match = re.fullmatch(r"\s*>=\s*v?(\d+(?:\.\d+){0,2})\s*", wanted)
    if not match or not _numbers(found):
        return None
    if _numbers(found) >= _numbers(match[1]):
        return None
    return f"node {found} is older than the {wanted} package.json asks for: the commit hooks may not install"


def _git_filter_set(target: Path) -> bool:
    out = subprocess.run(
        ["git", "config", "--get-regexp", r"^filter\..*\.clean$"],
        cwd=target,
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(out.stdout.strip())
