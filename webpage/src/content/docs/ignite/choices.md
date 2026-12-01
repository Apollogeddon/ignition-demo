---
title: What a project is made for
order: 2
description: What a new project gets out of the box, the choices ignite init offers, what you change by editing afterwards, and what the template doesn't support.
---

A project made with `ignite init` is the template's framework and your Ignition projects. Out of the box it's one opinionated stack. This page says which parts of it you choose at `init`, which you change by editing a file afterwards, and which the template doesn't cover, so you can tell whether it fits before you start.

## Is it for you?

| Your site | Fit | How |
| --- | --- | --- |
| Perspective on 8.1, 8.3 or both, kept in git and reviewed | Yes | The default |
| A redundant pair on Kubernetes (k3s, EKS, AKS, GKE) | Yes | The default; another distribution needs [three settings](../../components/cluster/#another-kubernetes-distribution) |
| One gateway on one server, no cluster | Yes | `--deploy compose --single-gateway` |
| Not sure where production goes yet | Yes | `--deploy none`, and add it later with `ignite sync` |
| A database you already run, or a managed one | Yes | `--external-database` |
| Vision clients, or scale-out frontend and backend gateways | Partly | Builds and runs, but the checks and scaffolds are Perspective's, and scale-out is a [guide](../../guides/scaling-out/), not a choice |
| CI other than GitHub Actions, or an air-gapped site | No | See [Not supported](#not-supported) |

## Out of the box

`ignite init my-plant` makes a project for:

- **Ignition 8.1 and 8.3:** one gateway image built for each line, with checks against both lines' scripting API.
- **Production on Kubernetes** (or on one Docker host, with `--deploy compose`): OpenTofu stages in `cluster/` deploy a redundant Master/Backup pair with the [ignition-failover](https://github.com/apollogeddon/ignition-helm) chart, PostgreSQL, nightly backups and gateway metrics. A GitHub Actions pipeline plans the deployment, and a reviewer approves it.
- **A develop stack:** Docker Compose runs a gateway with your projects mounted live, and PostgreSQL.
- **Perspective projects:** a `library` project that the application project inherits from, with tested scripts, named queries, a design system in two looks (HMI and web), and agent guidance.
- **GitHub:** Actions for CI and releases, Dependabot, CODEOWNERS.

## Choices at init

| Choice | Flag | Default | What changes |
| --- | --- | --- | --- |
| Ignition lines | `--no-81` | 8.1 and 8.3 | 8.3 only: no 8.1 seed, event scripts, adapter, API stubs or CI jobs |
| Where production runs | `--deploy kubernetes\|compose\|none` | `kubernetes` | `compose`: one Docker host (see below); `none`: no production deployment yet |
| Gateways | `--single-gateway` | a redundant pair | One gateway: `redundancy = false` in the example tfvars, a one-gateway e2e check, and no convergence test |
| The database | `--external-database` | PostgreSQL run by the stack | A PostgreSQL server you run, such as a managed one: `external_database` in the example tfvars (see below) |
| The database engine | `--database postgres\|sqlserver\|mysql` | `postgres` | SQL Server or MySQL: external in production, run by the develop stack (see below); not with `--example` |
| Example | `--example` | the starter | The Waterworks example instead of the starter (not with `--no-81`) |

`ignite.toml` records the choices, and `ignite sync` keeps every framework file to them. `ignite doctor` prints them, with a link to the docs for each. The CLI's own help says the same: `ignite init --help`.

### One Docker host

`--deploy compose` (with `--single-gateway`) is for a site that runs one gateway on one Docker host, without a Kubernetes cluster. `compose/` runs:

- the released gateway image behind Caddy, which terminates TLS with a Let's Encrypt certificate or its own CA, redirects HTTP and sends HSTS;
- PostgreSQL, or an external database with `--external-database` (or `--database`);
- a `config` service that applies the same `resources` module as Kubernetes;
- nightly gateway and database backups.

Everything comes from `compose/.env`, which you write on the host. CI's `e2e (compose)` brings the stack up and checks it as a user would. The project has no `cluster/environments` or Kubernetes pipelines. The [Compose docs](../../components/compose/) cover starting, upgrading and backups. For a redundant pair, use Kubernetes, even a single-node k3s.

### No production yet

`--deploy none` is for a project that runs on the develop stack until you decide where production goes. It leaves out the Kubernetes stages (`cluster/environments`), the `platform` and `gateway` modules, the e2e and deploy workflows and the `/deploy-k3s` skill. It keeps the `resources` module, which `develop/config` applies to the develop gateway on 8.3. CI's `infra` job checks whichever modules are there. To add Kubernetes later, set `deploy = "kubernetes"` in `ignite.toml` and run `ignite sync`: the framework's files come back.

### One gateway

`--single-gateway` sets `redundancy = false` in `k3s.example.tfvars`, and the e2e pipeline deploys and checks one gateway. The convergence test, which only a pair needs, isn't included. The [cluster docs](../../components/cluster/#one-gateway) cover what changes in the deployment.

### An external database

`--external-database` is for a production database you already run or buy as a service. The infra stage's `external_database` points the gateway at it, and the platform module then runs no database or `pg_dump` backup of its own. Apply the schema to it once, with `scripts/db-init.sh`. The develop stack still runs its own PostgreSQL. The [cluster docs](../../components/cluster/#an-external-database) have the details. A project made without the flag can set `external_database` later all the same: the flag only writes the example.

### SQL Server or MySQL

`--database sqlserver` or `--database mysql` makes a project on that engine, and makes production's database external, as production runs only PostgreSQL itself:

- **Develop** runs the engine: MySQL 8.4, or SQL Server 2022's Developer edition. Read its licence terms, and accept them yourself with `MSSQL_ACCEPT_EULA=Y` in `develop/.env`.
- **The gateway** connects with Ignition's own drivers: SQL Server's, and MySQL's through the MariaDB driver Ignition bundles. On 8.3 the `resources` module's `engine` picks it; on 8.1 the seed's `GATEWAY_DB_DEMO_DRIVER`.
- **Production** uses `external_database` with `engine` in the example tfvars, or `DB_ENGINE` in `compose/.env`. `scripts/db-init.sh` applies the schema to it, from a `sqlserver://` or `mysql://` URL.
- **The schema and named queries are yours** to write in that engine's SQL: the starter's `database/init` is empty. CI's named-query tests check each query's parameters against its `resource.json`, without a database, and the e2e checks have no database queries of their own.

The Waterworks example's schema, seed data and named queries are PostgreSQL's, so `--example` needs PostgreSQL.

## Changed by editing, after init

These are settings in files you own or copy, rather than choices `init` makes:

| To | Edit |
| --- | --- |
| Pin an Ignition patch release | `gateway/base/<line>/Dockerfile`, with `/bump-ignition` |
| Use another Kubernetes distribution (EKS, AKS, GKE) | `storage_class`, `ingress_class` and `ingress_namespace` in the infra stage's tfvars: see [Another Kubernetes distribution](../../components/cluster/#another-kubernetes-distribution) |
| Keep OpenTofu's state elsewhere | `backend.hcl`: the stages use the kubernetes backend, and any other backend works |
| Add more environments | Staging and prod on the same stages ([cluster docs](../../components/cluster/), Several environments) |
| Add Ignition projects | `uv run poe scaffold project <name>`, or `/new-project` |
| Change the look | `custom.skin` in the project's session properties: `hmi` or `web` |
| Import projects from a gateway | `/adopt-script` and `uv run poe adopt --baseline` |

## Not supported

The template doesn't cover these. Each would need its own version of several framework files.

| Not supported | Why, and what to do instead |
| --- | --- |
| A database other than PostgreSQL, SQL Server or MySQL | The `resources` module, `scripts/db-init.sh` and the develop stack know those three; Oracle or MariaDB would need each of them extended |
| SQL Server or MySQL run by the production stack | Production runs only PostgreSQL itself: on those engines it's external, and its backups are its owner's |
| Vision projects | The checks, scaffolds and docs are Perspective's. A Vision project kept in `projects/` still builds into the image. |
| Scale-out (frontend and backend gateways) | One gateway, or one pair, per environment. [Scaling out](../../guides/scaling-out/) shows how to change the template for it. |
| CI other than GitHub Actions | The workflows call forgepy's and forgejs's reusable pipelines on GitHub |
| Air-gapped sites | `--source` takes a local checkout of the template, but the images, packages and the OpenTofu provider mirror would need mirroring too |
| Windows as the developer machine | Untested: the scripts are bash, and `scripts/setup-git.ps1` is the only PowerShell |
