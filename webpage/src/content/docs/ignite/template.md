---
title: Changing the template
order: 6
description: "For contributors to the template itself: placing a new file, the starter project, Markdown sections, and ignite's own checks."
---

Every change to this repository reaches projects through `ignite`, so a template change has one more question to answer than a change to a project: **whose is this file?**

## Placing a new file

`ignite/manifest.toml` must place every file git tracks, and the CLI's tests fail on one it doesn't. Add the new file's path, or a folder that holds it, to one class (the [classes](../sync/#whats-whose)):

```toml
[managed]
paths = [
  "scripts",          # the framework's: synced into every project
]

[seeded]
paths = [
  "scripts/e2e-check.d",   # the most specific path wins: each project's own
]
```

- **managed** if every project should get later fixes to it. Keep these generic: a managed file that names Waterworks shows up in every project.
- **seeded** if a project is expected to change it: its application, schema or settings.
- **example** if only Waterworks needs it. If the starter then needs a stand-in, so a project still passes its checks, add one under `ignite/starter` at the same path.
- **excluded** if it's the template's own: the site, `cli/`, `ignite/`, the changelog.

A file a project needs written per project, such as `CODEOWNERS`, goes in `ignite/templates` with a `[[template]]` entry: `__NAME__`, `__OWNER__` and `__REPOSITORY__` are replaced at `init`.

## Markdown that serves both

A managed Markdown file is read in the template and in every project. Wrap whatever is only true here in the [ignite sections](../sync/#markdown-for-the-template-and-for-projects): `template` for the site, `cli/` and the template's own checklists, `example` for Waterworks, and `project` for a project's version of the same advice. Each marker stands on a line of its own and wraps whole lines, inside a list as well, indented with it:

```md
- **docs:** `uv run pymarkdown scan -r --respect-gitignore -ae .md,.mdx -e "**/CHANGELOG.md" -e "webpage/**" .`.
  <!-- ignite: template -->
  - **website:** in `webpage/`, `npm run build`.
  <!-- ignite: end -->
```

Make a project and read what it gets:

```sh
uvx --from ./cli ignite init "$TMPDIR/starter" --source . --no-git
uvx --from ./cli ignite init "$TMPDIR/example" --source . --no-git --example
```

`--source .` uses this checkout as it is on disk, uncommitted changes included.

## Ignition 8.1's parts

A file only one choice needs goes under its tag in `ignite/manifest.toml` (`[line."8.1"]`, `[only.kubernetes]`), as well as in its class. An alternative to the template's own, like `--single-gateway`'s `redundancy = false`, goes in a commented-out `# ignite: <tag> instead` block, which a project with the tag gets uncommented ([How sync works](../sync/#choices)); the template stays the default project, so its CI keeps testing what most projects get. A test in `cli/tests` fails on a marker whose tag ignite doesn't know. A file only 8.1 needs goes under `[line."8.1"]` in `ignite/manifest.toml`, as well as in its class. Lines only 8.1 needs inside a shared file go between `# ignite: 8.1 only` and `# ignite: end 8.1`, indented with them. The wording keeps ruff from taking them for commented-out code. `ignite / starter (8.3 only)` makes a project with `--no-81` and runs its checks.

## A project folder line

A framework file that lists every Ignition project gets a `# ignite: projects` … `# ignite: end` block and a `[[block]]` entry with the line to write per project, `{name}` standing for the project's folder. Sync writes it from the project's `projects/*/src`, and leaves it out of the file's hash.

## ignite's own checks

On every pull request, and for a release, the `ignite` pipeline runs:

- **`ignite / test`**: ruff, and the CLI's tests against a copy of the checkout: the manifest places every file, `init` makes a starter and an example project, their Markdown has no template sections left, and `sync` updates, keeps, forces and reports as it should.
- **`ignite / starter`**: a starter project made with `uvx --from ./cli ignite init --source .`, then its own checks: the projects' for 8.3 and 8.1, the named queries, the scripts' and the gateway's tests, and its 8.1 event scripts regenerated and compared with the starter's `data.bin`.

Locally, in `cli/`:

```sh
uv run --group dev ruff check .
uv run --group dev pytest -q
```

## Releasing

Projects pin a ref, so a template release is what most of them sync to. A change that a project would need to act on, such as a renamed input, a new required secret, or a file moving between classes, goes in the release notes: sync moves the files, but only the release notes say why.
