---
name: new-query
description: Add a named query to an Ignition project (query.sql and resource.json with its parameters) and check it against the database schema. Use when asked to add or change a named query, or a script needs data from the database.
---

1. **Scaffold it** from `projects/`, declaring each parameter with its type (int, long, float, bool or string):

   ```sh
   cd projects
   uv run poe scaffold query <project> <group>/<name> assetId:int since:long   # --database <connection>, default demo
   ```

2. **Write the SQL** in `<project>/src/ignition/named-query/<group>/<name>/query.sql`, using `:name` for each declared parameter. Parameters are values, never identifiers: a table or column that varies needs separate queries. Keep it plain SQL that runs on the deployed database (PostgreSQL here).
3. **Schema:** if the query needs a table or column that doesn't exist, add it under `database/init/`, which PostgreSQL runs only on a new volume: a develop stack needs `down -v` (ask the user first, as it deletes the data) to pick it up.
4. **Check it** with `database/tests`: the parameter check always runs; with `DATABASE_URL` set it also runs the query against a database built from `database/init` (see `database/README.md` for the one-line Postgres container):

   ```sh
   uv run --no-project --with pytest --with 'psycopg[binary]' pytest -q database/tests
   ```

   A parameter type the tests have no sample value for needs one in `SAMPLES` in `database/tests/test_named_queries.py`. The database run also fails a query that returns no rows against the seed data (`database/init/02-seed.sql`), so give it samples that hit the seed: the default `int` is 1, but only some assets have rows in every table (events are on assets 6, 7 and 9, within the last 30 hours).
5. **Call it** from a script module through `library.db.namedQuery("<group>/<name>", {...})`, and test that module with `namedQuery` patched (`/new-script`).
