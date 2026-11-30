"""ignite against a copy of the template: the manifest places every file, init makes a starter or example
project, sync updates what the project hasn't changed and keeps what it has, and --check reports drift."""

from __future__ import annotations

import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from ignite.cli import main
from ignite.commands import init, node_too_old, sync
from ignite.state import State
from ignite.template import IgniteError, Manifest, fetch, render

TEMPLATE = Path(__file__).resolve().parents[2]


def git(cwd: Path, *args: str) -> str:
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        env={**env, "PATH": shutil.os.environ["PATH"]},
    ).stdout


@pytest.fixture(scope="session")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A git copy of the template as it is in this checkout, uncommitted changes included."""
    root = tmp_path_factory.mktemp("template")
    files = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=TEMPLATE,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split("\0")
    for name in filter(None, files):
        source = TEMPLATE / name
        if source.is_file():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, root / name)
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "template")
    return root


def make(tmp_path: Path, template: Path, *, example: bool = False) -> Path:
    target = tmp_path / ("example" if example else "starter")
    init(
        target,
        name="Acme Plant",
        source=str(template),
        ref="main",
        example=example,
        owner="acme/ignition",
        repository="acme/plant",
        force=False,
        git=False,
    )
    return target


def test_the_manifest_places_every_template_file(template: Path) -> None:
    with fetch(str(template), "main") as t:
        unplaced = [f for f in t.files() if t.manifest.classify(f) is None]
    assert unplaced == [], "add these to ignite/manifest.toml"


def test_the_most_specific_path_wins() -> None:
    manifest = Manifest.load(TEMPLATE / "ignite/manifest.toml")
    assert manifest.classify("projects/project/src/project.json") == "seeded"
    assert manifest.classify("projects/project/src/ignition/timer/process/handleTimerEvent.py") == "example"
    assert manifest.classify("projects/library/src/ignition/script-python/library/log/code.py") == "managed"
    assert manifest.classify("scripts/e2e-check.d/waterworks.sh") == "example"
    assert manifest.classify("webpage/package.json") == "excluded"


def test_a_starter_project(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    assert (target / "projects/project/src/com.inductiveautomation.perspective/views/Page/Home/view.json").is_file()
    assert not (target / "projects/project/src/ignition/timer").exists(), "the example's process timer"
    assert not (target / "scripts/e2e-check.d/waterworks.sh").exists()
    assert not (target / "webpage").exists()
    assert not (target / "cli").exists() and not (target / "ignite").exists()
    assert (target / "projects/library/src/udts/index.json").read_text().strip() == "[]"
    assert "@acme/ignition" in (target / ".github/CODEOWNERS").read_text()
    assert "github.com/acme/plant/security" in (target / ".github/SECURITY.md").read_text()
    assert (target / "README.md").read_text().startswith("# Acme Plant\n")
    assert "last-release-sha" not in (target / ".github/release.json").read_text()
    state = State.load(target)
    assert state.example == "none" and state.ref == "main" and len(state.commit) == 40
    assert "gateway/Dockerfile" in state.managed and "projects/project/src/project.json" not in state.managed


def test_an_example_project(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template, example=True)
    assert (target / "projects/project/src/ignition/timer/process/handleTimerEvent.py").is_file()
    assert (target / "scripts/e2e-check.d/waterworks.sh").is_file()
    assert State.load(target).example == "waterworks"


def test_the_blocks_list_every_project(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    dockerfile = (target / "gateway/Dockerfile").read_text()
    assert "projects/library/src/ assets/projects/library/" in dockerfile
    assert "projects/project/src/ assets/projects/project/" in dockerfile


def test_init_refuses_a_folder_with_files(tmp_path: Path, template: Path) -> None:
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "notes.txt").write_text("mine")
    with pytest.raises(IgniteError, match="isn't empty"):
        init(
            tmp_path / "busy",
            name="x",
            source=str(template),
            ref="main",
            example=False,
            owner=None,
            repository=None,
            force=False,
            git=False,
        )


def test_sync_is_a_no_op_on_a_new_project(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    report = sync(target, ref=None, source=None, check=True, force=False)
    assert not report.changes and not report.edited


def test_sync_updates_untouched_files_and_keeps_changed_ones(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    upstream = tmp_path / "upstream"
    shutil.copytree(template, upstream)
    (upstream / "scripts/sanitise.py").write_text((upstream / "scripts/sanitise.py").read_text() + "\n# newer\n")
    (upstream / "scripts/setup-git.sh").write_text((upstream / "scripts/setup-git.sh").read_text() + "\n# newer\n")
    (upstream / "scripts/new-tool.sh").write_text("#!/bin/sh\n")
    (upstream / "gateway/README.md").unlink()
    git(upstream, "add", "-A")
    git(upstream, "commit", "-q", "-m", "newer")
    # the project changed one framework file and one of its own
    (target / "scripts/setup-git.sh").write_text("# our own setup\n")
    (target / "projects/project/src/project.json").write_text("{}\n")

    check = sync(target, ref=None, source=str(upstream), check=True, force=False)
    assert check.changes and (target / "gateway/README.md").is_file(), "--check changes nothing"

    report = sync(target, ref=None, source=str(upstream), check=False, force=False)
    assert report.updated == ["scripts/sanitise.py"]
    assert report.added == ["scripts/new-tool.sh"]
    assert report.removed == ["gateway/README.md"]
    assert report.edited == ["scripts/setup-git.sh"]
    assert (target / "scripts/sanitise.py").read_text().endswith("# newer\n")
    assert (target / "scripts/setup-git.sh").read_text() == "# our own setup\n", "a changed file is kept"
    assert (target / "projects/project/src/project.json").read_text() == "{}\n", "the project's own file"
    assert not (target / "gateway/README.md").exists()

    # still flagged on the next sync, and --force takes the template's
    again = sync(target, ref=None, source=str(upstream), check=False, force=False)
    assert again.edited == ["scripts/setup-git.sh"] and not again.changes
    sync(target, ref=None, source=str(upstream), check=False, force=True)
    assert (target / "scripts/setup-git.sh").read_text().endswith("# newer\n")


def test_a_new_project_folder_joins_the_blocks_without_counting_as_a_change(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    (target / "projects/hmi/src").mkdir(parents=True)
    report = sync(target, ref=None, source=None, check=False, force=False)
    assert not report.edited, "the block follows the project's folders, so it's not an edit"
    assert "projects/hmi/src/ assets/projects/hmi/" in (target / "gateway/Dockerfile").read_text()
    assert "!projects/hmi/src/" in (target / ".dockerignore").read_text()
    assert "../projects/hmi/src:" in (target / "develop/docker-compose.yml").read_text()


def test_a_deleted_framework_file_stays_deleted(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    (target / ".vscode/extensions.json").unlink()
    report = sync(target, ref=None, source=None, check=False, force=False)
    assert report.deleted == [".vscode/extensions.json"]
    assert not (target / ".vscode/extensions.json").exists()


def test_the_command_line(tmp_path: Path, template: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "cli"
    assert main(["init", str(target), "--source", str(template), "--no-git"]) == 0
    assert "with the starter project" in capsys.readouterr().out
    assert main(["sync", "--check", "--path", str(target)]) == 0
    assert "Up to date" in capsys.readouterr().out
    (target / "scripts/sanitise.py").write_text("changed\n")
    assert main(["sync", "--check", "--path", str(target)]) == 0, "a changed file isn't drift from the template"
    assert main(["sync", "--path", str(tmp_path / "nowhere")]) == 2
    assert "ignite init" in capsys.readouterr().err
    assert main(["doctor", "--path", str(target)]) in (0, 1)


def test_ignite_toml_is_valid_toml(tmp_path: Path, template: Path) -> None:
    target = make(tmp_path, template)
    data = tomllib.loads((target / "ignite.toml").read_text())
    assert data["project"]["name"] == "Acme Plant"
    assert all(len(v) == 64 for v in data["managed"].values())


def test_render_resolves_the_markdown_sections() -> None:
    text = (
        b"# Title\n\nShared.\n\n<!-- ignite: template -->\nTemplate only.\n<!-- ignite: end -->\n\n"
        b"  <!-- ignite: example -->\n  - Example only.\n  <!-- ignite: end -->\n"
        b"<!-- ignite: project\nProject only.\n-->\n\nEnd.\n"
    )
    starter = render("README.md", text, example=False).decode()
    assert starter == "# Title\n\nShared.\n\nProject only.\n\nEnd.\n"
    assert "  - Example only.\n" in render("README.md", text, example=True).decode()
    assert render("notes.txt", text, example=False) == text


def test_project_docs_leave_out_the_template(tmp_path: Path, template: Path) -> None:
    starter = make(tmp_path, template)
    for path in starter.rglob("*.md"):
        text = path.read_text()
        assert "<!-- ignite:" not in text, path
        assert "ignite/manifest.toml" not in text, path
        assert "webpage/src/content/docs" not in text, path
    claude = (starter / ".claude/CLAUDE.md").read_text()
    assert "Waterworks example** is live data" not in claude
    assert "`ignite.toml`" in claude
    assert "## The demo application" not in (starter / "projects/README.md").read_text()

    example = make(tmp_path, template, example=True)
    assert "## The demo application" in (example / "projects/README.md").read_text()
    assert "Waterworks example** is live data" in (example / ".claude/CLAUDE.md").read_text()
    report = sync(example, ref=None, source=None, check=True, force=False)
    assert not report.changes and not report.edited


def test_doctor_notes_a_node_older_than_package_json_asks_for() -> None:
    assert node_too_old("v22.23.5", ">=24")
    assert node_too_old("v24.1.0", ">=24") is None
    assert node_too_old("v24.1.0", ">=24.2") is not None
    assert node_too_old("v26.0.0", "^24") is None  # other ranges aren't checked
    assert node_too_old(None, ">=24") is None


def test_render_drops_a_line_it_doesnt_have() -> None:
    text = b"a: 1\n  # ignite: 8.1 only\n  b: 2\n  # ignite: end 8.1\nc: 3\n"
    assert render("x.yml", text, example=False) == text
    assert render("x.yml", text, example=False, lines=("8.3",)) == b"a: 1\nc: 3\n"


def test_an_83_only_project(tmp_path: Path, template: Path) -> None:
    target = tmp_path / "only83"
    init(
        target,
        name="Plant",
        source=str(template),
        ref="main",
        example=False,
        owner=None,
        repository=None,
        force=False,
        git=False,
        lines=("8.3",),
    )
    assert State.load(target).lines == ("8.3",)
    for gone in (
        "gateway/seed",
        "gateway/base/8.1",
        "scripts/generate-event-scripts.sh",
        "projects/library/src/ignition/script-python/library/gateway81",
        "projects/project/src/ignition/event-scripts",
    ):
        assert not (target / gone).exists(), gone
    assert "ignite: 8.1 only" not in (target / ".github/workflows/.index.yml").read_text()
    assert "ignition81" not in (target / "projects/pyproject.toml").read_text()
    report = sync(target, ref=None, source=None, check=True, force=False)
    assert not report.changes and not report.edited and not report.deleted


def test_the_example_needs_81(tmp_path: Path, template: Path) -> None:
    with pytest.raises(IgniteError, match=r"needs 8\.1"):
        init(
            tmp_path / "x",
            name="Plant",
            source=str(template),
            ref="main",
            example=True,
            owner=None,
            repository=None,
            force=False,
            git=False,
            lines=("8.3",),
        )


def test_render_drops_a_line_from_markdown() -> None:
    text = b"| a | b |\n<!-- ignite: 8.1 only -->\n| seed | 8.1 |\n<!-- ignite: end 8.1 -->\nafter\n"
    assert b"seed" in render("x.md", text, example=False)
    assert render("x.md", text, example=False, lines=("8.3",)) == b"| a | b |\nafter\n"


def test_render_resolves_css_sections() -> None:
    text = b"a {}\n/* ignite: example */\n.x {}\n/* ignite: end */\nb {}\n"
    assert render("s.css", text, example=False) == b"a {}\nb {}\n"
    assert b".x {}" in render("s.css", text, example=True)
