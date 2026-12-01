---
title: Commands
order: 3
description: ignite's commands, their options, what they print and their exit codes.
---

```sh
uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite <command> [options]
```

`ignite --help`, and `--help` after each command, list the options, what a project assumes, and examples. Pin the template's release in the URL (`...ignition-demo@v2.2.0#subdirectory=cli`) to run that release's `ignite`. Installed with `uv tool install`, it's just `ignite <command>`.

## ignite init

Makes a new project in a folder: the template's framework files, then the starter project or the example, then the files written for this project.

```sh
ignite init my-plant --owner my-org/ignition-team --repository my-org/my-plant
```

| Option | Does |
| --- | --- |
| `path` | The folder to make it in: new, or empty |
| `--name` | The system's name, for the README (default: the folder's name) |
| `--example` | The Waterworks example (the live plant model, its pages, database and checks) instead of the starter |
| `--no-81` | 8.3 only: leaves out 8.1's seed, event scripts, configuration adapter, API stubs and CI jobs, and their lines in shared files. `ignite.toml` records it (`lines`), and sync keeps them out. Not with `--example` |
| `--deploy` | Where production runs: `kubernetes` (the default: `cluster/`, the e2e and deploy pipelines), `compose` for one Docker host (`compose/`, with `--single-gateway`), or `none` for the develop stack only, for now ([What a project is made for](../choices/)) |
| `--single-gateway` | One gateway instead of a redundant Master/Backup pair: `redundancy = false` in the example tfvars, a one-gateway e2e check, and no convergence test |
| `--external-database` | Production uses a PostgreSQL server you run instead of the stack's own: `external_database` in the example tfvars; apply its schema with `scripts/db-init.sh` |
| `--database postgres\|sqlserver\|mysql` | The database engine (default `postgres`). SQL Server and MySQL run in the develop stack, and are external in production; not with `--example` ([SQL Server or MySQL](../choices/#sql-server-or-mysql)) |
| `--owner` | The GitHub user or `org/team` that reviews every change, for `.github/CODEOWNERS` (default: a placeholder) |
| `--repository` | The GitHub repository it will live in, as `owner/name`, for `.github/SECURITY.md` |
| `--ref` | The template's branch, tag or commit (default: `main`). `ignite.toml` records it, and `sync` follows it |
| `--source` | The template: a git URL (default: this repository), or a local checkout, as it is on disk |
| `--force` | Write into a folder that isn't empty |
| `--no-git` | Don't run `git init -b main` |

It writes:

- every framework and seeded file, with its Markdown's [ignite sections](../sync/#markdown-for-the-template-and-for-projects) resolved;
- the starter, or with `--example` the example's files;
- for its choices: none of the files `ignite/manifest.toml` lists for a choice it didn't make (`[line."8.1"]`, `[only.kubernetes]`), none of the blocks marked `# ignite: <choice> only` for one, and the alternatives marked `# ignite: <choice> instead` for the ones it did ([How sync works](../sync/#choices));
- `README.md`, `.github/CODEOWNERS`, `.github/SECURITY.md` and the release-please files from the template's `ignite/templates`, with the name, owner and repository;
- the [project blocks](../sync/#project-blocks), listing the projects it made;
- `ignite.toml`: the template's source, ref and commit, the project's choices, and a hash of every framework file.

It refuses a template whose manifest doesn't place every file, so a template change can't ship a file nobody decided about.

## ignite sync

Brings the framework files up to the template at a ref, file by file. Run it in the project, or point `--path` at one.

```sh
ignite sync                # to the ref ignite.toml records
ignite sync --ref v2.2.0   # to a release, which ignite.toml then records
ignite sync --check        # change nothing: exit 1 if the framework is behind
```

| Option | Does |
| --- | --- |
| `--ref` | The template's branch, tag or commit (default: the one `ignite.toml` records) |
| `--source` | The template, if not the one `ignite.toml` records |
| `--check` | Change nothing. Print what would change, and exit 1 if anything would |
| `--force` | Also replace framework files you've changed with the template's |
| `--path` | The project (default: the current folder) |

Each file it touches gets one line:

```text
updated           scripts/e2e-check.sh
added             cluster/modules/gateway/metrics/rules.yml
removed           scripts/old-helper.sh
kept (changed)    gateway/Dockerfile: you've changed it; --force replaces it with the template's
kept (deleted)    .github/workflows/e2e.yml: you've deleted it; it stays deleted
Synced with the template at 4ccba4f05b0a: 1 updated, 1 added, 1 removed, 1 kept as you changed them
```

Review the result with `git diff` and commit it with `ignite.toml`, which now records the new commit.

## ignite doctor

Checks the tools a project needs, and the project's own setup. It changes nothing.

| Tool | Needed for | Required |
| --- | --- | --- |
| `git` | Version control, and fetching the template | Yes |
| `docker` | The develop stack and the gateway image | Yes |
| `uv` | The projects' checks and the scripts | Yes |
| `node` | The commit hooks (`npm ci`) | No |
| `tofu` | Deploying to Kubernetes, and `develop/config` on 8.3 | No |
| `kubectl` | Working with a cluster | No |

OpenTofu and kubectl become required in a project made for Kubernetes. In a project, it also notes the template it was made from, what it was made for (its choices, each with a link to its docs), and whether the commit hooks and the resource sanitiser are installed and Docker's daemon is running.

## Exit codes

| Code | Means |
| --- | --- |
| `0` | Done; for `sync --check`, up to date; for `doctor`, every required tool found |
| `1` | `sync --check`: the framework is behind the template. `doctor`: a required tool is missing |
| `2` | A problem to fix first, printed as `ignite: ...`: a folder that isn't empty, no `ignite.toml`, a template ref git can't fetch, or a manifest that doesn't place a file |
