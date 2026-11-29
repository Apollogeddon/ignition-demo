---
title: Keeping current in CI
order: 4
description: A scheduled job that checks a project's framework against the template, and one that proposes the update as a pull request.
---

`ignite sync --check` changes nothing and exits 1 when the template at the project's ref has framework changes the project doesn't, which makes it a scheduled check. Which changes count depends on the ref in `ignite.toml`:

- **A branch** (`main`, the default): every framework change on it, as it lands.
- **A tag** (`v2.2.0`): nothing, until you move the project to a newer one with `ignite sync --ref`. Check against `--ref main` to hear about new work anyway.

## A scheduled check

Add a workflow of your own, such as `.github/workflows/template.yml`. It isn't a framework file, so sync never changes it:

```yaml
name: template

on:
  schedule:
    - cron: "17 6 * * 1"   # Mondays
  workflow_dispatch:

permissions:
  contents: read

jobs:
  check:
    name: template / check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@v7
      - name: Check the framework against the template
        run: uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite sync --check
```

A failed run lists each file that would be updated, added or removed, and each one you've changed (`kept (changed)`), which sync would keep.

## Proposing the update

To have CI make the change rather than report it, run `ignite sync` and open a pull request with the result. The update usually changes `.github/workflows/`, and GitHub only lets a token with the `workflows` permission push those, which the default `GITHUB_TOKEN` doesn't have: use a GitHub App token or a fine-grained token with **Contents**, **Pull requests** and **Workflows** write, here as the `TEMPLATE_TOKEN` secret.

```yaml
  update:
    name: template / update
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          token: ${{ secrets.TEMPLATE_TOKEN }}
      - uses: astral-sh/setup-uv@v7
      - name: Sync the framework with the template
        run: uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite sync
      - name: Propose it
        env:
          GH_TOKEN: ${{ secrets.TEMPLATE_TOKEN }}
        run: |
          git add -A
          git diff --cached --quiet && exit 0
          git switch -c ignite/sync
          git -c user.name="ignite" -c user.email="ignite@users.noreply.github.com" commit -m "chore: sync the framework with the template"
          git push --force-with-lease origin ignite/sync
          gh pr create --fill --head ignite/sync || true
```

The pull request then runs the project's own CI, which checks the new framework against your projects before anyone merges it.

## The template's own CI

The template checks the other side: on every pull request, `ignite / starter` makes a project from the change with `ignite init` and runs that project's checks, so a template change that would break a new project fails before it merges ([Changing the template](../template/)).
