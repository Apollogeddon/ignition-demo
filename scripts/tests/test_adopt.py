"""Tests for adopt.py: a project's Designer-written scripts brought into the template's checks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adopt import ensure_init, import_system, main

# a script library module as the Designer writes one: system.* with no import, % logging, no docstrings
DESIGNER = '''def readLevels(paths):
	values = system.tag.readBlocking(paths)
	logger = system.util.getLogger("levels")
	logger.info("read %d tags" % len(values))
	return [v.value for v in values]
'''

RESOURCE = {
    "scope": "A",
    "version": 1,
    "restricted": False,
    "overridable": True,
    "files": ["code.py"],
    "attributes": {"lastModification": {"actor": "jane", "timestamp": "2026-10-07T09:47:28Z"}},
}


def designer_project(root: Path) -> Path:
    package = root / "plant" / "src" / "ignition" / "script-python" / "plant" / "levels"
    package.mkdir(parents=True)
    (package / "code.py").write_text(DESIGNER)
    (package / "resource.json").write_text(json.dumps(RESOURCE, indent=4))
    return package


def test_imports_system_where_it_is_used(tmp_path: Path) -> None:
    package = designer_project(tmp_path)
    assert import_system(package / "code.py", write=True)
    text = (package / "code.py").read_text()
    assert text.startswith("import system\n")
    assert not import_system(package / "code.py", write=True)  # once only


def test_import_goes_after_the_module_docstring(tmp_path: Path) -> None:
    code = tmp_path / "code.py"
    code.write_text('"""Levels.\n\nRead them.\n"""\n\nX = system.tag\n')
    import_system(code, write=True)
    assert code.read_text() == '"""Levels.\n\nRead them.\n"""\n\nimport system\n\nX = system.tag\n'


def test_a_from_import_doesnt_bind_system(tmp_path: Path) -> None:
    code = tmp_path / "code.py"
    code.write_text("from system.tag import readBlocking\n\nX = system.util\n")
    assert import_system(code, write=True)
    code.write_text("import system\n\nX = system.util\n")
    assert not import_system(code, write=True)


def test_adds_init_and_lists_it(tmp_path: Path) -> None:
    package = designer_project(tmp_path)
    assert ensure_init(package, write=True)
    assert (package / "__init__.py").read_text() == '"""The levels script package."""\n\nfrom .code import *\n'
    resource = json.loads((package / "resource.json").read_text())
    assert resource["files"] == ["code.py", "__init__.py"]
    assert resource["attributes"]["lastModification"]["actor"] == "system"  # sanitised
    assert not ensure_init(package, write=True)


def test_check_changes_nothing(tmp_path: Path, monkeypatch, capsys) -> None:
    package = designer_project(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["--check"]) == 1
    assert "uses system without importing it" in capsys.readouterr().out
    assert (package / "code.py").read_text() == DESIGNER
    assert not (package / "__init__.py").exists()
    assert main([]) == 0
    assert main(["--check"]) == 0


def test_ignores_system_in_docstrings_comments_and_from_imports(tmp_path: Path) -> None:
    code = tmp_path / "code.py"
    code.write_text('''"""Runs system.db.execQuery on 8.3."""

# system.tag is read below through the import
from system.tag import readBlocking


def read(paths):
	return readBlocking(paths)
''')
    assert not import_system(code, write=True)


def test_init_takes_the_module_summary(tmp_path: Path) -> None:
    package = designer_project(tmp_path)
    (package / "code.py").write_text('"""Tank levels, read in bulk.\n\nMore.\n"""\n' + DESIGNER)
    ensure_init(package, write=True)
    assert (package / "__init__.py").read_text().startswith('"""Tank levels, read in bulk."""')
