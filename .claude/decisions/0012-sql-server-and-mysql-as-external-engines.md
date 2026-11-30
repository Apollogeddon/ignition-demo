# 0012: SQL Server and MySQL as database engines, external in production

**Status:** Accepted

## Context

The template used PostgreSQL everywhere: the platform module and Compose ran it, the `resources` module built its JDBC URL, `scripts/db-init.sh` used `psql`, and the named-query tests ran against it. Many Ignition sites already run SQL Server or MySQL, often a corporate instance a DBA owns, and would rather not add a PostgreSQL server only for the gateway. Ignition ships drivers for both.

## Decision

`ignite init --database sqlserver` or `--database mysql` makes a project on that engine:

- **The gateway** connects with Ignition's bundled drivers: `Microsoft SQLServer`, and MySQL through `MariaDB`. The `resources` module's `database.engine` picks the driver, translator, URL form and default port on 8.3; the seed's `GATEWAY_DB_DEMO_DRIVER` does on 8.1.
- **Production uses one you run:** the infra stage's `external_database.engine`, or Compose's `DB_ENGINE`. The template runs only PostgreSQL itself in production.
- **Develop runs the engine:** MySQL 8.4, or SQL Server 2022's Developer edition, whose licence the user accepts in `develop/.env`, as with the Ignition EULA.
- **`scripts/db-init.sh`** takes `mysql://` and `sqlserver://` URLs, with each engine's client.
- **The schema and named queries are the project's,** in its engine's SQL. CI's named-query tests check their parameters only; the database run stays PostgreSQL's.

The Waterworks example stays PostgreSQL's, and `--example` needs it.

## Consequences

- **A site keeps the database it already runs,** with the same configuration-as-code path to it on 8.1 and 8.3.
- **Production backups are the database owner's** on those engines, as for an external PostgreSQL.
- **Less is checked on those engines:** no named query runs against a real schema in CI, and the e2e checks have no database queries. A project can add its own.
- **The 8.3 path needs an ignition-tofu release after 1.3.0,** whose `ignition_database_connection` takes the gateway's own driver names (`Microsoft SQLServer` was refused before).
- **The develop stack has three database services to keep working,** marked per engine, so a project gets only its own.

## Alternatives considered

- **PostgreSQL only, documented:** honest, but it rules the template out for sites whose database is a given.
- **SQL Server and MySQL run by the production stack too:** a second and third stateful service to secure, back up and upgrade in the cluster and on Compose, for databases a site usually already runs well.
- **An engine-neutral schema and named queries for the example:** the example's time-series queries lean on PostgreSQL (`generate_series`, `date_trunc`), and portable SQL would make them worse at what they show.
- **Oracle and MariaDB too:** Ignition has drivers for both, and the `resources` module's engine map would take them. Left out until someone needs them, as each adds a develop service and a client to `db-init.sh` to keep working.
