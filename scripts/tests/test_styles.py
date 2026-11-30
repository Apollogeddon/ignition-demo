"""Tests for styles.py: the library README's catalog matches its style classes."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from styles import main


def classes(root: Path, *names: str) -> Path:
    base = root / "style-classes"
    for name in names:
        (base / name).mkdir(parents=True)
        (base / name / "style.json").write_text("{}")
    return base


def readme(root: Path, body: str) -> Path:
    path = root / "README.md"
    path.write_text("## Components\n\n`Hmi/Widget` is a view.\n\n## Style classes\n\n" + body)
    return path


def run(root: Path, base: Path, doc: Path) -> int:
    return main(["--readme", str(doc), "--classes", str(base)])


def test_matching_catalog_passes(tmp_path: Path) -> None:
    base = classes(tmp_path, "Hmi/Page", "Hmi/Alarm/High")
    assert run(tmp_path, base, readme(tmp_path, "| `Hmi/Page` | a |\n| `Hmi/Alarm/High` | b |\n")) == 0


def test_a_class_missing_from_the_readme_fails(tmp_path: Path, capsys) -> None:
    base = classes(tmp_path, "Hmi/Page", "Hmi/Panel")
    assert run(tmp_path, base, readme(tmp_path, "| `Hmi/Page` | a |\n")) == 1
    assert "not in" in capsys.readouterr().out


def test_a_listed_class_that_doesnt_exist_fails(tmp_path: Path) -> None:
    base = classes(tmp_path, "Hmi/Page")
    assert run(tmp_path, base, readme(tmp_path, "| `Hmi/Page` | a |\n| `Hmi/Gone` | b |\n")) == 1
