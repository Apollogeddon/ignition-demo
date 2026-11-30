"""Tests for scaffold.py: a module, named query and view, laid out as the template builds them."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scaffold import ScaffoldError, main, module, project, query, view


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


def test_project_joins_every_list(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    projects = repo / "projects"
    (projects / "library" / "src").mkdir(parents=True)
    (projects / "app" / "src").mkdir(parents=True)
    (projects / "pyrightconfig.json").write_text('{"include": ["library", "app"], "extraPaths": []}')
    (projects / "pyproject.toml").write_text('[tool.coverage.run]\nsource = ["library/src/ignition/script-python"]\n')
    (repo / "gateway").mkdir()
    (repo / "gateway" / "Dockerfile").write_text("FROM x\n# ignite: projects\nCOPY old\n# ignite: end\n")
    project(projects, "filling", None)
    src = projects / "filling" / "src"
    assert json.loads((src / "project.json").read_text())["parent"] == "library"
    assert (src / "ignition" / "script-python" / "filling" / "home" / "code.py").is_file()
    pages = json.loads((src / "com.inductiveautomation.perspective" / "page-config" / "config.json").read_text())
    assert pages["pages"]["/"]["viewPath"] == "Page/Home"
    assert "filling" in json.loads((projects / "pyrightconfig.json").read_text())["include"]
    assert "filling/src/ignition/script-python" in (projects / "pyproject.toml").read_text()
    dockerfile = (repo / "gateway" / "Dockerfile").read_text()
    assert "projects/filling/src/ assets/projects/filling/" in dockerfile
    assert "projects/app/src/" in dockerfile and "COPY old" not in dockerfile


def test_project_name_is_checked(tmp_path: Path) -> None:
    (tmp_path / "library" / "src").mkdir(parents=True)
    with pytest.raises(ScaffoldError, match="usable project name"):
        project(tmp_path, "Packaging", None)


def test_project_name_cant_shadow_a_python_module(tmp_path: Path) -> None:
    (tmp_path / "library" / "src").mkdir(parents=True)
    with pytest.raises(ScaffoldError, match="shadow"):
        project(tmp_path, "json", None)
