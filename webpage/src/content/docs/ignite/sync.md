---
title: How sync works
order: 4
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

## Choices

A project is made for its `ignite init` choices ([What a project is made for](../choices/)), and `ignite.toml` records them:

```toml
[project]
lines = ["8.3"]
deploy = "kubernetes"
gateways = 1
```

Each choice gives the project tags: its Ignition lines (`8.1`, `8.3`), where production runs (`kubernetes`, or `no-deploy`), and `pair` or `single`. The template marks what a tag needs in three ways, and sync renders every framework file for the project's tags, so what a choice left out never comes back:

- **Paths:** the manifest lists the files only a tag needs, under `[line."8.1"]` and `[only.kubernetes]`. A project without the tag doesn't get them.
- **Blocks only a tag needs,** in a shared file, in its own comment syntax (HTML comments in Markdown). `kubernetes+pair` needs both:

  ```yaml
          include:
            # ignite: 8.1 only
            - ignition: "8.1"
              group: ignition81
            # ignite: end 8.1
            - ignition: "8.3"
  ```

- **Alternatives** to the template's own, commented out in the template, which runs the defaults. A project with the tag gets them uncommented:

  ```hcl
  # ignite: single instead
  # redundancy = false
  # ignite: end single
  ```

To change a choice later, edit it in `ignite.toml` and run `ignite sync`: the framework's files and blocks for it come back or go. Your own files that differ (the starter's gateway events, `projects/pyproject.toml`) don't change; compare them with the template's.

## Your own end-to-end checks

The template's e2e checks cover what every project shares: the gateways, routing, TLS, the API, the database connection, metrics and backups. Add your application's own as a script in `scripts/e2e-check.d/`, a seeded folder, which `scripts/e2e-check.sh` sources with its `check`, `count` and `named_query_rows` helpers. The example's `scripts/e2e-check.d/waterworks.sh` shows how.
