# Claude Code Instructions

General working rules (subagent routing, tool use, response style) live in the user-level `~/.claude/CLAUDE.md`. This file is project-specific.

## Reading the codebase

`cluster/`, `develop/`, `gateway/`, `scripts/` and the projects' scripts are small: read what you need directly. Use an `Explore` agent only for `node_modules` and `projects/.venv`. `settings.json` denies `Read` on secrets and noise: tfstate, real tfvars, `backend.hcl`, `develop/.env`, `.terraform/` and the lockfiles (`uv.lock`, `package-lock.json`, `.terraform.lock.hcl`). `.claude/hooks/guard.py` also blocks any other `*.tfvars`, `.env` or `backend.hcl`. Read the `.example` instead, and check a resolved version with `uv tree`, `npm ls <pkg>` or `tofu providers`.

<!-- ignite: template -->
`webpage/`, the documentation site, is a separate Astro package: use an `Explore` agent for it, and `settings.json` denies `Read` on its `dist/`.
<!-- ignite: end -->

A `PostToolUse` hook (`.claude/hooks/read_counter.py`) reminds you past 10 Read/Grep/Glob calls in a session.

## Quality Control

- A `PostToolUse` hook (`.claude/hooks/lint_on_edit.py`) runs on every file touched by `Edit`/`Write`: `tofu fmt` on `*.tf`/`*.tftest.hcl`, `ruff check --fix` + `ruff format` on `projects/**/*.py` (the projects' uv env), `shellcheck` on `*.sh`, `actionlint` on workflows, and `scripts/sanitise.py --check` on a project's `resource.json`. Errors it can't fix are returned to you: fix them before moving on. A `tofu`, `shellcheck` or `actionlint` not on PATH is skipped silently, so run its check yourself or say it wasn't run; the Python files need `uv`.
- A `SessionStart` hook (`.claude/hooks/session_start.py`) installs the git hooks (lefthook, through uv: `scripts/commit_check.py` on `commit-msg`, the checks on `pre-commit`) in a fresh clone. Without uv, it says so: keep subjects to 100 characters, as CI's `commits / lint` checks them.
- `/validate` runs every check below and reports per area. Before reporting a change complete, run the checks for each area it touches:
  - **cluster/develop:** `tofu fmt -check -recursive cluster develop`; `tofu validate` in each module and stage (`init -backend=false` first); `tofu test` in `cluster/modules/{platform,gateway,resources}` and `cluster/environments/k3s/infra`; `promtool check rules` and `test rules` on `cluster/modules/gateway/metrics` (Prometheus's image, as `infra.yml` runs it). `resources`, the config stages and `develop/config` need the Ignition provider mirror in `TF_CLI_CONFIG_FILE` (see `/validate`).
  - **scripts/gateway:** `scripts/check-ignition-versions.sh`, `uv run --no-project --with pytest pytest -q scripts/tests`, `database/tests` (the named queries against the schema; `DATABASE_URL` for the database run, see `database/README.md`), `bash scripts/tests/*_test.sh`, `bash gateway/tests/*_test.sh`, shellcheck on every `*.sh`, and `sanitise.py --check` on every `resource.json`.
  - **projects:** in `projects/`, `uv run poe lint`, `type`, `compat`, `test` and `sync-check`, for both the `ignition83` (default) and `ignition81` groups.
  - **ci:** `actionlint` on changed workflows.
  - **docs:** `uv run pymarkdown scan -r --respect-gitignore -ae .md,.mdx -e "**/CHANGELOG.md" -e "webpage/**" .` (PyMarkdown, configured in the root `pyproject.toml`); the site's pages have their own lint, under website.
  <!-- ignite: template -->
  - **website:** in `webpage/`, `npx @biomejs/biome ci .`, `npm run lint:md` (markdownlint-cli2 on its pages), `npm run type` and `npm run build`; axe in both themes when a style or component changed.
  - **ignite:** in `cli/`, `uv run --group dev ruff check .` and `uv run --group dev pytest -q`; for a change to `ignite/starter`, also a starter project's checks (see `.github/WORKFLOWS.md`, `ignite / starter`).
  <!-- ignite: end -->
  - **commits:** `uv run --no-project scripts/commit_check.py --from origin/main --to HEAD` (CI's `commits / lint` also checks the PR title).
- Run `/code-review` (medium+) on non-trivial diffs before considering them done; use `/simplify` as a cleanup pass afterward.

## Principles

1. **Everything covered is code:** a gateway is rebuilt from the repository, not configured by hand (Practices, Not covered yet, lists the gaps).
2. **One owner per setting:** the image, the chart or OpenTofu, never two.
3. **Immutable releases:** changing a gateway means shipping an image; rolling back means the previous tag.
4. **Checks before review:** formatted, linted, typed and tested before a person reads it.
5. **Safe by default:** no default passwords, no secrets in git, no infrastructure change without the user.

Before UI or script work in `projects/`, read `projects/README.md` (Design principles: the ISA-101 HMI look for operators, the web look for dashboards, Perspective and script rules; How views are built; Two looks; Script conventions) and `projects/library/README.md` (the shared modules, components and `Hmi/*` style classes).

## Architecture

Ignition 8.1 or 8.3 as code: one repository builds the gateway image, its configuration and its projects.

- **`gateway/`** is the image: `gateway/Dockerfile` (one `IGNITION_VERSION` build arg for both lines) bakes in `projects/*/src`, assets and the 8.1 seed (`seed/seed.json`). `api-token.sh` installs the 8.3 API key on start and restarts the gateway once. `gateway/base/<line>/Dockerfile` only pins each line's release for Dependabot.
- **`projects/`** is the Ignition projects (`library`, inherited by `project`) as the Designer writes them, plus their Python checks: forgepy's Jython setup, ruff, basedpyright against the `ignition-api-stubs` group per version, `poe compat` (vermin + `forgepy check-jython`) and pytest with `system.*` mocks in `conftest.py`. `scripts/sanitise.py` (a git filter, `scripts/setup-git.sh`) strips Designer noise from `resource.json`. The `project` project's gateway events seed an 8.1 gateway (`library.seed`) and import `library`'s UDT definitions on start.
<!-- ignite: example -->
- **The Waterworks example** is live data: the `process` gateway timer (`project.process`) runs a plant model on the UDT instances `[default]Assets/<area>/<asset>` every 5 seconds, and their history goes to the `demo` SQL historian (8.1 makes it per connection; 8.3 gets it from the `resources` module). Its own e2e checks are `scripts/e2e-check.d/waterworks.sh`.
<!-- ignite: end -->
- **`develop/`** is the compose stack: the gateway built from `gateway/Dockerfile` with the project folders mounted live, and Postgres. `develop/config` applies the cluster's `resources` module to it on 8.3.
<!-- ignite: kubernetes only -->
- **`cluster/`** is three modules, `platform` (namespace, Postgres, backups), `gateway` (the `ignition-failover` chart, its Secret, backups) and `resources` (gateway resources through the Ignition provider, 8.3), and the k3s environment's two stages: `infra` (platform + gateway) and then `config` (resources, reading `infra`'s state). Both use the kubernetes backend (a Secret plus Lease in `tofu-state`) with state and plans encrypted by `TF_VAR_state_passphrase`. `chart_path` installs a local, unreleased chart; a chart from 5.0, or a local one, takes the module's own Secret through `existingSecret`.
<!-- ignite: end kubernetes -->
<!-- ignite: compose only -->
- **`compose/`** is production on one Docker host: the released gateway image behind Caddy (TLS, HSTS), PostgreSQL (the `database` profile) or an external database, a `config` service that applies `compose/config` (the cluster's `resources` module) on 8.3, and nightly backups. Everything comes from `compose/.env`, which the user writes; `scripts/compose-check.sh` checks a running stack, and CI's `e2e (compose)` runs it.
<!-- ignite: end compose -->
<!-- ignite: no-deploy instead
- **`cluster/modules/resources`** is the gateway's resources (database connection, historian, alarm journal, user source) through the Ignition provider, which `develop/config` applies to the develop gateway on 8.3. There's no production deployment yet: `ignite init --deploy kubernetes` in a new folder shows what one adds.
-->
<!-- ignite: template -->
- **`cli/` and `ignite/`** are `ignite`, the CLI that makes a new project from this template (`ignite init`) and keeps its framework current (`ignite sync`), run with `uvx --from git+...#subdirectory=cli`. `ignite/manifest.toml` places every template file as managed (the framework, synced), seeded (the project's own after init), example (Waterworks) or excluded; `ignite/starter` is what a project gets instead of the example; `ignite/templates` the files it writes per project. The `# ignite: projects` blocks in the Dockerfile, `.dockerignore` and the develop compose file list `projects/*/src`, and ignite rewrites them. An application's own e2e checks go in `scripts/e2e-check.d/`.
- **`webpage/`** is the Astro docs site. `webpage/src/content/docs/components/*.md` mirror the component READMEs.
<!-- ignite: end -->
<!-- ignite: project
- **`ignite.toml`** records the Ignition template this repository was made from with `ignite`. The framework files (`cluster/`, `gateway/`, `scripts/`, `.github/`, `.claude/`, `library`'s scripts) come from it: `ignite sync` updates the ones you haven't changed. Change them here when you need to, and say so in the commit, as sync then keeps your version. An application's own e2e checks go in `scripts/e2e-check.d/`, beside `e2e-check.sh`.
-->
- **`.claude/decisions/`** records why the significant choices were made, and the alternatives ruled out. Read the relevant one before changing a pattern it covers, or proposing an alternative it rejects.
- **CI.** `.github/workflows/.index.yml` is the root workflow. Its `changes` job path-filters the checks, and each job calls one pipeline: forgepy's `library`/`version`/`patch`/`merge` at `@main` (and forgejs's `website`/`pages` for a documentation site in `webpage/`), plus the repository's own `scripts.yml`, `infra.yml`, `docker.yml` and `deploy.yml`. `deploy.yml` runs only on a manual run (or `DEPLOY_ON_PUSH`), and plans in the `k3s-plan` environment and applies the reviewed, encrypted plan in `k3s`. `.github/WORKFLOWS.md` documents every job.

## Change checklist

<!-- ignite: kubernetes only -->
- **A module or stage input:**
  1. `variables.tf` (with a `validation` where it has rules);
  2. the inputs table in `cluster/README.md`;
  3. a `run` in the module's `tests/*.tftest.hcl`;
  4. the k3s `infra`/`config` wiring, `k3s.example.tfvars`, and `develop/config` if it applies there.
- **A chart value:** the key must exist in the chart's `values.schema.json` for the pinned `chart_version` (and any `chart_path` chart). Every container needs `run_as_non_root`: kubernetes provider 3.5 sends an unset one as false, and restricted Pod Security rejects it.
<!-- ignite: end kubernetes -->
- **An Ignition version:** follow `/bump-ignition`; `scripts/check-ignition-versions.sh` lists every place still on the old release.
- **A `resource.json`:** keep it sanitised (`scripts/sanitise.py --fix`), and regenerate the 8.1 event scripts with `scripts/generate-event-scripts.sh` when a gateway event, timer or message handler changes.
- **A UDT** (`projects/library/src/udts`): on a running develop gateway, import the edited file (8.3: `POST /data/api/v1/tags/import`) before the project is scanned, as the update event exports the gateway's definitions back over the files.
- **A project script, named query, view, UDT or project:** start with `/new-script`, `/new-query`, `/new-view`, `/edit-udt` or `/new-project` (`uv run poe scaffold` lays the files out); a script from the Designer or another project goes through `/adopt-script`.
- **A style class or a library component:** add it to `projects/library/README.md`'s catalog (`uv run poe styles` checks it), with its web look under `Skin/Web` in the stylesheet if it differs.
- **A colour in a view or script:** a name from `library.skin` or the project's palette, never a literal that should change with the look: `var(--ui-line)` in a style, `{session.custom.palette.uiLine}` on a component's own colour property, `colour(name, skin)` in a script (`projects/README.md`, Two looks).
- **A project script:** Jython 2.7 rules (type comments, `.format()`, `from .code import *` in `__init__.py`, listed in `resource.json`), plus a test in `projects/<project>/tests`. A script inside a view (a transform, event or handler) is checked by `uv run poe views`; keep a transform to one call into a script module.
- **A workflow:** actionlint, the job table in `.github/WORKFLOWS.md`, and the `changes` filter in `.index.yml` if it adds paths.
- **A significant decision** (a pattern others will follow, something hard to reverse, or an alternative ruled out): a record in `.claude/decisions/`, from the template in its `README.md`.
<!-- ignite: template -->
- **Docs:** update the README, and its mirror under `webpage/src/content/docs/`, in the same change.
- **A new file in the template:** place it in `ignite/manifest.toml` (cli's tests fail on an unplaced file). A Waterworks-only file is `example`; if the starter then needs a stand-in, add it under `ignite/starter`, and check the starter with `uvx --from ./cli ignite init <tmp> --source .` and its checks. Markdown that ignite copies can hold `<!-- ignite: template -->`, `<!-- ignite: example -->` and `<!-- ignite: project ... -->` sections ([Start your own project](https://apollogeddon.github.io/ignition-demo/docs/ignite/overview/)).
<!-- ignite: end -->
<!-- ignite: project
- **Docs:** update the README of the folder you change in the same change.
- **A framework file** (one `ignite.toml` lists): prefer `ignite sync` to editing it; if you do edit it, sync reports it from then on and keeps your version.
-->

## Deployment rules

- Never run `tofu apply`/`destroy`, `state rm/mv/push`, `import`, `kubectl apply/delete`, `helm install/upgrade/uninstall` or `docker compose down -v` without the user asking for that run. `settings.json` asks for these anyway. `/deploy-develop` and `/deploy-k3s` stop before each one.
- State, plans, `terraform.tfvars`, `backend.hcl` and `develop/.env` hold secrets. Never read, print, commit or paste them. Pass passwords and keys as `TF_VAR_*` or in git-ignored files.
- Only the user can accept the Ignition EULA. Never set `accept_eula = true` in a committed file other than a test, and keep it commented out in `k3s.example.tfvars`; `guard.py` blocks it in example files. `develop/` and the smoke tests accept it for the local image only.

## Commits

A one-line, lowercase conventional subject, `type(scope): what, so why`, with the scope `cluster`, `develop`, `gateway`, `projects`, `ci` or `docs` (`deps` is Dependabot's). For example: `fix(cluster): set runAsNonRoot on every container, as kubernetes provider 3.5 sends it unset as false`. No body or trailers unless asked. Stage paths explicitly, never `git add -A`.
