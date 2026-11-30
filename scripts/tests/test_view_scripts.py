"""Tests for view_scripts.py: the scripts inside Perspective views, checked like the script library."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from view_scripts import find_scripts, is_one_call, main, module_for


def view(root: Path, body: dict) -> Path:
    path = root / "app" / "src" / "com.inductiveautomation.perspective" / "views" / "Page" / "Home" / "view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(body))
    (root / "app" / "src" / "ignition" / "script-python" / "app" / "home").mkdir(parents=True)
    return path


def binding(code: str) -> dict:
    return {"binding": {"type": "expr", "transforms": [{"type": "script", "code": code}]}}


VIEW = {
    "custom": {},
    "propConfig": {"custom.rows": binding("\treturn app.home.getRows()")},
    "root": {
        "type": "ia.container.flex",
        "events": {"system": {"onStartup": {"type": "script", "scope": "G", "config": {"script": "\tpass"}}}},
        "children": [
            {
                "type": "ia.input.button",
                "events": {"dom": {"onClick": {"type": "script", "scope": "G", "config": {"script": "\tsystem.perspective.sendMessage('go')"}}}},
                "scripts": {
                    "messageHandlers": [{"messageType": "go", "pageScope": True, "script": "\tself.view.custom.x = payload"}],
                    "customMethods": [{"name": "total", "params": ["a", "b"], "script": "\treturn a + b"}],
                },
            }
        ],
    },
}


def test_finds_each_kind_with_its_signature(tmp_path: Path) -> None:
    path = view(tmp_path, VIEW)
    found = {s.kind: s.signature for s in find_scripts(path, VIEW)}
    assert found == {
        "transform": "self, value, quality, timestamp",
        "event": "self, event",
        "handler": "self, payload",
        "method": "self, a, b",
    }
    startup = [s for s in find_scripts(path, VIEW) if s.where.endswith("onStartup")]
    assert startup[0].signature == "self"


def test_module_compiles_and_records_lines(tmp_path: Path) -> None:
    scripts = find_scripts(view(tmp_path, VIEW), VIEW)
    source = module_for(scripts)
    compile(source, "scripts.py", "exec")
    lines = source.splitlines()
    for script in scripts:
        assert lines[script.line - 1].startswith(f"def {script.kind}_")


def test_one_call() -> None:
    assert is_one_call("\treturn app.home.getRows()")
    assert is_one_call("\t# the rows\n\treturn app.home.getRows(value, 3)")
    assert not is_one_call("\trows = app.home.getRows()\n\treturn rows")
    assert not is_one_call("\treturn [r for r in value if r]")


@pytest.mark.skipif(not shutil.which("ruff"), reason="needs ruff, as `uv run poe views` has")
def test_clean_view_passes(tmp_path: Path, monkeypatch, capsys) -> None:
    view(tmp_path, VIEW)
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert "5 view script(s): 0 error(s), 0 warning(s)" in capsys.readouterr().out


@pytest.mark.skipif(not shutil.which("ruff"), reason="needs ruff, as `uv run poe views` has")
def test_reports_errors_and_fat_transforms(tmp_path: Path, monkeypatch, capsys) -> None:
    bad = json.loads(json.dumps(VIEW))
    bad["propConfig"]["custom.rows"] = binding("\trows = app.home.getRows()\n\treturn [r for r in rowz]")
    view(tmp_path, bad)
    monkeypatch.chdir(tmp_path)
    assert main([]) == 1
    out = capsys.readouterr().out
    assert "propConfig.custom.rows.binding.transforms[0]: F821 Undefined name `rowz`" in out
    assert "a transform with its own logic" in out


@pytest.mark.skipif(not shutil.which("ruff"), reason="needs ruff, as `uv run poe views` has")
def test_strict_fails_on_a_warning(tmp_path: Path, monkeypatch) -> None:
    fat = json.loads(json.dumps(VIEW))
    fat["propConfig"]["custom.rows"] = binding("\trows = app.home.getRows()\n\treturn rows")
    view(tmp_path, fat)
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert main(["--strict"]) == 1
