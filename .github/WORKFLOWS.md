# GitHub workflows

This repository uses GitHub Actions to check the projects and the infrastructure code, version the repository, build and publish the gateway image, and check and deploy a documentation site in `webpage/` if there is one. This page describes each workflow for contributors and maintainers.

## CI orchestration

The root workflow, [`.index.yml`](./workflows/.index.yml) (`index`), runs on every pull request, every push to `main`, a manual run, the `auto-merged` dispatch the merge pipeline sends, weekly for the patch pipeline, and nightly for the e2e pipeline. Each of its jobs calls one pipeline, or is a stage of one, so the run page lists every job as `<pipeline> / <stage>`. The pipelines are [forgepy](https://github.com/apollogeddon/forgepy)'s and [forgejs](https://github.com/apollogeddon/forgejs)'s shared ones, and five of the repository's own: [`scripts.yml`](./workflows/scripts.yml), [`infra.yml`](./workflows/infra.yml), [`docker.yml`](./workflows/docker.yml), [`e2e.yml`](./workflows/e2e.yml) and [`deploy.yml`](./workflows/deploy.yml).

| Job | Pipeline | Runs |
| --- | --- | --- |
| `changes` | (this workflow) | Always: on a pull request, works out which checks the change needs. Each check runs only when its own files, or a workflow, changed |
| `commits / lint` | (this workflow) | On a pull request: its title and, unless a bot opened it, each commit, against Conventional Commits (`scripts/commit_check.py`) |
| `version / release` | forgepy's `version.yml` | On `main`, except on the weekly schedule ([Releases](#releases)) |
| `library (8.1)`, `library (8.3)` / `lint`, `scan`, `test` | forgepy's `library.yml` | On a pull request that changes `projects/`, and on `main` when the run creates a release ([Projects](#projects)) |
| `scripts / lint`, `scripts / test` | `scripts.yml` | On a pull request that changes the scripts, the gateway, the projects or the database, and for a release ([Scripts](#scripts)) |
| `infra / lint`, `infra / test`, `infra / scan` | `infra.yml` | On a pull request that changes the OpenTofu code or the Dockerfile, and for a release ([Infra](#infra)) |
| `docker (8.1)`, `docker (8.3)` / `build`, `test`, `push` | `docker.yml` | On a pull request that changes the image, once the library and scripts checks pass; on every push to `main`, which pushes the image ([Gateway image](#gateway-image)) |
<!-- ignite: kubernetes only -->
| `e2e (published) / deploy`, `e2e (ignition-helm) / deploy`, `e2e (upgrade) / deploy`, `e2e (convergence) / deploy` | `e2e.yml` | On a pull request that changes the cluster code, the gateway, the projects or the database, against the pinned chart, and as an upgrade from its base when it changes the cluster code or the image; nightly and on a manual run, also against an ignition-helm branch ([E2E](#e2e)) |
<!-- ignite: end kubernetes -->
<!-- ignite: compose only -->
| `e2e (compose) / check` | `compose.yml` | On a pull request that changes `compose/`, the gateway, the projects, the database or the config the stack applies; nightly and on a manual run ([Compose](#compose)) |
<!-- ignite: end compose -->
<!-- ignite: kubernetes only -->
| `deploy / plan`, `deploy / apply` | `deploy.yml` | On a manual run, and on a push to `main` when the `DEPLOY_ON_PUSH` variable is `true` ([Deploy](#deploy)) |
<!-- ignite: end kubernetes -->
| `publish / assets` | (this workflow) | When the run creates a release, once its checks and images pass ([Releases](#releases)) |
| `website / lint`, `scan`, `build`, `check` | forgejs's `website.yml` | Every run but the weekly one, when there's a site in `webpage/` ([Documentation site](#documentation-site)) |
| `website / lint (markdown)` | (this workflow) | Every run but the weekly one, when there's a site in `webpage/` |
| `docs / lint` | (this workflow) | Every run but the weekly one ([Documentation site](#documentation-site)) |
| `pages / deploy` | forgejs's `pages.yml` | On `main`, once the site's checks pass, when there's a site |
| `patch (projects) / update` | forgepy's `patch.yml` | Weekly, on a manual run, and after the `auto-merged` dispatch ([Patches](#patches)) |
| `merge / review`, `merge / squash` | forgepy's `merge.yml` | On Dependabot's pull requests, once every check above passed or was skipped ([Dependabot](#dependabot)) |

<!-- ignite: template -->

In the template itself, `ignite / test`, `ignite / starter`, `ignite / starter (8.3 only)` and `ignite / starter (choices)` (`ignite.yml`) run on every pull request, and for a release: the CLI's lint and tests, then a project made with `ignite init` from the pull request, checked as its own CI would check it ([ignite](#ignite)).

<!-- ignite: end -->

A new push to a pull request cancels its previous run. Every other run has a concurrency group of its own, so a run on `main`, running or queued, is never cancelled and a release is never created without its images.

## Projects

The `library` job runs [forgepy](https://github.com/apollogeddon/forgepy)'s `library.yml` on `projects/`, once per Ignition API (8.1 and 8.3). Each run installs that version's [Ignition API stubs](https://pypi.org/project/ignition-api-stubs/) from its uv dependency group (`ignition81` or `ignition83`):

- **Ruff**: checks formatting and lints the scripts, with forgepy's Jython 2.7 rules.
- **basedpyright**: type-checks the scripts against the API stubs.
- **Jython 2.7 compatibility** (`poe compat`): vermin fails on syntax, modules or functions Jython 2.7 lacks, and `forgepy check-jython` fails on the commas after `*args` that Jython rejects.
- **forgepy sync check**: fails if forgepy's managed configs under `projects/.forgepy/` are out of date.
- **Pytest**: runs the unit tests, with mocks for the `system.*` modules.
- **OSV-Scanner**: reports known vulnerabilities in `uv.lock`, failing a pull request on a high or critical one.

There's nothing to build, so the `build` stage is off, and Gitleaks is turned off, as the website's scan already covers the whole repository.

## Scripts

[`scripts.yml`](./workflows/scripts.yml) checks the repository tooling and the project resources.

`scripts / lint`:

- **shellcheck**: lints every shell script in the repository, with a pinned shellcheck version.
- **Sanitised resources**: fails if a committed `resource.json` still carries the Designer's noise.
- **Ignition versions**: `scripts/check-ignition-versions.sh` fails if a file names an Ignition release other than the ones pinned in `gateway/base/<line>/Dockerfile`. Dependabot moves those pins on to each line's patch releases, and this check then lists every other place the new release must go.
- **Event scripts**: fails if the 8.1 gateway event scripts are out of date with their script files.

`scripts / test`:

- **Sanitiser tests**: unit tests for the resource sanitiser.
- **Named queries**: `database/tests` checks each named query's SQL uses exactly the parameters its `resource.json` declares, then runs it, with sample values, in a PostgreSQL service built from `database/init`, inside a transaction it rolls back. A query the schema or the seed rejects fails here, not in a gateway. A project on SQL Server or MySQL (`ignite init --database`) runs the parameter checks only, without the service.
- **Ignition version check tests**: tests `scripts/check-ignition-versions.sh` itself.
- **E2E check tests**: tests `scripts/e2e-check.sh`, the e2e pipeline's checks, against stubbed `kubectl` and `curl`.
- **Restore drill tests**: tests `scripts/restore-drill.sh` against stubbed `kubectl` and `docker`: a complete restore passes, and a missing resource, no backup, a short copy or a gateway that doesn't restore each fail.
- **Asset installer tests**: tests the gateway image's asset installer.
- **API key bootstrap tests**: tests the script that installs the 8.3 API key.
- **Trial keepalive tests**: tests that the 8.1 sign-in sends any admin password as valid JSON, and that failing resets back off.

<!-- ignite: template -->

## ignite

[`ignite.yml`](./workflows/ignite.yml) checks `ignite`, the CLI in `cli/` that makes a new project from this template, and what it makes.

`ignite / test`: ruff, then the CLI's tests against a copy of the template: `ignite/manifest.toml` places every file, `init` makes a starter and an example project, `sync` updates the framework files a project hasn't changed and keeps the ones it has, and `--check` reports drift.

`ignite / starter`: a project made with `uvx --from ./cli ignite init --source .`, then the checks its own CI runs: the projects' for 8.3 and 8.1, the named queries, the scripts' tests, and its 8.1 event scripts regenerated from its 8.3 ones and compared with `ignite/starter`'s. A template change that would break a new project fails here.

`ignite / starter (8.3 only)`: the same for a project made with `--no-81`. It also fails if any `# ignite: 8.1 only` line is left in it.

`ignite / starter (choices)`: a project made with `--deploy none`, and one with `--single-gateway --no-81`. Each must be sync-clean and have valid workflows (actionlint); the first must have no Kubernetes stages or e2e jobs, and the second no alternative left commented out.

<!-- ignite: end -->

## Infra

[`infra.yml`](./workflows/infra.yml) checks the infrastructure code with OpenTofu.

`infra / lint`:

- **Format**: runs `tofu fmt -check` over `cluster/` and `develop/`.
- **Validate**: validates the `platform`, `gateway` and `resources` modules, the k3s `infra` and `config` stages, and `develop/config`. The config stages install the Ignition provider from its network mirror, checked against the build each stage's committed `.terraform.lock.hcl` records.

`infra / test`:

- **tofu test**: runs the modules' and the k3s `infra` stage's tests against mock providers: the variables' validations, the plan-time checks, and the rendered chart values, Secret, backup jobs and ingress. The Ignition provider's schema comes from its network mirror, as in `lint`.
- **Alert rules**: `promtool check rules` and `promtool test rules` on the gateway module's `metrics/alerts.yaml` and `alerts_test.yaml`, in Prometheus's own image: each alert fires when it should, and a healthy pair fires none.

`infra / scan`:

- **Trivy**: scans the OpenTofu code, the Compose file and the Dockerfile for misconfigurations, failing on high or critical ones. `.trivyignore` lists the accepted findings, each with its reason.

<!-- ignite: kubernetes only -->
## E2E

[`e2e.yml`](./workflows/e2e.yml) deploys the k3s environment to a throwaway k3d cluster on the runner, to catch what only a cluster refuses. Its one stage, `deploy`:

1. Builds the 8.3 gateway image and imports it into k3s ([k3d](https://k3d.io), a pinned binary checked against its digest), with `image_pull_policy = "Never"`.
2. Installs cert-manager with a private CA `ClusterIssuer` named `cluster-issuer`.
3. Applies `infra` and `config` as [`cluster/README.md`](../cluster/README.md#deploying-to-k3s) describes, with a generated passphrase, `accept_eula = true` for this throwaway cluster only, the host `ignition.<node IP>.nip.io`, and `SSL_CERT_FILE` for the CA.
4. Runs [`scripts/e2e-check.sh`](../scripts/e2e-check.sh), retrying each check for up to 5 minutes while the gateway restarts for its API key: both gateways Ready, the active Service on exactly one, `StatusPing` `RUNNING` through the ingress, HTTP answering 301, HTTPS sending `Strict-Transport-Security`, the API refusing a request without a key (its description included), the `demo` connection valid through the API, the Assets named query returning rows, the metrics exporter reading each gateway's redundancy state and the connection's health, and each backup job completing.
5. Runs [`scripts/perspective_check.py`](../scripts/perspective_check.py): every page in the project's `page-config` opened in Chromium through the ingress, which must connect, render components and show no quality overlay (Perspective's mark for a failed binding). A screenshot of each page is kept as the `perspective-*` artifact for 7 days.
6. Runs [`scripts/restore-drill.sh`](../scripts/restore-drill.sh): the newest gateway backup, which step 4 had the CronJob take, restored into a fresh gateway from the same image on the runner. It must reach `RUNNING` and bring back every resource in the live gateway's `core` configuration. The backup holds secrets, so it isn't kept.

On a failure it prints pods, events, certificates and gateway logs, never Secrets.

| Job | Chart | Runs |
| --- | --- | --- |
| `e2e (published)` | the gateway module's `chart_version` | On a pull request that changes `cluster/`, `gateway/`, `projects/`, `database/` or the check scripts; nightly; manual |
| `e2e (ignition-helm)` | [ignition-helm](https://github.com/apollogeddon/ignition-helm)'s `charts/failover` at `E2E_CHART_REF` (default `main`), through `chart_path` | Nightly; manual |
| `e2e (upgrade)` | the gateway module's `chart_version` | On a pull request that changes the cluster code or the image: the base commit deployed first, then the pull request applied over it |
| `e2e (convergence)` | the gateway module's `chart_version` | Nightly; manual: an upgrade from the same commit with a marked page title, watching what the new Backup serves while the Master restarts |

`e2e (upgrade)` passes the pull request's base as `upgrade_from`. The pipeline checks that commit out, builds its image, applies its own `infra` and `config` stages and runs its own `e2e-check.sh`. Then the usual steps apply the pull request's stages over the same state, as an upgrade of a running pair, and every check above runs against the upgraded deployment. A fresh deploy hides what only an upgrade meets: a field Kubernetes won't change in place, a renamed resource OpenTofu would replace, a chart upgrade the release refuses.

`e2e (convergence)` answers a question about the gateway rather than about a change: during a rolling upgrade, does the new Backup serve the new image's projects, or the old Master's copied by redundancy sync? It sets `convergence`, which builds this commit's image with the `/` page's title set to `convergence-<run id>`, deploys the same commit unmarked first, and runs `scripts/convergence-watch.sh` beside the upgrade's apply. While the Backup runs the new image and the Master is old or restarting, the ingress routes to the Backup, and the watch loads the page there (`scripts/page_title.py`). It fails if the Backup served the old title, and warns if it got no reading in that window.

To test another repository laid out as ignition-helm, call `e2e.yml` with `chart_repository` and `chart_ref`.

<!-- ignite: end kubernetes -->
<!-- ignite: compose only -->
## Compose

`e2e (compose) / check` brings the production compose stack (`compose/docker-compose.yml`) up on the runner and checks it as a user would. It builds the gateway image from the commit, writes a `compose/.env` for the run (the EULA accepted for that throwaway stack only, with generated passwords and an API key, and Caddy's own CA), and starts every service. `scripts/compose-check.sh` then checks:

- RUNNING over HTTPS, with a certificate that verifies against Caddy's CA;
- HTTP redirected to HTTPS, and HSTS sent;
- the API refusing a request without a key;
- the `config` service exiting 0, and the database connection valid;
- each backup job running.

`scripts/perspective_check.py` then opens every Perspective page through Caddy. It's the same kind of proof `e2e.yml` gives for Kubernetes ([compose/README.md](../compose/README.md)).

<!-- ignite: end compose -->
<!-- ignite: kubernetes only -->
## Deploy

[`deploy.yml`](./workflows/deploy.yml) applies the k3s environment on a manual run of `index` (Actions → index → Run workflow), and on a push to `main` when the variable `DEPLOY_ON_PUSH` is `true`. It deploys the tag or digest `TFVARS` pins, not the image the run built. A manual run also runs `index`'s other manual-run jobs, such as the image push.

- **`plan`** (environment `k3s-plan`): plans `infra` into an encrypted plan file, kept for a day.
- **`apply`** (environment `k3s`): after the required reviewers approve, applies that plan, then plans and applies `config` (8.3 only).

Give `k3s` required reviewers, both environments a deployment branch rule for `main`, and both the same secrets:

| Name | Kind | What it holds |
| --- | --- | --- |
| `KUBECONFIG` | secret | A kubeconfig allowed into the release's and the state's namespaces |
| `TF_STATE_PASSPHRASE` | secret | The state and plan passphrase |
| `TFVARS` | secret | The `infra` stage's `terraform.tfvars` |
| `CONFIG_TFVARS` | secret, optional | The `config` stage's `terraform.tfvars` |
| `CA_CERT` | secret, optional | A private CA's certificate, to verify the ingress |
| `KUBE_CONTEXT` | variable, optional | The kubeconfig context (default `default`) |
| `TF_STATE_NAMESPACE` | variable, optional | The state namespace (default `tofu-state`) |
| `DEPLOY_RUNNER` | variable, optional | A self-hosted runner's label, for a cluster on a private network |

- Without `KUBECONFIG`, `TF_STATE_PASSPHRASE` or `TFVARS`, `plan` leaves a notice and `apply` is skipped, so forks pass.
- The jobs share a concurrency group, and the state's Lease stops a second apply.
- The runner must reach the cluster's API, and the ingress for `config`.

**Staging and prod.** Several environments can share one set of stages. A manual run takes `environment` (say `prod`) and `stages` (`k3s`), and a push deploys `DEPLOY_ENVIRONMENT` from `DEPLOY_STAGES` (repository variables, say `staging` and `k3s`). Each environment then has its own GitHub environments (`staging-plan` and `staging`, `prod-plan` and `prod`), its own secrets, and its own state, `ignition-infra-<environment>` and `ignition-config-<environment>`. Its `TFVARS` sets its own `namespace` and `hostname`, so the two can share a cluster (`cluster/environments/k3s/infra/staging.example.tfvars`). An environment in its own folder, such as plain `k3s`, keeps the state names it had.

Promotion is the same image moving on: staging deploys the release's tag (or digest) from its `TFVARS`; once it has run there, set the same tag in prod's `TFVARS` and run `index` with `environment: prod`. The release's `images-<version>.txt` records which digest that was ([Releases](#releases)).

**Cloud clusters.** For EKS, GKE or AKS, use OIDC instead of a kubeconfig: grant `id-token: write` in `deploy.yml` and in `.index.yml`'s `deploy` job, add the cloud's login action (`aws-actions/configure-aws-credentials`, `google-github-actions/auth`, `azure/login`) trusting the `environment:k3s` and `environment:k3s-plan` subjects, and write the kubeconfig with its CLI (`aws eks update-kubeconfig`, `gcloud container clusters get-credentials`, `az aks get-credentials`).

<!-- ignite: end kubernetes -->
## Gateway image

[`docker.yml`](./workflows/docker.yml) builds the gateway image once per Ignition version, as `docker (8.1)` and `docker (8.3)`. It stays local rather than forgepy's `docker.yml`, as the image is `gateway/Dockerfile` with the Ignition version as a build argument, `main` pushes it as well as a release, and the pushed image is smoke-tested again:

- **`build`**: builds `gateway/Dockerfile` with the projects baked in, into the Actions cache.
- **`test`**: loads the image from that cache and smoke-tests it: that the asset installer ran, the projects load, Perspective serves them, the startup event imports the UDTs, and the icon library and web files are served. On 8.3 it also starts two gateways with an API key and checks that the key is refused over plain HTTP, taken behind a TLS proxy (`X-Forwarded-Proto: https`, as Traefik sends), and taken over plain HTTP with `GATEWAY_API_TOKEN_REQUIRE_TLS=false`.
- **`push`**: on `main`, pushes the image to `ghcr.io/apollogeddon/ignition-gateway`, with an SPDX SBOM and SLSA provenance (`mode=max`) attached as BuildKit attestations. The push builds again from the cache, so it then smoke-tests the pushed image, by digest; if that fails, a release stays a draft. When the run creates a release, it also records the release's image by digest for the release's files.

Every tag starts with the Ignition version:

| Tag | Published |
| --- | --- |
| `<ignition version>-main` | Every push to `main` |
| `<ignition version>-sha-<full commit SHA>` | Every push to `main` |
| `<ignition version>-<release version>` | When the run creates a release |

## Releases

release-please (`.github/release.json`) versions the repository from Conventional Commits. It keeps a release pull request open with the next version and the `CHANGELOG.md` entry, and creates the GitHub release and its `v<version>` tag when that pull request merges.

The release is created as a draft, with its tag created straight away (`draft` and `force-tag-creation`), because the repository's releases are immutable once published and can't take files afterwards. In the same run, as a tag that release-please creates with `GITHUB_TOKEN` doesn't start a workflow of its own:

1. The release's checks run: `library`, `scripts` and `infra`, whatever the release changed.
2. `docker / push` publishes the release's images and records each one by digest.
3. `publish / assets` runs `scripts/release-artifacts.sh` on the release's tag. It builds a zip of each Ignition project (a git archive of `projects/<project>/src`, dated with the commit, so the same commit gives the same bytes), `images-<version>.txt` with the images by digest, and `SHA256SUMS`. It attaches them to the draft and then publishes it.

If a check or an image fails, the release stays a draft. Re-running the failed jobs attaches the files and publishes it.

## Documentation site

Three jobs check an [Astro](https://astro.build/) documentation site in `webpage/` and one deploys it, when there's a site (`changes` looks for `webpage/package.json`). They aren't path filtered, as Gitleaks scans the whole repository here; without a site, the `library` checks run Gitleaks instead:

- **`website`**: calls [forgejs](https://github.com/apollogeddon/forgejs)'s `website.yml`: Gitleaks over the whole repository and OSV-Scanner on the site's dependencies (`scan`), Biome and the type check (`lint`), the build (`build`), then the built site's internal links with lychee and every page against WCAG 2.2 A and AA with axe (`check`), so a broken or inaccessible site fails the pull request.
- **`website / lint (markdown)`**: a website stage of the repository's own, as no shared pipeline lints Markdown: markdownlint-cli2, from the site's own packages, over its pages, with the rules in `webpage/.markdownlint-cli2.jsonc`.
- **`docs / lint`**: the repository's other Markdown (READMEs, `.claude`, `.github`), with PyMarkdown through uv and the rules in the root `pyproject.toml`. It needs no site, so a project made with `ignite init` has it too.
- **`pages / deploy`**: on `main`, once both pass, forgejs's `pages.yml` deploys the built site to GitHub Pages. Every push to `main` deploys it, not only a release, as a documentation change makes no release.

## Patches

Weekly, on a manual run, and after the merge pipeline's `auto-merged` dispatch, **`patch (projects)`** calls forgepy's `patch.yml`, which refreshes forgepy's managed configs in `projects/.forgepy/` and proposes the refresh as a pull request.

Vulnerable dependencies, in `projects/uv.lock` and the site's npm packages alike, are left to Dependabot security updates, which open their own pull requests that `merge` squashes like any other Dependabot update. They only run once **Dependabot security updates** are turned on in the repository's settings (Settings → Advanced Security).

## Dependabot

`merge` calls forgepy's `merge.yml` on Dependabot's pull requests: `review` asks the owner for a review, which CODEOWNERS doesn't request on a bot's, and `squash` turns on squash auto-merge once every check in the run, `e2e` and `e2e (compose)` included, passed or was skipped, then sends the `auto-merged` dispatch so `main`'s pipeline runs for the merge. GitHub Actions updates change workflow files, which the workflow token may not merge, so a person merges those.
