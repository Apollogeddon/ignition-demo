# __NAME__

Ignition as code, made with [`ignite`](https://apollogeddon.github.io/ignition-demo/docs/ignite/overview/) from the Ignition template: the gateway image, its configuration and its projects all come from this repository.

## Start

```sh
scripts/setup-git.sh    # once per clone: the resource sanitiser (setup-git.ps1 on Windows)
npm ci                  # once per clone: the commit hooks
cp develop/.env.example develop/.env    # then set its passwords
docker compose -f develop/docker-compose.yml up -d --build
```

The gateway is at <http://localhost:8088>. Edit the projects in the Designer or in `projects/*/src`, and check them in `projects/`:

```sh
uv run poe lint && uv run poe type && uv run poe test
```

## Stay current

The framework files (the gateway image, the cluster modules, the workflows, the scripts and the agent harness) come from the template. `ignite sync` brings them up to a newer release, leaving your own files and any framework file you've changed alone:

```sh
uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite sync
```

`ignite.toml` records the template's version and the framework files as ignite last wrote them. The template's documentation covers the [architecture](https://apollogeddon.github.io/ignition-demo/docs/guides/architecture/), [best practices](https://apollogeddon.github.io/ignition-demo/docs/guides/best-practices/) and [deploying to Kubernetes](https://apollogeddon.github.io/ignition-demo/docs/components/cluster/).
