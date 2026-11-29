---
title: Start your own project
order: 1.5
description: Make your own Ignition-as-code repository from this template with ignite, and keep its framework current.
---

`ignite` makes a new repository from this template: the framework (the gateway image, the cluster modules, the workflows, the scripts and the agent harness) and a starter project to build on. Later, it brings the framework up to newer releases of the template without touching your own work.

## What you need

[uv](https://docs.astral.sh/uv/) and git. Nothing else is installed: uv fetches `ignite` from this repository and runs it in a throwaway environment, with its own Python if you have none.

## Make a project

```sh
uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite init my-plant \
  --owner my-org/ignition-team --repository my-org/my-plant
```

| Option | Does |
| --- | --- |
| `--example` | Brings the Waterworks example (the live plant model, its pages, database and checks) instead of the starter |
| `--owner` | Who reviews every change, for `.github/CODEOWNERS` |
| `--repository` | The GitHub repository it will live in, for `.github/SECURITY.md` |
| `--name` | The system's name, for the README (default: the folder's name) |
| `--ref` | The template's branch, tag or commit (default: `main`). Pin a release for repeatable projects |

The **starter** has the two projects the framework expects: `library`, the shared project with the framework's scripts and styles, and `project`, the application, with one page, its gateway events and their tests. Every check the template runs passes on it, so CI is green from the first commit. Then:

```sh
cd my-plant
scripts/setup-git.sh       # the resource sanitiser (setup-git.ps1 on Windows)
npm ci                     # the commit hooks
cp develop/.env.example develop/.env    # then set its passwords
docker compose -f develop/docker-compose.yml up -d --build
```

`ignite doctor` checks the tools the project needs, and its setup.

To keep `ignite` on your `PATH` instead, install it as a uv tool, and update it with `uv tool upgrade ignite`:

```sh
uv tool install "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli"
```

## Keep it current

```sh
ignite sync                # to the ref ignite.toml records
ignite sync --ref v2.2.0   # to a release
```

Sync updates the **framework files** to the template at that ref, file by file:

- A framework file **you haven't changed** is updated, added if it's new, or removed if the template dropped it.
- A framework file **you've changed** is reported and left as you made it. `--force` replaces it with the template's.
- A framework file **you've deleted** stays deleted.
- **Your own files** (your projects' pages and scripts, your schema, your environments' settings) are never touched.

A project folder you add, `projects/<name>/src`, is added to the gateway image, the build context and the develop stack too.

`ignite sync --check` changes nothing and exits 1 when the framework is behind the template, for a scheduled CI job.

## What's whose

The template's `ignite/manifest.toml` puts every file in one class:

| Class | Examples | After `init` |
| --- | --- | --- |
| **managed** | `cluster/`, `gateway/`, `scripts/`, `.github/workflows/`, `.claude/`, the `library` project's scripts | The framework's: `sync` keeps it current |
| **seeded** | `projects/project/`, `database/init/`, `projects/pyproject.toml` | Yours, from a starting point |
| **example** | The Waterworks pages, scripts, data and checks | Only with `--example` |
| **excluded** | This documentation site, the template's changelog | Never copied |

`ignite.toml`, in your project, records the template's source, ref and commit, and a hash of each framework file as `ignite` last wrote it: that's how sync tells a file you've changed from one you haven't. Commit it.

## Your own end-to-end checks

The template's e2e checks cover what every project shares: the gateways, routing, TLS, the API, the database connection, metrics and backups. Add your application's own as a script in `scripts/e2e-check.d/`, which the e2e checks source with their `check`, `count` and `named_query_rows` helpers. The Waterworks example's `scripts/e2e-check.d/waterworks.sh` shows how.
