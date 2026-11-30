---
title: Getting started
order: 1
description: Clone the repository, run a local gateway and make your first change.
---

This guide is for anyone trying the demo for the first time. It gets a gateway running on your machine with the demo projects loaded, then walks through one change from the Designer to a commit. To make your own repository from the template instead, see [Start your own project](../../ignite/overview/).

## Requirements

- Docker or Podman with Compose
- [uv](https://docs.astral.sh/uv/), for the script checks and the resource sanitiser
- Git
- Optional: Node.js 24 or later (`engines` in `package.json`) and npm, for the commit hooks

Nothing else is needed to develop: the develop stack configures its own gateway. To deploy you need [OpenTofu](https://opentofu.org/) and a Kubernetes cluster; see [Cluster](../../components/cluster/).

## 1. Clone and enable the sanitiser

```sh
git clone https://github.com/apollogeddon/ignition-demo.git
cd ignition-demo
scripts/setup-git.sh          # once per clone (setup-git.ps1 on Windows)
npm ci                        # optional: installs the git hooks
```

`setup-git.sh` registers a git filter that strips the Designer's timestamps and signatures from `resource.json` files as they are staged. Without it, every Designer save shows up as a change. See [Projects](../../components/projects/#the-resource-sanitiser).

`npm ci` installs lefthook, which lints staged scripts and checks that commit messages follow [Conventional Commits](https://www.conventionalcommits.org/). Everything comes from npmjs, so it needs no token. Without it, CI still checks every commit.

## 2. Start the develop stack

```sh
cp develop/.env.example develop/.env        # then set the passwords, and on 8.3 GATEWAY_API_TOKEN
docker compose -f develop/docker-compose.yml up -d --build
```

Set `GATEWAY_API_TOKEN` before the first `up`: `.env.example` shows the one-line command that generates it. The gateway installs it as its API key.

This builds the gateway image from `gateway/Dockerfile`, the same image every environment runs, and starts it with a PostgreSQL database initialised from `database/init`. On 8.3, a one-shot `config` service then applies `develop/config`, the cluster's own `resources` module, to the gateway: the `demo` database connection, the alarm journal, the historian and the rest. Watch it finish with `docker compose -f develop/docker-compose.yml logs -f config`; it ends with "The develop gateway is configured". On 8.1 there's nothing to apply, as the gateway seeds the same configuration itself from `gateway/seed/seed.json`.

On its first start with the API key, an 8.3 gateway restarts once to load it, so for about 30 seconds the gateway answers 503. The `config` service waits through it. A gateway with no licence runs as a two-hour trial, after which it stops serving clients and the Designer: reset the trial from the gateway's web page (or restart the stack) and carry on.

Starting the stack accepts the [Ignition EULA](https://inductiveautomation.com/ignition/license) for this local image: the compose file sets `ACCEPT_IGNITION_EULA: "Y"`, so only start it if you accept it.

| Service | Address | Login |
| --- | --- | --- |
| Gateway | <http://localhost:8088> | `admin` / `IGNITION_ADMIN_PASSWORD` |
| Database | `localhost:5432` | database and user `demo` / `DB_PASSWORD` |

> **Tip:** set `IGNITION_VERSION` in `develop/.env` to any 8.1 or 8.3 image tag, then rebuild with `up -d --build`. The projects, scripts and UDTs work on both. The default is an 8.3 release.

## 3. Make a change

1. Open the Designer from the gateway's home page and edit a view or script. The project folders are mounted live, so the change lands straight in `projects/*/src`.
2. Run the checks:

   ```sh
   cd projects
   uv sync
   uv run ruff format --check . && uv run ruff check .
   uv run basedpyright
   uv run poe compat
   uv run pytest
   ```

3. Commit. The sanitiser keeps the diff to what you actually changed.

## Next steps

- [Architecture](../architecture/): how the image, the chart and OpenTofu divide the work.
- [Development workflow](../workflow/): the edit, check and commit loop in more detail.
- [Cluster](../../components/cluster/): deploy the same image to Kubernetes.
