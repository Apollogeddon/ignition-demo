---
title: "0009: Adopt by template, kept current by a sync CLI"
order: 9
description: New projects come from this template through ignite, which later syncs the framework files it owns.
---

**Status:** Accepted

## Context

A team adopting this repository copied it and then deleted the Waterworks example by hand. From then on every framework improvement (a pipeline, a module fix, a new check) had to be merged by hand, so copies fell behind and stopped getting the template's fixes.

## Decision

`ignite`, a Python CLI in `cli/`, makes and maintains projects:

- **`ignite init`** fetches the template at a ref and copies its files by `ignite/manifest.toml`, which puts every file in one class: **managed** (the framework), **seeded** (the project's own after init), **example** (Waterworks only) or **excluded**. Without `--example`, `ignite/starter` stands in for the example.
- **`ignite sync`** updates the managed files to a newer ref. `ignite.toml` records each managed file's hash as ignite last wrote it, so a file the project hasn't changed is updated, and one it has is kept and reported.
- **It runs with `uvx`** from this repository's `cli/` folder, and uses only Python's standard library: no install, nothing to publish.
- **The template generates what depends on a project's folders,** the `# ignite: projects` blocks, rather than copying them.

[ignite](../../ignite/overview/) documents the commands and how sync decides.

## Consequences

- **A new project passes every check from its first commit,** as CI makes a starter project from each pull request and runs its checks.
- **Framework fixes reach projects** with one command, and a project's own changes are never overwritten silently.
- **Every new file in the template must be classified,** which the CLI's tests enforce.
- **The framework and the example are separable,** which the e2e hook folder (`scripts/e2e-check.d`) made possible for the end-to-end checks.
- **A project that changes a managed file owns that change:** sync reports it on every run until it's reverted or forced.

## Alternatives considered

- **A GitHub template repository.** It makes a copy but can't update one.
- **A git subtree or submodule of the framework.** The framework's files are spread through the repository (workflows, the Dockerfile, the harness), which neither fits.
- **copier or cookiecutter.** They do templating and updates, but add a dependency and a template language for what a manifest and a hash per file do here.
- **A Go binary, like forgego.** No runtime needed, but a second toolchain in this repository; uv is already every adopter's prerequisite.
