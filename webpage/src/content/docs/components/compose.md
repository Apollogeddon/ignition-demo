---
title: Compose
description: Production on one Docker host, behind Caddy, for a project made with ignite init --deploy compose.
---

Production on one Docker host, for a project made with `ignite init --deploy compose`: the released gateway image behind [Caddy](https://caddyserver.com/), which terminates TLS, with PostgreSQL or an external database, the gateway's configuration applied by OpenTofu, and nightly backups.

It's the develop stack's opposite in the ways that matter for production:

- nothing is built on the host or mounted live;
- only Caddy publishes ports;
- the EULA, the passwords and the API key all come from a file you write;
- the gateway is configured the same way as on Kubernetes, with the `resources` module.

It runs one gateway. For a redundant pair, use Kubernetes (`cluster/`), even a single-node k3s.

| Service | Does |
| --- | --- |
| `gateway` | The image from `GATEWAY_IMAGE`, with its data on the `gateway-data` volume |
| `proxy` | Caddy: HTTPS for `GATEWAY_HOSTNAME`, HTTP redirected, HSTS, Perspective's WebSockets passed through |
| `config` | On 8.3, applies `compose/config` (the cluster's `resources` module: the database connection, historian, alarm journal, users and audit) once the gateway's API answers, then exits. 8.1 seeds itself |
| `database` | PostgreSQL 17, initialised from `database/init` on first start (the `database` profile) |
| `backup` | A gateway backup (`.gwbk`, 8.3) nightly at 02:47 UTC, into the `backups` volume |
| `database-backup` | A `pg_dump` nightly at 02:23 UTC, into the same volume (the `database` profile) |

## Starting

On the host, with Docker and a checkout of the repository at a release tag:

1. **Write `compose/.env`** from `compose/.env.example`. It's git-ignored. Set:
   - `GATEWAY_IMAGE`: a released image, `ghcr.io/<owner>/ignition-gateway:<ignition version>-<release version>`;
   - `GATEWAY_HOSTNAME`, the name users browse to;
   - the passwords, and an API key, as the comments in the file show how to make them.

   Read the [Ignition EULA](https://inductiveautomation.com/ignition/license) before you set `ACCEPT_IGNITION_EULA=Y`: only you can accept it.
2. **Choose the certificate:**
   - `TLS=<your email>` gets one from Let's Encrypt. That needs a public host name, and ports 80 and 443 open to the internet.
   - `TLS=internal` uses Caddy's own CA. Browsers then need its root certificate:

     ```sh
     docker compose -f compose/docker-compose.yml cp proxy:/data/caddy/pki/authorities/local/root.crt .
     ```

     Install that certificate as a trusted root on the clients.
3. **Licensing,** if you have it, goes in `compose/gateway.env`, also git-ignored: `IGNITION_LICENSE_KEY=` and `IGNITION_ACTIVATION_TOKEN=`.
4. **Start it:**

   ```sh
   docker compose -f compose/docker-compose.yml up -d
   ```

   The gateway takes a few minutes on its first start: it installs the API key and restarts once. The `config` service then configures it and exits.
5. **Check it:**

   ```sh
   set -a; . compose/.env; set +a
   COMPOSE="docker compose -f compose/docker-compose.yml" scripts/compose-check.sh
   ```

## An external database

Leave the `database` profile out of `COMPOSE_PROFILES`, and set `DB_HOST` (and `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_OPTIONS=sslmode=require` for a managed one). Apply its schema once, before the first start, with `scripts/db-init.sh` ([Database](../database/#an-external-database)). The stack then runs no PostgreSQL and no `pg_dump`: the database's backups are its owner's. For SQL Server or MySQL, also set `DB_ENGINE=sqlserver` or `mysql` (`ignite init --database` writes it): the config service connects with that engine's driver, and on 8.1 the gateway's `GATEWAY_DB_DEMO_` settings in `docker-compose.yml` are that engine's.

## Upgrading

Move `GATEWAY_IMAGE` to the newer release, then:

```sh
docker compose -f compose/docker-compose.yml up -d
```

The gateway restarts on the new image, so sessions drop for the minute it takes. Take a backup first:

```sh
docker compose -f compose/docker-compose.yml exec backup /backup/gateway.sh
```

Check out the same release of the repository on the host, so `compose/config` and the rest match the image. Roll back by moving `GATEWAY_IMAGE` back.

## Backups

The backups are on the `backups` volume, kept for `BACKUP_RETENTION_DAYS` (7). Copy them off the host, too.

- **The gateway:** restore a `.gwbk` from the gateway's web UI, or start a fresh gateway with it.
- **The database:** restore a `.dump` with `pg_restore`.
- **8.1:** it has no backup API, so back up the `gateway-data` volume instead.

## In CI

`e2e (compose)` (`.github/workflows/compose.yml`) brings the stack up on the runner from the image built from the pull request, with Caddy's own CA, and runs `scripts/compose-check.sh` and every Perspective page. It runs on a pull request that changes the stack, the image, the projects or the database, and nightly.
