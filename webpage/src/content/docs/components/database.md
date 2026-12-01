---
title: Database
description: The demo application's schema and seed data.
---

`database/init/` holds the demo application's PostgreSQL schema and seed rows, shared by every environment. PostgreSQL runs the files in name order when it creates an empty database. Both the develop stack and the `platform` OpenTofu module mount this folder at `/docker-entrypoint-initdb.d`, so every environment starts from the same data.

| File | Contents |
| --- | --- |
| `01-schema.sql` | The `area`, `asset` (with each asset's unit and rated capacity), `asset_reading` and `asset_event` tables |
| `02-seed.sql` | Example areas and assets, three days of readings ending when the database is created, and a few events |

## Schema

```sql
CREATE TABLE area (
    name        text    PRIMARY KEY,
    description text    NOT NULL DEFAULT '',
    position    integer NOT NULL DEFAULT 0      -- display order
);

CREATE TABLE asset (
    id      integer PRIMARY KEY,
    name    text    NOT NULL,
    area    text    REFERENCES area (name),
    kind    text    NOT NULL,
    enabled boolean NOT NULL DEFAULT true,
    online  boolean NOT NULL DEFAULT true,      -- reporting or not
    unit    text    NOT NULL DEFAULT '',        -- unit of its readings
    capacity double precision NOT NULL DEFAULT 100 CHECK (capacity > 0)  -- rated maximum
);

CREATE TABLE asset_reading (                    -- one value per asset and time
    asset_id integer          NOT NULL REFERENCES asset (id),
    ts       timestamptz      NOT NULL,
    value    double precision NOT NULL,
    PRIMARY KEY (asset_id, ts)
);

CREATE TABLE asset_event (                      -- notes, acknowledgements, status changes
    id       serial      PRIMARY KEY,
    asset_id integer     NOT NULL REFERENCES asset (id),
    ts       timestamptz NOT NULL DEFAULT now(),
    kind     text        NOT NULL CHECK (kind IN ('note', 'acknowledge', 'status')),
    message  text        NOT NULL DEFAULT '',
    operator text        NOT NULL DEFAULT ''
);
```

The seed generates a reading every 15 minutes for the 72 hours before the database is created: a daily cycle with noise, the same on every fresh database. The two offline assets read zero for the last six hours. The views chart the 72 hours up to the latest reading, so the seeded data still charts days later.

An asset's `capacity` is the rated maximum of its readings, in its unit: a pump's or blower's design flow, a mixer's top speed, a tank's 100 %. The Plant page's gauges and the Analytics page's intake gauge and area load scale to it.

An asset's `kind` (`pump`, `blower`, `mixer`, `level`) matches one of the equipment UDTs in the `library` project (see [Projects](../projects/#udt-definitions)).

## Connecting

The gateway reaches the database through the `demo` connection, which the `resources` OpenTofu module creates on 8.3 and the seed (`gateway/seed/seed.json`) creates on 8.1. The `project` project's named queries use that connection, and its `recordEvent` gateway message handler writes operator notes and acknowledgements to `asset_event` (see [Projects](../projects/#the-demo-application)).

> **Note:** the init scripts only run when the database volume is first created, so an existing database keeps its old tables and rows. To reload them locally, reset the develop stack with `docker compose -f develop/docker-compose.yml down -v`.

## Tests

`database/tests/test_named_queries.py` checks every named query in `projects/` against this schema:

- **Parameters:** the SQL uses exactly the parameters its `resource.json` declares, no more and no fewer.
- **The query runs:** with a sample value for each parameter, against a database built from `init/`, inside a transaction that is rolled back. Every `Query` must return rows from the seed data.

A column renamed in the schema, or a parameter added in the Designer but not the SQL, fails here instead of in a gateway. CI's `scripts / test` runs it against a PostgreSQL service. Locally:

```sh
docker run -d --name nq -e POSTGRES_PASSWORD=postgres -p 5432:5432 \
  -v "$PWD/database/init:/docker-entrypoint-initdb.d:ro" docker.io/library/postgres:17
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres \
  uv run --no-project --with pytest --with 'psycopg[binary]' pytest -q database/tests
```

Without `DATABASE_URL`, only the parameter checks run.

## An external database

Production can use a database the cluster doesn't run: PostgreSQL, SQL Server or MySQL ([An external database](../cluster/#an-external-database)). Nothing creates its schema on first start, so apply `database/init` to it once, before the first deploy:

```sh
DATABASE_URL='postgresql://ignition:<password>@db.example.com:5432/scada?sslmode=require' scripts/db-init.sh
```

`scripts/db-init.sh` runs the files in name order, each in one transaction, with `psql` (or PostgreSQL's image through Docker). It refuses a database that already has tables, as the files create them. A `mysql://` or `sqlserver://` URL runs them with `mysql` or `sqlcmd` (or their images) instead; those engines commit DDL as they go, so clear a half-applied schema before running it again.

### SQL Server and MySQL

A project made with `ignite init --database sqlserver` or `--database mysql` uses that engine everywhere: the develop stack runs it (MySQL 8.4, or SQL Server 2022's Developer edition, whose licence terms you accept with `MSSQL_ACCEPT_EULA=Y` in `develop/.env`), and production uses one you run. `database/init`'s files are in that engine's SQL; MySQL runs them as PostgreSQL does, and SQL Server through `develop/database-init/sqlserver.sh`, which also creates the `demo` database and login. The named-query tests check each query's parameters against its `resource.json`; the database run is PostgreSQL's.
