---
title: Start your own project
order: 1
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

`--example` brings the Waterworks example (the live plant model, its pages, database and checks) instead of the starter; [Commands](../commands/) lists every option.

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

Sync updates the **framework files** you haven't changed, keeps the ones you have and reports them, and never touches your own files. [How sync works](../sync/) covers what's whose and how sync decides; [Keeping current in CI](../ci/) checks for a newer template on a schedule.

## Next

- [Commands](../commands/): every option, what sync prints, and the exit codes.
- [How sync works](../sync/): what's the framework's and what's yours, and how sync decides.
- [Keeping current in CI](../ci/): a scheduled check for a newer template.
- [Changing the template](../template/): for contributors to the template itself.
