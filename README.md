<br />
<div align="center">
  <a href="https://apollogeddon.github.io/ignition-demo">
    <img src="webpage/public/favicon.png" alt="Logo" width="100" height="100">
  </a>
  <h3 align="center">Ignition Demo Stack</h3>
  <p align="center">
    A template for running Ignition as code: the gateway image, its configuration and its projects all come from one repository.
    <br />
    <a href="https://apollogeddon.github.io/ignition-demo"><strong>Read the docs</strong></a>
    <br />
    <br />
    <a href="https://apollogeddon.github.io/ignition-demo/docs/guides/getting-started/">Getting started</a>
    &middot;
    <a href="https://apollogeddon.github.io/ignition-demo/docs/guides/architecture/">Architecture</a>
    &middot;
    <a href="https://apollogeddon.github.io/ignition-demo/docs/guides/workflow/">Development workflow</a>
    &middot;
    <a href="https://apollogeddon.github.io/ignition-demo/docs/guides/best-practices/">Practices</a>
  </p>
</div>

## Overview

Ignition Demo Stack is a template for teams building Perspective applications on Ignition 8.3 and deploying them to Kubernetes; 8.1 is supported for migration, with fewer features. The gateway, its configuration and its projects all come from this repository, so every environment is built the same way. It brings together the [Ignition Helm charts](https://github.com/apollogeddon/ignition-helm) and the [Ignition Terraform provider](https://github.com/apollogeddon/ignition-tofu).

The [practices](https://apollogeddon.github.io/ignition-demo/docs/guides/best-practices/) guide lists the practices this template follows, where each lives and what isn't covered yet, and the decision records in `.claude/decisions/` explain the larger choices.

## Features

- **Projects as code.** Each Ignition project lives in `projects/` as the files the Designer writes. A git filter strips the Designer's noise (timestamps, actors, signatures) so diffs show only real changes.
- **Tested scripts.** Project scripts are formatted, linted, type-checked, checked for Jython 2.7 compatibility and unit tested under Python against the Ignition API stubs, for both 8.1 and 8.3.
- **Immutable gateway image.** `gateway/` bakes the projects into the image, so shipping a project means shipping a new image tag, and both gateways in a redundant pair run the same code.
- **Platform as code.** `cluster/` uses OpenTofu to install the `ignition-failover` Helm chart with redundancy, TLS and active routing, plus its database.
- **Gateway resources as code.** On 8.3, `cluster/`'s `resources` module creates the running gateway's resources through its REST API with the Ignition provider: database connections, alarm journals, user sources and more. On 8.1, the gateway seeds the same resources itself on start.
- **One owner per setting.** The image, the chart and OpenTofu each own a distinct set of settings, so nothing is managed from two places.

## Requirements

- Docker or Podman with Compose, for the local develop stack
- [uv](https://docs.astral.sh/uv/), for the script checks and the resource sanitiser
- Node.js and npm, for the commit hooks
- OpenTofu and a Kubernetes cluster, to deploy

## Setup

Once per clone, enable the resource sanitiser and install the commit hooks:

```sh
scripts/setup-git.sh    # setup-git.ps1 on Windows
npm ci
```

`npm ci` installs lefthook, which lints staged Python scripts and shell scripts and checks that commit messages follow Conventional Commits. It also installs `@apollogeddon/forgejs` from GitHub Packages, which needs a GitHub token with `read:packages` in your user `~/.npmrc`:

```sh
npm config set "//npm.pkg.github.com/:_authToken" "<token>"
```

## Start your own

`ignite` makes your own repository from this template, with the framework and a starter project, and later keeps the framework current with `ignite sync`. You need [uv](https://docs.astral.sh/uv/) and git:

```sh
uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite init my-plant
```

See [Start your own project](https://apollogeddon.github.io/ignition-demo/docs/ignite/overview/).

## Quick start

Run a gateway and database locally, with the projects mounted live:

```sh
cp develop/.env.example develop/.env    # then set the passwords
docker compose -f develop/docker-compose.yml up -d --build
```

The gateway is then at <http://localhost:8088>. See [`develop/`](develop/README.md) for the settings and the edit loop.

Run the script checks:

```sh
cd projects
uv sync
uv run ruff format --check . && uv run ruff check .
uv run basedpyright
uv run poe compat
uv run pytest
```

See [`projects/`](projects/README.md) for the script conventions and every task.

## Gateway images

CI publishes the gateway image to `ghcr.io/apollogeddon/ignition-gateway` for Ignition 8.1 and 8.3. Every tag starts with the Ignition version:

| Tag | Published |
| --- | --- |
| `<ignition version>-main` | On every push to `main` |
| `<ignition version>-sha-<commit>` | On every push to `main`, for the full commit SHA |
| `<ignition version>-<release version>` | For each release |

Each image carries an SPDX SBOM and SLSA provenance, which `docker buildx imagetools inspect <image> --format '{{ json .SBOM }}'` (or `.Provenance`) shows.

## Release artifacts

Each [GitHub release](https://github.com/Apollogeddon/ignition-demo/releases) carries, beside its images:

| File | Contents |
| --- | --- |
| `ignition-library-<version>.zip`, `ignition-project-<version>.zip` | Each Ignition project as of the release, for a gateway's project import (import `library` first, as `project` inherits from it) |
| `images-<version>.txt` | The release's gateway images, pinned by digest |
| `SHA256SUMS` | Checksums of the files above: `sha256sum -c SHA256SUMS` |

The projects are the same files the release's images run.

## Deploy

Each environment is applied in two stages, with their state encrypted in a Secret in the cluster: `infra` (the platform and the gateway), then `config` (the gateway's configuration). On 8.3 both are required, as `config` creates the database connection the project's named queries use. See [`cluster/`](cluster/README.md) for the k3s reference environment. CI's `e2e` pipeline deploys both to a throwaway k3d cluster and checks the result ([`.github/WORKFLOWS.md`](.github/WORKFLOWS.md#e2e)).

## Repository layout

| Path | Contents |
| --- | --- |
| `projects/library/` | An inheritable project: shared scripts, styles, views and UDT definitions |
| `projects/project/` | The application project; inherits from `library` |
| `gateway/` | The gateway image: Ignition plus the projects |
| `database/` | The demo database's schema and seed data |
| `cluster/modules/` | OpenTofu modules: `platform`, `gateway`, `resources` |
| `cluster/environments/` | One root module per environment (`k3s` is the reference) |
| `develop/` | Docker Compose for local development, with the projects mounted live |
| `scripts/` | Repository tooling: the resource sanitiser, git setup, the 8.1 event script generator and the e2e pipeline's deployment checks |
| `webpage/` | The documentation site (Astro) |

## Who owns what

| Owner | Owns |
| --- | --- |
| The gateway image | Project contents: views, scripts, named queries, UDT definitions |
| The Helm chart | Redundancy, the Gateway Network, certificates, Pod Security |
| OpenTofu (`resources`) | Gateway resources: connections, providers, users, alarming |

Projects are deliberately not managed through the REST API. The image is their single source, so a gateway never drifts from the tag it runs.

## Documentation

The [documentation site](https://apollogeddon.github.io/ignition-demo) covers the architecture, the development workflow and each component in detail. CI and release automation are described in [`.github/WORKFLOWS.md`](.github/WORKFLOWS.md), and security reporting in [`.github/SECURITY.md`](.github/SECURITY.md).

## Contributing

Pull requests are welcome. Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat: ...`, `fix(webpage): ...`), which the commit hook checks; releases and `CHANGELOG.md` are generated from them.

## License

Released under the [MIT License](LICENSE).

Ignition is a trademark of Inductive Automation. This project is not affiliated with or endorsed by Inductive Automation.
