"""The projects' named queries, against the real schema.

Each named query's SQL is checked against the parameters its resource.json declares, then run in PostgreSQL
built from database/init, so a query that the schema or the seed would reject fails here rather than in a
gateway. Every query runs in a transaction that is rolled back, so the inserts leave nothing behind.

The database tests need DATABASE_URL, a connection to a database initialised from database/init:

    docker run -d --name nq -e POSTGRES_PASSWORD=postgres -p 5432:5432 \
        -v "$PWD/database/init:/docker-entrypoint-initdb.d:ro" docker.io/library/postgres:17
    DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres \
        uv run --no-project --with pytest --with 'psycopg[binary]' pytest -q database/tests

Without it they're skipped, unless REQUIRE_DATABASE is set, as it is in CI, where a skip would hide them.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
NAMED_QUERIES = sorted(ROOT.glob("projects/*/src/ignition/named-query/**/resource.json"))

# A parameter in Ignition's SQL is :name; PostgreSQL's casts (::bigint) are not
PARAMETER = re.compile(r"(?<![:\w]):([A-Za-z_]\w*)")

# Ignition's named query parameter types, by sqlType, with a value each that the seed accepts
SAMPLE_BY_TYPE: dict[int, Any] = {0: 1, 1: 1, 2: 1, 3: 1, 4: 1.5, 5: 1.5, 6: True, 7: "note"}

# Where a type's sample isn't enough: (query, parameter) -> value
SAMPLES: dict[tuple[str, str], Any] = {
    ("events/list", "assetId"): 0,  # 0 is every asset's events
    ("events/list", "limit"): 20,
    ("events/insert", "message"): "named query test",
    ("events/insert", "operator"): "pytest",
}


@dataclass(frozen=True)
class NamedQuery:
    name: str
    kind: str
    sql: str
    parameters: tuple[tuple[str, int], ...]

    def values(self) -> dict[str, Any]:
        return {ident: SAMPLES.get((self.name, ident), SAMPLE_BY_TYPE[sql_type]) for ident, sql_type in self.parameters}


def load(resource: Path) -> NamedQuery:
    attributes = json.loads(resource.read_text())["attributes"]
    folder = resource.parent
    return NamedQuery(
        # its path under named-query/, as the project calls it: events/list
        name=folder.relative_to(_named_query_root(folder)).as_posix(),
        kind=attributes["type"],
        sql=(folder / "query.sql").read_text(),
        parameters=tuple(
            (p["identifier"], p["sqlType"]) for p in attributes.get("parameters", []) if p["type"] == "Parameter"
        ),
    )


def _named_query_root(folder: Path) -> Path:
    for parent in folder.parents:
        if parent.name == "named-query":
            return parent
    raise ValueError(folder)


QUERIES = [load(resource) for resource in NAMED_QUERIES]
IDS = [query.name for query in QUERIES]


def without_comments(sql: str) -> str:
    return "\n".join(line.split("--", 1)[0] for line in sql.splitlines())


def test_there_are_named_queries() -> None:
    # a project made with `ignite init` may not have any yet; it has nothing to check until it does
    if not QUERIES:
        pytest.skip("no named queries under projects/*/src/ignition/named-query yet")


@pytest.mark.parametrize("query", QUERIES, ids=IDS)
def test_parameters_match_their_declarations(query: NamedQuery) -> None:
    used = set(PARAMETER.findall(without_comments(query.sql)))
    declared = {ident for ident, _ in query.parameters}
    assert used == declared, f"used {sorted(used)}, declared {sorted(declared)}"


@pytest.mark.parametrize("query", QUERIES, ids=IDS)
def test_parameter_types_are_known(query: NamedQuery) -> None:
    for ident, sql_type in query.parameters:
        assert sql_type in SAMPLE_BY_TYPE or (query.name, ident) in SAMPLES, f"{ident}: sqlType {sql_type}"


@pytest.fixture(scope="module")
def connection() -> Iterator[Any]:  # a psycopg connection; psycopg is imported only when there's a database
    url = os.environ.get("DATABASE_URL")
    if not url:
        if os.environ.get("REQUIRE_DATABASE"):
            pytest.fail("REQUIRE_DATABASE is set, but DATABASE_URL isn't")
        pytest.skip("DATABASE_URL isn't set")
    psycopg = pytest.importorskip("psycopg")
    with psycopg.connect(url) as conn:
        yield conn


@pytest.mark.parametrize("query", QUERIES, ids=IDS)
def test_runs_against_the_schema(query: NamedQuery, connection: Any) -> None:
    sql = PARAMETER.sub(lambda m: f"%({m.group(1)})s", query.sql)
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, query.values())
            if query.kind == "Query":
                assert cursor.description, "a Query returns columns"
                rows = cursor.fetchall()
                # the seed has areas, assets, three days of readings and events, so every query has rows
                assert rows, "no rows against the seed data"
            else:
                assert cursor.rowcount >= 0
    finally:
        connection.rollback()
