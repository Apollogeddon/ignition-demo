"""Tests for scaffold.py: a module, named query and view, laid out as the template builds them."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scaffold import ScaffoldError, main, module, query, view


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "app" / "src").mkdir(parents=True)
    return tmp_path


def test_module(root: Path) -> None:
    written = module(root, "app", "pumps")
    package = root / "app" / "src" / "ignition" / "script-python" / "app" / "pumps"
    assert package / "code.py" in written
    code = (package / "code.py").read_text()
    compile(code, "code.py", "exec")
    assert "def getPumps():" in code
    assert (package / "__init__.py").read_text().endswith("from .code import *\n")
    assert json.loads((package / "resource.json").read_text())["files"] == ["code.py", "__init__.py"]
    assert "from app.pumps.code import getPumps" in (root / "app" / "tests" / "test_pumps.py").read_text()


def test_query_uses_every_parameter(root: Path) -> None:
    query(root, "app", "pumps/list", ["areaId:int", "name:string"], "demo")
    folder = root / "app" / "src" / "ignition" / "named-query" / "pumps" / "list"
    sql = (folder / "query.sql").read_text()
    assert ":areaId" in sql and ":name" in sql
    attributes = json.loads((folder / "resource.json").read_text())["attributes"]
    assert [(p["identifier"], p["sqlType"]) for p in attributes["parameters"]] == [("areaId", 2), ("name", 7)]
    assert attributes["database"] == "demo"


def test_query_needs_a_type(root: Path) -> None:
    with pytest.raises(ScaffoldError, match="give each parameter a type"):
        query(root, "app", "pumps/list", ["areaId"], "demo")


def test_view_binds_one_call_and_maps_a_page(root: Path) -> None:
    view(root, "app", "Page/Pumps", "/pumps", None)
    perspective = root / "app" / "src" / "com.inductiveautomation.perspective"
    body = json.loads((perspective / "views" / "Page" / "Pumps" / "view.json").read_text())
    transform = body["propConfig"]["custom.data"]["binding"]["transforms"][0]["code"]
    assert transform == "\treturn app.pumps.getPumps()"
    pages = json.loads((perspective / "page-config" / "config.json").read_text())["pages"]
    assert pages["/pumps"] == {"title": "Pumps", "viewPath": "Page/Pumps"}


def test_never_overwrites(root: Path) -> None:
    module(root, "app", "pumps")
    with pytest.raises(ScaffoldError, match="already there"):
        module(root, "app", "pumps")


def test_rejects_a_bad_name(root: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(root)
    assert main(["module", "app", "2pumps"]) == 2
    assert "isn't a usable module name" in capsys.readouterr().err
    assert main(["module", "nope", "pumps"]) == 2
