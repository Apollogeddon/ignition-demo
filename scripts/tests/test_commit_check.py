"""Tests for commit_check.py: the header's form, type, subject and length, the body's layout and line
length, the messages git writes itself, and the three ways it's called."""

from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commit_check import main, problems


@pytest.mark.parametrize(
    "message",
    [
        "fix(cluster): set runAsNonRoot on every container",
        "feat: add a page",
        "feat(projects)!: rename the module",
        "docs: tell /new-query to pick samples that hit the seed",
        "fix(deps): bump postgres to 17.12 (#113)",
        "fix: a subject\n\nA body line.\n\nRefs: #1",
        "fix: a subject\n\nhttps://example.com/" + "x" * 120,
        "Merge pull request #116 from Apollogeddon/claude/branch",
        "Merge remote-tracking branch 'origin/main' into skill-fixes",
        'Revert "fix: a subject"',
        "fixup! fix: a subject",
        "fix: a subject\n# a comment git leaves in the editor\n",
    ],
)
def test_passes(message: str) -> None:
    assert problems(message) == []


@pytest.mark.parametrize(
    ("message", "problem"),
    [
        ("", "empty"),
        ("add a page", "isn't `type(scope): subject`"),
        ("feature: add a page", "`feature` isn't a type"),
        ("Fix: add a page", "`Fix` isn't a type"),
        ("fix(): add a page", "scope in brackets is empty"),
        ("fix: ", "subject is empty"),
        ("fix: Add a page", "capital letter"),
        ("fix: add a page.", "full stop"),
        ("fix: " + "a" * 100, "over 100"),
        ("fix: a subject\nno blank line", "blank line must separate"),
        ("fix: a subject\n\n" + "word " * 30, "line 3 is"),
    ],
)
def test_fails(message: str, problem: str) -> None:
    assert any(problem in found for found in problems(message)), problems(message)


def test_a_title_on_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("fix: Bad title\n"))
    assert main([]) == 1
    assert "capital letter" in capsys.readouterr().out


def test_a_message_file(tmp_path: Path) -> None:
    good, bad = tmp_path / "good", tmp_path / "bad"
    good.write_text("fix(ci): lint the root workflow\n")
    bad.write_text("Updated stuff\n")
    assert main(["--edit", str(good)]) == 0
    assert main(["--edit", str(bad)]) == 1


def test_a_range_of_commits(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(tmp_path), *args], check=True, capture_output=True
        )

    git("init", "-q")
    for message in ("chore: start", "fix: a good one", "Bad one"):
        git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            message,
        )
    base = subprocess.run(
        ["git", "-C", str(tmp_path), "rev-list", "--max-parents=0", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    monkeypatch_cwd = Path.cwd()
    try:
        os.chdir(tmp_path)
        assert main(["--from", base, "--to", "HEAD"]) == 1
    finally:
        os.chdir(monkeypatch_cwd)
    out = capsys.readouterr().out
    assert "✔" in out and "✖" in out and "1 of 2 failed" in out
