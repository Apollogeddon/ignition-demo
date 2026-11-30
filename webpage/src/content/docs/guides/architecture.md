---
title: Architecture
order: 2
description: How the gateway image, the Helm chart and OpenTofu divide the work.
---

The demo treats an Ignition deployment as code, and gives each setting exactly one owner. What it covers is never configured by hand in a deployed gateway, and nothing is managed from two places at once. Some things aren't covered yet, such as tag instances and security zones; [Practices](../best-practices/#not-covered-yet) lists them.

## Overview

```mermaid
flowchart LR
    Repo[Repository] -->|projects/| Image[Gateway image]
    Repo -->|cluster/| Tofu[OpenTofu]
    Tofu -->|helm| Chart[ignition-failover chart]
    Image --> Chart
    Chart --> Pair[Master + Backup gateways]
    Tofu -->|REST API| Pair
    Tofu --> DB[(PostgreSQL)]
    Pair --> DB
```

1. **The gateway image** bakes the projects from `projects/` into Ignition.
2. **OpenTofu** installs the [ignition-failover](https://apollogeddon.github.io/ignition-helm/) Helm chart, which runs that image as a redundant pair, plus the database.
3. **OpenTofu** then creates the running gateway's resources through its REST API with the [Ignition provider](https://apollogeddon.github.io/ignition-tofu/) (the `resources` module).

## Who owns what

| Owner | Owns |
| --- | --- |
| The gateway image | Project contents: views, scripts, named queries, UDT definitions |
| The Helm chart | Redundancy, the Gateway Network, certificates, Pod Security |
| OpenTofu (`resources`) | Gateway resources: database connections, alarm journals, providers, users |

Projects are deliberately **not** managed through the REST API. The image is their single source, so a gateway never drifts from the tag it runs.

## Why the projects live in the image

- **One source of truth.** The tag a gateway runs fully describes its projects; there is nothing to drift.
- **Redundancy.** Master and Backup run the same image, so once both run it they have the same projects. Redundancy sync can still copy the Master's projects to the Backup, so while a rolling upgrade has replaced only one of them, the two may differ: don't fail over mid-rollout. The nightly `e2e (convergence)` check watches a rollout for exactly this.
- **Rollback.** Rolling back is deploying the previous tag.

The flip side is that a deployed gateway's projects are read-only in practice: Designer edits there are lost on the next restart. Make changes against the [develop stack](../../components/develop/), where the project folders are mounted live, and commit them.

## Two-stage deployment

Each environment is applied in two stages, because the Ignition provider can only connect once the gateway is running:

| Stage | Providers | Creates |
| --- | --- | --- |
| `infra` | kubernetes, helm | The namespace, the database and the gateway |
| `config` | ignition | The gateway's configuration; it reads the database details from the `infra` state |

Both keep their state in a Secret in the cluster, locked by a Lease and encrypted with a passphrase, as it holds every password. See [Cluster](../../components/cluster/#1-state).

## Repository layout

| Path | What it holds |
| --- | --- |
| `projects/library/` | An inheritable project: shared scripts, styles, views and UDT definitions |
| `projects/project/` | The application project; inherits from `library` |
| `gateway/` | The gateway image: Ignition plus the projects |
| `cluster/modules/` | OpenTofu modules: `platform`, `gateway`, `resources` |
| `cluster/environments/` | One root module per environment (`k3s` is the reference) |
| `database/` | The application's schema and seed data |
| `develop/` | Docker Compose for local development, with the projects mounted live |
| `scripts/` | Repository tooling: the resource sanitiser (`sanitise.py`) and the git setup that enables it (`setup-git.sh`, `setup-git.ps1`); `generate-event-scripts.sh`, which builds 8.1's `data.bin` from the 8.3 event scripts (with `ignition/event_scripts.py`); `check-ignition-versions.sh`, which finds files still on an old Ignition release; `e2e-check.sh`, `perspective_check.py` and `restore-drill.sh`, the e2e pipeline's checks; `release-artifacts.sh`, a release's project zips and image digests; and their tests in `tests/` |
| `cli/`, `ignite/` | `ignite`, the CLI that makes a new project from this template and keeps its framework current; its manifest, starter project and per-project templates ([Start your own project](../../ignite/overview/)) |
| `webpage/` | This documentation site (Astro); its component pages mirror the folders' READMEs |
| `.github/` | The CI workflows (`.index.yml` calls one pipeline per job; [`WORKFLOWS.md`](https://github.com/apollogeddon/ignition-demo/blob/main/.github/WORKFLOWS.md) documents each), Dependabot, release-please and CODEOWNERS |
