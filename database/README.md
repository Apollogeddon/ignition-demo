# Database

<!-- ignite: example -->
The demo application's PostgreSQL schema and seed data, shared by every environment.
<!-- ignite: end -->
<!-- ignite: project
The application's PostgreSQL schema and seed data, shared by every environment.
-->

`init/` holds the SQL files. PostgreSQL runs them in name order when it creates an empty database; both the develop stack and the `platform` OpenTofu module mount this folder at `/docker-entrypoint-initdb.d`.

<!-- ignite: example -->
| File | Contents |
| --- | --- |
| `init/01-schema.sql` | The `area`, `asset` (with each asset's unit and rated capacity), `asset_reading` and `asset_event` tables |
| `init/02-seed.sql` | Example areas and assets, three days of readings ending when the database is created, and a few events |

<!-- ignite: end -->
The gateway reaches the database through the `demo` connection, which the `resources` OpenTofu module creates on 8.3 and the seed (`gateway/seed/seed.json`) creates on 8.1, and the projects' named queries use it.
<!-- ignite: example -->
The `project` project's `recordEvent` gateway message handler writes operator notes and acknowledgements to `asset_event`. Its views chart the 72 hours up to the latest reading, so the seeded data still charts days later.
<!-- ignite: end -->

## Tests

`tests/test_named_queries.py` checks every named query in `projects/` against this schema: that its SQL uses exactly the parameters its `resource.json` declares, and that it runs, with sample values, against a database built from `init/`. Each runs in a transaction that is rolled back. CI's `scripts / test` runs it against a PostgreSQL service; locally:

```sh
docker run -d --name nq -e POSTGRES_PASSWORD=postgres -p 5432:5432 \
  -v "$PWD/database/init:/docker-entrypoint-initdb.d:ro" docker.io/library/postgres:17
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres \
  uv run --no-project --with pytest --with 'psycopg[binary]' pytest -q database/tests
```

Without `DATABASE_URL` only the parameter checks run.

## An external database

Production can use a PostgreSQL server the cluster doesn't run ([An external database](../cluster/README.md#an-external-database)). Nothing creates its schema on first start, so apply `init/` to it once, before the first deploy:

```sh
DATABASE_URL='postgresql://ignition:<password>@db.example.com:5432/scada?sslmode=require' scripts/db-init.sh
```

`scripts/db-init.sh` runs the files in name order, each in one transaction, with `psql` (or PostgreSQL's image through Docker). It refuses a database that already has tables, as the files create them.

## Resetting

The init scripts only run when the database volume is first created, so an existing database keeps its old tables and rows. To reload them locally, reset the develop stack with `docker compose -f develop/docker-compose.yml down -v`.
