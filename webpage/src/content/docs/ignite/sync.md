---
title: How sync works
order: 3
description: What's the framework's and what's yours, how ignite tells a file you've changed from one you haven't, and how it adapts shared files to your project.
---

A project made with `ignite` is two things in one repository: the **framework**, which the template keeps improving, and **your system**, which is yours from the first commit. Sync only ever moves the framework forward, and only where you haven't taken a file over.

## What's whose

The template's `ignite/manifest.toml` puts every file in it in one class. The most specific path wins, so `projects/library/src/ignition` can be the framework's while `projects/library/src/udts/index.json` is yours.

| Class | Examples | In a project |
| --- | --- | --- |
| **managed** | `cluster/`, `develop/`, `gateway/`, `scripts/`, `.github/`, `.claude/`, the `projects/` tooling, the `library` project's scripts and styles | The framework's: written by `init`, kept current by `sync` |
| **seeded** | `projects/project/`, `database/init/`, `projects/pyproject.toml`, `scripts/e2e-check.d/` | Yours, from a starting point: written by `init`, never touched again |
| **example** | The Waterworks pages, scripts, named queries, UDTs, seed data and checks | Only with `init --example`, then yours like a seeded file |
| **excluded** | This documentation site, `cli/`, `ignite/`, the template's README, changelog and license | Never copied |

The starter, `ignite/starter`, fills the gaps the example leaves: one page, the gateway events, their tests and an empty schema. A file you add yourself isn't in the manifest at all, so sync never sees it.

## How sync decides

`ignite.toml`, in your project, records the template's source, ref and commit, and a SHA-256 of each framework file as ignite last wrote it. Sync compares three versions of each file: the one `ignite.toml` recorded, the one in your project, and the one in the template at the new ref.

| Your file | The template's | Sync |
| --- | --- | --- |
| As ignite wrote it | Changed | Updates it |
| As ignite wrote it | Removed | Removes it |
| Not there | New | Adds it |
| Changed by you | Anything | Keeps yours and reports it, every sync; `--force` takes the template's |
| Deleted by you | Still there | Leaves it deleted and reports it; `--force` adds it back |
| As ignite wrote it | Unchanged | Nothing to do |

Files are compared with LF line endings, so a Windows checkout doesn't read as a change. Taking a file over is a choice you can undo: delete your version and run `ignite sync --force`, or restore it with git, and sync manages it again.

## Project blocks

Three framework files list every Ignition project: the gateway image's `COPY` lines (`gateway/Dockerfile`), the build context's allow list (`.dockerignore`) and the develop stack's mounts (`develop/docker-compose.yml`). Each holds a marked block:

```dockerfile
# ignite: projects
COPY --chown=ignition:ignition projects/library/src/ assets/projects/library/
COPY --chown=ignition:ignition projects/project/src/ assets/projects/project/
# ignite: end
```

Sync rewrites each block from the `projects/*/src` folders it finds, so a project you add (`projects/<name>/src`) joins the image, the context and the stack. The block's lines aren't part of the file's hash: a new project doesn't make the file read as changed, and an update to the rest of the file still applies.

## Markdown for the template and for projects

The framework's Markdown (the agent instructions, the workflow guide, the READMEs) serves the template and every project at once. HTML comments, which no Markdown renderer shows, mark what's whose:

```md
<!-- ignite: template -->
Only in the template: dropped from projects.
<!-- ignite: end -->

<!-- ignite: example -->
About the Waterworks example: kept in a project made with --example.
<!-- ignite: end -->

<!-- ignite: project
A project's own version: uncommented there.
-->
```

So the template's `.claude/CLAUDE.md` tells an agent about `cli/` and the documentation site, and a project's tells it about `ignite.toml` and how to change a framework file. Sync hashes a file as it renders for your project, so the sections never read as a change.

## Ignition 8.1

A project made with `ignite init --no-81` is 8.3 only. The template lists the files only 8.1 needs under `[line."8.1"]` in its manifest, and marks the lines only 8.1 needs in shared files (the CI matrices, the Dockerfile, the develop stack, `projects/pyproject.toml`):

```yaml
        include:
          # ignite: 8.1 only
          - ignition: "8.1"
            group: ignition81
          # ignite: end 8.1
          - ignition: "8.3"
```

`ignite.toml` records the project's lines (`lines = ["8.3"]`), and sync renders every framework file the same way, so the 8.1 parts never come back. To add 8.1 later, set `lines = ["8.1", "8.3"]` and run `ignite sync`: the framework's 8.1 files and lines return. Your own files that differ (the starter's gateway events, `projects/pyproject.toml`) don't change; compare them with the template's.

## Your own end-to-end checks

The template's e2e checks cover what every project shares: the gateways, routing, TLS, the API, the database connection, metrics and backups. Add your application's own as a script in `scripts/e2e-check.d/`, a seeded folder, which `scripts/e2e-check.sh` sources with its `check`, `count` and `named_query_rows` helpers. The example's `scripts/e2e-check.d/waterworks.sh` shows how.
