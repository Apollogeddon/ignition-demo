---
title: Development workflow
order: 3
description: The edit, check, commit and ship loop.
---

Every change follows the same path: edit against a local gateway, check the scripts outside it, commit a clean diff, and ship a new image tag.

```mermaid
flowchart LR
    Edit[Edit in the Designer] --> Check[ruff, basedpyright, pytest]
    Check --> Commit[Commit]
    Commit --> CI[CI builds the image]
    CI --> Deploy[Deploy the new tag]
```

## 1. Edit

Start the [develop stack](../../components/develop/) and edit in the Designer. The gateway rescans the project folders every 10 seconds, so you can also edit files in an editor and see them in the gateway.

## 2. Check

Gateway scripts run on Jython 2.7, but the checks run them under Python with the [Ignition API stubs](https://pypi.org/project/ignition-api-stubs/):

```sh
cd projects
uv sync
uv run ruff format --check . && uv run ruff check .
uv run basedpyright
uv run poe compat
uv run pytest
```

`poe compat` checks that the scripts stay valid Jython 2.7, which the Python checks can't tell you.

`conftest.py` registers mocks for the `system.*` modules, so scripts import under pytest exactly as they do in the gateway. See [Projects](../../components/projects/#script-conventions) for the conventions that make this work.

## 3. Commit

The resource sanitiser runs as a git filter (enabled once with `scripts/setup-git.sh`). It rewrites the fields the Designer changes on every save, so a commit only shows what actually changed.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat: ...`, `fix(webpage): ...`). Running `uv run lefthook install` at the repository root installs the lefthook hooks: one checks commit messages (`scripts/commit_check.py`), and the pre-commit hooks run ruff on staged Python files, the Jython compatibility check when a script changes, `projects-sync-check` (`uv run poe sync-check`, which fails if forgepy's managed configs in `projects/.forgepy/` are out of date), and shellcheck on staged shell scripts.

## 4. Ship

CI runs on every pull request and every push to `main`, nightly, weekly and on a manual run. Each job on the run page reads `<pipeline> / <stage>`, and on a pull request each pipeline but the website's runs only when its own files changed:

| Pipeline | What it does |
| --- | --- |
| `library (8.1)`, `library (8.3)` | forgepy's `library.yml`, once per Ignition API: ruff format and lint, basedpyright, the Jython 2.7 compatibility check and the forgepy config drift check (`lint`), OSV-Scanner (`scan`) and pytest (`test`) |
| `scripts` | shellcheck, that every committed `resource.json` is clean, that the Ignition versions match the base images and that the 8.1 event scripts are up to date (`lint`), and the sanitiser's and the image scripts' tests (`test`) |
| `infra` | `tofu fmt` and `tofu validate` for the modules and both stages (`lint`), `tofu test` against mock providers for the modules and the k3s `infra` stage (`test`), and a Trivy misconfiguration scan (`scan`) |
| `docker (8.1)`, `docker (8.3)` | builds and smoke-tests the image for 8.1 and 8.3 (`build`, `test`); on `main`, pushes it to GHCR and tests the pushed image (`push`) |
| `website` | forgejs's `website.yml`: Gitleaks over the repository and OSV-Scanner, Biome and the type check, the build, and the built site's links and accessibility; `website / lint (markdown)` runs markdownlint over every Markdown file |
| `pages` | on `main`, deploys this site to GitHub Pages |
| `e2e (published)`, `e2e (ignition-helm)` | deploys both k3s stages to a throwaway k3d cluster and runs `scripts/e2e-check.sh` (`deploy`): on a pull request that changes `cluster/`, `gateway/`, `projects/` or `database/`, against the pinned chart, and nightly, also against an ignition-helm branch |
| `deploy` | on a manual run (or a push to `main` with `DEPLOY_ON_PUSH`), plans the k3s environment (`plan`) and applies the reviewed plan (`apply`) |
| `version`, `publish` | on `main`, release-please's release pull request and release (`version / release`), then the release's project exports and image digests (`publish / assets`) |
| `patch (projects)` | weekly, on a manual run and after a Dependabot merge, proposes a refresh of forgepy's managed configs as a pull request (`update`) |
| `merge` | on Dependabot's pull requests, asks for a review and turns on squash auto-merge once every check passed or was skipped (`review`, `squash`) |

On `main`, release-please keeps a release pull request open with the next version and changelog, generated from the Conventional Commits. Merging it creates the release as a draft; the same run checks it, publishes its images, and `publish / assets` attaches the project exports and image digests and publishes it.

Every published tag starts with the Ignition version:

| Tag | Published |
| --- | --- |
| `<ignition version>-main` | Every push to `main` |
| `<ignition version>-sha-<commit>` | Every push to `main` |
| `<ignition version>-<release version>` | Each release |

To deploy, set the new release's image tag (and optionally its digest) in the environment and apply it: by hand, or with a manual run of `index`, whose `deploy / apply` applies the `deploy / plan` the `k3s` environment's reviewers approved (see [Cluster](../../components/cluster/#from-ci)). With a staging environment, a push to `main` can deploy there, and prod gets the same tag once staging has run it ([Cluster](../../components/cluster/#several-environments)). Because the projects are in the image, a rollback is deploying the previous tag.

## A hotfix

A deployed gateway's projects come from its image, so even a one-line fix to a production script is a pull request, a release and a deploy. Editing the gateway in the Designer would last only until its next restart. The route, with rough times: step 2's are from this repository's own CI runs on GitHub's hosted runners, and the rest are estimates to replace with your own:

| Step | What happens | Time |
| --- | --- | --- |
| 1. Fix | A branch from `main`, the fix and its test, checked locally (`uv run poe lint`, `type`, `compat`, `test`, and the develop stack) | Yours |
| 2. Pull request | The checks for what changed: for a script, `library` (about a minute), `scripts` (under a minute), `docker` (3 to 4 minutes, build and smoke test) and `e2e (published)` (about 10 minutes) | About 12 minutes |
| 3. Review and merge | A reviewer approves; merging runs `main`'s pipeline, which pushes the `<ignition version>-main` and `-sha-<commit>` images | About 5 minutes |
| 4. Release | Merging release-please's pull request (a `fix:` makes a patch release) runs the release's checks, pushes its images and attaches its files | About 10 minutes |
| 5. Staging | The release's tag in staging's `TFVARS`, then a deploy (on the push, or a manual run): plan, approval, apply, and the gateways' rolling restart | 10 to 15 minutes, plus the approval |
| 6. Prod | The same tag in prod's `TFVARS`, and a manual run with `environment: prod` | 10 to 15 minutes, plus the approval |

That's about an hour from a reviewed fix to prod, most of it waiting on checks and approvals that a direct edit would skip. For an outage, steps 3 and 4 can run back to back as soon as the checks pass. Deploy times depend on the cluster, chiefly how long the gateways take to start, so time your own staging deploy once and keep the number here.
