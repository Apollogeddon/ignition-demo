# Develop

A local development environment: a gateway and database in Docker (or Podman), built from the same `gateway/Dockerfile` as every other environment, with `projects/library/src` and `projects/project/src` mounted live into the gateway.

```sh
cp develop/.env.example develop/.env        # set the passwords and GATEWAY_API_TOKEN, pick IGNITION_VERSION
docker compose -f develop/docker-compose.yml up -d --build
```

- Starting the stack accepts the [Ignition EULA](https://inductiveautomation.com/ignition/license) for this local image: the compose file sets `ACCEPT_IGNITION_EULA: "Y"`, so only start it if you accept it.
- Gateway: <http://localhost:8088> (`admin` / `IGNITION_ADMIN_PASSWORD`); open the Designer from there.
- Database: `localhost:5432`, database and user `demo` (`DB_PASSWORD`), initialised from `database/init` the first time the volume is created.
- Both publish their ports on 127.0.0.1 only, so the `change-me` passwords in `.env.example` aren't reachable from the network.
- On 8.3, the one-shot `config` service configures the gateway once its API answers ([Gateway configuration](#gateway-configuration)).
- Without a licence the gateway runs a two-hour trial, after which clients and the Designer stop: reset it from the gateway's web page, or restart the stack.
- Ignition 8.1 or 8.3: set `IGNITION_VERSION` in `.env` to any 8.1 or 8.3 image tag and rebuild with `up -d --build`. The projects, scripts and UDTs work on both.

## The loop

1. Edit in the Designer (or in an editor: the gateway rescans the project folders every 10 seconds). Changes land in `projects/*/src`.
2. Run the checks in `projects/` (see [`projects/README.md`](../projects/README.md)): ruff, basedpyright, `poe compat` and pytest.
3. Check the pages render: `scripts/perspective_check.py` opens every Perspective page in a browser and fails on any binding that shows a quality overlay, as the e2e pipeline does:

   ```sh
   uv run --no-project --with playwright==1.65.2 playwright install chromium   # once
   uv run --no-project --with playwright==1.65.2 scripts/perspective_check.py http://localhost:8088
   ```

4. Commit. `scripts/setup-git.sh` makes git strip the Designer's noise from `resource.json` files as they are staged.

## Gateway configuration

On 8.3, the stack's one-shot `config` service applies `config/`, the cluster's own `resources` module, to this gateway. It creates the `demo` database connection the project's named queries use, the `demo` historian the tag history needs and the alarm journal; until it has run, every page that runs a named query shows an ERROR. It runs OpenTofu in its own container (`config/Dockerfile`, with the Ignition provider's mirror in `config/tofurc`), so nothing needs installing here:

- It authenticates with `GATEWAY_API_TOKEN` from `.env` (`.env.example` shows how to generate one), which the gateway installs for itself on start. Set it before the first `up`. The compose file sets `GATEWAY_API_TOKEN_REQUIRE_TLS=false`, so the gateway takes the key over plain HTTP on the stack's network.
- On its first start with a key, the gateway restarts once to load it, and answers 503 for about 30 seconds. The service waits for the API (up to 5 minutes), applies, and exits: `docker compose -f develop/docker-compose.yml logs config` ends with "The develop gateway is configured".
- Its state lives on the `config-state` volume, so a later `up` changes only what changed. After editing `config/` or the module, apply again with `docker compose -f develop/docker-compose.yml run --rm config`.

To run OpenTofu from this machine instead (to see a plan, say), install the provider from its network mirror (see [`cluster/README.md`](../cluster/README.md#5-config)) and use `config/` directly; its state is then separate from the service's.

On 8.1 there is no REST API; the gateway seeds itself from `gateway/seed/seed.json` on start (mounted live from the repository). A new gateway's seeded alarm journal only starts at its second start: 8.1's journal manager ignores a journal added while it runs, so restart the gateway once (`docker compose -f develop/docker-compose.yml restart gateway`) before relying on the Alarms page's journal.

## Reset

```sh
docker compose -f develop/docker-compose.yml down        # keep the data volumes
docker compose -f develop/docker-compose.yml down -v     # start from scratch, the config service's state included
```
