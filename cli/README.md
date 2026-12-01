# ignite

Start an Ignition-as-code repository from the [Ignition template](https://github.com/apollogeddon/ignition-demo), and keep its framework current.

## Run it

There's nothing to install beyond [uv](https://docs.astral.sh/uv/) and git: uv fetches ignite from the template's repository and runs it in a throwaway environment.

```sh
uvx --from "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli" ignite init my-plant
```

Name a release to pin it: `git+https://github.com/apollogeddon/ignition-demo@v2.1.0#subdirectory=cli`. To keep `ignite` on your `PATH`, install it as a uv tool instead (`uv tool upgrade ignite` updates it):

```sh
uv tool install "git+https://github.com/apollogeddon/ignition-demo#subdirectory=cli"
```

## Commands

| Command | Does |
| --- | --- |
| `ignite init <folder>` | Makes a new project from the template: the framework (gateway image, cluster modules, workflows, scripts, agent harness) and a starter project. `--example` brings the Waterworks example instead of the starter; `--no-81` makes an 8.3-only project, `--deploy none` one with no production deployment yet, `--single-gateway` one gateway instead of a pair, `--external-database` one whose production database is a PostgreSQL server you run, and `--database sqlserver` or `mysql` one on that engine ([what each choice covers](https://apollogeddon.github.io/ignition-demo/docs/ignite/choices/)); `--owner` and `--repository` fill in `CODEOWNERS` and `SECURITY.md`; `--ref` picks the template's branch, tag or commit. |
| `ignite sync` | Updates the framework files to the template at `--ref` (default: the ref `ignite.toml` records). A framework file you haven't changed is updated; one you have changed is reported and left alone, unless `--force`. Your own files (your projects, schema, environments) are never touched. A project folder you add joins the Dockerfile, `.dockerignore` and develop stack. |
| `ignite sync --check` | Changes nothing, and exits 1 if the framework files are behind: for CI. |
| `ignite doctor` | Checks the tools a project needs for its choices (git, Docker, uv; OpenTofu and kubectl for Kubernetes; Node for the commit hooks), and the project's own setup, and prints what it was made for. |

## How it decides what's whose

The template's `ignite/manifest.toml` puts each of its files in one class: **managed** (the framework, kept current by sync), **seeded** (a starting point your project then owns), **example** (Waterworks only) or **excluded**. `ignite.toml`, in your project, records the template's commit and a hash of each framework file as ignite last wrote it, which is how sync tells a file you've changed from one you haven't.
