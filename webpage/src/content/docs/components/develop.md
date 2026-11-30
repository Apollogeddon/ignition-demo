---
title: Develop
description: A local gateway and database in Docker Compose, with the projects mounted live.
---

`develop/` is the local development environment: a gateway and a PostgreSQL database in Docker (or Podman). The gateway is built from the same `gateway/Dockerfile` as every other environment, with `projects/library/src` and `projects/project/src` mounted live into it.

## Starting

```sh
cp develop/.env.example develop/.env        # set the passwords and GATEWAY_API_TOKEN, pick IGNITION_VERSION
docker compose -f develop/docker-compose.yml up -d --build
```

Starting the stack accepts the [Ignition EULA](https://inductiveautomation.com/ignition/license) for this local image: the compose file sets `ACCEPT_IGNITION_EULA: "Y"`, so only start it if you accept it.

| Service | Address | Notes |
| --- | --- | --- |
| Gateway | <http://localhost:8088> | `admin` / `IGNITION_ADMIN_PASSWORD`; open the Designer from here |
| Database | `localhost:5432` | database and user `demo`; initialised from `database/init` the first time the volume is created |

Both publish their ports on 127.0.0.1 only, so the `change-me` passwords in `.env.example` aren't reachable from the network. On 8.3, a one-shot `config` service then configures the gateway ([Gateway resources](#gateway-resources)).

Without a licence the gateway runs a two-hour trial, after which clients and the Designer stop: reset it from the gateway's web page, or restart the stack.

## Settings

`develop/.env` (copied from `.env.example`, and ignored by git):

| Variable | Default | Purpose |
| --- | --- | --- |
| `IGNITION_VERSION` | an 8.3 release | Any 8.1 or 8.3 image tag; rebuild with `up -d --build` after changing it |
| `IGNITION_ADMIN_PASSWORD` | `change-me` | Gateway admin password |
| `DB_PASSWORD` | `change-me` | Database password for the `demo` user |
| `DEMO_USERS_PASSWORD` | `change-me` | 8.1: password of the seeded `operator` and `engineer` users |
| `GATEWAY_API_TOKEN` | empty | 8.3: API key the `config` service configures the gateway with, as `<name>:<secret>` (see `.env.example` for generating one); set it before the first `up` |
| `GATEWAY_HTTP_PORT` / `GATEWAY_HTTPS_PORT` | `8088` / `8043` | Host ports for the gateway |
| `DB_PORT` | `5432` | Host port for the database |
| `GATEWAY_MEMORY_MB` | `1024` | Gateway JVM heap |

## The loop

1. Edit in the Designer, or in an editor: the gateway rescans the project folders every 10 seconds. Changes land in `projects/*/src`.
2. Run the checks in `projects/`: ruff, basedpyright, `poe compat` and pytest (see [Projects](../projects/#checks)).
3. Check the pages render. `scripts/perspective_check.py` opens every page in the project's `page-config` in a browser, and fails on a page that doesn't connect or a binding that shows a quality overlay, Perspective's mark for an expression, tag or query that failed. The e2e pipeline runs it too:

   ```sh
   uv run --no-project --with playwright==1.65.2 playwright install chromium   # once
   uv run --no-project --with playwright==1.65.2 scripts/perspective_check.py http://localhost:8088
   ```

4. Commit. `scripts/setup-git.sh` makes git strip the Designer's noise from `resource.json` files as they are staged (see [Projects](../projects/#the-resource-sanitiser)).

## Gateway resources

**8.3.** The stack's one-shot `config` service applies `develop/config/`, the cluster's own `resources` module, to this gateway, so it gets the same resources as a deployed one: the `demo` database connection the project's named queries use, the `demo` historian the tag history needs and the alarm journal. Until it has run, every page that runs a named query shows an ERROR. It runs OpenTofu in its own container (`develop/config/Dockerfile`, with the Ignition provider's mirror in `develop/config/tofurc`), so nothing needs installing on your machine.

- It authenticates with `GATEWAY_API_TOKEN`, which the gateway installs for itself on start (the compose file sets `GATEWAY_API_TOKEN_REQUIRE_TLS=false`, so the gateway takes the key over plain HTTP on the stack's network).
- On its first start with a key, the gateway restarts once to load it, and answers 503 for about 30 seconds. The service waits for the API (up to 5 minutes), applies, and exits. `docker compose -f develop/docker-compose.yml logs config` ends with "The develop gateway is configured".
- Its state lives on the `config-state` volume, so a later `up` changes only what changed. After editing `develop/config/` or the module, apply again with `docker compose -f develop/docker-compose.yml run --rm config`.

To run OpenTofu from your machine instead (to see a plan, say), install the provider from its network mirror (see [Cluster](../cluster/#5-config)) and use `develop/config/` directly; its state is then separate from the service's.

**8.1.** There is no REST API; the gateway seeds itself from `gateway/seed/seed.json` on start (see [Gateway image](../gateway-image/#81-the-seed)). The seed folder is mounted live, so an edit to the spec is applied the next time the project restarts its scripts. A new gateway's seeded alarm journal only starts at its second start: 8.1's journal manager ignores a journal added while it runs, so restart the gateway once (`docker compose -f develop/docker-compose.yml restart gateway`) before relying on the Alarms page's journal.

## Reset

```sh
docker compose -f develop/docker-compose.yml down        # keep the data volumes
docker compose -f develop/docker-compose.yml down -v     # start from scratch, the config service's state included
```
